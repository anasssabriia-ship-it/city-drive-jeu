"""Trottoir du modèle de l'utilisateur (2026-11-27, C:\\Users\\anass\\Pictures\\road__avenue__street.glb, copié en
assets/trottoir_ref/source.glb ; l'utilisateur : « je veux exactement ce trottoir après allègement, en jaune, et sur les
ronds-points en rouge et blanc ; l'asphalte de la même couleur que l'asphalte d'avant, avec quelques imperfections » ;
« ne change pas la texture rose des trottoirs des villas, mais change les bordures »).
Allègement : on ne garde du modèle (atlas 3 x 2048², 14 Mo) que ce qui sert, en petites textures :
  - T_Bordure_JN_C (512x128) : une période de bordure peinte du modèle (jaune 214,147,0 / noir, 1,29 m, moitié-moitié),
    grain de béton du modèle, salissures en bas ; T_Bordure_RB_C : même chose rouge / blanc (ronds-points) ;
  - T_MR_Trottoir_C/_N (1024², 3 m comme les UV des trottoirs) : béton gris du modèle (bande de 0,88 m x 15 m de l'atlas)
    recousu en carré répétable ;
  - T_MR_Asphalte_C (4096x2048, même disposition qu'avant) : couleur moyenne de l'ancien asphalte
    (assets/textures/road/asphalt.jpg x teinte 0,52/0,53/0,55 -> 0,105/0,111/0,104 lin.) + imperfections : fissures
    colmatées, reprises rectangulaires, taches d'huile au milieu des voies, arrachements, usure ;
  - T_MR_Plaque_C (bouche-trous) et T_MR_Caniveau_C (bande de 30 cm le long des bordures ; le modèle n'a pas de
    caniveau : asphalte un peu plus sale) à la même couleur.
    python tools/trottoir_jaune/textures.py   -> assets/trottoir_jaune/*.png"""
import os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
Image.MAX_IMAGE_PIXELS = None
REF = 'C:/dev/game/assets/trottoir_ref/'; O = 'C:/dev/game/assets/trottoir_jaune/'; os.makedirs(O, exist_ok=True)
S = 'C:/Users/anass/AppData/Local/Temp/claude/9d5cc9691a2e2284/ae11f0a1-15bb-403b-8dd1-52172a4b0dd5/scratchpad/tex/'
lin = lambda a: (np.asarray(a, float) / 255.0) ** 2.2
srgb = lambda l: (np.clip(l, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)
rng = np.random.default_rng(27)
atlas = np.asarray(Image.open(REF + 'tex0.png').convert('RGB')).astype(float)
natlas = np.asarray(Image.open(REF + 'tex2.png').convert('RGB')).astype(float)
# béton du trottoir dans l'atlas : colonnes 70..175 (u 0,034..0,085), lignes 0..2047 ; marques « SH » évitées
beton = atlas[:, 70:176]; nbeton = natlas[:, 70:176]


def bruit(h, w, echelle, graine):
    r = np.random.default_rng(graine).random((max(2, h // echelle), max(2, w // echelle)))
    return np.asarray(Image.fromarray((r * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(float) / 255


# ---------- trottoir : carré de 3 m (410 px source) ----------
LH, TW, OV, N = 410, 106, 10, 4


_l = beton.mean(2); SOMBRE = (_l < _l.mean() * 0.6).sum(1) > 5      # lignes avec une marque « SH » (ou le bord)


def propre(y0):                                  # bande sans marque SH
    return not SOMBRE[y0:y0 + LH + OV].any()


starts = [y for y in range(0, 2048 - LH - OV, 37) if propre(y)]
print('bandes propres', len(starts))


def recoudre(src):
    cols = []
    for k in range(N):
        y0 = starts[(k * 5 + 3) % len(starts)]; b = src[y0:y0 + LH + OV].copy()
        a = np.linspace(0, 1, OV)[:, None, None]; b[:OV] = b[:OV] * a + b[LH:LH + OV] * (1 - a)   # raccord vertical
        cols.append(b[:LH] / b[:LH].mean((0, 1)) * src.mean((0, 1)))     # même luminosité moyenne par bande (taches gardées)
    W = N * (TW - OV); out = np.zeros((LH, W, 3)); acc = np.zeros((LH, W, 1))
    for k, c in enumerate(cols):
        x0 = k * (TW - OV); w = np.ones(TW); w[:OV] = np.linspace(0, 1, OV); w[-OV:] = np.linspace(1, 0, OV)
        for i in range(TW):
            x = (x0 + i) % W; out[:, x] += c[:, i] * w[i]; acc[:, x] += w[i]
    return out / np.maximum(acc, 1e-6)


T = recoudre(beton); Tn = recoudre(nbeton)
# bandes recousues de luminosités différentes : basse fréquence retirée (flou 60 px, en boucle), grain gardé
# (2026-11-27 matin, l'utilisateur : « le trottoir n'a pas la même texture que le GLB, les imperfections ») : plus de flou
# soustrait (il effaçait les taches) ; luminosité : dans le modèle le trottoir est 2,57 x plus clair que l'asphalte
# (0,115 / 0,045 lin.) -> 2,57 x 0,105 = 0,27 lin. (avant 0,13 : presque la couleur de la route)
_lt = lin(T); _lt *= 0.27 / _lt.mean(); T = srgb(_lt).astype(float)
# (2026-11-27, « le trottoir est toujours lisse ») imperfections sur le carré de 3 m (410 px) : fissures fines, taches,
# chewing-gums, reprises de béton plus claires ; gardées loin des bords (carré répétable)
_r = np.random.default_rng(5); _h, _w = T.shape[:2]; _lt = lin(T)
_im = Image.new('L', (_w, _h), 0); _d = ImageDraw.Draw(_im)
for _ in range(3):
    x, y = _r.uniform(60, _w - 60), _r.uniform(60, _h - 60); a = _r.uniform(0, 6.28); pts = [(x, y)]
    for _ in range(int(_r.integers(12, 30))):
        a += _r.normal(0, 0.45); x = min(max(x + 4 * np.cos(a), 8), _w - 8); y = min(max(y + 4 * np.sin(a), 8), _h - 8); pts.append((x, y))
    _d.line(pts, fill=255, width=1)
_f = np.asarray(_im).astype(float) / 255; _lt *= (1 - 0.5 * _f)[..., None]
_rep = Image.new('L', (_w, _h), 0); ImageDraw.Draw(_rep).rectangle((250, 40, 360, 130), fill=255)
_rp = np.asarray(_rep.filter(ImageFilter.GaussianBlur(1.5))).astype(float) / 255; _lt *= (1 + 0.10 * _rp)[..., None]
yy, xx = np.mgrid[0:_h, 0:_w]
for _ in range(6):                                                         # taches
    cx, cy, rr = _r.uniform(40, _w - 40), _r.uniform(40, _h - 40), _r.uniform(8, 30)
    _lt *= (1 - 0.22 * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * rr * rr)))[..., None]
for _ in range(25):                                                        # chewing-gums
    cx, cy, rr = _r.uniform(10, _w - 10), _r.uniform(10, _h - 10), _r.uniform(1.0, 2.2)
    _lt *= (1 - 0.55 * (((xx - cx) ** 2 + (yy - cy) ** 2) < rr * rr))[..., None]
_lt *= 0.27 / _lt.mean(); T = srgb(_lt).astype(float)
Image.fromarray(T.round().astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(O + 'T_MR_Trottoir_C.png')
Image.fromarray(Tn.round().astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(O + 'T_MR_Trottoir_N.png')
gr = lin(T).mean(2); gr = gr / gr.mean()                                  # grain du béton pour les bordures


# ---------- bordures peintes ----------
def bordure(c1, c2, nom):
    H, W = 128, 512
    g = np.asarray(Image.fromarray((np.clip(gr, 0, 2) * 127).astype(np.uint8)).resize((W, H))).astype(float) / 127
    A = np.zeros((H, W, 3)); A[:, :W // 2] = lin(c1); A[:, W // 2:] = lin(c2)
    A *= (0.82 + 0.18 * g)[..., None]
    v = np.linspace(0, 1, H)[:, None]                                        # v : bas (0) -> haut ; le bas est sali
    A *= (0.93 + 0.07 * bruit(H, W, 16, 5))[..., None]                       # (pas de dégradé en v : la face des tuiles va de v 0,12 à 1,33)
    use = bruit(H, W, 4, 7) > 0.90; A[use] = A[use] * 0.80 + lin((120, 118, 112)) * 0.20 * 0.6   # peinture usée
    Image.fromarray(srgb(A)).save(O + nom + '.png')


bordure((214, 147, 0), (214, 147, 0), 'T_Bordure_JN_C')   # (2026-11-27 matin, l'utilisateur : « tout en jaune, pas jaune et noir »)
bordure((196, 32, 30), (232, 232, 226), 'T_Bordure_RB_C')

# ---------- asphalte ----------
CIBLE = np.array([0.1048, 0.1111, 0.1041])


def charger(n, t): return np.asarray(Image.open(S + n + '.png').convert('RGB').resize((t, t), Image.LANCZOS)).astype(float)


asp = lin(charger('Asphalt_Road__8K_Albedo', 1366))
A = np.tile(asp, (2, 3, 1))[:2048, :4096]
A = A.mean(2, keepdims=True).repeat(3, 2)                                    # gris neutre (teinte de l'ancien, via CIBLE)
A = A / A.mean((0, 1)) * CIBLE
H, W = A.shape[:2]; v = np.linspace(0, 1, H)[:, None]
A *= (1 - 0.18 * (np.exp(-v / 0.05) + np.exp(-(1 - v) / 0.05)))[..., None]            # bords salis
A *= (1 - 0.05 * (np.exp(-((v - 0.30) / 0.05) ** 2) + np.exp(-((v - 0.70) / 0.05) ** 2)))[..., None]   # traces de roues
A *= (0.92 + 0.16 * bruit(H, W, 256, 11))[..., None]                                 # usure : grandes zones
# reprises (rectangles d'asphalte plus récent, un peu plus sombre, bords nets)
rep = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(rep)
for _ in range(7):
    w_, h_ = int(rng.integers(160, 520)), int(rng.integers(140, 420)); x_, y_ = int(rng.integers(0, W - w_)), int(rng.integers(120, H - h_ - 120))
    dr.rectangle((x_, y_, x_ + w_, y_ + h_), fill=255)
repa = np.asarray(rep).astype(float) / 255
A *= (1 - 0.13 * repa)[..., None]
# fissures colmatées (traits sombres sinueux, 3-5 px)
masq = Image.new('L', (W, H), 0); d = ImageDraw.Draw(masq)
for _ in range(16):
    x, y = rng.uniform(0, W), rng.uniform(100, H - 100); ang = rng.uniform(0, 2 * np.pi); pts = [(x, y)]
    for _ in range(int(rng.integers(20, 70))):
        ang += rng.normal(0, 0.35); x += 9 * np.cos(ang); y += 9 * np.sin(ang); pts.append((x % W, min(max(y, 0), H - 1)))
    for a_, b_ in zip(pts, pts[1:]):
        if abs(a_[0] - b_[0]) < 50: d.line((a_, b_), fill=255, width=int(rng.integers(3, 6)))
e = rep.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))             # joints des reprises colmatés aussi
fis = np.maximum(np.asarray(masq), np.asarray(e)).astype(float) / 255
A *= (1 - 0.45 * fis)[..., None]
# taches d'huile au milieu des voies
tache = np.zeros((H, W))
for vc in (0.22, 0.38, 0.62, 0.78):
    for _ in range(9):
        cx, cy = rng.uniform(0, W), (vc + rng.normal(0, 0.02)) * H; rx, ry = rng.uniform(25, 90), rng.uniform(15, 45)
        y0, y1, x0, x1 = max(0, int(cy - ry * 2)), min(H, int(cy + ry * 2)), max(0, int(cx - rx * 2)), min(W, int(cx + rx * 2))
        yy, xx = np.ogrid[y0:y1, x0:x1]
        tache[y0:y1, x0:x1] = np.maximum(tache[y0:y1, x0:x1], np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)))
A *= (1 - 0.30 * tache * bruit(H, W, 12, 13))[..., None]
# arrachements (petits trous plus sombres)
for _ in range(10):
    cx, cy = rng.uniform(40, W - 40), rng.uniform(80, H - 80); r = rng.uniform(10, 30)
    y0, y1, x0, x1 = int(cy - r), int(cy + r), int(cx - r), int(cx + r)
    yy, xx = np.ogrid[y0:y1, x0:x1]
    m = ((xx - cx) ** 2 + (yy - cy) ** 2) < r * r * (0.6 + 0.4 * rng.random((y1 - y0, x1 - x0)))
    sub = A[y0:y1, x0:x1]; sub[m] *= 0.6
A = A / A.mean((0, 1)) * CIBLE                                                   # couleur moyenne = l'ancien asphalte
Image.fromarray(srgb(A)).save(O + 'T_MR_Asphalte_C.png')
P = lin(charger('Asphalt_Road__8K_Albedo', 2048)); P = P.mean(2, keepdims=True).repeat(3, 2); P *= (0.92 + 0.16 * bruit(2048, 2048, 256, 17))[..., None]
P = P / P.mean((0, 1)) * CIBLE * 0.97; Image.fromarray(srgb(P)).save(O + 'T_MR_Plaque_C.png')
C = srgb(A[200:200 + 244, 0:820])                                                # ~1 m x 0,30 m d'asphalte de bord
C = lin(np.asarray(Image.fromarray(C).resize((512, 154), Image.LANCZOS))) * 0.85
Image.fromarray(srgb(C)).save(O + 'T_MR_Caniveau_C.png')
for f in sorted(os.listdir(O)): print(f, os.path.getsize(O + f) // 1024, 'Ko')
