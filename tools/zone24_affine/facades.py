"""Affinage du quartier populaire (zone #24), 2026-12-02 — partie IMAGES.
Pour chaque module de base (P01..P16) et ses variantes (_angle_d/_g, _clair, _ocre) :
  - retouches de la texture de façade : bandes en miroir / coutures floues / demi-magasins / demi-portes / taches de
    paraboles remplacées par des clones de mur propre (même rangée -> corniches alignées) ou un enduit propre ;
  - soubassement (bande sous les portes, images 29) refait en socle de ciment ;
  - netteté : agrandissement x2 (v7) / x3 (roses, découpe propre à chaque module de la bande partagée), accentuation,
    grain d'enduit (Real-ESRGAN indisponible : torch cassé sur ce PC) ;
  - atlas « kit » par module : rideaux / portes / vitrine photographiés nets (façades de rue P20, l'exemple de
    l'utilisateur) vieillis et teintés d'après la façade, + une case de matière salie par matériau de menuiserie.
    python tools/zone24_affine/facades.py            -> assets/zone24/affinage/<glb>/... + config.json
Les retouches sont données en pixels de l'image de base (mêmes dimensions pour les variantes)."""
import json, struct, os, sys, io, glob, hashlib
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ouvertures import grouper, vers_px
from nettete_murs import net5

GAME = r'C:\dev\game'; MOD = os.path.join(GAME, 'assets', 'zone24', 'affinage', 'sources'); OUT = os.path.join(GAME, 'assets', 'zone24', 'affinage')
ANALYSE = os.environ.get('ANALYSE', os.path.join(OUT, 'analyse.json'))
P20 = os.path.join(MOD, 'facades_rue.glb')
ROSES = ['rose_%02d' % i for i in range(10)]
V7 = ['v7_6e85', 'v7_14f6', 'v7_atlas', 'v7_974a', 'v7_bbc', 'v7_9fd5']

# --- retouches (pixels de l'image de base) : clone = (dst x0, y0, x1, y1, src x0, src y0) ; enduit = (x0, y0, x1, y1, ex0, ey0, ex1, ey1 échantillon)
SPEC = {
    'v7_6e85': {'facade_avant': dict(clones=[(0, 0, 42, 690, 46, 0)], enduits=[(0, 690, 47, 950, 5, 600, 40, 680)])},
    'v7_atlas': {'facade_avant': dict(clones=[(0, 0, 46, 760, 50, 0), (622, 0, 704, 760, 228, 0)],
                                      enduits=[(582, 760, 704, 1024, 118, 800, 142, 960)])},
    'v7_974a': {'facade_avant': dict(clones=[(0, 0, 34, 782, 36, 0), (92, 0, 205, 46, 205, 0), (545, 0, 655, 782, 195, 0), (655, 0, 677, 782, 195, 0),
                                             (548, 782, 658, 1024, 0, 782), (658, 782, 677, 1024, 0, 782)])},
    'v7_bbc': {'facade_avant': dict(clones=[(578, 0, 684, 842, 250, 0), (578, 842, 684, 1024, 236, 842)])},
    'v7_9fd5': {'facade_avant': dict(clones=[(0, 0, 44, 640, 50, 0), (574, 0, 669, 640, 275, 0), (669, 0, 694, 640, 275, 0)],
                                     enduits=[(566, 640, 694, 1024, 515, 760, 560, 900)])},
    'v7_14f6': {'facade_avant_A': dict(clones=[(518, 612, 568, 1024, 462, 612), (455, 735, 520, 815, 245, 735)]),
                'facade_avant_B': dict(clones=[(0, 712, 40, 1024, 222, 712), (30, 0, 140, 54, 322, 0), (140, 0, 250, 54, 322, 0),
                                               (250, 0, 330, 54, 322, 0), (58, 600, 138, 696, 150, 600)])},
}
# roses : bande partagée 5136 x 880 ; rez-de-chaussée refait en enduit propre (taches de retouche), + taches isolées
ROSE_SPEC = {
    'rose_02': dict(rdc=(956, 626, 1383, 836), ech=(1010, 560, 1150, 600)),
    'rose_03': dict(rdc=(1383, 642, 1728, 836), ech=(1440, 520, 1500, 560)),
    'rose_04': dict(rdc=(1728, 628, 2335, 836), ech=(1760, 560, 1800, 600), enduits=[(2150, 540, 2345, 630, 2250, 470, 2300, 510)]),
    'rose_05': dict(rdc=(2335, 556, 2696, 836), ech=(2600, 480, 2690, 540)),
    'rose_06': dict(rdc=(2696, 632, 3344, 836), ech=(2850, 410, 2950, 460), enduits=[(2700, 150, 2800, 205, 2850, 230, 2950, 270)]),
    'rose_07': dict(rdc=(3344, 636, 3676, 836), ech=(3540, 560, 3600, 600)),
    'rose_08': dict(rdc=(3676, 640, 3951, 836), ech=(3700, 440, 3740, 500), enduits=[(3320, 225, 3410, 265, 3200, 280, 3260, 300)]),
    'rose_09': dict(rdc=(3951, 652, 4612, 836), ech=(4060, 600, 4180, 640), enduits=[(4185, 540, 4425, 652, 4060, 470, 4180, 520)]),
}
ROSE_K = 3; V7_K = 2


def lire_glb(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b, 20 + n + 8


def images_glb(p):
    g, b, o = lire_glb(p); r = {}
    for i, im in enumerate(g.get('images', [])):
        bv = g['bufferViews'][im['bufferView']]; s = o + bv.get('byteOffset', 0)
        r[im.get('name', 'img%d' % i)] = cv2.imdecode(np.frombuffer(b[s:s + bv['byteLength']], np.uint8), cv2.IMREAD_COLOR)
    return g, r


def lin2srgb(c): c = np.clip(np.asarray(c, np.float64), 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def bruit(h, w, seed, echelles=((1, 0.8), (2, 0.7), (5, 0.5), (13, 0.35))):
    r = np.random.default_rng(seed); g = np.zeros((h, w), np.float32)
    for s, a in echelles:
        n = r.standard_normal((h // s + 2, w // s + 2)).astype(np.float32)
        g += a * cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_NEAREST)
    return g / (g.std() + 1e-6)


def plume(h, w, f, bords):
    """masque 0..1 avec rampes de f px sur les bords demandés (g, d, h, b) ; pas de rampe au bord de l'image."""
    m = np.ones((h, w), np.float32)
    if f <= 0: return m
    r = np.minimum(np.arange(w) + 1, f) / f; rr = np.minimum(np.arange(h) + 1, f) / f
    if bords[0]: m *= r[None, :]
    if bords[1]: m *= r[::-1][None, :]
    if bords[2]: m *= rr[:, None]
    if bords[3]: m *= rr[::-1][:, None]
    return m


def cloner(I, d, f=6):
    x0, y0, x1, y1, sx, sy = d; H, W = I.shape[:2]; w, h = x1 - x0, y1 - y0
    src = I[sy:sy + h, sx:sx + w].astype(np.float32)
    if src.shape[:2] != (h, w): src = cv2.resize(src, (w, h))
    m = plume(h, w, f, (x0 > 0, x1 < W, y0 > 0, y1 < H))[..., None]
    I[y0:y1, x0:x1] = (I[y0:y1, x0:x1] * (1 - m) + src * m).astype(np.uint8)


def enduit_propre(h, w, couleur, seed, salete=1.0, socle=0, bandeau=0):
    """enduit propre et net (esprit image 40) : couleur unie + grain fin + taches très douces + bas sali."""
    c = np.array(couleur, np.float32)[None, None, :]
    g = 1 + 0.035 * bruit(h, w, seed) + 0.045 * salete * bruit(h, w, seed + 1, ((25, 1.0), (60, 0.8)))
    I = c * g[..., None]
    xs = np.linspace(0, 1, w, dtype=np.float32)[None, :]                    # coulures verticales douces
    I *= (1 - 0.035 * salete * np.clip(bruit(1, w, seed + 3, ((7, 1.0), (19, 0.7))), 0, 3))[..., None]
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    I *= 1 - 0.12 * salete * np.clip((y - 0.75) / 0.25, 0, 1)            # bas sali (éclaboussures)
    I *= 1 - 0.10 * np.clip((0.06 - y) / 0.06, 0, 1)                     # ombre sous la corniche
    if bandeau:
        b = min(bandeau, h // 4); I[:b] = np.array([224, 228, 230], np.float32) * (1 + 0.03 * bruit(b, w, seed + 5))[..., None]
        I[b:b + max(2, b // 3)] *= 0.8
    if socle:
        s = min(socle, h); gris = 0.55 * np.array([128, 134, 138], np.float32) + 0.45 * c[0, 0] * 0.85
        I[h - s:] = gris * (1 + 0.05 * bruit(s, w, seed + 2))[..., None] * np.linspace(1.0, 0.86, s)[:, None, None]
        I[h - s:h - s + 2] *= 1.12
    return np.clip(I, 0, 255).astype(np.uint8)


def poser(I, x0, y0, x1, y1, P, f=6):
    H, W = I.shape[:2]; h, w = y1 - y0, x1 - x0
    m = plume(h, w, f, (x0 > 0, x1 < W, y0 > 0, y1 < H))[..., None]
    I[y0:y1, x0:x1] = (I[y0:y1, x0:x1] * (1 - m) + P[:h, :w] * m).astype(np.uint8)


def echantillon(I, r):
    x0, y0, x1, y1 = r; return np.median(I[y0:y1, x0:x1].reshape(-1, 3), 0)


def nettete(img, k, choc=0.0, lisse=0.0, grain=0.03, seed=0):
    I = img.astype(np.float32) / 255
    if lisse > 0:
        ep = cv2.edgePreservingFilter(img, flags=1, sigma_s=12, sigma_r=0.12).astype(np.float32) / 255; I = I * (1 - lisse) + ep * lisse
    h, w = I.shape[:2]; U = cv2.resize(I, (w * k, h * k), interpolation=cv2.INTER_LANCZOS4)
    if choc > 0:
        S = U.copy(); kk = np.ones((3, 3), np.uint8)
        for _ in range(2):
            B = cv2.GaussianBlur(S, (0, 0), 1.2); L = cv2.Laplacian(cv2.cvtColor(B, cv2.COLOR_BGR2GRAY), cv2.CV_32F)
            S = np.where((L < 0)[..., None], cv2.dilate(S, kk), cv2.erode(S, kk))
        gr = cv2.cvtColor(U, cv2.COLOR_BGR2GRAY); m = np.sqrt(cv2.Sobel(gr, cv2.CV_32F, 1, 0) ** 2 + cv2.Sobel(gr, cv2.CV_32F, 0, 1) ** 2)
        m = cv2.GaussianBlur(np.clip(m * 5, 0, 1), (0, 0), 1.2)[..., None] * choc; U = U * (1 - m) + S * m
    b = cv2.GaussianBlur(U, (0, 0), 0.5 * k); U = U + 0.7 * (U - b)
    U = U * (1 + grain * bruit(h * k, w * k, seed))[..., None]
    return np.clip(U * 255, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- kit (photos nettes de P20)
CROPS = {  # pixels de facades_photo de P20 (4096 x 2305)
    'rid_gris1': (100, 1735, 296, 1995), 'rid_gris2': (334, 1735, 572, 1995), 'rid_brun': (1392, 1742, 1636, 1995),
    'rid_sombre': (3518, 1700, 3972, 1995), 'porte_bleue1': (1212, 1740, 1296, 1988), 'porte_fer1': (630, 1696, 706, 1988),
    'porte_bois': (1708, 1772, 1798, 1988), 'porte_fer_blanche': (1862, 1738, 1940, 1988), 'porte_bleue2': (2434, 1782, 2614, 1990),
    'vitrine': (2884, 1750, 3380, 2000),
}
CASES = {  # case de l'atlas 2048 x 1024 (x0, y0, x1, y1)
    'rid_gris1': (0, 0, 256, 512), 'rid_gris2': (256, 0, 512, 512), 'rid_brun': (512, 0, 768, 512), 'rid_sombre': (768, 0, 1024, 512),
    'porte_bleue1': (0, 512, 256, 1024), 'porte_fer1': (256, 512, 512, 1024), 'porte_bois': (512, 512, 768, 1024), 'porte_fer_blanche': (768, 512, 1024, 1024),
    'porte_bleue2': (1024, 0, 1536, 512), 'vitrine': (1536, 0, 2048, 256),
}
GRILLE_CASES = [(1536 + 128 * (i % 4), 256 + 128 * (i // 4)) for i in range(8)] + [(1024 + 128 * (i % 8), 512 + 128 * (i // 8)) for i in range(32)]


def vieillir(P, teinte, force, seed):
    """usure : teinte de la façade voisine, poussière, bas sali, coulures de rouille, piqûres."""
    h, w = P.shape[:2]; I = P.astype(np.float32); r = np.random.default_rng(seed)
    t = np.array(teinte, np.float32); I = I * (0.78 + 0.22 * t / max(t.mean(), 1))[None, None, :] * (1 - 0.1 * force) + 0.1 * force * t
    lum = I.mean(2, keepdims=True); I = I * (1 - 0.18 * force) + lum * 0.18 * force       # un peu désaturé
    I *= (1 + 0.07 * force * bruit(h, w, seed, ((max(2, w // 12), 1.0), (max(3, w // 5), 0.8))))[..., None]
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    I = I * (1 - 0.28 * force * np.clip((y - 0.8) / 0.2, 0, 1)) + np.array([60, 75, 95], np.float32) * 0.12 * force * np.clip((y - 0.8) / 0.2, 0, 1)
    for _ in range(int(3 + 6 * force)):                                                    # coulures (BGR rouille)
        x = r.integers(0, w); l = int(h * r.uniform(0.1, 0.5)); y0 = r.integers(0, h // 3); a = r.uniform(0.08, 0.22) * force
        ww = max(1, w // 80); seg = I[y0:y0 + l, x:x + ww]; ramp = np.linspace(a, 0, seg.shape[0])[:, None, None]
        I[y0:y0 + l, x:x + ww] = seg * (1 - ramp) + np.array([40, 70, 120], np.float32) * ramp
    n = int(w * h / 900 * force)
    for _ in range(n):
        x, y_ = r.integers(0, w), r.integers(0, h); I[y_, x] *= r.uniform(0.6, 0.85)
    return np.clip(I, 0, 255).astype(np.uint8)


def categorie(nom):
    n = nom.lower()
    for k in ('verre', 'rideau', 'volet', 'porte_bois', 'porte_metal', 'menuiserie_blanche', 'alu', 'fer', 'interieur', 'pierre', 'beton', 'tableau', 'soubassement_vitrine'):
        if k in n: return k
    return 'autre'


def case_matiere(nom, fac, seed, S=128):
    c = lin2srgb(fac[:3])[::-1] * 255; cat = categorie(nom); r = np.random.default_rng(seed)
    I = np.ones((S, S, 3), np.float32) * c
    y = np.linspace(0, 1, S, dtype=np.float32)[:, None]; x = np.linspace(0, 1, S, dtype=np.float32)[None, :]
    if cat == 'verre':
        g = (0.75 + 0.7 * (1 - y) ** 2 + 0.25 * np.clip(1 - np.abs(x - y * 0.6 - 0.2) * 6, 0, 1)) * np.ones_like(x); I *= g[..., None]
        I += np.array([18, 14, 10], np.float32)                     # reflets de ciel chauds
    elif cat == 'rideau':
        I *= (0.86 + 0.14 * (np.sin(y * S * 0.75) > 0))[..., None] * np.ones((1, S, 1))
    elif cat in ('volet', 'porte_bois'):
        I *= (1 + 0.06 * bruit(S, S, seed, ((1, 0.4), (3, 1.0))) * (np.abs(np.sin(x * 40 + y * 3)) * 0.6 + 0.4))[..., None]
    I *= (1 + 0.05 * bruit(S, S, seed + 7, ((6, 1.0), (20, 0.8))))[..., None]
    I *= (1 - 0.22 * np.clip((y - 0.78) / 0.22, 0, 1))[..., None]                          # bas sali
    if cat in ('menuiserie_blanche', 'alu', 'pierre', 'beton'):                            # piqûres et coulures sur le clair
        for _ in range(6):
            xx = r.integers(0, S); l = r.integers(S // 6, S // 2); I[0:l, xx:xx + 2] *= 0.9
    return np.clip(I, 0, 255).astype(np.uint8)


def case_rideau_interieur(seed, S=128):
    """vitre avec rideau intérieur clair (plis) : une partie des fenêtres."""
    r = np.random.default_rng(seed); x = np.linspace(0, 1, S)[None, :]; y = np.linspace(0, 1, S)[:, None]
    tons = [(214, 206, 190), (196, 210, 222), (170, 190, 205), (210, 200, 230)]
    c = np.array(tons[seed % len(tons)], np.float32)
    plis = 0.82 + 0.18 * np.sin(x * S * 0.45 + 2 * np.sin(y * 3)) ** 2
    I = c[None, None, :] * plis[..., None] * np.ones((S, 1, 1))
    ouvert = r.uniform(0.25, 0.45); I[:, int(S * ouvert):int(S * (ouvert + 0.12))] *= 0.35       # entrebâillé : sombre
    I *= (1 - 0.15 * y)[..., None]
    return np.clip(I, 0, 255).astype(np.uint8)


def atlas_kit(materiaux, teinte, force, seed):
    """atlas 2048 x 1024 : photos vieillies + cases de matières ; renvoie (image BGR, cases)."""
    g, ims = images_glb(P20); ph = ims['facades_photo']; A = np.full((1024, 2048, 3), 128, np.uint8); cases = {}
    for k, (x0, y0, x1, y1) in CROPS.items():
        cx0, cy0, cx1, cy1 = CASES[k]; P = cv2.resize(ph[y0:y1, x0:x1], (cx1 - cx0, cy1 - cy0), interpolation=cv2.INTER_AREA)
        A[cy0:cy1, cx0:cx1] = vieillir(P, teinte, force, seed + hash(k) % 1000); cases[k] = CASES[k]
    i = 0
    for nom, fac in materiaux:
        if i >= len(GRILLE_CASES) - 4: break
        x0, y0 = GRILLE_CASES[i]; A[y0:y0 + 128, x0:x0 + 128] = case_matiere(nom, fac, seed + i); cases['mat:' + nom] = (x0, y0, x0 + 128, y0 + 128); i += 1
    for j in range(3):
        x0, y0 = GRILLE_CASES[i]; A[y0:y0 + 128, x0:x0 + 128] = case_rideau_interieur(seed + j); cases['rideau_int:%d' % j] = (x0, y0, x0 + 128, y0 + 128); i += 1
    return A, cases


# ---------------------------------------------------------------- accessoires (linge, grilles) : RGBA 1024 x 512
def accessoires(chemin):
    from PIL import ImageDraw, ImageFilter
    S = 4; W, H = 1024 * S, 512 * S; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = np.random.default_rng(42)
    cases = {}
    couleurs = [(226, 224, 215), (52, 66, 104), (138, 48, 52), (196, 170, 108), (96, 112, 84), (200, 150, 156), (78, 78, 82), (132, 160, 186), (236, 234, 226), (166, 104, 70)]
    # 10 vêtements dans des cases de 128 x 256 (x 0..1280 -> 8 par rangée sur 1024) : rangée 0 (y 0-256)
    formes = ['tshirt', 'serviette', 'pantalon', 'drap', 'tshirt', 'robe', 'serviette', 'chemise']
    for i, f in enumerate(formes):
        x0, y0 = i * 128 * S, 0; c = couleurs[i % len(couleurs)]; w, h = 128 * S, 256 * S; m = 6 * S
        if f == 'tshirt' or f == 'chemise':
            pts = [(x0 + m + 10 * S, y0 + m), (x0 + w - m - 10 * S, y0 + m), (x0 + w - m, y0 + 40 * S), (x0 + w - 28 * S, y0 + 52 * S), (x0 + w - 28 * S, y0 + 150 * S),
                   (x0 + 28 * S, y0 + 150 * S), (x0 + 28 * S, y0 + 52 * S), (x0 + m, y0 + 40 * S)]
        elif f == 'serviette':
            pts = [(x0 + m + 8 * S, y0 + m), (x0 + w - m - 8 * S, y0 + m), (x0 + w - m - 6 * S, y0 + 200 * S), (x0 + m + 6 * S, y0 + 200 * S)]
        elif f == 'pantalon':
            pts = [(x0 + 24 * S, y0 + m), (x0 + w - 24 * S, y0 + m), (x0 + w - 18 * S, y0 + 240 * S), (x0 + 70 * S, y0 + 240 * S), (x0 + 64 * S, y0 + 90 * S),
                   (x0 + 58 * S, y0 + 240 * S), (x0 + 12 * S, y0 + 240 * S)]
        elif f == 'drap':
            pts = [(x0 + m, y0 + m), (x0 + w - m, y0 + m), (x0 + w - m, y0 + 245 * S), (x0 + m, y0 + 250 * S)]
        else:  # robe
            pts = [(x0 + 34 * S, y0 + m), (x0 + w - 34 * S, y0 + m), (x0 + w - 30 * S, y0 + 60 * S), (x0 + w - 8 * S, y0 + 230 * S), (x0 + 8 * S, y0 + 230 * S), (x0 + 30 * S, y0 + 60 * S)]
        d.polygon(pts, fill=c + (255,))
        if f in ('serviette', 'drap'):                                     # rayures
            for k in range(3): yy = y0 + (30 + 55 * k) * S; d.rectangle([x0 + m + (16 * S if f == 'serviette' else 0), yy, x0 + w - m - (16 * S if f == 'serviette' else 0), yy + 6 * S], fill=tuple(int(v * 0.75) for v in c) + (255,))
        if f == 'chemise':
            for k in range(6): d.line([(x0 + w // 2, y0 + 20 * S + k * 22 * S), (x0 + w // 2, y0 + 30 * S + k * 22 * S)], fill=(250, 250, 250, 255), width=2 * S)
        for k in range(2): xx = x0 + (34 + 60 * k) * S; d.rectangle([xx, y0, xx + 5 * S, y0 + 12 * S], fill=(220, 190, 60, 255))   # pinces
        cases[f + '_%d' % i] = [i * 128, 0, i * 128 + 128, 256]
    # grilles de fer forgé : rangée 1 (y 256-512), 4 cases 256 x 256
    for i in range(4):
        x0, y0 = i * 256 * S, 256 * S; w = 256 * S; fer = (28, 28, 30, 255) if i != 2 else (235, 235, 232, 255); e = 5 * S
        d.rectangle([x0 + 4 * S, y0 + 4 * S, x0 + w - 4 * S, y0 + w - 4 * S], outline=fer, width=e)
        nb = 7 if i % 2 == 0 else 9
        for k in range(1, nb):
            xx = x0 + 4 * S + k * (w - 8 * S) // nb
            if i == 1:   # barreaux bombés en bas (comme l'image 40)
                d.line([(xx, y0 + 4 * S), (xx, y0 + 150 * S)], fill=fer, width=e)
                d.arc([xx - 18 * S, y0 + 120 * S, xx + 18 * S, y0 + 250 * S], 270, 90, fill=fer, width=e)
            else:
                d.line([(xx, y0 + 4 * S), (xx, y0 + w - 4 * S)], fill=fer, width=e)
        for yy in (y0 + 70 * S, y0 + 180 * S):
            d.line([(x0 + 4 * S, yy), (x0 + w - 4 * S, yy)], fill=fer, width=e)
        if i in (0, 3):   # petites volutes en S entre les traverses
            for k in range(1, nb):
                cx = x0 + 4 * S + k * (w - 8 * S) // nb - (w - 8 * S) // (2 * nb)
                d.arc([cx - 9 * S, y0 + 75 * S, cx + 9 * S, y0 + 125 * S], 90, 270, fill=fer, width=3 * S)
                d.arc([cx - 9 * S, y0 + 125 * S, cx + 9 * S, y0 + 175 * S], 270, 90, fill=fer, width=3 * S)
        cases['grille_%d' % i] = [i * 256, 256, i * 256 + 256, 512]
    # ombrage doux des vêtements (plis) : bandes verticales sombres
    a = np.array(im).astype(np.float32); hh = 256 * S
    rr = np.random.default_rng(3); plis = np.ones((hh, W), np.float32)
    for c0 in range(0, W, 128 * S):                                         # plis irréguliers par vêtement
        f = rr.uniform(6, 14) * S; ph = rr.uniform(0, 6); x = np.arange(128 * S)[None, :]; y = np.arange(hh)[:, None]
        plis[:, c0:c0 + 128 * S] = 1 - 0.22 * np.sin((x + 12 * S * np.sin(y / (40.0 * S) + ph)) / f) ** 8 - 0.06 * np.sin(x / (3.1 * f) + ph) ** 2
    tissu = 1 + 0.05 * bruit(hh // S, W // S, 9, ((1, 0.6), (3, 1.0))); tissu = cv2.resize(tissu, (W, hh))
    al = a[:hh, :, 3] > 0; bord = cv2.erode(al.astype(np.uint8), np.ones((5 * S, 5 * S), np.uint8)).astype(np.float32); bord = cv2.GaussianBlur(bord, (0, 0), 3 * S)
    a[:hh, :, :3] *= (plis * tissu * (0.8 + 0.2 * bord))[..., None]
    ombre = np.linspace(0.85, 1.05, hh)[:, None] ** -1; a[:hh, :, :3] *= np.clip(ombre, 0.9, 1.15)[..., None] * 0.97
    lum = a[:hh, :, :3].mean(2, keepdims=True); a[:hh, :, :3] = a[:hh, :, :3] * 0.72 + lum * 0.28          # moins saturé
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((1024, 512), Image.LANCZOS)
    im.save(chemin); return cases



# ================================================================ PASSE 2 (2026-12-03) : kit v2
# atlas 2048 x 1024 :
#   rideaux procéduraux nets 4 x (256 x 256) en (0..1024, 0..256) ; vitres de fenêtres 8 x (128 x 256) en (0..1024, 256..512)
#   portes photo (P20) 4 x (256 x 512) en (0..1024, 512..1024) ; porte double (1024..1536, 0..512)
#   vitrines 4 x (512 x 256) ; cases de matières 64 x 64 en (1024..2048, 768..1024)
CROPS = {'porte_bleue1': (1212, 1740, 1296, 1988), 'porte_fer1': (630, 1696, 706, 1988), 'porte_bois': (1708, 1772, 1798, 1988),
         'porte_fer_blanche': (1862, 1738, 1940, 1988), 'porte_bleue2': (2434, 1782, 2614, 1990)}
CASES = {'porte_bleue1': (0, 512, 256, 1024), 'porte_fer1': (256, 512, 512, 1024), 'porte_bois': (512, 512, 768, 1024), 'porte_fer_blanche': (768, 512, 1024, 1024),
         'porte_bleue2': (1024, 0, 1536, 512),
         'rid_gris1': (0, 0, 256, 256), 'rid_gris2': (256, 0, 512, 256), 'rid_brun': (512, 0, 768, 256), 'rid_sombre': (768, 0, 1024, 256),
         'vitrine': (1536, 0, 2048, 256), 'vitrine2': (1536, 256, 2048, 512), 'vitrine3': (1024, 512, 1536, 768), 'vitrine4': (1536, 512, 2048, 768)}
for _i in range(8): CASES['vitre:%d' % _i] = (_i * 128, 256, _i * 128 + 128, 512)
GRILLE_CASES = [(1024 + 64 * (i % 16), 768 + 64 * (i // 16)) for i in range(64)]
RIDEAUX = {'rid_gris1': (172, 176, 178), 'rid_gris2': (128, 132, 134), 'rid_brun': (104, 74, 54), 'rid_sombre': (62, 64, 66)}   # RVB


def rideau_net(W, H, rvb, seed, n_lames=22):
    """rideau métallique net : caisson en haut, coulisses, lames horizontales régulières (creux / bombé), lame finale
    avec serrure et deux poignées (comme l'image 40). Renvoie BGR."""
    r = np.random.default_rng(seed); c = np.array(rvb[::-1], np.float32); I = np.ones((H, W, 3), np.float32) * c
    hc = int(H * 0.11); hb = int(H * 0.06); g = max(3, W // 40)
    y = np.arange(H, dtype=np.float32); p = (H - hc - hb) / n_lames; ph = ((y - hc) % p) / p
    prof = np.where(ph < 0.14, 0.45 + 2.8 * ph, np.where(ph < 0.55, 1.1 - 0.12 * (ph - 0.14), 1.0 - 0.18 * (ph - 0.55)))
    I[hc:H - hb] *= prof[hc:H - hb, None, None]
    I[:hc] = c * 1.05; I[hc - 3:hc] = c * 0.5; I[:2] = c * 0.8                         # caisson + ombre dessous
    I[hc:, :g] *= 0.72; I[hc:, W - g:] *= 0.72                                           # coulisses
    I[H - hb:] = c * 0.82; I[H - hb:H - hb + 2] = c * 0.55; I[H - 3:] = c * 0.5          # lame finale
    cx = W // 2; yy = H - hb // 2
    I[yy - hb // 3:yy + hb // 3, cx - 3:cx + 3] = (25, 25, 25)                            # serrure
    for x in (W // 5, 4 * W // 5): I[yy - 2:yy + 2, x - W // 30:x + W // 30] = c * 0.45   # poignées
    return vieillir(np.clip(I, 0, 255).astype(np.uint8), rvb[::-1], 0.3, seed)


def vitre_fenetre(i, seed, W=128, H=256):
    """8 vitres variées : reflet, rideaux (blanc, coloré, voilage), volet roulant mi-baissé (brun, blanc, beige), 3/4."""
    r = np.random.default_rng(seed + i); y = np.linspace(0, 1, H, dtype=np.float32)[:, None]; x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    fond = (0.8 + 0.5 * (1 - y)) * np.ones_like(x)                                         # vitre sombre, ciel en haut
    I = fond[..., None] * np.array([52, 42, 36], np.float32)
    I += 55 * np.clip(1 - np.abs(x - (0.85 - y * 0.7)) * 7, 0, 1)[..., None]                # reflet oblique
    def rideau(c, ouv):
        R = np.array(c[::-1], np.float32) * (0.82 + 0.18 * np.sin(x * W * 0.5 + 2 * np.sin(y * 4)) ** 2)[..., None]
        m = (np.abs(x - 0.5) > ouv / 2)[..., None] * np.ones((H, 1, 1)); return I * (1 - m) + R * m
    def volet(c, f):
        h = int(H * f); V = np.array(c[::-1], np.float32) * np.ones((h, W, 3), np.float32); ph = (np.arange(h) % 7) / 7
        V *= np.where(ph < 0.2, 0.62, 1.0)[:, None, None]; V[-4:] *= 0.7; J = I.copy(); J[:h] = V; return J
    if i == 0: pass
    elif i == 1: I = rideau((222, 218, 206), 0.15)
    elif i == 2: I = rideau((176, 120, 112), 0.35)
    elif i == 3: I = I * 0.6 + rideau((236, 232, 222), 0.0) * 0.4                         # voilage
    elif i == 4: I = volet((120, 84, 60), 0.5)
    elif i == 5: I = volet((222, 220, 212), 0.62)
    elif i == 6: I = volet((196, 176, 140), 0.35); I[int(H * 0.35):] = rideau((210, 205, 195), 0.3)[int(H * 0.35):]
    else: I = volet((140, 100, 70), 0.78)
    I *= (1 + 0.03 * bruit(H, W, seed + i, ((2, 1.0), (7, 0.6))))[..., None]
    return np.clip(I, 0, 255).astype(np.uint8)


def vitrine_interieur(nom_png, seed, mi_fermee=False, W=512, H=256):
    """intérieur de boutique (assets/interiors/shops) recadré, assombri, reflet de vitre, montants alu, soubassement."""
    S = cv2.imread(os.path.join(GAME, 'assets', 'interiors', 'shops', nom_png)); g = S.max(2) > 18
    ys, xs = np.where(g); S = S[ys.min():ys.max(), xs.min():xs.max()]
    h0, w0 = S.shape[:2]; cx, cy = w0 // 2, int(h0 * 0.55); cw = int(min(w0, h0 * 2) * 0.8); ch = cw // 2
    S = S[max(0, cy - ch // 2):cy + ch // 2, max(0, cx - cw // 2):cx + cw // 2]
    I = cv2.resize(S, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) * 0.62
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]; x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    I += (38 * np.clip(1 - np.abs(x - (0.2 + y * 0.5)) * 5, 0, 1) + 20 * (1 - y))[..., None]        # reflets
    I *= (1 + 0.05 * bruit(H, W, seed, ((3, 1.0), (15, 0.8))))[..., None]
    alu = np.array([60, 62, 64], np.float32)
    for xx in (0, W // 3, 2 * W // 3, W - 6): I[:, xx:xx + 6] = alu
    I[:6] = alu; I[int(H * 0.86):] = np.array([70, 74, 78], np.float32) * (1 + 0.04 * bruit(H - int(H * 0.86), W, seed + 1))[..., None]
    if mi_fermee:
        R = rideau_net(W, int(H * 0.55) + int(H * 0.11), (150, 154, 156), seed)
        I[:R.shape[0]] = R[:int(H * 0.55) + int(H * 0.11)]
    return vieillir(np.clip(I, 0, 255).astype(np.uint8), (150, 150, 150), 0.35, seed)


def atlas_kit(materiaux, teinte, force, seed):
    g, ims = images_glb(P20); ph = ims['facades_photo']; A = np.full((1024, 2048, 3), 128, np.uint8); cases = {}
    for k, (x0, y0, x1, y1) in CROPS.items():
        cx0, cy0, cx1, cy1 = CASES[k]; P = cv2.resize(ph[y0:y1, x0:x1], (cx1 - cx0, cy1 - cy0), interpolation=cv2.INTER_AREA)
        A[cy0:cy1, cx0:cx1] = vieillir(P, teinte, force, seed + len(k)); cases[k] = CASES[k]
    for i, (k, rvb) in enumerate(RIDEAUX.items()):
        x0, y0, x1, y1 = CASES[k]; A[y0:y1, x0:x1] = rideau_net(x1 - x0, y1 - y0, rvb, seed + 31 * i); cases[k] = CASES[k]
    for i in range(8):
        x0, y0, x1, y1 = CASES['vitre:%d' % i]; A[y0:y1, x0:x1] = vitre_fenetre(i, seed); cases['vitre:%d' % i] = CASES['vitre:%d' % i]
    for k, (png, mf) in {'vitrine': ('d.jpg', False), 'vitrine2': ('e.jpg', False), 'vitrine3': ('c.jpg', False), 'vitrine4': ('j.jpg', True)}.items():
        x0, y0, x1, y1 = CASES[k]; A[y0:y1, x0:x1] = vitrine_interieur(png, seed + len(k), mf); cases[k] = CASES[k]
    i = 0
    for nom, fac in materiaux:
        if i >= len(GRILLE_CASES): break
        x0, y0 = GRILLE_CASES[i]; A[y0:y0 + 64, x0:x0 + 64] = cv2.resize(case_matiere(nom, fac, seed + i), (64, 64), interpolation=cv2.INTER_AREA)
        cases['mat:' + nom] = (x0, y0, x0 + 64, y0 + 64); i += 1
    for nom, rvb in (('marche', (150, 146, 138)),):
        x0, y0 = GRILLE_CASES[i]; t = carrelage(64, 64, rvb, 30, 16); A[y0:y0 + 64, x0:x0 + 64] = t; cases['mat:' + nom] = (x0, y0, x0 + 64, y0 + 64); i += 1
    return A, cases


def dalle_toit(chemin, S=1024, seed=21):
    """dalle de toit-terrasse raccordable (2 m) : chape grise, joints tous les 50 cm, taches d'eau, mousse sombre."""
    r = np.random.default_rng(seed); c = np.array([158, 160, 160], np.float32)
    def per(n_cases, amp):
        g = r.standard_normal((n_cases, n_cases)).astype(np.float32); g = np.tile(g, (3, 3))
        g = cv2.resize(g, (3 * S, 3 * S), interpolation=cv2.INTER_CUBIC)[S:2 * S, S:2 * S]; return amp * g / (g.std() + 1e-6)
    I = np.ones((S, S, 3), np.float32) * c * (1 + per(256, 0.03) + per(64, 0.02) + per(16, 0.025))[..., None]
    t = per(6, 1.0); I *= (1 - 0.07 * np.clip(t - 0.9, 0, 1.5))[..., None]                       # taches d'eau
    I[..., 1] *= (1 + 0.03 * np.clip(per(12, 1.0), 0, 2))                                             # verdâtre
    p = S // 4
    for k in range(4): I[k * p:k * p + 3] *= 0.62; I[:, k * p:k * p + 3] *= 0.62                       # joints
    cv2.imwrite(chemin, np.clip(I, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])


def carrelage(h, w, rvb, seed, pas=24, marche=0):
    """socle / marche : carreaux de pierre grise mouchetée salis, joints sombres ; marche = nez clair + ombre en haut."""
    r = np.random.default_rng(seed); c = np.array(rvb[::-1], np.float32)
    I = np.ones((h, w, 3), np.float32) * c * (1 + 0.06 * bruit(h, w, seed, ((1, 1.0), (2, 0.8))))[..., None]
    for x0 in range(0, w, pas):
        for y0 in range(marche, h, pas):
            I[y0:y0 + pas, x0:x0 + pas] *= r.uniform(0.9, 1.07)
    I[marche::pas] *= 0.6; I[:, ::pas] *= 0.6
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]; I *= 1 - 0.22 * np.clip((yy - 0.5) / 0.5, 0, 1)
    I *= (1 + 0.08 * bruit(h, w, seed + 3, ((max(2, w // 20), 1.0), (max(3, w // 6), 0.7))))[..., None]
    if marche:
        I[:marche] = c * 1.12 * (1 + 0.04 * bruit(marche, w, seed + 5))[..., None]; I[:3] = c * 1.25; I[marche:marche + 4] *= 0.55
    return np.clip(I, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- principal
def teinte_facade(I, y0=None):
    h = I.shape[0]; z = I[int(h * 0.15):int(h * 0.85)]; return np.median(z.reshape(-1, 3), 0)


def plinthe_y(R, fit, W, H):
    """haut de la bande à refaire sous les portes : bas des ouvertures « porte » (px), bas de la façade (px)."""
    z0 = fit['z'][0]; bas = []
    for g in grouper(R['composantes']):
        h = g['mx'][2] - g['mn'][2]
        if g['mn'][2] - z0 < 1.0 and h > 1.6 and g['mn'][2] > z0 + 0.15: bas.append(g['mn'][2])
    if not bas: return None
    zt = min(bas); _, yt = vers_px(fit, 0, zt, W, H); return int(yt) - 2


def main():
    A = json.load(open(ANALYSE)); os.makedirs(OUT, exist_ok=True)
    acc = accessoires(os.path.join(OUT, 'accessoires.png')); dalle_toit(os.path.join(OUT, 'dalle_toit.jpg')); cfg = {'dalle_toit': os.path.join(OUT, 'dalle_toit.jpg'), 'accessoires': os.path.join(OUT, 'accessoires.png'), 'acc_cases': acc, 'modules': {}}
    seuls = sys.argv[1:]
    # bande des roses
    _, rims = images_glb(os.path.join(MOD, 'rose_00.glb')); strip = rims['facades'].copy()
    for k, s in ROSE_SPEC.items():
        x0, y0, x1, y1 = s['rdc']; c = echantillon(strip, s['ech'])
        poser(strip, x0, y0, x1, y1, enduit_propre(y1 - y0, x1 - x0, c, hash(k) % 999, 0.9, socle=int((y1 - y0) * 0.14), bandeau=int((y1 - y0) * 0.05)), f=3)
        for e in s.get('enduits', []):
            c2 = echantillon(strip, e[4:]); poser(strip, e[0], e[1], e[2], e[3], enduit_propre(e[3] - e[1], e[2] - e[0], c2, 7, 0.4), f=8)
    for k in ROSES:
        fit = A[k]['images']['facades']['av']; Hs, Ws = strip.shape[:2]
        x0 = max(0, int(fit['u'][0] * Ws)); x1 = min(Ws, int(np.ceil(fit['u'][1] * Ws))); yt = int((1 - fit['v'][1]) * Hs)
        c = echantillon(strip, (x0 + 5, yt + 46, x1 - 5, yt + 70)); hh = 42
        P = enduit_propre(hh + 8, x1 - x0, c, 13, 0.5); P[:4] = np.clip(c * 1.18, 0, 255); P[4:6] = np.clip(c * 0.7, 0, 255)
        poser(strip, x0, max(0, yt - 8), x1, yt + hh, P, f=0)
    for base in V7 + ROSES:
        if seuls and base not in seuls: continue
        R = A[base]; d = os.path.join(OUT, base); os.makedirs(d, exist_ok=True)
        mats = []; fac_img = None
        for f in sorted(glob.glob(os.path.join(MOD, base + '*.glb'))):
            nomv = os.path.basename(f)[:-4]
            if nomv != base and not nomv[len(base):].startswith(('_angle', '_clair', '_ocre')): continue
            g, ims = images_glb(f); entree = {'images': {}, 'seed': int(hashlib.md5(base.encode()).hexdigest()[:6], 16)}
            if not mats: mats = [(m['name'], m['pbrMetallicRoughness'].get('baseColorFactor', [1, 1, 1, 1])) for m in g['materials'] if 'baseColorTexture' not in m.get('pbrMetallicRoughness', {})]
            for nom, I in sorted(ims.items(), key=lambda t: t[0] == 'soubassement'):
                cle = None
                for sk in SPEC.get(base, {}):
                    if nom == sk or (nom.startswith(base + '_' + sk) and nom[len(base + '_' + sk):] in ('_clair', '_ocre')): cle = sk
                if base.startswith('v7') and (cle or nom.startswith(base + '_facade_avant') or nom == 'facade_avant' or nom.startswith('facade_avant')):
                    sk = cle or next((k for k in R['images'] if k.startswith('facade_avant') and (nom == k or nom.startswith(base + '_' + k))), None)
                    s = SPEC.get(base, {}).get(sk, {}); J = I.copy()
                    for c in s.get('clones', []): cloner(J, c)
                    for e in s.get('enduits', []):
                        cc = echantillon(J, e[4:]); poser(J, e[0], e[1], e[2], e[3], enduit_propre(e[3] - e[1], e[2] - e[0], cc, 11, 0.6), f=6)
                    fit = R['images'].get(sk, {}).get('av')
                    if fit:
                        H_, W_ = J.shape[:2]; yt = plinthe_y(R, fit, W_, H_)
                        if yt and yt < H_ - 4:
                            c = teinte_facade(J); gris = 0.6 * np.array([140, 140, 136]) + 0.4 * c[::-1]
                            poser(J, 0, yt, W_, H_, carrelage(H_ - yt, W_, tuple(gris), 5, pas=max(12, (H_ - yt) // 3), marche=max(5, (H_ - yt) // 4)), f=2)
                            J[yt:yt + 3] = (J[yt:yt + 3].astype(np.float32) * 1.1).clip(0, 255).astype(np.uint8)   # arête du socle
                    if fac_img is None: fac_img = J
                    J = nettete(J, V7_K, choc=0.0, lisse=0.15, grain=0.025, seed=3)
                    p = os.path.join(d, '%s__%s.jpg' % (nomv, nom)); cv2.imwrite(p, J, [cv2.IMWRITE_JPEG_QUALITY, 88]); entree['images'][nom] = p
                elif nom == 'soubassement':
                    ref = fac_img if fac_img is not None else I
                    c = echantillon(ref, (0, int(ref.shape[0] * 0.8), ref.shape[1], int(ref.shape[0] * 0.9))) * 0.92
                    gris = 0.6 * np.array([140, 140, 136]) + 0.4 * c[::-1]; J = carrelage(256, 512, tuple(gris), 9, pas=64)
                    p = os.path.join(d, '%s__%s.jpg' % (nomv, nom)); cv2.imwrite(p, J, [cv2.IMWRITE_JPEG_QUALITY, 88]); entree['images'][nom] = p
                elif nom == 'facades' and base in ROSES:
                    fit = R['images']['facades']['av']; Hs, Ws = strip.shape[:2]
                    x0 = max(0, int(fit['u'][0] * Ws) - 8); x1 = min(Ws, int(np.ceil(fit['u'][1] * Ws)) + 8)
                    y0 = max(0, int((1 - fit['v'][1]) * Hs) - 8); y1 = min(Hs, int(np.ceil((1 - fit['v'][0]) * Hs)) + 8)
                    J = net5(strip[y0:y1, x0:x1].copy(), ROSE_K, K=7, seed=4)
                    if fac_img is None: fac_img = strip[y0:y1, x0:x1].copy()
                    p = os.path.join(d, '%s__%s.jpg' % (nomv, nom)); cv2.imwrite(p, J, [cv2.IMWRITE_JPEG_QUALITY, 88]); entree['images'][nom] = p
                    entree['recadrage'] = {'image': nom, 'u0': x0 / Ws, 'u1': x1 / Ws, 'v0': 1 - y1 / Hs, 'v1': 1 - y0 / Hs}
            cfg['modules'][nomv] = entree
        # atlas kit du module (variantes : même atlas)
        t = teinte_facade(fac_img) if fac_img is not None else np.array([150, 170, 190])
        At, cases = atlas_kit(mats, t, 1.0 if base.startswith('v7') else 0.7, 17)
        p = os.path.join(d, 'kit_%s.jpg' % base); cv2.imwrite(p, At, [cv2.IMWRITE_JPEG_QUALITY, 90])
        for nomv, e in cfg['modules'].items():
            if nomv == base or nomv.startswith(base + '_'): e['kit'] = p; e['cases'] = cases; e['base'] = base
        print('images', base, len(mats), 'matériaux')
    ancien = {}
    pc = os.path.join(OUT, 'config.json')
    if seuls and os.path.exists(pc): ancien = json.load(open(pc))['modules']
    ancien.update(cfg['modules']); cfg['modules'] = ancien
    json.dump(cfg, open(pc, 'w'), indent=1)


if __name__ == '__main__':
    main()
