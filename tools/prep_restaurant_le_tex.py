"""Textures of the « Restaurant le » row of the user's picture
tools/reality/sources/models8/restaurant_le.jpeg (tools/build_restaurant_le.py),
into assets/models8/restaurant_le/:
  white.jpg / white_n.jpg   weathered white render, a 5 m x 10 m tile (1024 x 2048):
                            fine mottling, rain streaks from the top, dirt at the
                            foot (bottom 0.8 m), grey splashes; its relief = the CC0
                            Concrete034 normal map (assets/textures/pbr) tiled 4 x 8
  ochre.jpg / ochre_n.jpg   the gate's small ochre bricks (0.24 x 0.075 m courses),
                            colour sampled on the picture's towers, a 2 m tile
  beige.jpg                 the bank's beige stone cladding (big slabs), a 2 m tile
  slabs.jpg                 the sidewalk's dark grey concrete slabs (1 m, wet), a 4 m tile
  curb.jpg                  the curb's light concrete, a 2 m tile
  bank_front.jpg            the bank front under the fascia (blue glass, posters),
                            cut out of the picture (it is seen face on there)
  bank_door.jpg             the beige stone entrance with its dark glazed door
  billboard.jpg             a generic dark film poster (no person), made here

    python3 tools/prep_restaurant_le_tex.py
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC = 'tools/reality/sources/models8/restaurant_le.jpeg'
OUT = 'assets/models8/restaurant_le'
os.makedirs(OUT, exist_ok=True)
pic = Image.open(SRC).convert('RGB')
K = pic.size[0] / 2000                    # (the picture measured in 2000 px wide coordinates)
rng = np.random.default_rng(11)


def crop(box, size):
    return pic.crop(tuple(int(v * K) for v in box)).resize(size, Image.LANCZOS)


def fbm(h, w, scale, octaves=4, seed=0):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    a, tot = 1.0, 0.0
    for o in range(octaves):
        gh, gw = max(2, int(h / scale * 2 ** o)), max(2, int(w / scale * 2 ** o))
        g = r.random((gh, gw)).astype(np.float32)
        g = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
        out += a * g; tot += a; a *= 0.5
    return out / tot


def save(a, name, q=90):
    Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name), quality=q)


def tile_normal(src, reps, size):
    n = Image.open(src).convert('RGB')
    w, h = size
    tw, th = w // reps[0], h // reps[1]
    t = n.resize((tw, th), Image.LANCZOS)
    out = Image.new('RGB', (tw * reps[0], th * reps[1]))
    for i in range(reps[0]):
        for j in range(reps[1]):
            out.paste(t, (i * tw, j * th))
    return out.resize(size)


# --- weathered white render: 5 m x 10 m, 1024 x 2048 (rows from the top: v = 1 at the top) ------
W, H = 1024, 2048
base = np.array([0.90, 0.89, 0.86], np.float32)
m = fbm(H, W, 220, 5, 1)
img = base[None, None, :] * (0.94 + 0.08 * m[..., None])
# rain streaks: thin vertical grey runs hanging from random heights, fading down
streak = np.zeros((H, W), np.float32)
for _ in range(90):
    x = rng.integers(0, W); w_ = rng.integers(2, 9)
    y0 = rng.integers(0, H // 2); L = rng.integers(150, 900)
    prof = np.linspace(1, 0, L) ** 1.5 * rng.uniform(0.15, 0.5)
    y1 = min(H, y0 + L)
    streak[y0:y1, x:x + w_] = np.maximum(streak[y0:y1, x:x + w_], prof[:y1 - y0, None])
streak = np.asarray(Image.fromarray((streak * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
img *= (1 - 0.25 * streak[..., None] * np.array([1.0, 1.0, 0.95]))
# dirt at the foot: the bottom 0.8 m (164 px), splashed
y = np.arange(H)[:, None] / H * 10.0            # metres from the top
foot = np.clip((y - 9.2) / 0.8, 0, 1) ** 1.3
splash = fbm(H, W, 18, 3, 3)
dirt = np.clip(foot * (0.6 + 0.8 * splash), 0, 1)
img = img * (1 - 0.45 * dirt[..., None]) + np.array([0.42, 0.40, 0.36]) * 0.45 * dirt[..., None]
# large grey blotches here and there
blot = np.clip((fbm(H, W, 500, 3, 7) - 0.6) * 4, 0, 1)
img *= (1 - 0.12 * blot[..., None])
save(img, 'white.jpg')
tile_normal('assets/textures/pbr/concrete034_n.jpg', (4, 8), (W, H)).save(os.path.join(OUT, 'white_n.jpg'), quality=90)

# --- ochre bricks: 2 m tile, 1024 px ------------------------------------------------------------------
ochre = np.asarray(crop((318, 505, 336, 552), (16, 40)), np.float32).reshape(-1, 3).mean(0) / 255
print('ochre colour', ochre.round(3))
S = 1024
px = S / 2.0
img = np.zeros((S, S, 3), np.float32)
nrm = np.zeros((S, S), np.float32)
rows = int(2.0 / 0.075)
for r in range(rows):
    y0, y1 = int(r * 0.075 * px), int((r + 1) * 0.075 * px)
    off = (r % 2) * 0.12
    x = -off
    while x < 2.0:
        x0, x1 = int(max(0, x) * px), int(min(2.0, x + 0.24) * px)
        c = ochre * rng.uniform(0.86, 1.12) * np.array([1.0, rng.uniform(0.97, 1.03), rng.uniform(0.92, 1.05)])
        img[y0:y1, x0:x1] = c
        nrm[y0:y1, x0:x1] = 1
        x += 0.24
mortar = np.ones((S, S), bool)
for r in range(rows + 1):
    mortar[max(0, int(r * 0.075 * px) - 2):int(r * 0.075 * px) + 2] = True
img = np.where((nrm[..., None] > 0), img, ochre * 0.7)
for r in range(rows):
    y0, y1 = int(r * 0.075 * px), int((r + 1) * 0.075 * px)
    img[y0:y0 + 3] = ochre * 0.68
    off = (r % 2) * 0.12
    x = -off
    while x < 2.0:
        xi = int(max(0, x) * px)
        img[y0:y1, xi:xi + 3] = ochre * 0.68
        x += 0.24
img *= (0.9 + 0.2 * fbm(S, S, 80, 4, 5))[..., None]
save(img, 'ochre.jpg')
# its relief: mortar lines sunk
h = np.asarray(Image.fromarray((np.clip(img.mean(-1) / ochre.mean(), 0, 1.3) / 1.3 * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 4
dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 4
n = np.stack([-dx, dy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
save(n * 0.5 + 0.5, 'ochre_n.jpg')

# --- beige stone cladding: 2 m tile, slabs 0.6 x 0.4 m ------------------------------------------------
beige = np.array([0.80, 0.70, 0.53], np.float32)
img = np.zeros((S, S, 3), np.float32)
for r in range(5):
    for c in range(4):
        y0, y1 = int(r * 0.4 * px), int((r + 1) * 0.4 * px)
        xo = (r % 2) * 0.3
        for k in range(4):
            x0 = int(((c * 0.6 + xo) % 2.0) * px)
        img[y0:y1] = img[y0:y1]
img[:] = beige
img *= (0.9 + 0.18 * fbm(S, S, 60, 5, 9))[..., None]
for r in range(6):
    yy = int(r * 0.4 * px); img[max(0, yy - 2):yy + 2] *= 0.75
    for c in range(5):
        xx = int(((c * 0.6 + (r % 2) * 0.3) % 2.0) * px)
        img[yy:min(S, yy + int(0.4 * px)), max(0, xx - 2):xx + 2] *= 0.75
save(img, 'beige.jpg')

# --- sidewalk slabs: 4 m tile, 1 m slabs, dark wet concrete --------------------------------------------
img = np.zeros((S, S, 3), np.float32)
px4 = S / 4.0
for i in range(4):
    for j in range(4):
        c = np.array([0.30, 0.30, 0.31]) * rng.uniform(0.8, 1.15)
        img[int(j * px4):int((j + 1) * px4), int(i * px4):int((i + 1) * px4)] = c
img *= (0.85 + 0.3 * fbm(S, S, 50, 5, 12))[..., None]
wet = np.clip((fbm(S, S, 300, 3, 13) - 0.45) * 3, 0, 1)
img *= (1 - 0.25 * wet[..., None])
for i in range(5):
    v = int(i * px4); img[max(0, v - 2):v + 2] *= 0.55; img[:, max(0, v - 2):v + 2] *= 0.55
save(img, 'slabs.jpg')

# --- curb: light concrete, 2 m tile -------------------------------------------------------------------------
img = np.ones((256, 1024, 3), np.float32) * np.array([0.72, 0.72, 0.70])
img *= (0.9 + 0.18 * fbm(256, 1024, 40, 4, 14))[..., None]
img[:, 510:514] *= 0.6
save(img, 'curb.jpg')

# --- the bank's front and its stone entrance, face on in the picture ----------------------------------------
# (the sign stand standing before it, X 400..483 from Y 618 down, painted out: the glass panel
# beside it copied over its left part, the dark door's colour over its right part)
bank = pic.copy()
k = lambda v: int(v * K)
glass = bank.crop((k(357), k(618), k(400), k(684)))
bank.paste(glass, (k(400), k(618)))
door = np.asarray(bank.crop((k(446), k(600), k(480), k(616))), np.float32).reshape(-1, 3).mean(0)
ImageDraw.Draw(bank).rectangle([k(443), k(618), k(484), k(684)], fill=tuple(int(c) for c in door))
bank.crop(tuple(k(v) for v in (299, 556, 516, 684))).resize((1024, 604), Image.LANCZOS).save(os.path.join(OUT, 'bank_front.jpg'), quality=92)
crop((516, 553, 597, 684), (384, 620)).save(os.path.join(OUT, 'bank_door.jpg'), quality=92)

# --- billboard: a generic dark film poster (abstract sun motif, unreadable lines) -----------------------------
bw, bh = 1024, 768
b = Image.new('RGB', (bw, bh), (18, 20, 34))
d = ImageDraw.Draw(b)
g = np.linspace(0, 1, bh)[:, None]
arr = np.asarray(b, np.float32) / 255
arr = arr * (0.6 + 0.6 * (1 - g))[..., None] if False else arr
b = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(b)
cx, cy = bw // 2, int(bh * 0.33)
for k in range(28):
    a = k / 28 * 2 * np.pi
    x0, y0 = cx + 95 * np.cos(a), cy + 95 * np.sin(a)
    x1, y1 = cx + 150 * np.cos(a), cy + 150 * np.sin(a)
    d.ellipse([x1 - 16, y1 - 16, x1 + 16, y1 + 16], fill=(214, 168, 70))
    d.line([x0, y0, x1, y1], fill=(170, 120, 50), width=6)
d.ellipse([cx - 92, cy - 92, cx + 92, cy + 92], fill=(30, 26, 22))
for i, (y_, w_) in enumerate(((0.62, 0.55), (0.70, 0.75), (0.76, 0.6), (0.86, 0.45))):
    yy = int(bh * y_); ww = int(bw * w_)
    for x in range((bw - ww) // 2, (bw + ww) // 2, 26):
        d.rectangle([x, yy, x + rng.integers(10, 22), yy + (16 if i != 1 else 26)], fill=(225, 222, 210) if i != 3 else (190, 150, 70))
b = b.filter(ImageFilter.GaussianBlur(1.2))
b.save(os.path.join(OUT, 'billboard.jpg'), quality=92)
print('written', sorted(os.listdir(OUT)))
