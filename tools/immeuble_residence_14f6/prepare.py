"""Préparation des textures pour le troisième immeuble (forme en L, deux volumes).
Source : C:\\Users\\anass\\Pictures\\14f640b4-5311-4de0-b584-8a37e67b919b.png
"""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

sys.stdout.reconfigure(encoding='utf-8')
SRC = Path(r'C:\Users\anass\Pictures\14f640b4-5311-4de0-b584-8a37e67b919b.png')
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets' / 'buildings' / 'immeuble_residence_14f6'
OUT.mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(31)

def bruit(h, w, scale, amp):
    n = rng.random((h // scale + 2, w // scale + 2)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    return 1 + (n - .5) * 2 * amp


# ---------------------------------------------------------------- façade avant : on découpe les deux volumes
im = Image.open(SRC)
W, H = im.size
face = im.crop((0, 0, W * 0.50, H * 0.60))
a = np.asarray(face.convert('RGBA'), np.int16)
rgb, alpha = a[..., :3], a[..., 3]
mask = ~((rgb > 240).all(2) & (alpha > 200))
ys, xs = np.nonzero(mask)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
face_crop = face.crop((x0, y0, x1 + 1, y1 + 1))
fw, fh = face_crop.size
print('face crop', fw, fh)

# Le bâtiment est en deux volumes : gauche (bas) et droite (haut).
# Dans la photo, le toit du volume gauche est environ à y = 0,25 de la hauteur depuis le haut.
# Coordonnées relatives dans face_crop :
split_x = 0.495  # joint vertical entre les deux volumes
roof_A_y = 0.245  # toit du volume A depuis le haut

sx = int(fw * split_x)
ry = int(fh * roof_A_y)

# Volume A (gauche, bas) : x 0..sx, y ry..fh-1
face_A = face_crop.crop((0, ry, sx, fh))
face_A = face_A.resize((int(face_A.width * 1024 / face_A.height), 1024), Image.LANCZOS)
face_A = ImageEnhance.Contrast(face_A).enhance(1.05)
face_A.save(OUT / 'facade_avant_A.jpg', quality=92)
print('facade_avant_A.jpg', face_A.size)

# Volume B (droite, haut) : x sx..fw-1, y 0..fh-1
face_B = face_crop.crop((sx, 0, fw, fh))
face_B = face_B.resize((int(face_B.width * 1024 / face_B.height), 1024), Image.LANCZOS)
face_B = ImageEnhance.Contrast(face_B).enhance(1.05)
face_B.save(OUT / 'facade_avant_B.jpg', quality=92)
print('facade_avant_B.jpg', face_B.size)

print('couleur moyenne facade', np.round(rgb[mask].mean(0)).astype(int))

# ---------------------------------------------------------------- mur latéral/arrière : crépi clair usé
MW, MH = 512, 1024
mur = np.zeros((MH, MW, 3), np.float32)
c_base = np.array([205, 190, 165], np.float32)
for y in range(MH):
    mur[y] = c_base
for _ in range(150):
    cx, cy = rng.integers(0, MW), rng.integers(0, MH)
    rx, ry = rng.integers(10, 70), rng.integers(25, 150)
    k = rng.uniform(0.55, 0.95)
    col = c_base * k
    if rng.random() < .35:
        col = np.array([170, 155, 130], np.float32)
    for dy in range(-ry, ry + 1):
        for dx in range(-rx, rx + 1):
            if (dx/rx)**2 + (dy/ry)**2 <= 1:
                yy, xx = cy + dy, cx + dx
                if 0 <= yy < MH and 0 <= xx < MW:
                    mur[yy, xx] = mur[yy, xx] * 0.6 + col * 0.4
mur *= bruit(MH, MW, 5, .12)[..., None]
mur = np.clip(mur, 0, 255).astype(np.uint8)
M = Image.fromarray(mur)
dr = ImageDraw.Draw(M)
for _ in range(25):
    x1, y1 = rng.integers(0, MW), rng.integers(0, MH)
    a = rng.uniform(-0.3, 0.3)
    L = rng.integers(50, 220)
    x2, y2 = x1 + L * math.sin(a), y1 + L * math.cos(a)
    dr.line([(x1, y1), (x2, y2)], fill=(125, 110, 90), width=1)
M = M.filter(ImageFilter.GaussianBlur(.35))
M.save(OUT / 'mur_lateral.jpg', quality=90)
print('mur_lateral.jpg', M.size)

# ---------------------------------------------------------------- toit
RW, RH = 512, 512
toit = np.full((RH, RW, 3), [175, 170, 160], np.float32)
for _ in range(50):
    cx, cy = rng.integers(0, RW), rng.integers(0, RH)
    r = rng.integers(15, 70)
    col = np.array([145, 140, 130], np.float32) if rng.random() < .6 else np.array([110, 105, 98], np.float32)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx*dx + dy*dy <= r*r:
                yy, xx = cy + dy, cx + dx
                if 0 <= yy < RH and 0 <= xx < RW:
                    toit[yy, xx] = toit[yy, xx] * 0.5 + col * 0.5
toit *= bruit(RH, RW, 6, .10)[..., None]
Image.fromarray(np.clip(toit, 0, 255).astype(np.uint8)).save(OUT / 'toit.jpg', quality=90)
print('toit.jpg', (RW, RH))

# ---------------------------------------------------------------- soubassement granuleux gris
SW, SH = 512, 256
soub = np.full((SH, SW, 3), [145, 145, 145], np.float32)
soub *= bruit(SH, SW, 2, .18)[..., None]
soub += rng.normal(0, 8, soub.shape)
Image.fromarray(np.clip(soub, 0, 255).astype(np.uint8)).save(OUT / 'soubassement.jpg', quality=90)
print('soubassement.jpg', (SW, SH))

# ---------------------------------------------------------------- bande bleue
BW, BH = 512, 64
bord = np.full((BH, BW, 3), [140, 160, 185], np.float32)
bord *= bruit(BH, BW, 2, .08)[..., None]
Image.fromarray(np.clip(bord, 0, 255).astype(np.uint8)).save(OUT / 'bande_bleue.jpg', quality=90)
print('bande_bleue.jpg', (BW, BH))

# ---------------------------------------------------------------- métal foncé pour grilles/portes
MW2, MH2 = 256, 256
metal = np.full((MH2, MW2, 3), [45, 42, 40], np.float32)
metal *= bruit(MH2, MW2, 2, .10)[..., None]
Image.fromarray(np.clip(metal, 0, 255).astype(np.uint8)).save(OUT / 'metal_fonce.jpg', quality=90)
print('metal_fonce.jpg', (MW2, MH2))

print('toutes les textures sont dans', OUT)
