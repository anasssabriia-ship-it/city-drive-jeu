"""Préparation des textures pour l'immeuble résidentiel à partir de la planche de vues.
Source : C:\\Users\\anass\\Pictures\\bbbc38f4-4283-40a6-bca6-7e50feea0c09.png
Sorties dans assets/buildings/immeuble_residence_bbc/ :
  - facade_avant.jpg  : texture principale de la façade de face (recadrée, redressée)
  - mur_lateral.jpg   : crépi ocre usé pour les murs pignon/arrière
  - toit.jpg          : toiture plate / chape usée
  - soubassement.jpg  : bandeau noir granuleux du bas
  - bordure.jpg       : bandeau rouge/orange entre étages et autour du rez
"""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

sys.stdout.reconfigure(encoding='utf-8')
SRC = Path(r'C:\Users\anass\Pictures\bbbc38f4-4283-40a6-bca6-7e50feea0c09.png')
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets' / 'buildings' / 'immeuble_residence_bbc'
OUT.mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(7)

def bruit(h, w, scale, amp):
    n = rng.random((h // scale + 2, w // scale + 2)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    return 1 + (n - .5) * 2 * amp


# ---------------------------------------------------------------- façade avant : recadrage de la vue de face
im = Image.open(SRC)
W, H = im.size
# la vue de face occupe le tiers gauche de la planche, du haut jusqu'aux deux tiers de la hauteur
face = im.crop((0, 0, W * 0.34, H * 0.72))
# recadrage automatique du fond blanc
a = np.asarray(face.convert('RGBA'), np.int16)
rgb, alpha = a[..., :3], a[..., 3]
mask = ~((rgb > 240).all(2) & (alpha > 200))
ys, xs = np.nonzero(mask)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
face_crop = face.crop((x0, y0, x1 + 1, y1 + 1))
# redressement : la façade est presque orthogonale ; on la redimensionne simplement en rectangle
fw, fh = face_crop.size
# on la met à une résolution de 1024 de haut
face_tex = face_crop.resize((int(fw * 1024 / fh), 1024), Image.LANCZOS)
# amélioration légère du contraste pour le jeu
face_tex = ImageEnhance.Contrast(face_tex).enhance(1.05)
face_tex.save(OUT / 'facade_avant.jpg', quality=92)
print('facade_avant.jpg', face_tex.size)

# couleurs moyennes relevées sur la façade, pour générer les autres murs
cols = rgb[mask].mean(0)
print('couleur moyenne facade', np.round(cols).astype(int))

# ---------------------------------------------------------------- mur latéral/arrière : crépi ocre usé (moins de taches rondes, plus de salissures façon façade)
MW, MH = 512, 1024
mur = np.zeros((MH, MW, 3), np.float32)
# base ocre/beige proche de la façade moyenne
c_base = np.array([200, 165, 125], np.float32)
for y in range(MH):
    mur[y] = c_base
# taches d'humidité / écaillage irréguliers, allongés verticalement (ruissellement)
for _ in range(120):
    cx, cy = rng.integers(0, MW), rng.integers(0, MH)
    rx, ry = rng.integers(8, 50), rng.integers(20, 120)
    k = rng.uniform(0.6, 0.95)
    col = c_base * k
    if rng.random() < .30:
        col = np.array([170, 130, 90], np.float32)  # tache rougeatre
    for dy in range(-ry, ry + 1):
        for dx in range(-rx, rx + 1):
            if (dx/rx)**2 + (dy/ry)**2 <= 1:
                yy, xx = cy + dy, cx + dx
                if 0 <= yy < MH and 0 <= xx < MW:
                    mur[yy, xx] = mur[yy, xx] * 0.6 + col * 0.4
mur *= bruit(MH, MW, 5, .12)[..., None]
mur = np.clip(mur, 0, 255).astype(np.uint8)
M = Image.fromarray(mur)
# fissures fines aléatoires
dr = ImageDraw.Draw(M)
for _ in range(18):
    x1, y1 = rng.integers(0, MW), rng.integers(0, MH)
    a = rng.uniform(-0.3, 0.3)  # presque verticales
    L = rng.integers(40, 180)
    x2, y2 = x1 + L * math.sin(a), y1 + L * math.cos(a)
    dr.line([(x1, y1), (x2, y2)], fill=(115, 90, 65), width=1)
M = M.filter(ImageFilter.GaussianBlur(.35))
M.save(OUT / 'mur_lateral.jpg', quality=90)
print('mur_lateral.jpg', M.size)

# ---------------------------------------------------------------- toit : béton / chape usée avec quelques taches
RW, RH = 512, 512
toit = np.full((RH, RW, 3), [180, 175, 165], np.float32)
for _ in range(40):
    cx, cy = rng.integers(0, RW), rng.integers(0, RH)
    r = rng.integers(15, 60)
    col = np.array([150, 145, 135], np.float32) if rng.random() < .6 else np.array([120, 115, 105], np.float32)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx*dx + dy*dy <= r*r:
                yy, xx = cy + dy, cx + dx
                if 0 <= yy < RH and 0 <= xx < RW:
                    toit[yy, xx] = toit[yy, xx] * 0.5 + col * 0.5
toit *= bruit(RH, RW, 6, .10)[..., None]
Image.fromarray(np.clip(toit, 0, 255).astype(np.uint8)).save(OUT / 'toit.jpg', quality=90)
print('toit.jpg', (RW, RH))

# ---------------------------------------------------------------- béton du local de toit : gris usé, taché
BW2, BH2 = 512, 512
beton = np.full((BH2, BW2, 3), [155, 148, 138], np.float32)
for _ in range(60):
    cx, cy = rng.integers(0, BW2), rng.integers(0, BH2)
    r = rng.integers(10, 70)
    col = np.array([120 + rng.integers(-15,15), 115 + rng.integers(-15,15), 105 + rng.integers(-15,15)], np.float32)
    if rng.random() < .4:
        col = np.array([90, 85, 78], np.float32)  # tache sombre d'humidité
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx*dx + dy*dy <= r*r:
                yy, xx = cy + dy, cx + dx
                if 0 <= yy < BH2 and 0 <= xx < BW2:
                    beton[yy, xx] = beton[yy, xx] * 0.55 + col * 0.45
beton *= bruit(BH2, BW2, 6, .10)[..., None]
Image.fromarray(np.clip(beton, 0, 255).astype(np.uint8)).save(OUT / 'beton_attic.jpg', quality=90)
print('beton_attic.jpg', (BW2, BH2))

# ---------------------------------------------------------------- soubassement : noir granuleux
SW, SH = 512, 256
soub = np.full((SH, SW, 3), [35, 35, 38], np.float32)
soub *= bruit(SH, SW, 2, .15)[..., None]
soub += rng.normal(0, 6, soub.shape)
Image.fromarray(np.clip(soub, 0, 255).astype(np.uint8)).save(OUT / 'soubassement.jpg', quality=90)
print('soubassement.jpg', (SW, SH))

# ---------------------------------------------------------------- bordure rouge/orange
BW, BH = 512, 128
bord = np.full((BH, BW, 3), [165, 80, 55], np.float32)
bord *= bruit(BH, BW, 2, .10)[..., None]
Image.fromarray(np.clip(bord, 0, 255).astype(np.uint8)).save(OUT / 'bordure.jpg', quality=90)
print('bordure.jpg', (BW, BH))

print('toutes les textures sont dans', OUT)
