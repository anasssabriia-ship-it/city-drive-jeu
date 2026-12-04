"""Textures of the Anfaplace Mall entrance (tools/build_anfaplace.py), cut
from the picture tools/reality/sources/models6/anfaplace.jpeg (2752 x 1536,
white background):
  - ochre.jpg: the curved wall's board-formed ochre concrete, its panel
    joints and tie holes (a part left of the logo, straightened, made seamless);
  - stone.jpg: the planter's stone blocks (its long wall, straightened);
  - stone_light.jpg: the low wall's pale blocks at the bottom right;
  - logo.png: the « AP » logo (navy script, the coloured X), cut out of the wall;
  - hedge.jpg, leaves_anfahedge.png: the clipped hedge (a tile, a leaf clump);
  - frond.png: a date palm's frond (pinnate: a rachis, narrow leaflets), drawn.

    python3 tools/prep_anfaplace_tex.py
"""
import os
import numpy as np
import cv2

SRC = 'tools/reality/sources/models6/anfaplace.jpeg'
OUT = 'assets/models6/anfaplace'
os.makedirs(OUT, exist_ok=True)
im = cv2.imread(SRC)
rng = np.random.default_rng(6)


def warp(quad, w, h):
    M = cv2.getPerspectiveTransform(np.float32(quad), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(im, M, (w, h), flags=cv2.INTER_CUBIC)


def seamless(t, k=0.2, vertical=True):
    h, w = t.shape[:2]
    t = t.astype(np.float32)
    bw = int(w * k)
    ramp = np.linspace(0, 1, bw)[None, :, None]
    t[:, :bw] = t[:, :bw] * ramp + t[:, w - bw:] * (1 - ramp)
    t = t[:, :w - bw]
    if vertical:
        bh = int(h * k)
        ramp = np.linspace(0, 1, bh)[:, None, None]
        t[:bh] = t[:bh] * ramp + t[h - bh:] * (1 - ramp)
        t = t[:h - bh]
    return np.clip(t, 0, 255).astype(np.uint8)


def flatten(t, sigma=60):
    """The picture's light taken out (the shading of the scene, not of the material)."""
    t = t.astype(np.float32)
    low = cv2.GaussianBlur(t, (0, 0), sigma)
    return np.clip(t / np.maximum(low, 1) * low.reshape(-1, 3).mean(0), 0, 255).astype(np.uint8)


# ochre wall: left of the logo and under it (its joints: verticals every ~160 px there)
ochre = warp([(1650, 450), (1985, 450), (1985, 1000), (1650, 1000)], 640, 1050)
cv2.imwrite(os.path.join(OUT, 'ochre.jpg'), seamless(flatten(ochre), 0.15), [cv2.IMWRITE_JPEG_QUALITY, 90])
# the planter's stone wall (its straight part, its top and bottom edges)
stone = warp([(582, 970), (745, 1000), (745, 1110), (582, 1076)], 512, 320)
cv2.imwrite(os.path.join(OUT, 'stone.jpg'), seamless(flatten(stone, 40), 0.15, vertical=False), [cv2.IMWRITE_JPEG_QUALITY, 90])
stone2 = warp([(1578, 1092), (1648, 1094), (1648, 1250), (1578, 1250)], 256, 512)
cv2.imwrite(os.path.join(OUT, 'stone_light.jpg'), seamless(flatten(stone2, 40), 0.15, vertical=False), [cv2.IMWRITE_JPEG_QUALITY, 90])
# the portal's concrete (its slab's underside), and the stairs' dark stone
cv2.imwrite(os.path.join(OUT, 'portal.jpg'), seamless(flatten(cv2.resize(im[575:640, 1010:1290], (512, 256)), 30), 0.2), [cv2.IMWRITE_JPEG_QUALITY, 90])
st = im[1020:1060, 1150:1450].astype(np.float32)
cv2.imwrite(os.path.join(OUT, 'stair.jpg'), seamless(cv2.resize(st, (1024, 128)).astype(np.uint8), 0.2, vertical=False), [cv2.IMWRITE_JPEG_QUALITY, 90])

# the logo: what differs from the wall's ochre (navy, green, yellow, cyan, orange), its drop shadow left out
x0, y0, x1, y1 = 1985, 415, 2585, 850
lg = im[y0:y1, x0:x1].astype(np.float32)
hsv = cv2.cvtColor(lg.astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
ochre_like = (H > 8) & (H < 26) & (S < 150)
navy = (H > 95) & (H < 135) & (S > 60)
vivid = (S > 120) & ~((H > 8) & (H < 26) & (S < 175))
a = (navy | vivid).astype(np.uint8)
a = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lab, stt, _ = cv2.connectedComponentsWithStats(a)
keep = np.zeros_like(a)
for i in range(1, n):
    if stt[i, 4] > 300: keep[lab == i] = 1
rgba = np.dstack([lg.astype(np.uint8), (cv2.GaussianBlur(keep.astype(np.float32), (3, 3), 0) * 255).astype(np.uint8)])
cv2.imwrite(os.path.join(OUT, 'logo.png'), rgba)

# hedge: a tile and a clump of its leaves (brightest kept)
hed = im[835:885, 200:520]
cv2.imwrite(os.path.join(OUT, 'hedge.jpg'), seamless(cv2.resize(hed, (1024, 256)), 0.2), [cv2.IMWRITE_JPEG_QUALITY, 90])
t = cv2.resize(im[835:880, 300:345], (512, 512), interpolation=cv2.INTER_CUBIC)
lum = cv2.GaussianBlur(t.astype(np.float32).mean(2), (0, 0), 1.0)
al = (lum > np.percentile(lum, 40)).astype(np.uint8)
yy, xx = np.mgrid[0:512, 0:512]
al[np.hypot(xx - 256, yy - 256) / 256 > 0.95] = 0
cv2.imwrite(os.path.join(OUT, 'leaves_anfahedge.png'), np.dstack([t, al * 255]))

# a date palm's frond: rachis up the middle, leaflets in V both sides, shorter toward the tip
Hh, Ww = 1024, 256
fr = np.zeros((Hh, Ww, 4), np.uint8)
for k in range(70):
    v = 0.04 + 0.95 * k / 70
    y = int((1 - v) * Hh)
    L = Ww * 0.47 * (1 - 0.65 * v) * (0.6 if v < 0.12 else 1.0)
    for side in (-1, 1):
        c = (int(Ww / 2), y)
        e = (int(Ww / 2 + side * L), int(y - L * 0.55))
        g = rng.uniform(0.75, 1.1)
        cv2.line(fr, c, e, (int(40 * g), int(105 * g), int(70 * g), 255), 4, cv2.LINE_AA)
cv2.line(fr, (Ww // 2, Hh), (Ww // 2, 0), (40, 95, 110, 255), 6, cv2.LINE_AA)
cv2.imwrite(os.path.join(OUT, 'frond.png'), fr)
print('written', OUT)
