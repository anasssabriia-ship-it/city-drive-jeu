"""Textures du mur méditerranéen (affiné) et de la clôture modulaire (2026-11-11), générées ici (numpy/PIL) ;
les écaillures sont prises sur la texture tirée de la planche (mur_mediterraneen_fortifie/textures/enduit_ecaille.jpg).
    python3 tools/hotel_cloture/textures.py  -> assets/hotel_cloture/tex/"""
import numpy as np
from PIL import Image, ImageFilter
from pathlib import Path
OUT = Path('assets/hotel_cloture/tex'); OUT.mkdir(parents=True, exist_ok=True)
SRC = Path('assets/models_touche_claude/mur_mediterraneen_fortifie/textures')
rng = np.random.default_rng(11)
def bruit(h, w, echelles=((8, .5), (32, .3), (128, .2)), wrap=True):
    out = np.zeros((h, w))
    for s, a in echelles:
        g = rng.standard_normal((max(2, h // s) + 1, max(2, w // s) + 1))
        if wrap: g[-1] = g[0]; g[:, -1] = g[:, 0]
        out += a * np.asarray(Image.fromarray(g.astype(np.float32)).resize((w, h), Image.BICUBIC))
    return out / sum(a for _, a in echelles)
def save(a, name, q=90):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); im.save(OUT / name, quality=q); print(name, im.size)

# --- enduit à la chaux vieilli : 6 m x 3 m (2048 x 1024), bas sali, coulures, écaillures de la planche
H, W = 1024, 2048
base = np.array([236, 231, 218], float)
n = bruit(H, W, ((4, .25), (24, .35), (160, .4)))
a = base[None, None] * (1 + .035 * n[..., None])
v = np.linspace(0, 1, H)[:, None]                                   # (0 en haut de l'image = haut du mur)
sale = np.clip((v - .78) / .22, 0, 1) ** 1.6 * (.7 + .3 * bruit(H, W, ((16, 1),)))
a = a * (1 - .16 * sale[..., None]) + np.array([150, 128, 96]) * .16 * sale[..., None]
for _ in range(70):                                                 # coulures sous le chaperon
    x = rng.integers(0, W); L = rng.integers(60, 420); wdt = rng.integers(2, 7)
    prof = np.linspace(1, 0, L) ** 1.5 * rng.uniform(.03, .08)
    for k in range(-wdt, wdt + 1): a[:L, (x + k) % W] *= (1 - prof[:, None] * (1 - abs(k) / (wdt + 1)))
ec = np.asarray(Image.open(SRC / 'enduit_ecaille.jpg').convert('RGB').resize((1024, 256)), float)[:200]
m = (ec.mean(-1) < 200) & (ec[..., 2] < ec[..., 0] - 18)                # (les plaques beiges = l'enduit tombé)
m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), float) / 255
for x0, y0, sc in ((150, 640, 1.0), (980, 700, .8), (1500, 600, 1.1), (620, 380, .6)):
    w2, h2 = int(1024 * sc * .45), int(200 * sc * .8)
    sx = rng.integers(0, 1024 - 460)
    pm = np.asarray(Image.fromarray((m[:, sx:sx + 460] * 255).astype(np.uint8)).resize((w2, h2)), float)[..., None] / 255
    fx = np.minimum(np.arange(w2), np.arange(w2)[::-1]) / (w2 * .15); fy = np.minimum(np.arange(h2), np.arange(h2)[::-1]) / (h2 * .15)
    pm = pm * np.clip(np.minimum(fy[:, None], fx[None]), 0, 1)[..., None]
    pc = np.asarray(Image.fromarray(ec[:, sx:sx + 460].astype(np.uint8)).resize((w2, h2)), float)
    y1, x1 = min(H, y0 + h2), min(W, x0 + w2)
    a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - pm[:y1 - y0, :x1 - x0]) + pc[:y1 - y0, :x1 - x0] * pm[:y1 - y0, :x1 - x0]
save(a, 'enduit_vieilli.jpg')

# --- pierre ocre en blocs : 1 m x 0.5 m (512 x 256) : grain, joints creux, arêtes usées
H, W = 256, 512
a = np.array([184, 152, 104], float)[None, None] * (1 + .07 * bruit(H, W, ((3, .4), (12, .4), (64, .2)))[..., None])
for y in range(H):
    for x in range(W):
        pass
yy, xx = np.mgrid[:H, :W]
row = yy // 128; off = (row % 2) * 128
joint = (yy % 128 < 4) | ((xx + off) % 256 < 4)
a[joint] = a[joint] * .62
blk = ((yy // 128) * 7 + ((xx + off) // 256) * 3) % 5
a *= (1 + (blk[..., None] - 2) * .025)
save(a, 'pierre_ocre_blocs.jpg')

# --- béton de la clôture : gris clair, 2 m x 2 m (1024)
H = W = 1024
a = np.array([168, 167, 162], float)[None, None] * (1 + .06 * bruit(H, W, ((2, .35), (10, .35), (90, .3)))[..., None])
pores = rng.random((H, W)) < .004
a[pores] *= .7
v = np.linspace(0, 1, H)[:, None]; sale = np.clip((v - .85) / .15, 0, 1)
a = a * (1 - .12 * sale[..., None])
save(a, 'beton_cloture.jpg')

# --- grillage métallique en losanges (alpha) : 0.24 m (256 px), fil 4 px
S = 256; yy, xx = np.mgrid[:S, :S] / S
d1 = np.abs(((xx + yy) * 4) % 1 - .5); d2 = np.abs(((xx - yy) * 4) % 1 - .5)
fil = (np.maximum(d1, d2) > .5 - .045)
rgba = np.zeros((S, S, 4)); rgba[..., :3] = [120, 124, 126]; rgba[..., 3] = fil * 255
rgba[..., :3] *= (1 + .25 * (np.maximum(d1, d2)[..., None] - .45) * 4)
Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), 'RGBA').save(OUT / 'grillage_losanges.png'); print('grillage_losanges.png')

# --- tuiles vernissées olive : variations (256 x 64 = 4 m de rangées)
a = np.array([112, 122, 72], float)[None, None] * (1 + .12 * bruit(64, 256, ((2, .5), (16, .5)))[..., None])
save(a, 'tuile_olive.jpg')
