"""Textures of the Megarama cinema (tools/build_megarama.py), from the user's
picture tools/reality/sources/models8/megarama.jpeg (2752 x 1536 px):
  posters.jpg   the poster wall: the picture's 15 whole posters in their frames
  louvres.jpg   the green-grey louvred glazing (a clean stretch, tiled)
  doors.jpg     a bay of the glass entrance doors
  park.jpg      the car park entrance's louvres
  white.jpg     the white render: the car park's stained wall, light evened, tileable
  band.jpg      the ring bands: that white, dirtier underneath, rain streaks
  column.jpg    the columns: that white, splashed over the stone feet
  stone.jpg     the tan travertine of the columns' feet and the plinths
  billboard.jpg a generic black and white film poster (the picture's shows a real
                person: not copied), illegible text
  noentry.png   the no-entry sign

    python3 tools/prep_megarama_tex.py <out_dir>
"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
im = Image.open('tools/reality/sources/models8/megarama.jpeg').convert('RGB')
rng = np.random.default_rng(3)
save = lambda a, name: Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(out, name), quality=90)


def crop(box, size, name):
    im.crop(box).resize(size, Image.LANCZOS).save(os.path.join(out, name), quality=92)


def tile_from(box, size):
    """A crop, its large-scale light divided away, its ends cross-faded (tiles along u)."""
    a = np.asarray(im.crop(box).resize(size, Image.LANCZOS), np.float32) / 255
    lum = a.mean(-1, keepdims=True)
    a = a / np.maximum(gaussian_filter(lum, (size[1] / 5, size[0] / 5, 0)), 0.05) * lum.mean()
    k = size[0] // 6
    ramp = np.linspace(0, 1, k)[None, :, None]
    a[:, :k] = a[:, :k] * ramp + a[:, -k:] * (1 - ramp)
    return a[:, :size[0] - k]


# the poster wall: the picture's whole posters (none hidden by a column or a palm), each in its grey
# frame, side by side on the dark grey wall (15 posters a tile)
POSTERS = [(374, 412), (414, 469), (476, 531), (607, 654), (737, 774), (781, 834), (903, 951), (957, 1000),
           (1015, 1066), (1072, 1122), (1184, 1232), (1239, 1287), (1296, 1342), (1507, 1552), (1557, 1602)]
PW, PH, GAP = 120, 164, 16
sheet = Image.new('RGB', (len(POSTERS) * (PW + GAP), 256), (58, 58, 60))
d = ImageDraw.Draw(sheet)
d.rectangle([0, 0, sheet.width, 20], fill=(215, 214, 210))
d.rectangle([0, 236, sheet.width, 256], fill=(150, 148, 144))
for k, (x0, x1) in enumerate(POSTERS):
    p = im.crop((x0 + 2, 1031, x1 - 2, 1099)).resize((PW, PH), Image.LANCZOS)
    x = k * (PW + GAP) + GAP // 2
    d.rectangle([x - 5, 35, x + PW + 5, 45 + PH], fill=(170, 170, 168))
    sheet.paste(p, (x, 40))
sheet.resize((2048, 256), Image.LANCZOS).save(os.path.join(out, 'posters.jpg'), quality=92)
lv = np.asarray(im.crop((912, 954, 1050, 1020)).resize((256, 128), Image.LANCZOS), np.float32) / 255
save(np.concatenate([lv, lv[:, ::-1]], 1), 'louvres.jpg')
crop((362, 1118, 566, 1214), (512, 256), 'doors.jpg')
crop((2128, 1058, 2352, 1172), (512, 256), 'park.jpg')

white = tile_from((2405, 1108, 2735, 1240), (1024, 410))
white = white / white.mean() * 0.84
save(white, 'white.jpg')
W8 = Image.fromarray((np.clip(white, 0, 1) * 255).astype(np.uint8))

b = np.asarray(W8.resize((1024, 256)), np.float32) / 255
v = np.linspace(0, 1, 256)[:, None, None]
b *= 1.0 - 0.16 * v ** 2.2
streak = np.zeros((256, 1024), np.float32)
for k in range(46):
    x = int(rng.uniform(0, 1020)); L = int(rng.uniform(40, 230)); w = int(rng.uniform(1, 4))
    streak[:L, x:x + w] += np.linspace(0.18, 0.0, L)[:, None] * rng.uniform(0.4, 1.0)
streak = gaussian_filter(streak, (2, 0.8))
save(b * (1 - streak[..., None]) * np.array([1.0, 0.98, 0.95]), 'band.jpg')

c_ = np.asarray(W8.resize((256, 1024)), np.float32) / 255
z = np.linspace(18, 0, 1024)[:, None, None]
c_ *= 1.0 - 0.22 * np.exp(-np.maximum(z - 1.4, 0) / 0.9)
c_ *= 1.0 - 0.08 * np.exp(-(18 - z) / 1.5)
for k in range(10):
    x = int(rng.uniform(0, 254)); L = int(rng.uniform(100, 500))
    c_[:L, x:x + 2] *= 0.9
save(c_, 'column.jpg')

st = tile_from((1141, 1176, 1171, 1244), (128, 256))
save(np.concatenate([st, st[:, ::-1]], 1), 'stone.jpg')

W, H = 768, 896
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
g = 0.06 + 0.5 * np.exp(-(((xx - 560) / 260) ** 2 + ((yy - 260) / 230) ** 2))
g += 0.25 * np.exp(-(((xx - 470) / 90) ** 2 + ((yy - 420) / 160) ** 2))
g += 0.04 * gaussian_filter(rng.standard_normal((H, W)), 6)
txt = np.zeros((H, W), np.float32)
for row in range(6):
    y0 = 300 + row * 34; x = 30
    while x < 330:
        wd = int(rng.uniform(14, 60)); txt[y0 + 3:y0 + 11, x:x + wd] = 0.85; x += wd + int(rng.uniform(6, 12))
for y0, x0, x1, hh in ((700, 260, 690, 26), (790, 30, 720, 22)):
    x = x0
    while x < x1:
        wd = int(rng.uniform(16, 70)); txt[y0:y0 + hh, x:x + wd] = 0.9; x += wd + int(rng.uniform(8, 16))
txt[640:648, 300:600] = 0.7
txt = gaussian_filter(txt, 2.4) * 0.7
g = np.clip(g + txt * (1 - g), 0, 1)
for k in range(30):
    x0, y0, L, a = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(40, 200), rng.uniform(-0.6, 0.6)
    for t in np.linspace(0, 1, int(L)):
        xi, yi = int(x0 + t * L * math.cos(a)), int(y0 + t * L * math.sin(a))
        if 0 <= xi < W and 0 <= yi < H: g[yi, xi] = min(1, g[yi, xi] + 0.25)
g = gaussian_filter(g, 0.7)
bb = np.stack([g, g, g * 1.02], -1)
strip = gaussian_filter((rng.random((32, 710)) > 0.45).astype(np.float32), 1.2)
bb[838:870, 30:740] = np.stack([0.15 + 0.5 * strip, 0.05 + 0.1 * strip, 0.08 + 0.12 * strip], -1)
save(bb, 'billboard.jpg')

s = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
d = ImageDraw.Draw(s)
d.ellipse([4, 4, 124, 124], fill=(200, 25, 30, 255), outline=(240, 240, 240, 255), width=5)
d.rectangle([24, 54, 104, 74], fill=(245, 245, 245, 255))
s.save(os.path.join(out, 'noentry.png'))
print('written', out)
