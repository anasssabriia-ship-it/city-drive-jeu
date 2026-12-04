"""Textures of the Tahiti Beach Club entrance (tools/build_tahiti_beach.py), from
the user's picture tools/reality/sources/models8/tahiti_beach.jpeg (crops) or
drawn here, into assets/models8/tahiti_beach/:
  thatch.jpg (+ _n)  the straw roofs (drawn strokes, the picture's straw colors)
  bamboo.jpg         the host stand's bamboo cladding (crop, tiled across)
  timber.jpg (+ _n)  dark weathered timber planks (drawn)
  concrete.jpg       the walkway's light concrete slabs (drawn, joints every 1.5 m)
  grating.jpg        the cast-iron drain grating (drawn)
  sign_terrazza.jpg, sign_chiringuito.jpg   golden wood boards, dark serif letters (drawn)
  flag_ma.png        Morocco: red, the green outlined five-pointed star (drawn)
  flag_terrazza.jpg  the white banner with « TERRAZZA » in red (drawn)
  leaves.jpg         the clipped box shrubs' leaves (drawn)

    python3 tools/prep_tahiti_beach_tex.py
"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter

SRC = 'tools/reality/sources/models8/tahiti_beach.jpeg'
OUT = 'assets/models8/tahiti_beach'
os.makedirs(OUT, exist_ok=True)
pic = Image.open(SRC).convert('RGB')
K = 2752 / 2000          # (crops measured on a 2000 px wide preview)
rng = np.random.default_rng(11)
crop = lambda a, b, c, d: pic.crop(tuple(int(v * K) for v in (a, b, c, d)))
SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
SERIF_B = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'


def save(arr, name, q=90):
    Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name), quality=q)


def tileable(a, blend=0.18):
    """Opposite edges cross-faded (the picture's crop made to repeat)."""
    h, w = a.shape[:2]
    bw, bh = int(w * blend), int(h * blend)
    out = a.copy()
    t = np.linspace(0, 1, bw)[None, :, None]
    out[:, :bw] = a[:, :bw] * t + a[:, -bw:] * (1 - t)
    out = out[:, :w - bw]
    t = np.linspace(0, 1, bh)[:, None, None]
    out[:bh] = out[:bh] * t + out[-bh:] * (1 - t)
    return out[:out.shape[0] - bh]


def normal_from(lum, strength, smooth=1.2):
    h = lum - gaussian_filter(lum, max(2.0, lum.shape[1] / 64), mode='wrap')
    h = gaussian_filter(h, smooth, mode='wrap')
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength * 50
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength * 50
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5


# --- thatch: straw strokes along the slope (v), in courses, the picture's straw colors ----------------------
W, H = 1024, 1024
cols = np.asarray(crop(480, 400, 690, 440)).reshape(-1, 3).astype(np.float32) / 255
cols = cols[(cols.mean(1) > 0.25) & (cols.mean(1) < 0.85)]
im = Image.new('RGB', (W, H), (70, 56, 40))
d = ImageDraw.Draw(im)
for course in range(8):                                      # 8 courses a tile, each lapping the next
    y0 = course * H / 8
    for _ in range(2600):
        x = rng.uniform(0, W); y = y0 + rng.uniform(-20, H / 8)
        L = rng.uniform(40, 110); a = rng.normal(0, 0.12)
        c = cols[rng.integers(len(cols))] * rng.uniform(0.75, 1.15)
        for dx in (-W, 0, W):
            d.line([(x + dx, y), (x + dx + L * math.sin(a), y + L * math.cos(a))], fill=tuple(int(v * 255) for v in np.clip(c, 0, 1)), width=int(rng.integers(2, 5)))
    d.rectangle([0, int(y0 + H / 8) - 6, W, int(y0 + H / 8)], fill=(60, 48, 34))  # (the course's shadowed butt)
th = np.asarray(im.filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
save(th, 'thatch.jpg')
save(normal_from(th.mean(-1), 2.5, 0.8), 'thatch_n.jpg')

# --- bamboo: the host stand's cladding (its front, straight) ------------------------------------------
ba = np.asarray(crop(985, 790, 1140, 1090).resize((512, 1024), Image.LANCZOS), np.float32) / 255
ba = tileable(ba, 0.12)
ba = np.asarray(Image.fromarray((ba * 255).astype(np.uint8)).resize((512, 1024), Image.LANCZOS), np.float32) / 255
save(ba, 'bamboo.jpg')

# --- timber: dark weathered planks, grain along u ----------------------------------------------------------
W, H = 1024, 512
u = np.linspace(0, 1, W)[None, :]; v = np.linspace(0, 1, H)[:, None]
g = np.zeros((H, W))
for _ in range(16):
    fr = rng.uniform(8, 60); ph = rng.uniform(0, 6.3)
    g += rng.uniform(0.2, 1) * np.sin(2 * math.pi * fr * (v + 0.01 * np.sin(2 * math.pi * rng.uniform(0.5, 3) * u + ph)) + ph)
g = (g - g.min()) / np.ptp(g)
planks = np.minimum(np.floor(v * 4), 3)                                   # 4 planks a tile
shade = 0.85 + 0.3 * np.asarray([rng.random() for _ in range(4)])[planks.astype(int).ravel()].reshape(H, 1)
base = np.array([0.15, 0.12, 0.10]); worn = np.array([0.32, 0.27, 0.22])
tim = base[None, None] * (1 - g[..., None] * 0.5) + worn[None, None] * g[..., None] * 0.45
tim *= shade[..., None]
tim *= (1 + 0.08 * rng.standard_normal((H, W, 1)))
joint = (np.abs(np.mod(v * 4, 1.0) - 0.0) < 0.012) | (np.mod(v * 4, 1.0) > 0.988)
tim[np.broadcast_to(joint, (H, W))] *= 0.35
# weathering: lighter dry patches
tim *= 1 + 0.35 * gaussian_filter(rng.random((H, W)), 30)[..., None]
save(tim, 'timber.jpg')
save(normal_from(tim.mean(-1), 3.0), 'timber_n.jpg')

# --- concrete walkway: light slabs, joints every 1.5 m (tile = 3 m) --------------------------------------
W = H = 1024
c = 0.78 + 0.05 * gaussian_filter(rng.standard_normal((H, W)), 3, mode='wrap') + 0.06 * gaussian_filter(rng.standard_normal((H, W)), 40, mode='wrap')
c += 0.03 * rng.standard_normal((H, W))
j = np.zeros((H, W), bool); j[:, 0:3] = True; j[:, W // 2:W // 2 + 3] = True; j[0:3] = True; j[H // 2:H // 2 + 3] = True
c[j] *= 0.62
con = np.stack([c * 0.98, c * 0.97, c * 0.94], -1)
save(con, 'concrete.jpg')

# --- grating: dark cast iron, slots across --------------------------------------------------------------------
gr = np.full((128, 512, 3), 0.20) * np.array([1.0, 0.85, 0.7])
for x in range(0, 512, 16):
    gr[16:112, x + 4:x + 12] = 0.03
gr *= 1 + 0.15 * rng.standard_normal((128, 512, 1))
save(gr, 'grating.jpg')


# --- the sign boards: golden wood, a dark frame, dark serif letters --------------------------------------------
def board(text, sub, name, w=1600, h=300):
    x = np.linspace(0, 1, w)[None, :]; y = np.linspace(0, 1, h)[:, None]
    gg = np.zeros((h, w))
    for _ in range(10):
        fr = rng.uniform(4, 30); ph = rng.uniform(0, 6.3)
        gg += rng.uniform(0.3, 1) * np.sin(2 * math.pi * fr * (y + 0.02 * np.sin(2 * math.pi * 1.5 * x + ph)) + ph)
    gg = (gg - gg.min()) / np.ptp(gg)
    wood = np.array([0.80, 0.62, 0.28])[None, None] * (0.85 + 0.25 * gg[..., None])
    wood *= 1 - 0.25 * gaussian_filter(rng.random((h, w)), 25)[..., None]          # (weathered)
    im = Image.fromarray(np.clip(wood * 255, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(70, 50, 30), width=14)
    d.rectangle([22, 22, w - 23, h - 23], outline=(120, 85, 40), width=4)
    f = ImageFont.truetype(SERIF, int(h * (0.48 if sub else 0.56)))
    tw = d.textlength(text, font=f)
    ty = int(h * (0.16 if sub else 0.2))
    d.text(((w - tw) / 2, ty), text, font=f, fill=(48, 32, 18))
    if sub:
        f2 = ImageFont.truetype(SERIF, int(h * 0.12))
        tw2 = d.textlength(sub, font=f2)
        d.text(((w - tw2) / 2, int(h * 0.72)), sub, font=f2, fill=(60, 42, 24))
    im.save(os.path.join(OUT, name), quality=92)


board('TERRAZZA', None, 'sign_terrazza.jpg')
board('CHIRINGUITO', '& BEACH CLUB', 'sign_chiringuito.jpg', 1600, 280)

# --- Morocco's flag: red, a green five-pointed star drawn as an outline (pentagram) -------------------------------
FW, FH = 900, 600
im = Image.new('RGB', (FW, FH), (193, 39, 45))
d = ImageDraw.Draw(im)
cx, cy, R = FW / 2, FH / 2, FH * 0.30
pts = [(cx + R * math.sin(2 * math.pi * k / 5), cy - R * math.cos(2 * math.pi * k / 5)) for k in range(5)]
order = [0, 2, 4, 1, 3, 0]
for a, b in zip(order, order[1:]):
    d.line([pts[a], pts[b]], fill=(0, 98, 51), width=int(FH * 0.045))
for p in pts:
    d.ellipse([p[0] - FH * 0.012, p[1] - FH * 0.012, p[0] + FH * 0.012, p[1] + FH * 0.012], fill=(0, 98, 51))
im.save(os.path.join(OUT, 'flag_ma.png'))

# --- the white TERRAZZA banner (vertical): the name in red, a thin red line ---------------------------------------
im = Image.new('RGB', (600, 900), (238, 236, 232))
d = ImageDraw.Draw(im)
f = ImageFont.truetype(SERIF_B, 120)
txt = Image.new('RGBA', (900, 200), (0, 0, 0, 0))
ImageDraw.Draw(txt).text((20, 20), 'TERRAZZA', font=f, fill=(180, 30, 35, 255))
txt = txt.rotate(90, expand=True)
im.paste(txt, (230, 0), txt)
d.line([(180, 60), (180, 840)], fill=(180, 30, 35), width=6)
im = im.filter(ImageFilter.GaussianBlur(0.6))
im.save(os.path.join(OUT, 'flag_terrazza.jpg'), quality=92)

# --- clipped box leaves --------------------------------------------------------------------------------------------
W = H = 512
lv = np.zeros((H, W, 3)) + np.array([0.13, 0.26, 0.07])
for _ in range(2600):
    x, y = rng.integers(0, W), rng.integers(0, H); r = rng.integers(4, 10)
    col = np.array([0.18, 0.36, 0.09]) * rng.uniform(0.6, 1.4)
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    m = (xx * xx / (r * r) + yy * yy / (r * r * 0.4)) <= 1
    ys, xs = (np.arange(-r, r + 1)[:, None] + y) % H, (np.arange(-r, r + 1)[None, :] + x) % W
    lv[ys, xs] = np.where(m[..., None], col, lv[ys, xs])
save(lv, 'leaves.jpg')
print('written', sorted(os.listdir(OUT)))
