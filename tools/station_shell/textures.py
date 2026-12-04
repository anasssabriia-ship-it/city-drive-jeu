"""Station Shell (2026-11-25) : textures de l'affinage (planche de référence de l'utilisateur, source/reference.png).
  pecten.png (coquille jaune bordée de rouge, cannelures), select.png (bandeau « Shell SELECT » de la boutique),
  prix.png (panneau de prix du totem), interieur.png (rayonnages vus derrière la vitrine), piste.png (béton taché, 1 tuile = 4 m),
  vpower.png (étiquette rouge des pompes).
    python tools/station_shell/textures.py   -> assets/station_shell/textures/*.png"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O = 'C:/dev/game/assets/station_shell/textures/'; os.makedirs(O, exist_ok=True)
JAUNE, ROUGE, BLANC = (251, 206, 7), (221, 29, 33), (245, 245, 242)
F = lambda t: ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', t)

# coquille : éventail de 11 cannelures sur fond blanc
im = Image.new('RGB', (1024, 1024), BLANC); d = ImageDraw.Draw(im)
cx, cy, R = 512, 760, 430
pts = []
for k in range(0, 181, 3):
    a = math.radians(180 + k); r = R * (1 + 0.05 * math.cos(math.radians(k * 11 / 1.0)))
    pts.append((cx + r * math.cos(a), cy + r * math.sin(a) * 1.05))
base = [(cx - 150, cy + 130), (cx + 150, cy + 130)]
d.polygon(pts + [(cx + 210, cy + 60), base[1], base[0], (cx - 210, cy + 60)], fill=ROUGE)
pts2 = [(cx + (x - cx) * 0.9, cy + (y - cy) * 0.9) for x, y in pts]
d.polygon(pts2 + [(cx + 180, cy + 45), (cx + 120, cy + 105), (cx - 120, cy + 105), (cx - 180, cy + 45)], fill=JAUNE)
for k in range(11):
    a = math.radians(196 + k * 14.8)
    d.line([(cx, cy + 80), (cx + R * 0.86 * math.cos(a), cy + R * 0.9 * math.sin(a))], fill=ROUGE, width=16)
d.rectangle([cx - 130, cy + 85, cx + 130, cy + 125], fill=ROUGE)
im.save(O + 'pecten.png')

# bandeau de boutique
im = Image.new('RGB', (2048, 256), JAUNE); d = ImageDraw.Draw(im)
d.text((780, 40), 'Shell', font=F(70), fill=ROUGE); d.text((760, 110), 'SELECT', font=F(120), fill=(40, 40, 40))
im.save(O + 'select.png')

# panneau de prix (totem)
im = Image.new('RGB', (512, 1024), BLANC); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 512, 380], fill=BLANC); pe = Image.open(O + 'pecten.png').resize((340, 340)); im.paste(pe, (86, 20))
d.rectangle([0, 380, 512, 1024], fill=(30, 30, 32))
for k, (lib, prix) in enumerate((('V-Power', '15.49'), ('Sans plomb', '14.39'), ('Diesel', '12.89'))):
    y = 410 + k * 200; d.rectangle([20, y, 492, y + 170], fill=(15, 15, 16), outline=(80, 80, 80), width=3)
    d.text((40, y + 10), lib, font=F(44), fill=JAUNE if k == 0 else BLANC); d.text((150, y + 70), prix, font=F(84), fill=(255, 70, 40))
im.save(O + 'prix.png')

# intérieur de boutique : rayonnages colorés, éclairage
rng = np.random.default_rng(5); im = Image.new('RGB', (1024, 512), (235, 235, 228)); d = ImageDraw.Draw(im)
for row in range(4):
    y = 90 + row * 95; d.rectangle([0, y + 70, 1024, y + 78], fill=(160, 160, 165))
    x = 0
    while x < 1024:
        w = int(rng.integers(14, 34)); c = tuple(int(v) for v in rng.integers(40, 230, 3)); d.rectangle([x, y, x + w - 3, y + 68], fill=c); x += w
d.rectangle([0, 0, 1024, 40], fill=(250, 250, 245))
im.filter(ImageFilter.GaussianBlur(1.2)).save(O + 'interieur.png')

# béton de piste taché (4 m)
a = np.ones((1024, 1024, 3)) * np.array([0.62, 0.61, 0.58])
n = rng.random((32, 32)); n = np.array(Image.fromarray((n * 255).astype(np.uint8)).resize((1024, 1024), Image.BICUBIC)) / 255.0
a *= (0.9 + 0.16 * n)[..., None]; a *= (0.95 + 0.08 * rng.random((1024, 1024)))[..., None]
for _ in range(14):                                                       # taches d'huile
    cx_, cy_, r = rng.integers(0, 1024, 2).tolist() + [int(rng.integers(20, 90))]
    yy, xx = np.ogrid[:1024, :1024]; dd = np.sqrt((xx - cx_) ** 2 + (yy - cy_) ** 2) / r
    a *= (1 - (0.16 + 0.08 * rng.random()) * np.clip(1 - dd, 0, 1) ** 1.5 * (0.7 + 0.3 * n))[..., None]   # taches diffuses
for x in (0, 512): a[:, x:x + 3] *= 0.75                                   # joints de dalles (2 m)
for y in (0, 512): a[y:y + 3] *= 0.75
Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(O + 'piste.png')

im = Image.new('RGB', (512, 256), ROUGE); d = ImageDraw.Draw(im); d.text((70, 70), 'V-Power', font=F(90), fill=BLANC); im.save(O + 'vpower.png')
print('textures ok')
