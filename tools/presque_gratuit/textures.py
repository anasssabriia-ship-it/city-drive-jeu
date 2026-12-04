"""Textures procédurales (2026-11-23, « points presque gratuits ») :
  T_Trottoir_Briques   briques de trottoir 20 x 10 cm en appareil décalé (1024 px = 2 m) : R = détail gris (joints sombres,
                       variation par brique, grain), G = parité de la brique (damier rouge / blanc), B = hauteur (normale) ;
  T_Ecume              écume répétable (RGBA, blanc, alpha = mousse) ;
  T_Gerbe              gerbe de vague contre un mur, 4 x 4 images (RGBA) : la gerbe monte, s'ouvre et retombe ;
  T_Piscine            fond de piscine en carreaux bleus avec lignes de lumière (caustiques).
    python tools/presque_gratuit/textures.py"""
from pathlib import Path
import numpy as np, cv2
ICI = Path(__file__).parent; OUT = ICI / 'textures'; OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(23)
def bruit(n, echelles, rng):
    """bruit fractal répétable (somme d'octaves de bruit lissé avec enroulement)."""
    s = np.zeros((n, n), np.float32)
    for k, (c, a) in enumerate(echelles):
        g = rng.random((c, c)).astype(np.float32)
        g = cv2.resize(np.tile(g, (3, 3)), (n * 3, n * 3), interpolation=cv2.INTER_CUBIC)[n:2 * n, n:2 * n]
        s += a * g
    return s / sum(a for _, a in echelles)
# --- briques : 1024 px = 2 m -> brique 20 x 10 cm = 102 x 51 px
N = 1024; bw, bh = N / 10, N / 20
y, x = np.mgrid[0:N, 0:N].astype(np.float32)
rang = np.floor(y / bh); xd = x + (rang % 2) * bw / 2; col = np.floor(xd / bw) % 10
idb = (rang * 10 + col).astype(int)
fx = (xd % bw) / bw; fy = (y % bh) / bh
joint = np.minimum(np.minimum(fx, 1 - fx) * bw, np.minimum(fy, 1 - fy) * bh)          # px jusqu'au joint
mortier = np.clip(joint / 4.0, 0, 1)
var = rng.uniform(0.82, 1.0, idb.max() + 1)[idb]
grain = bruit(N, [(64, 1.0), (256, 0.6)], rng)
detail = (0.35 + 0.65 * mortier) * var * (0.88 + 0.24 * grain)
parite = ((rang + col) % 2).astype(np.float32)
haut = np.clip(joint / 6.0, 0, 1) * 0.8 + 0.2 * grain
img = np.dstack([haut, parite, detail])                    # (BGR) -> R = détail, G = parité, B = hauteur
cv2.imwrite(str(OUT / 'T_Trottoir_Briques.png'), (np.clip(img, 0, 1) * 255).astype(np.uint8))
gx = cv2.Sobel(haut, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(haut, cv2.CV_32F, 0, 1, ksize=3); k = 1.5
Nn = np.dstack([np.ones_like(haut), -gy * k, -gx * k]); Nn /= np.linalg.norm(Nn, axis=2, keepdims=True)
cv2.imwrite(str(OUT / 'T_Trottoir_Briques_N.png'), ((Nn * 0.5 + 0.5) * 255).astype(np.uint8))
# --- écume : 512 px répétable
n = 512; b = bruit(n, [(8, 1.0), (32, 0.7), (128, 0.4)], rng)
mousse = np.clip((b - 0.45) * 3.5, 0, 1) ** 1.4
cv2.imwrite(str(OUT / 'T_Ecume.png'), np.dstack([np.full((n, n), 255, np.uint8)] * 3 + [(mousse * 255).astype(np.uint8)]))
# --- gerbe : 4 x 4 images de 256 px (atlas 1024)
F = 256; atlas = np.zeros((F * 4, F * 4), np.float32); g2 = bruit(F, [(16, 1.0), (64, 0.6)], rng)
for i in range(16):
    t = i / 15.0
    hgt = np.sin(np.clip(t * 1.6, 0, 1) * np.pi / 2) * (1 - max(0, t - 0.7) / 0.3 * 0.4)    # montée puis retombée
    larg = 0.25 + 0.55 * t
    dens = (1 - t) ** 0.7
    yy, xx = np.mgrid[0:F, 0:F].astype(np.float32) / F
    base = 1 - yy                                                                         # 0 en bas, 1 en haut
    demi = 0.06 + (0.12 + 0.30 * t) * np.clip(base / max(hgt, 0.05), 0, 1.3)              # panache évasé vers le haut
    lat = np.abs(xx - 0.5) / demi
    bord = np.clip(1 - lat, 0, 1) ** 0.6 * (0.6 + 0.8 * np.roll(g2, i * 17, 1))            # bord déchiqueté
    sommet = np.clip((hgt - base) / 0.18, 0, 1) ** 0.8
    forme = np.clip(bord, 0, 1) * sommet * np.clip(base * 10, 0, 1)
    gouttes = np.clip((np.roll(g2, i * 9, 0) - 0.35) * 2.5, 0, 1)
    a = np.clip(forme * (0.5 + 0.8 * gouttes) * dens, 0, 1)
    r, c = divmod(i, 4); atlas[r * F:(r + 1) * F, c * F:(c + 1) * F] = a
cv2.imwrite(str(OUT / 'T_Gerbe.png'), np.dstack([np.full(atlas.shape, 255, np.uint8)] * 3 + [(atlas * 255).astype(np.uint8)]))
# --- piscine : 512 px = 2 m, carreaux 10 cm + caustiques
n = 512; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
carreau = np.minimum((xx % 25.6), (yy % 25.6)) < 1.5
c1 = bruit(n, [(6, 1.0), (12, 0.5)], rng); caust = np.clip(1 - np.abs(np.sin(c1 * 18)) * 3, 0, 1) ** 2
bleu = np.dstack([np.full((n, n), 0.78), np.full((n, n), 0.55), np.full((n, n), 0.12)]).astype(np.float32)   # BGR
bleu = bleu * (1 - 0.25 * carreau[..., None]) + caust[..., None] * 0.35
cv2.imwrite(str(OUT / 'T_Piscine.png'), (np.clip(bleu, 0, 1) * 255).astype(np.uint8))
print('OK', sorted(p.name for p in OUT.glob('*.png')))

# --- (2026-11-23, photo de l'utilisateur resultats_codex/2048.webp) dalles de trottoir en pierre grise mouchetée
#     40 x 40 cm (1024 px = 2 m), joints sableux, chaque dalle un peu plus claire / plus sombre ; T_Dalles (couleur) + T_Dalles_N
rng2 = np.random.default_rng(2048); N = 1024; s = N / 5
y, x = np.mgrid[0:N, 0:N].astype(np.float32)
ix, iy = np.floor(x / s), np.floor(y / s); idd = (iy * 5 + ix).astype(int)
fx, fy = (x % s) / s, (y % s) / s
j = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) * s                  # px jusqu'au joint
dalle = np.clip((j - 2.5) / 3.0, 0, 1)
teinte = rng2.uniform(0.86, 1.10, 25)[idd]; froid = rng2.uniform(-0.03, 0.04, 25)[idd]
mouch = (rng2.random((N, N)) < 0.06).astype(np.float32) * rng2.uniform(-0.35, 0.3, (N, N)).astype(np.float32)
mouch = cv2.GaussianBlur(mouch, (0, 0), 0.8) * 2.2
nuage = bruit(N, [(10, 1.0), (40, 0.5), (160, 0.4)], rng2)
g_ = (0.455 * teinte * (0.9 + 0.2 * nuage) + mouch * 0.25)
pierre = np.dstack([g_ * (1.0 + froid), g_ * (1.0 + froid * 0.3), g_ * 1.02])       # (BGR) gris un peu bleuté par endroits
sable = np.dstack([np.full((N, N), 0.52), np.full((N, N), 0.53), np.full((N, N), 0.53)]) * (0.85 + 0.3 * nuage[..., None])
col = pierre * dalle[..., None] + sable * (1 - dalle[..., None])
cv2.imwrite(str(OUT / 'T_Dalles.png'), (np.clip(col, 0, 1) * 255).astype(np.uint8))
h_ = dalle * 0.8 + 0.15 * nuage + 0.05 * mouch
gx = cv2.Sobel(h_, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(h_, cv2.CV_32F, 0, 1, ksize=3)
Nn = np.dstack([np.ones_like(h_), -gy * 1.2, -gx * 1.2]); Nn /= np.linalg.norm(Nn, axis=2, keepdims=True)
cv2.imwrite(str(OUT / 'T_Dalles_N.png'), ((Nn * 0.5 + 0.5) * 255).astype(np.uint8))
# --- bordure peinte usée (512 px = 1 m) : R = peinture présente (1) / béton à nu (0), G = crasse (taches sombres), B = grain
n = 512; pb = bruit(n, [(6, 1.0), (24, 0.8), (96, 0.6), (256, 0.4)], rng2)
peinture = np.clip((pb - 0.18) * 6.0, 0, 1)                                         # ~60 % peint, larges plaques parties (photo 2026-11-23 033441)
crasse = np.clip((bruit(n, [(8, 1.0), (48, 0.7), (200, 0.5)], rng2) - 0.55) * 3.0, 0, 1)
grainb = bruit(n, [(128, 1.0), (512, 0.8)], rng2)
cv2.imwrite(str(OUT / 'T_Bordure.png'), (np.dstack([grainb, crasse, peinture]) * 255).astype(np.uint8))
print('OK dalles + bordure')