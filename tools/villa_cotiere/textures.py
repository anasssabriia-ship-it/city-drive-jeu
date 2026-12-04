"""Textures du kit « villa côtière » (planche de l'utilisateur, 2026-11-07 : modèle de référence des zones villa).
    python3 tools/villa_cotiere/textures.py
Source : tools/villa_cotiere/reference_x4.png (planche agrandie x4, Real-ESRGAN). Coordonnées ci-dessous en pixels de
l'affichage 2212 px de large (x K = pixels de l'image x4). Les découpes sont rendues raccordables (bords fondus avec
une copie décalée d'une demi-tuile). Palme et rameau de pin dessinés (transparence), écorce de palmier reprise de
assets/plants/date_palm.glb (PlantCatalog, CC-BY, déjà crédité).
Sortie : assets/villa_cotiere/tex/*.jpg|png"""
import random, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

ROOT = Path(__file__).resolve().parents[2]
REF = Image.open(ROOT / 'tools/villa_cotiere/reference_x4.png').convert('RGB')
K = REF.width / 2212
OUT = ROOT / 'assets/villa_cotiere/tex'; OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(7)

def crop(box):
    return REF.crop(tuple(int(round(v * K)) for v in box))

def seamless(im, size):
    """Tuile raccordable : l'image et sa copie décalée d'une demi-tuile fondues par un masque en losange."""
    im = im.resize(size, Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    b = np.roll(np.roll(a, size[1] // 2, 0), size[0] // 2, 1)
    yy, xx = np.mgrid[0:size[1], 0:size[0]]
    dx = np.abs(xx / (size[0] - 1) - 0.5) * 2; dy = np.abs(yy / (size[1] - 1) - 0.5) * 2
    w = np.clip((np.maximum(dx, dy) - 0.55) / 0.4, 0, 1)[..., None]     # bords -> copie décalée (son centre)
    return Image.fromarray((a * (1 - w) + b * w).astype(np.uint8))

def quilt(src, size, patch=96, n=None, seed=1):
    """Tuile raccordable sans motif : morceaux de la source pris au hasard, collés les uns sur les autres en boucle
    (tore), bords fondus sur 20 % seulement : l'intérieur de chaque morceau reste net (feuilles lisibles)."""
    r = random.Random(seed); src = np.asarray(src).astype(np.float32)
    patch = min(patch, src.shape[0] - 8, src.shape[1] - 8)
    W, H = size; out = np.zeros((H, W, 3), np.float32)
    yy, xx = np.mgrid[0:patch, 0:patch]; c = (patch - 1) / 2
    m = np.clip((1 - np.maximum(np.abs(xx - c), np.abs(yy - c)) / c) / 0.2, 0, 1)[..., None]
    step = patch * 0.6
    cells = [(x, y) for y in np.arange(0, H, step) for x in np.arange(0, W, step)]
    r.shuffle(cells)
    for k, (x, y) in enumerate(cells + cells[:len(cells) // 3]):
        sx = r.randrange(0, src.shape[1] - patch); sy = r.randrange(0, src.shape[0] - patch)
        x = int(x + r.uniform(-step / 3, step / 3)) - patch // 2; y = int(y + r.uniform(-step / 3, step / 3)) - patch // 2
        ys = (np.arange(patch) + y) % H; xs = (np.arange(patch) + x) % W
        a = m if k else np.ones_like(m)
        reg = out[np.ix_(ys, xs)]
        out[np.ix_(ys, xs)] = reg * (1 - a) + src[sy:sy + patch, sx:sx + patch] * a
    # (premier passage : les trous éventuels remplis par un flou de l'ensemble)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

def save(im, name, q=90):
    p = OUT / name
    if name.endswith('.png'): im.save(p)
    else: im.convert('RGB').save(p, quality=q)
    print(name, im.size)

# --- surfaces unies (pastilles « MATERIALS » de la planche) : collage de morceaux, sans motif ----------------------
up = lambda b, f=4: crop(b).resize((int((b[2] - b[0]) * K * f / 2), int((b[3] - b[1]) * K * f / 2)), Image.LANCZOS)
save(quilt(up((1540, 1291, 1634, 1362)), (512, 512), 80).filter(ImageFilter.MedianFilter(7)), 'stuc_blanc.jpg')
save(quilt(up((1671, 1291, 1765, 1362)), (512, 512), 80).filter(ImageFilter.MedianFilter(5)), 'enduit_sable.jpg')
ch = quilt(up((1540, 1291, 1634, 1362)), (512, 512), 80, seed=3).filter(ImageFilter.MedianFilter(7))
save(ImageEnhance.Color(Image.blend(ch, Image.new('RGB', ch.size, (226, 218, 200)), 0.35)).enhance(0.9), 'chaperon.jpg')
save(quilt(up((2069, 1484, 2166, 1557)), (512, 512), 96), 'gazon.jpg')
# dallage terre cuite : 3 x 3 dalles par tuile (comme la pastille), teinte de chaque dalle un peu différente, joints
nz = np.asarray(Image.effect_noise((384, 384), 40).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)[..., None] / 128 - 1
a = np.ones((384, 384, 3), np.float32) * np.array([194, 110, 86], np.float32) * (1 + 0.06 * nz)
for i in range(3):
    for j in range(3):
        a[i * 128:(i + 1) * 128, j * 128:(j + 1) * 128] *= rng.uniform(0.9, 1.07)
t = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(t)
for i in range(3):
    d.rectangle([i * 128, 0, i * 128 + 2, 384], fill=(150, 92, 76)); d.rectangle([0, i * 128, 384, i * 128 + 2], fill=(150, 92, 76))
save(t, 'terre_cuite.jpg')

# --- végétation taillée : grandes plages de la vue héros (feuilles nettes, reflets jaunes du soleil) -----------------
save(ImageEnhance.Color(ImageEnhance.Brightness(quilt(up((1250, 600, 1395, 690), 2), (1024, 1024), 110, seed=11)).enhance(1.08)).enhance(1.2), 'haie.jpg')            # haie taillée au-dessus du mur
save(ImageEnhance.Brightness(ImageEnhance.Color(quilt(up((610, 628, 880, 700), 2), (1024, 1024), 128)).enhance(0.95)).enhance(0.8), 'massif_mixte.jpg')       # massif vert / rouge devant le mur
save(ImageEnhance.Brightness(ImageEnhance.Color(quilt(up((1700, 650, 1830, 725), 2), (1024, 1024), 128)).enhance(0.95)).enhance(0.85), 'massif_rouge.jpg')     # arbuste brun-rouge (coin)
save(ImageEnhance.Color(ImageEnhance.Brightness(quilt(up((1250, 600, 1395, 690), 2), (1024, 1024), 128)).enhance(1.05)).enhance(1.15), 'buisson_rond.jpg')     # gros buisson rond près de l'entrée
save(quilt(up((240, 640, 340, 690), 2), (512, 512), 96), 'massif_bas.jpg')            # petit massif fleuri à gauche

# --- fenêtres (vue héros) -------------------------------------------------------------------------------------------
save(crop((1704, 391, 1772, 477)).resize((448, 576), Image.LANCZOS), 'fenetre_rideaux.jpg')
save(crop((1575, 402, 1591, 478)).resize((96, 448), Image.LANCZOS), 'fenetre_etroite.jpg')
# --- écorce de palmier des Canaries (bases des palmes en losanges) ---------------------------------------------------
src = ROOT / 'tools/villa_cotiere/src_palm/img0.png'     # (date_palm.glb : Phoenix_crown_01)
tr = Image.open(src).convert('RGB').crop((0, 300, 512, 2048))
tr = ImageEnhance.Contrast(ImageEnhance.Brightness(tr).enhance(0.55)).enhance(1.35)   # (planche : tronc brun-noir, marques claires)
save(quilt(tr, (512, 1024), 220, seed=4).resize((256, 1024), Image.LANCZOS), 'tronc_palmier.jpg')

# --- palme dessinée (bas = base de la palme, haut = pointe), folioles en V vers la pointe ----------------------------
def frond(w=512, h=2048, s=2):
    W, H = w * s, h * s
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = W / 2
    n = 190
    for i in range(n):
        f = i / (n - 1)
        v = 0.10 + 0.88 * f                                  # position le long de la palme
        y = H * (1 - v)
        span = math.sin(min(1, (f + 0.12) / 0.55) * math.pi / 2) * (1 - max(0, f - 0.55) / 0.45 * 0.82)
        L = (W * 0.5 - 6 * s) * span * rng.uniform(0.86, 1.0)
        for side in (-1, 1):
            ang = math.radians(rng.uniform(40, 52))          # folioles inclinées vers la pointe
            x1 = cx + side * L * math.sin(ang); y1 = y - L * math.cos(ang) * 0.55
            g = rng.uniform(0.75, 1.15)
            col = (int(52 * g), int(98 * g), int(26 * g), 255) if rng.random() > 0.3 else (int(98 * g), int(140 * g), int(36 * g), 255)
            wd = (15 + 10 * span) * s
            nx, ny = (y1 - y), -(x1 - cx); nl = math.hypot(nx, ny) or 1; nx, ny = nx / nl * wd / 2, ny / nl * wd / 2
            d.polygon([(cx - nx, y - ny), (cx + nx, y + ny), (x1, y1)], fill=col)
            d.line([(cx, y), (x1 * 0.6 + cx * 0.4, y1 * 0.6 + y * 0.4)], fill=(min(255, col[0] + 30), min(255, col[1] + 30), col[2] + 10, 255), width=max(1, s))
    for i in range(14):                                       # épines jaunes à la base
        y = H * (1 - 0.02 - 0.08 * i / 13)
        for side in (-1, 1):
            d.line([(cx, y), (cx + side * 40 * s, y - 25 * s)], fill=(170, 150, 70, 255), width=2 * s)
    d.polygon([(cx - 10 * s, H), (cx + 10 * s, H), (cx + 2 * s, 0), (cx - 2 * s, 0)], fill=(176, 170, 62, 255))   # rachis
    return im.resize((w, h), Image.LANCZOS)
save(frond(), 'palme.png')

# --- rameau de pin de Norfolk (vu de dessus : branche + rameaux en cordes de petites aiguilles) ----------------------
def spray(w=1024, h=512, s=2):
    W, H = w * s, h * s
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cy = H / 2
    for i in range(64):
        f = i / 63
        x = W * (0.04 + 0.94 * f)
        L = H * 0.47 * (0.35 + 0.65 * math.sin(min(1, f / 0.35) * math.pi / 2)) * (1 - 0.55 * max(0, f - 0.6) / 0.4)
        for side in (-1, 1):
            ang = math.radians(rng.uniform(55, 70)); x1 = x + L * math.cos(ang); y1 = cy + side * L * math.sin(ang)
            steps = int(L / (2.2 * s))
            for k in range(steps):        # corde d'aiguilles : petits traits obliques serrés
                t = k / max(1, steps - 1)
                px, py = x + (x1 - x) * t, cy + (y1 - cy) * t
                g = rng.uniform(0.7, 1.2) * (0.85 + 0.3 * t)
                c = (int(30 * g), int(66 * g), int(20 * g), 255) if rng.random() > 0.22 else (int(88 * g), int(120 * g), int(34 * g), 255)
                r = (10 - 3.5 * t) * s
                d.line([(px - r * 0.7, py - r), (px + r * 0.7, py + r)], fill=c, width=2 * s)
                d.line([(px - r * 0.7, py + r), (px + r * 0.7, py - r)], fill=c, width=2 * s)
    d.line([(0, cy), (W, cy)], fill=(95, 75, 50, 255), width=5 * s)
    return im.resize((w, h), Image.LANCZOS)
save(spray(), 'rameau_pin.png')

# --- grappes de dattes (orange) et écorce de pin -------------------------------------------------------------------
im = Image.new('RGB', (256, 256)); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 256, 256], fill=(150, 95, 25))
for i in range(1400):
    x, y = rng.uniform(0, 256), rng.uniform(0, 256); r = rng.uniform(2.5, 5); g = rng.uniform(0.8, 1.15)
    d.ellipse([x - r, y - r * 1.4, x + r, y + r * 1.4], fill=(int(235 * g), int(165 * g), int(35 * g)))
save(im.filter(ImageFilter.GaussianBlur(0.6)), 'dattes.jpg')
im = Image.new('RGB', (256, 512), (96, 78, 62)); d = ImageDraw.Draw(im)
for i in range(700):
    x, y = rng.uniform(0, 256), rng.uniform(0, 512); g = rng.uniform(0.6, 1.25)
    d.line([(x, y), (x + rng.uniform(-3, 3), y + rng.uniform(6, 22))], fill=(int(96 * g), int(78 * g), int(62 * g)), width=2)
save(seamless(im, (256, 512)), 'ecorce_pin.jpg')

# --- franges de feuilles (cartes transparentes posées sur les haies et massifs : contours feuillus de la planche) ---
# couleur de chaque feuille = pixel tiré au hasard dans la texture de la masse correspondante (raccord garanti)
def leaves(src_name, out_name, flowers=None, n=110, size=512, seed=3, green=0.0, gain=1.05, nflowers=0.1):
    r = random.Random(seed); s = 2; W = size * s
    src = np.asarray(Image.open(OUT / src_name).convert('RGB'))
    lum = src.mean(-1); pool = src[lum > np.percentile(lum, 35)]          # (pas les creux d'ombre)
    greens = pool[(pool[:, 1] > pool[:, 0] * 1.05)]                          # (feuilles vertes de la même source)
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(n):
        a = r.uniform(0, 2 * math.pi); rad = (r.random() ** 0.6) * W * 0.36
        cx, cy = W / 2 + math.cos(a) * rad, W / 2 + math.sin(a) * rad * 0.9
        L = r.uniform(60, 95) * s; w = L * r.uniform(0.34, 0.48); ang = r.uniform(0, math.pi)
        src_ = greens if (len(greens) and r.random() < green) else pool
        c = tuple(int(v) for v in src_[r.randrange(len(src_))]); c = (min(255, int(c[0] * gain)), min(255, int(c[1] * gain)), min(255, int(c[2] * gain)), 255)
        pts = []
        for k in range(16):
            t = k / 16 * 2 * math.pi; x, y = math.cos(t) * L / 2, math.sin(t) * w / 2 * (1 - 0.3 * math.cos(t))
            pts.append((cx + x * math.cos(ang) - y * math.sin(ang), cy + x * math.sin(ang) + y * math.cos(ang)))
        lit = r.uniform(1.08, 1.22); dark = r.uniform(0.72, 0.86)
        c1 = tuple(min(255, int(v * lit)) for v in c[:3]) + (255,); c2 = tuple(int(v * dark) for v in c[:3]) + (255,)
        d.polygon(pts[:9], fill=c1); d.polygon(pts[8:] + [pts[0]], fill=c2)          # deux moitiés de part et d'autre de la nervure
        d.line([pts[0], pts[8]], fill=tuple(int(v * 0.7) for v in c[:3]) + (255,), width=max(1, s))
    if flowers:
        for i in range(int(n * nflowers)):
            a = r.uniform(0, 2 * math.pi); rad = (r.random() ** 0.6) * W * 0.4
            cx, cy = W / 2 + math.cos(a) * rad, W / 2 + math.sin(a) * rad * 0.9; rr = r.uniform(10, 16) * s
            col = flowers[r.randrange(len(flowers))]
            for k in range(5):
                t = k / 5 * 2 * math.pi + r.uniform(0, 1)
                d.ellipse([cx + math.cos(t) * rr - rr * 0.7, cy + math.sin(t) * rr - rr * 0.7, cx + math.cos(t) * rr + rr * 0.7, cy + math.sin(t) * rr + rr * 0.7], fill=col)
    return save(im.resize((size, size), Image.LANCZOS), out_name)
leaves('haie.jpg', 'feuilles_haie.png', green=0.9, gain=1.42)
leaves('buisson_rond.jpg', 'feuilles_buisson.png', seed=4, green=0.9, gain=1.3)
leaves('massif_rouge.jpg', 'feuilles_rouge.png', seed=5, green=0.3, gain=1.12)
leaves('massif_mixte.jpg', 'feuilles_mixte.png', flowers=[(200, 70, 88, 255), (176, 52, 60, 255)], seed=6, green=0.72, gain=1.1, nflowers=0.03)
leaves('massif_bas.jpg', 'feuilles_bas.png', flowers=[(214, 96, 118, 255), (232, 222, 210, 255)], seed=7, green=0.92, gain=1.1, nflowers=0.035)

# coeur des masses (sous les franges) : versions assombries, les franges claires ressortent (relief de la planche)
for n in ('haie', 'buisson_rond', 'massif_rouge', 'massif_mixte', 'massif_bas'):
    save(ImageEnhance.Brightness(Image.open(OUT / f'{n}.jpg')).enhance(0.72 if n in ('haie', 'buisson_rond') else 0.62), f'{n}_coeur.jpg')

# --- matières réalistes (ambientCG, CC0 : tools/villa_cotiere/pbr_src/, 2K JPG) : couleur retintée à la teinte de la
# pastille de la planche (le détail photo est gardé : salissures, grain), relief (normal GL), ORM (occlusion, rugosité,
# métal) -> <nom>.jpg, <nom>_n.jpg, <nom>_orm.jpg. (2026-11-07, demande de l'utilisateur : « plus de texture réaliste »)
SRC = ROOT / 'tools/villa_cotiere/pbr_src'
def swatch_mean(box):
    return np.asarray(crop(box)).reshape(-1, 3).astype(np.float32).mean(0)
def load(a, kind, size):
    p = SRC / a / f'{a}_2K-JPG_{kind}.jpg'
    return Image.open(p).convert('RGB' if kind in ('Color', 'NormalGL') else 'L').resize((size, size), Image.LANCZOS) if p.exists() else None
def pbr(asset, out, target, size=1024, detail=1.0, keep_hue=0.15, rough=(1.0, 0.0), metal=False, cells=0, cell_var=0.0, grout=None):
    c = np.asarray(load(asset, 'Color', size)).astype(np.float32)
    lum = c.mean(-1, keepdims=True); L = lum / lum.mean()
    tinted = np.asarray(target, np.float32) * (1 + detail * (L - 1))
    hue = c / c.reshape(-1, 3).mean(0) * np.asarray(target, np.float32)
    col = tinted * (1 - keep_hue) + hue * keep_hue
    if cells:                                  # dalles : teinte un peu différente d'une dalle à l'autre
        r = random.Random(11); k = size // cells
        for i in range(cells):
            for j in range(cells):
                col[i * k:(i + 1) * k, j * k:(j + 1) * k] *= r.uniform(1 - cell_var, 1 + cell_var)
    if grout is not None:                      # joints (pixels sombres de la source) : couleur de joint
        g = np.clip((0.75 - L) / 0.25, 0, 1)
        col = col * (1 - g) + np.asarray(grout, np.float32) * g
    save(Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)), f'{out}.jpg')
    save(load(asset, 'NormalGL', size), f'{out}_n.jpg')
    ao = load(asset, 'AmbientOcclusion', size); ro = load(asset, 'Roughness', size); me = load(asset, 'Metalness', size) if metal else None
    R = np.asarray(ao) if ao else np.full((size, size), 255, np.uint8)
    G = np.clip(np.asarray(ro).astype(np.float32) * rough[0] + rough[1] * 255, 0, 255).astype(np.uint8)
    B = np.asarray(me) if me else np.zeros((size, size), np.uint8)
    save(Image.fromarray(np.stack([R, G, B], -1)), f'{out}_orm.jpg')

T_STUC = swatch_mean((1545, 1295, 1630, 1358)) * 1.02
T_SABLE = swatch_mean((1676, 1295, 1760, 1358))
T_CHAP = swatch_mean((1808, 1295, 1893, 1358))
T_TERRE = np.array([176, 98, 66], np.float32)
print('teintes planche', T_STUC.round(), T_SABLE.round(), T_CHAP.round())
pbr('Plaster001', 'r_stuc', T_STUC, detail=0.55, keep_hue=0.1)
pbr('Plaster007', 'r_sable', T_SABLE, detail=0.6, keep_hue=0.12)
pbr('Concrete046', 'r_chaperon', T_CHAP, detail=0.5, keep_hue=0.1)
pbr('Concrete046', 'r_bordure_blanche', T_STUC * 0.97, detail=0.45, keep_hue=0.1)
pbr('Concrete034', 'r_bordure', np.array([128, 126, 122]), detail=0.8, keep_hue=0.2)
pbr('Tiles107', 'r_terre_cuite', T_TERRE, detail=0.8, keep_hue=0.0, cells=8, cell_var=0.07, grout=(150, 128, 112))
pbr('Ground048', 'r_terre', np.array([70, 50, 36]), detail=1.0, keep_hue=0.5, size=512)
pbr('Bark012', 'r_ecorce', np.array([96, 80, 64]), detail=1.0, keep_hue=0.2, size=512)
pbr('Metal029', 'r_metal', np.array([30, 30, 29]), detail=1.0, keep_hue=0.0, size=512, metal=True)
pbr('Concrete046', 'r_beige', T_SABLE * 0.97, detail=0.5, keep_hue=0.1)          # allée devant l'entrée

# relief tiré de la luminosité (tronc des palmiers, coeur des haies et massifs) : hauteur = luminosité floutée
def normal_from(name, out, strength=3.0, blur=1.2):
    im = Image.open(OUT / name).convert('L').filter(ImageFilter.GaussianBlur(blur))
    h = np.asarray(im).astype(np.float32) / 255
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    save(Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)), out)
normal_from('tronc_palmier.jpg', 'tronc_palmier_n.jpg', 6.0)
for n in ('haie', 'buisson_rond', 'massif_rouge', 'massif_mixte', 'massif_bas'):
    normal_from(f'{n}_coeur.jpg', f'{n}_coeur_n.jpg', 5.0, 0.8)

# --- salissures (bandes transparentes posées sur les murs) : pied de mur (terre, éclaboussures), coulures sous les
# chaperons et la corniche. Alpha progressif ; tuile horizontale de 4 m.
def grime_base(W=1024, H=256, seed=21):
    r = random.Random(seed); a = np.zeros((H, W), np.float32)
    yy = np.linspace(0, 1, H)[:, None]                              # 0 = haut de la bande, 1 = pied du mur
    nz = np.asarray(Image.effect_noise((W, H), 60).filter(ImageFilter.GaussianBlur(6))).astype(np.float32) / 255
    a += np.clip((yy - 0.25) / 0.75, 0, 1) ** 1.6 * (0.55 + 0.6 * (nz - 0.5))
    im = Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255)); d = ImageDraw.Draw(im)
    for i in range(500):                                             # éclaboussures
        x = r.uniform(0, W); y = H * (1 - r.random() ** 2 * 0.6); rr = r.uniform(1, 3)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=int(r.uniform(90, 200)))
    al = np.asarray(im.filter(ImageFilter.GaussianBlur(1))).astype(np.float32) / 255 * 0.75
    rgb = np.zeros((H, W, 3), np.float32) + np.array([88, 72, 56])
    return Image.fromarray(np.dstack([rgb, al * 255]).astype(np.uint8), 'RGBA')
def streaks(W=1024, H=256, seed=22):
    r = random.Random(seed); a = np.zeros((H, W), np.float32)
    yy = np.linspace(0, 1, H)                                         # 0 = sous le chaperon
    for i in range(70):
        x = r.uniform(0, W); w = r.uniform(2, 10); L = r.uniform(0.15, 0.9) ** 1.5; s = r.uniform(0.05, 0.3)
        xs = np.arange(W); prof = np.exp(-((xs - x) / w) ** 2)
        for j, y in enumerate(yy):
            if y < L: a[j] += prof * s * (1 - y / L) ** 0.8
    a += np.clip(1 - yy / 0.1, 0, 1)[:, None] * 0.25                   # ombre sale juste sous le débord
    nz = np.asarray(Image.effect_noise((W, H), 40).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    al = np.clip(a * (0.5 + 1.0 * (nz - 0.3)), 0, 0.32)
    rgb = np.zeros((H, W, 3), np.float32) + np.array([96, 88, 76])
    return Image.fromarray(np.dstack([rgb, al * 255]).astype(np.uint8), 'RGBA')
save(grime_base(), 'salissure_pied.png')
save(streaks(), 'coulures.png')

# fenêtre étroite (la découpe de la planche était presque noire) : châssis brun, reflet de ciel, rideau clair
def narrow_window(W=128, H=448):
    im = Image.new('RGB', (W, H), (70, 52, 38)); a = np.zeros((H - 20, W - 20, 3), np.float32)
    yy = np.linspace(0, 1, H - 20)[:, None, None]
    a[:] = np.array([150, 162, 172]) * (1 - yy) + np.array([38, 44, 50]) * yy
    a[:, : (W - 20) // 2] = a[:, : (W - 20) // 2] * 0.35 + np.array([206, 186, 150]) * 0.65   # rideau
    xs = np.arange((W - 20) // 2)[None, :, None]; a[:, : (W - 20) // 2] *= 0.85 + 0.15 * np.cos(xs * 0.9)  # plis
    im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (10, 10))
    d = ImageDraw.Draw(im); d.rectangle([W // 2 - 3, 0, W // 2 + 3, H], fill=(70, 52, 38)); d.rectangle([0, H // 3 - 3, W, H // 3 + 3], fill=(70, 52, 38))
    return im
save(narrow_window(), 'fenetre_etroite2.jpg')

# --- images regroupées (allègement 2026-11-07 : moins de matériaux = moins d'appels de dessin) -------------------
# feuilles : 5 franges dans une image 2048 x 1024 (4 x 2 cases de 512) ; ordre = ATLAS_FEUILLES de build.py
FEUILLES = ['feuilles_haie.png', 'feuilles_buisson.png', 'feuilles_rouge.png', 'feuilles_mixte.png', 'feuilles_bas.png']
at = Image.new('RGBA', (2048, 1024), (0, 0, 0, 0))
for i, f in enumerate(FEUILLES):
    at.paste(Image.open(OUT / f).convert('RGBA').resize((512, 512)), ((i % 4) * 512, (i // 4) * 512))
save(at, 'feuilles_atlas.png')
# fenêtres : rideaux (x 0-640), étroite (640-832), vitre sombre / châssis (pastilles, x 832-928)
fa = Image.new('RGB', (1024, 1024), (40, 40, 40))
fa.paste(Image.open(OUT / 'fenetre_rideaux.jpg').convert('RGB').resize((640, 1024)), (0, 0))
fa.paste(Image.open(OUT / 'fenetre_etroite2.jpg').convert('RGB').resize((192, 1024)), (640, 0))
ImageDraw.Draw(fa).rectangle([832, 0, 1023, 511], fill=(13, 15, 17)); ImageDraw.Draw(fa).rectangle([832, 512, 1023, 1023], fill=(18, 18, 18))
save(fa, 'fenetres_atlas.jpg')
# petites pièces : pastilles de couleur 64 px (grille 8 x 8) ; ordre = DIVERS de build.py
def mean_of(name): return tuple(int(v) for v in np.asarray(Image.open(OUT / name).convert('RGB')).reshape(-1, 3).mean(0))
DIVERS = [(89, 166, 203), (196, 197, 197), (255, 248, 230), (135, 116, 97),   # (teintes linéaires des matériaux -> sRGB)
           mean_of('r_metal.jpg'), mean_of('r_terre.jpg'), mean_of('r_beige.jpg'), mean_of('r_ecorce.jpg')]
da = Image.new('RGB', (512, 512), (128, 128, 128)); dd = ImageDraw.Draw(da)
for i, c in enumerate(DIVERS): dd.rectangle([(i % 8) * 64, (i // 8) * 64, (i % 8) * 64 + 63, (i // 8) * 64 + 63], fill=c)
save(da, 'divers_atlas.jpg')
# salissures : coulures en haut, pied de mur en bas (chacune sur toute la largeur : la répétition horizontale reste)
sa = Image.new('RGBA', (1024, 512)); sa.paste(Image.open(OUT / 'coulures.png'), (0, 0)); sa.paste(Image.open(OUT / 'salissure_pied.png'), (0, 256))
save(sa, 'salissures.png')
