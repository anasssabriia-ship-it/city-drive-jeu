"""Préparation des textures pour le sixième immeuble (très vieilli, volets marron, rideaux).
Source : C:\\Users\\anass\\Pictures\\Atlas architectural d'un immeuble vieillissant.png
"""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

sys.stdout.reconfigure(encoding='utf-8')
SRC = Path(r'C:\Users\anass\Pictures\Atlas architectural d’un immeuble vieillissant.png')
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets' / 'buildings' / 'immeuble_residence_atlas'
OUT.mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(97)

def bruit(h, w, scale, amp):
    n = rng.random((h // scale + 2, w // scale + 2)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    return 1 + (n - .5) * 2 * amp


# ---------------------------------------------------------------- façade avant
im = Image.open(SRC)
W, H = im.size
face = im.crop((0, 0, W * 0.34, H * 0.75))
a = np.asarray(face.convert('RGBA'), np.int16)
rgb, alpha = a[..., :3], a[..., 3]
mask = ~((rgb > 240).all(2) & (alpha > 200))
ys, xs = np.nonzero(mask)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
face_crop = face.crop((x0, y0, x1 + 1, y1 + 1))
fw, fh = face_crop.size
face_tex = face_crop.resize((int(fw * 1024 / fh), 1024), Image.LANCZOS)
face_tex = ImageEnhance.Contrast(face_tex).enhance(1.05)
face_tex.save(OUT / 'facade_avant.jpg', quality=92)
print('facade_avant.jpg', face_tex.size)

print('couleur moyenne facade', np.round(rgb[mask].mean(0)).astype(int))

# ---------------------------------------------------------------- mur latéral/arrière : crépi très usé, écaillé
MW, MH = 512, 1024
mur = np.zeros((MH, MW, 3), np.float32)
c_base = np.array([195, 185, 165], np.float32)
for y in range(MH):
    mur[y] = c_base
for _ in range(180):
    cx, cy = rng.integers(0, MW), rng.integers(0, MH)
    rx, ry = rng.integers(15, 90), rng.integers(30, 180)
    k = rng.uniform(0.50, 0.95)
    col = c_base * k
    if rng.random() < .40:
        col = np.array([160, 150, 130], np.float32)
    if rng.random() < .15:
        col = np.array([130, 125, 110], np.float32)  # taches sombres
    for dy in range(-ry, ry + 1):
        for dx in range(-rx, rx + 1):
            if (dx/rx)**2 + (dy/ry)**2 <= 1:
                yy, xx = cy + dy, cx + dx
                if 0 <= yy < MH and 0 <= xx < MW:
                    mur[yy, xx] = mur[yy, xx] * 0.55 + col * 0.45
mur *= bruit(MH, MW, 5, .14)[..., None]
mur = np.clip(mur, 0, 255).astype(np.uint8)
M = Image.fromarray(mur)
dr = ImageDraw.Draw(M)
for _ in range(30):
    x1, y1 = rng.integers(0, MW), rng.integers(0, MH)
    a = rng.uniform(-0.3, 0.3)
    L = rng.integers(50, 240)
    x2, y2 = x1 + L * math.sin(a), y1 + L * math.cos(a)
    dr.line([(x1, y1), (x2, y2)], fill=(120, 112, 95), width=1)
M = M.filter(ImageFilter.GaussianBlur(.35))
M.save(OUT / 'mur_lateral.jpg', quality=90)
print('mur_lateral.jpg', M.size)

# ---------------------------------------------------------------- toit
RW, RH = 512, 512
toit = np.full((RH, RW, 3), [170, 165, 155], np.float32)
for _ in range(50):
    cx, cy = rng.integers(0, RW), rng.integers(0, RH)
    r = rng.integers(15, 70)
    col = np.array([140, 135, 125], np.float32) if rng.random() < .6 else np.array([105, 100, 93], np.float32)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx*dx + dy*dy <= r*r:
                yy, xx = cy + dy, cx + dx
                if 0 <= yy < RH and 0 <= xx < RW:
                    toit[yy, xx] = toit[yy, xx] * 0.5 + col * 0.5
toit *= bruit(RH, RW, 6, .10)[..., None]
Image.fromarray(np.clip(toit, 0, 255).astype(np.uint8)).save(OUT / 'toit.jpg', quality=90)
print('toit.jpg', (RW, RH))

# ---------------------------------------------------------------- soubassement / RDC bas
SW, SH = 512, 256
soub = np.full((SH, SW, 3), [115, 110, 105], np.float32)
soub *= bruit(SH, SW, 2, .15)[..., None]
soub += rng.normal(0, 7, soub.shape)
Image.fromarray(np.clip(soub, 0, 255).astype(np.uint8)).save(OUT / 'soubassement.jpg', quality=90)
print('soubassement.jpg', (SW, SH))

# ---------------------------------------------------------------- frise verte/corniche
BW, BH = 512, 96
frise = np.full((BH, BW, 3), [120, 130, 115], np.float32)
frise *= bruit(BH, BW, 2, .10)[..., None]
Image.fromarray(np.clip(frise, 0, 255).astype(np.uint8)).save(OUT / 'frise.jpg', quality=90)
print('frise.jpg', (BW, BH))

print('toutes les textures sont dans', OUT)
