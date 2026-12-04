"""Textures of the rocky bank of the user's picture
tools/reality/sources/models9/talus.jpeg (Gemini image, 2026-10-25), for
tools/build_talus.py:
  - face.jpg: the bank's rock and earth face over the hedge, straightened
    (PIL QUAD, corners read off the picture) to 24 m x 4.6 m, the big palm's
    trunk patched out, ends cross-faded so it repeats;
  - face_n.jpg: its relief (normal map, OpenGL): the face's shapes and the
    grain of « Conglomérat principal » (yannhautevelle, Sketchfab,
    CC BY-NC-SA 4.0: not for a commercial use), also laid in its colors;
  - hedge.jpg: the clipped hedge's front between two bollards, straightened
    to 3 m x 1.3 m, repeating;
  - top.png: the tufts and shrubs on the bank's crest cut out of the white
    sky, each column slid so the crest is the card's bottom (no plant
    floating), the palms' trunks left out.

    python3 tools/prep_talus_tex.py <out dir>
"""
import sys, os, json
import numpy as np
from PIL import Image, ImageFilter

SRC = 'tools/reality/sources/models9/talus.jpeg'
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
pic = Image.open(SRC).convert('RGB')


def wrap(a, n):
    """The last n columns cross-faded into the first ones, then dropped."""
    w = np.linspace(0, 1, n, dtype=np.float32)[None, :, None]
    a = a.copy()
    a[:, :n] = a[:, :n] * w + a[:, -n:] * (1 - w)
    return a[:, :-n]


# the face: top-left, bottom-left, bottom-right, top-right (picture px)
FACE = [(420, 700), (430, 1262), (1930, 1218), (1922, 900)]
face = np.asarray(pic.transform((3072, 472), Image.QUAD, sum(FACE, ()), Image.BICUBIC), np.float32)
# (the big palm's trunk in front of it, picture x 1205..1335: replaced by the
# rock just left of it, its edges blended)
tx = [int((x - FACE[0][0]) / (FACE[3][0] - FACE[0][0]) * face.shape[1]) for x in (1195, 1345)]
wdt = tx[1] - tx[0]
patch = face[:, tx[0] - wdt:tx[0]].copy()
ramp = np.clip(np.minimum(np.arange(wdt), wdt - 1 - np.arange(wdt)) / 24.0, 0, 1)[None, :, None]
face[:, tx[0]:tx[1]] = patch * ramp + face[:, tx[0]:tx[1]] * (1 - ramp)
face = wrap(face, 144)

# The rock's grain (the user, 2026-10-25): « Conglomérat principal » by
# yannhautevelle (Sketchfab, CC BY-NC-SA 4.0), its texture atlas
# (tools/reality/sources/models9/conglomerat_tex.jpg): the 8 biggest squares of
# rock in it (no grey background), in a mosaic over the face as fine detail
# (~1.6 m a cell) and as relief (face_n.jpg, from both)
from scipy.ndimage import distance_transform_edt, gaussian_filter
cg = np.asarray(Image.open('tools/reality/sources/models9/conglomerat_tex.jpg').convert('RGB'), np.float32)
bg = (np.abs(cg - 64).max(2) < 10)
dist = distance_transform_edt(~bg)
# the 8 biggest rock squares, far apart
squares, dd = [], dist.copy()
for _ in range(8):
    cy, cx = np.unravel_index(np.argmax(dd), dd.shape)
    r = int(min(dd[cy, cx] / 1.45, 200))
    if r < 40: break
    sq = np.asarray(Image.fromarray(cg[cy - r:cy + r, cx - r:cx + r].astype(np.uint8)).resize((256, 256), Image.LANCZOS), np.float32).mean(2)
    squares.append(sq / sq.mean())
    dd[max(0, cy - 300):cy + 300, max(0, cx - 300):cx + 300] = 0
# a mosaic of them over the face: 256 px cells (1.5 m... 2 m), each a random
# square turned / flipped, feathered into its neighbours over 48 px
rng = np.random.default_rng(7)
acc = np.zeros(face.shape[:2], np.float32); wsum = np.zeros_like(acc)
ramp = np.minimum(np.arange(256), 255 - np.arange(256)).astype(np.float32)
feather = np.clip(np.minimum(ramp[:, None], ramp[None, :]) / 48.0, 0.02, 1)
for y in range(-48, face.shape[0], 208):
    for x in range(-48, face.shape[1], 208):
        t = np.rot90(squares[rng.integers(len(squares))], rng.integers(4))
        if rng.random() < 0.5: t = t[:, ::-1]
        ys, xs_ = slice(max(0, y), min(face.shape[0], y + 256)), slice(max(0, x), min(face.shape[1], x + 256))
        ty, tx_ = slice(ys.start - y, ys.stop - y), slice(xs_.start - x, xs_.stop - x)
        acc[ys, xs_] += t[ty, tx_] * feather[ty, tx_]; wsum[ys, xs_] += feather[ty, tx_]
grain = acc / np.maximum(wsum, 1e-6)
face = face * (1 + 0.4 * (grain - 1))[..., None]
Image.fromarray(face.clip(0, 255).astype(np.uint8)).save(os.path.join(out, 'face.jpg'), quality=90)
# relief: the face's own shapes (high-pass) and the grain, as heights
lum = face.mean(2) / 255
h = (lum - gaussian_filter(lum, 12, mode='wrap')) * 1.0 + (grain - 1) * 0.18
dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 2.5
dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 2.5
nrm = np.dstack([-dx, dy, np.ones_like(h)])
nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(out, 'face_n.jpg'), quality=92)
print('grain: %d rock squares' % len(squares))

HEDGE = [(700, 1306), (702, 1478), (1000, 1462), (998, 1292)]          # (between two bollards)
hedge = np.asarray(pic.transform((448, 200), Image.QUAD, sum(HEDGE, ()), Image.BICUBIC), np.float32)
Image.fromarray(wrap(hedge, 48).clip(0, 255).astype(np.uint8)).save(os.path.join(out, 'hedge.jpg'), quality=90)

# the crest's plants: from the crest line up 110 px, the palms' trunks masked
CREST = [(150, 632), (420, 660), (700, 700), (1100, 742), (1400, 790), (1600, 830), (1900, 880), (2170, 920)]
TRUNKS = [(340, 420), (560, 610), (990, 1080), (1150, 1360), (1400, 1560)]
x0, x1, y0, y1 = 160, 2160, 520, 940
a = np.asarray(pic.crop((x0, y0, x1, y1)), np.float32)
d = np.sqrt(((255 - a) ** 2).sum(2))
alpha = np.clip((d - 18) / 30, 0, 1)
xs = np.arange(x0, x1)
crest = np.interp(xs, [p[0] for p in CREST], [p[1] for p in CREST]) - y0
rows = np.arange(y1 - y0)[:, None]
alpha[(rows > crest[None, :] - 2) | (rows < crest[None, :] - 110)] = 0
for t0, t1 in TRUNKS: alpha[:, (xs >= t0) & (xs <= t1)] = 0
alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)), np.float32) / 255
rgba = np.dstack([a, alpha * 255]).astype(np.uint8)
cut = np.clip(np.round(crest - 2).astype(int), 1, rgba.shape[0])
card = np.zeros((110, rgba.shape[1], 4), np.uint8)
for j, c in enumerate(cut):
    lo = max(0, c - 110)
    card[110 - (c - lo):, j] = rgba[lo:c, j]
Image.fromarray(card, 'RGBA').save(os.path.join(out, 'top.png'))
json.dump({'face_m': [24, 4.6], 'hedge_m': [3, 1.3], 'top_m': [30, 1.6]}, open(os.path.join(out, 'tex.json'), 'w'))
print('TEX written', out)
