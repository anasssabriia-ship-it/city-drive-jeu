"""Enduit du mur végétalisé (planche « détail enduit ») : chaux blanc cassé, plaques écaillées qui montrent l'enduit gris-beige
dessous (bord plus sombre), salissures montant du pied. 2048 x 1536 px = 4 m x 3 m (UV : u = s / 4, v = h / 3).
    python tools/mur_vegetalise/textures.py"""
import numpy as np
from PIL import Image, ImageFilter
from pathlib import Path
R = Path(__file__).resolve().parents[2]; OUT = R / 'assets/mur_vegetalise/tex'; OUT.mkdir(parents=True, exist_ok=True)
W, H = 2048, 1536; rg = np.random.default_rng(11)
def bruit(n, flou):
    a = Image.fromarray((rg.random((H // n, W // n)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    return np.array(a.filter(ImageFilter.GaussianBlur(flou)), np.float32) / 255
base = np.array(Image.open(R / 'assets/hotel_cloture/tex/enduit_vieilli.jpg').convert('RGB').resize((W, H)), np.float32)
lum = base.mean(-1, keepdims=True); base = np.array([240, 233, 224], np.float32) * (.86 + .16 * (lum / lum.mean()))
h = (H - np.arange(H, dtype=np.float32))[:, None] / H * 3.0           # hauteur en m (bas de l'image = pied)
# plaques écaillées : surtout entre 0,2 et 1,4 m, quelques-unes plus haut
b1 = bruit(64, 6) * .6 + bruit(16, 3) * .4
poids = np.exp(-((h - .7) / .55) ** 2) * .9 + .12
ecaille = np.clip((b1 * poids - .50) * 12, 0, 1)
bord = np.clip((b1 * poids - .47) * 12, 0, 1) - ecaille
dessous = np.array([196, 184, 166], np.float32) * (.88 + .2 * bruit(16, 4))[..., None]
img = base * (1 - ecaille[..., None]) + dessous * ecaille[..., None]
img *= (1 - .28 * np.clip(bord, 0, 1))[..., None]
# salissures du pied (remontées d'humidité), coulures légères sous le chaperon
pied = np.clip(1 - h / (.45 + .35 * bruit(32, 8)), 0, 1) ** 1.5
img = img * (1 - .5 * pied[..., None]) + np.array([110, 100, 86], np.float32) * .5 * pied[..., None]
coul = np.clip(1 - (3.0 - h) / .4, 0, 1) * bruit(4, 2)[:1].repeat(H, 0) * .12
img *= (1 - coul[..., None] * .5)
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(OUT / 'enduit_ecaille.jpg', quality=90)
print('enduit_ecaille.jpg')
