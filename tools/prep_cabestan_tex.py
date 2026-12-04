"""Textures of the Cabestan entrance (tools/build_cabestan.py), cut from the
user's picture tools/reality/sources/cabestan/entrance.jpeg (2400 x 1792,
its background white):
  - corten.jpg: the steel frame's beam, straightened, made seamless;
  - panel.jpg: the slanted corten plate with its engraved lines, straightened;
  - banner.jpg: the barrier's black cover, « OCEAN VIEW / CABESTAN / SINCE 1920 »;
  - hedge.png, ivy.png: the planters' hedge and the ivy wall (tiles);
  - cards/*.png: the tall plants (bamboo, banana, the fan palms' crowns,
    the ivy wall, the left hedge), cut out along their outline against the
    white background and hand-drawn masks inside the picture.

    python3 tools/prep_cabestan_tex.py
"""
import os
import numpy as np
import cv2

SRC = 'tools/reality/sources/cabestan/entrance.jpeg'
OUT = 'assets/cabestan'
os.makedirs(os.path.join(OUT, 'cards'), exist_ok=True)
im = cv2.imread(SRC)


def warp(quad, w, h):
    M = cv2.getPerspectiveTransform(np.float32(quad), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(im, M, (w, h), flags=cv2.INTER_CUBIC)


def seamless(t, k=0.25):
    """Wraps a texture: its right / bottom quarter blended into its left / top."""
    h, w = t.shape[:2]
    t = t.astype(np.float32)
    bw = int(w * k)
    ramp = np.linspace(0, 1, bw)[None, :, None]
    t[:, :bw] = t[:, :bw] * ramp + t[:, w - bw:] * (1 - ramp)
    t = t[:, :w - bw]
    bh = int(h * k)
    if bh > 4:
        ramp = np.linspace(0, 1, bh)[:, None, None]
        t[:bh] = t[:bh] * ramp + t[h - bh:] * (1 - ramp)
        t = t[:h - bh]
    return np.clip(t, 0, 255).astype(np.uint8)


# corten: the beam's face (its two edges in the picture), straightened, the panel's
# plain upper part added below for more of it
beam = warp([(1400, 798), (1985, 700), (1985, 848), (1400, 895)], 1024, 192)
plate = warp([(1430, 935), (1900, 912), (1890, 1010), (1430, 1030)], 1024, 192)
cv2.imwrite(os.path.join(OUT, 'corten.jpg'), seamless(np.concatenate([beam, plate], 0), 0.2), [cv2.IMWRITE_JPEG_QUALITY, 90])
# the engraved plate, whole
cv2.imwrite(os.path.join(OUT, 'panel.jpg'), warp([(1370, 920), (1948, 890), (1922, 1258), (1352, 1252)], 1536, 864), [cv2.IMWRITE_JPEG_QUALITY, 90])
# the barrier's cover
cv2.imwrite(os.path.join(OUT, 'banner.jpg'), warp([(830, 1281), (1370, 1291), (1374, 1540), (827, 1494)], 1200, 512), [cv2.IMWRITE_JPEG_QUALITY, 92])
# hedge and ivy tiles
cv2.imwrite(os.path.join(OUT, 'hedge.jpg'), seamless(cv2.resize(im[1300:1400, 1450:1850], (1024, 256)), 0.2), [cv2.IMWRITE_JPEG_QUALITY, 90])
cv2.imwrite(os.path.join(OUT, 'bamboo.jpg'), seamless(cv2.resize(im[700:1100, 820:1250], (700, 650)), 0.2), [cv2.IMWRITE_JPEG_QUALITY, 90])
cv2.imwrite(os.path.join(OUT, 'ivy.jpg'), seamless(cv2.resize(im[1150:1450, 2000:2350], (700, 600)), 0.2), [cv2.IMWRITE_JPEG_QUALITY, 90])

# leaf clumps: the leaves of a texture kept, the dark gaps between them see-through
# (alpha from brightness), its edge faded round: foliage cards crossed in clumps
def leaves(name, box, keep):
    """A square of the picture's foliage (x0, y0, x1, y1): its brightest keep share
    (the leaves) kept, the rest (the dark gaps) see-through, its edge faded round."""
    x0, y0, x1, y1 = box
    t = cv2.resize(im[y0:y1, x0:x1], (1024, 1024), interpolation=cv2.INTER_CUBIC)
    lum = cv2.GaussianBlur(t.astype(np.float32).mean(2), (0, 0), 1.0)
    a = (lum > np.percentile(lum, 100 * (1 - keep))).astype(np.uint8)
    a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    yy, xx = np.mgrid[0:1024, 0:1024]
    r = np.hypot(xx - 512, yy - 512) / 512 + 0.04 * np.sin(np.arctan2(yy - 512, xx - 512) * 5)
    a[r > 0.92] = 0
    cv2.imwrite(os.path.join(OUT, name), np.dstack([t, a * 255]))


leaves('leaves_hedge.png', (1460, 1270, 1660, 1470), 0.62)
leaves('leaves_ivy.png', (2060, 1150, 2330, 1420), 0.62)
leaves('leaves_bamboo.png', (850, 720, 1150, 1020), 0.55)

# the fan palms' trunk (its criss-cross of old leaf bases), straightened, repeated upward
trunk = warp([(395, 1000), (455, 1000), (470, 1340), (400, 1340)], 128, 640)
cv2.imwrite(os.path.join(OUT, 'trunk.jpg'), trunk, [cv2.IMWRITE_JPEG_QUALITY, 90])

# a fan palm's leaf (Washingtonia / Livistona, as in the picture): a half disc of
# narrow green segments from the petiole's end, their tips split and drooping
rng = np.random.default_rng(4)
S = 512                                                                               # (a 2:1 picture: the half disc fills it)
yy, xx = np.mgrid[0:S, 0:2 * S].astype(np.float32)
cx, cy = S, S * 0.98
r = np.hypot(xx - cx, yy - cy) / (S * 0.96); ang = np.arctan2(cy - yy, xx - cx)       # 0..pi upward
N = 52
seg = (ang - 0.12) / (np.pi - 0.24) * N
frac = seg - np.floor(seg)
width = np.where(r < 0.45, 0.5, 0.5 - 0.42 * np.clip((r - 0.45) / 0.55, 0, 1))      # solid near the middle, each segment tapering to a point
blade = (np.abs(frac - 0.5) < width) & (r < 1.0) & (r > 0.05) & (seg > 0) & (seg < N)
blade &= ~((r > 0.8) & (np.abs(frac - 0.5) < 0.03))                                   # the split tips
g = 0.85 + 0.15 * np.cos(frac * 2 * np.pi) + 0.06 * rng.normal(0, 1, (S, 2 * S))
light = 1.0 + 0.35 * np.clip(1 - r, 0, 1)
col = np.stack([0.17 * g * light, 0.36 * g * light, 0.15 * g * light], 2)
cv2.imwrite(os.path.join(OUT, 'fan.png'), np.dstack([(np.clip(col[..., ::-1], 0, 1) * 255).astype(np.uint8), (blade * 255).astype(np.uint8)]))
cv2.imwrite(os.path.join(OUT, 'fan_dark.png'), np.dstack([(np.clip(col[..., ::-1] * np.array([0.7, 0.62, 0.6]), 0, 1) * 255).astype(np.uint8), (blade * 255).astype(np.uint8)]))
# a fan palm's leaflet (one segment of its fan): narrow, pointed, its fold a lighter line
H, W = 512, 64
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
t = yy / H
half = W * 0.48 * np.clip(1.0 - t, 0, 1) ** 0.55          # (to a point)
d = np.abs(xx - W / 2)
blade = d < half
shade = 0.8 + 0.25 * (d / (W / 2)) + 0.08 * rng.normal(0, 1, (H, W))
col = np.stack([0.17 * shade, 0.37 * shade, 0.15 * shade], 2)
col[d < 2.5] *= 1.35
cv2.imwrite(os.path.join(OUT, 'leaflet.png'), np.dstack([(np.clip(col[..., ::-1], 0, 1) * 255).astype(np.uint8), (blade * 255).astype(np.uint8)]))
cv2.imwrite(os.path.join(OUT, 'leaflet_dark.png'), np.dstack([(np.clip(col[..., ::-1] * 0.7, 0, 1) * 255).astype(np.uint8), (blade * 255).astype(np.uint8)]))

# a banana leaf: a long blade, its midrib, a few tears
H, W = 1024, 256
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
t = yy / H; half = 0.46 * W * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.6
d = np.abs(xx - W / 2)
blade = d < half
for k in range(9):
    y0 = rng.uniform(0.15, 0.95) * H; side = rng.choice([-1, 1])
    blade &= ~((np.abs(yy - y0 - (xx - W / 2) * 0.35 * side) < 1.5) & ((xx - W / 2) * side > W * 0.08))
shade = 0.75 + 0.25 * np.sin(yy / H * 70 + d * 0.02) * 0.3 + 0.15 * (d / (W / 2))
col = np.stack([0.30 * shade, 0.50 * shade, 0.22 * shade], 2) * (1 + 0.12 * rng.normal(0, 1, (H, W)))[..., None]
col[d < 4] = (0.62, 0.68, 0.30)                                                        # the midrib
cv2.imwrite(os.path.join(OUT, 'banana_leaf.png'), np.dstack([(np.clip(col[..., ::-1], 0, 1) * 255).astype(np.uint8), (blade * 255).astype(np.uint8)]))

# plant cards: (name, box x0, y0, x1, y1, mask polygon in picture px or None = the box)
CARDS = [
    ('palms', 250, 530, 980, 1080, [(250, 900), (300, 640), (520, 560), (700, 530), (900, 560), (980, 700), (960, 1000), (700, 1080), (420, 1080), (260, 1000)]),
    ('bamboo', 760, 380, 1430, 1310, [(760, 700), (900, 420), (1100, 380), (1300, 450), (1420, 560), (1380, 790), (1295, 800), (1295, 1300), (760, 1300)]),
    ('banana', 1150, 120, 2000, 800, [(1150, 500), (1350, 150), (1700, 120), (2000, 300), (2000, 675), (1400, 780), (1250, 790), (1150, 700)]),
    ('ivy', 1940, 0, 2400, 1560, [(2005, 400), (2150, 200), (2400, 0), (2400, 1555), (1950, 1555), (1950, 1300), (2005, 1100), (2015, 700)]),
    ('lefthedge', 0, 820, 400, 1310, [(0, 820), (400, 820), (400, 1300), (160, 1308), (0, 1250)]),
]
white = (im.astype(np.int32).min(2) > 236)
for name, x0, y0, x1, y1, poly in CARDS:
    crop = im[y0:y1, x0:x1]
    a = ~white[y0:y1, x0:x1]
    if poly:
        m = np.zeros(a.shape, np.uint8)
        cv2.fillPoly(m, [np.array([(x - x0, y - y0) for x, y in poly], np.int32)], 1)
        m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 6) > 0.5
        a &= m
    alpha = cv2.GaussianBlur(a.astype(np.float32), (3, 3), 0)
    rgba = np.dstack([crop, (alpha * 255).astype(np.uint8)])
    cv2.imwrite(os.path.join(OUT, 'cards', name + '.png'), rgba)
    print('card', name, crop.shape[1], 'x', crop.shape[0])
side = cv2.imread('assets/textures/sidewalk/paving_grey.jpg').astype(np.float32)
cv2.imwrite(os.path.join(OUT, 'sidewalk.jpg'), np.clip(side / side.reshape(-1, 3).mean(0) * np.array([168, 176, 182]), 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])
# the gate in dark bronze (the user asked for another colour than the corten): the
# corten's light and wear kept, its hue taken down to a dark warm grey
for src, dst in (('corten.jpg', 'gate_dark.jpg'), ('panel.jpg', 'panel_dark.jpg')):
    t = cv2.imread(os.path.join(OUT, src)).astype(np.float32)
    lum = t.mean(2, keepdims=True)
    d = lum / lum.mean() * np.array([42, 47, 54]) * 0.95 + (t - lum) * 0.15            # (BGR)
    cv2.imwrite(os.path.join(OUT, dst), np.clip(d, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
print('written', OUT)
