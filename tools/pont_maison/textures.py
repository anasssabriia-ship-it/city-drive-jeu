"""Pierre du pont et de la plateforme de la maison (2026-11-14, l'utilisateur : « pas en ruine », planche reference.png) :
pierre de taille calcaire beige en assises régulières (0,5 m), joints fins, légères plaques de chaux plus claires et
fondues (pas de pixels), salissures douces en pied. 2048 x 1024 = 4 m x 2 m. Dallage du tablier : 1024 x 1024 = 2 x 2 m.
    python tools/pont_maison/textures.py"""
import numpy as np
from PIL import Image, ImageFilter
from pathlib import Path
OUT = Path(__file__).resolve().parents[2] / 'assets/pont_maison/tex'; OUT.mkdir(parents=True, exist_ok=True)
rg = np.random.default_rng(14)
def bruit(H, W, n, flou):
    a = Image.fromarray((rg.random((max(2, H // n), max(2, W // n))) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    return np.array(a.filter(ImageFilter.GaussianBlur(flou)), np.float32) / 255
def appareil(W, H, ppm, assise, l0, l1, base, joint=(150, 138, 118), var=.07):
    img = np.zeros((H, W, 3), np.float32); y = 0; k = 0
    while y < H:
        h = int(assise * ppm); x = -int(rg.uniform(0, l1 * ppm)) if k % 2 else 0
        while x < W:
            l = int(rg.uniform(l0, l1) * ppm); c = np.array(base, np.float32) * (1 + rg.uniform(-var, var)) + rg.uniform(-6, 6)
            img[y:y + h, max(0, x):min(W, x + l)] = c; x += l
            img[y:y + h, max(0, x - 3):min(W, x + 2)] = joint
        img[max(0, y + h - 3):min(H, y + h + 1)] = joint; y += h; k += 1
    g = bruit(H, W, 4, 1.2) - .5; img *= (1 + .10 * g)[..., None]                  # grain de la pierre
    t = bruit(H, W, 60, 14); chaux = np.clip((t - .74) * 4, 0, 1) * .4        # plaques de chaux fondues
    img = img * (1 - chaux[..., None]) + np.array([228, 222, 208], np.float32) * chaux[..., None]
    return img
p = appareil(2048, 1024, 512, .5, .8, 1.4, (184, 168, 138))
h = (1024 - np.arange(1024, dtype=np.float32))[:, None] / 512                     # hauteur (m)
p *= (1 - .18 * np.clip(1 - h / .6, 0, 1) * bruit(1024, 2048, 40, 8))[..., None]  # salissure du pied
Image.fromarray(np.clip(p, 0, 255).astype(np.uint8)).save(OUT / 'pierre_taille.jpg', quality=92)
d = appareil(1024, 1024, 512, .5, .5, .9, (176, 164, 140), joint=(128, 118, 100), var=.05)
Image.fromarray(np.clip(d, 0, 255).astype(np.uint8)).save(OUT / 'dallage.jpg', quality=92)
print('pierre_taille.jpg, dallage.jpg')
