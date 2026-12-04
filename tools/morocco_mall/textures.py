"""Textures du Morocco Mall (2026-11-24) -> assets/morocco_mall/ : toit = recadrage de l'image satellite (toit_sat.jpg,
avec son cadre en px dans toit_sat.json), façade crème à panneaux et affiches (facade_creme.png), façade vitrée
(facade_verre.png), verrière (verriere.png).    python tools/morocco_mall/textures.py"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
O = Path('C:/dev/game/assets/morocco_mall'); S = Image.open('C:/dev/game/comparaisons/grand_chantier_20261124/lotE/satellite.png').convert('RGB')
cadre = (280, 200, 940, 810); S.crop(cadre).resize((1320, 1220), Image.LANCZOS).save(O / 'toit_sat.jpg', quality=92)
(O / 'toit_sat.json').write_text(json.dumps(dict(cadre=cadre)))
rng = np.random.default_rng(5)
# façade crème : panneaux 3 m (512 px = 12 m de large x 20 m de haut ? -> 512 x 1024 = 10 m x 20 m), joints, bandeau, affiches
W, H = 512, 1024; im = Image.new('RGB', (W, H), (232, 221, 196)); d = ImageDraw.Draw(im)
for x in range(0, W, 77): d.line([(x, 0), (x, H)], fill=(205, 192, 165), width=3)
for y in range(0, H, 128): d.line([(0, y), (W, y)], fill=(212, 200, 175), width=2)
d.rectangle([0, H - 140, W, H], fill=(70, 78, 84))                                   # rez-de-chaussée vitré
for x in range(0, W, 64): d.line([(x, H - 140), (x, H)], fill=(40, 44, 48), width=4)
for k in range(2):                                                                   # affiches encadrées
    x0 = 40 + k * 250; c = [(170, 40, 60), (30, 90, 150), (200, 150, 40), (60, 120, 70)][rng.integers(4)]
    d.rectangle([x0, 330, x0 + 170, 700], fill=(250, 248, 242), outline=(120, 110, 95), width=6)
    d.rectangle([x0 + 18, 350, x0 + 152, 640], fill=c); d.rectangle([x0 + 30, 655, x0 + 140, 680], fill=(60, 60, 60))
im.filter(ImageFilter.GaussianBlur(0.6)).save(O / 'facade_creme.png')
# façade vitrée : verre bleu-gris, montants
im = Image.new('RGB', (512, 512), (58, 74, 88)); d = ImageDraw.Draw(im)
for x in range(0, 512, 64): d.line([(x, 0), (x, 512)], fill=(150, 155, 160), width=4)
for y in range(0, 512, 128): d.line([(0, y), (512, y)], fill=(150, 155, 160), width=5)
a = np.array(im).astype(float); a += np.linspace(0, 25, 512)[:, None, None]; Image.fromarray(np.clip(a, 0, 255).astype('uint8')).save(O / 'facade_verre.png')
# verrière : losanges
im = Image.new('RGB', (512, 512), (70, 100, 125)); d = ImageDraw.Draw(im)
for k in range(-512, 1024, 48): d.line([(k, 0), (k + 512, 512)], fill=(200, 205, 210), width=3); d.line([(k, 512), (k + 512, 0)], fill=(200, 205, 210), width=3)
im.save(O / 'verriere.png')
print('textures ok')
