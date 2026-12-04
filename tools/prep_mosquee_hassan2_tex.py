"""Textures of the Hassan II Mosque model (tools/build_mosquee_hassan2.py), cut out
of the user's picture tools/reality/sources/models8/mosquee.jpeg (2528 x 1696,
seen from the esplanade: the hall's front square-on, the minaret's two faces),
written into assets/models8/mosquee_hassan2/:
  - picture_clean.jpg: the picture with the people at the foot of the
    building painted out (OpenCV inpainting of hand-measured boxes);
  - front.jpg (+ front_n.jpg): the whole front, px 140..2460 x 900..1372, laid
    on the model by projection (the model's front faces map straight back to
    the picture's pixels, see PROJ in the build script);
  - min_{L,R}_{base,lattice,arch,zellige}, lan_{L,R}: the minaret's faces per
    band (+ _n normal maps); windows.json: their dark openings (windows) found
    in them, as boxes in the crop's UV (u right, v up);
  - stone.jpg (+ _n): a plain stretch of masonry, made seamless;
  - roof_tiles.jpg (+ _n), paving.jpg.
Normal maps: the luminance's detail (high-pass), smoothed, as a height
(tools/make_pbr_maps.py's way): the carved lattice reads at grazing light.

    python3 tools/prep_mosquee_hassan2_tex.py
"""
import os, json
import numpy as np
import cv2
from PIL import Image
from scipy.ndimage import gaussian_filter, label, find_objects

SRC = 'tools/reality/sources/models8/mosquee.jpeg'
OUT = 'assets/models8/mosquee_hassan2'
os.makedirs(OUT, exist_ok=True)

# --- the people painted out (picture px: left, top, right, bottom) ----------------------------------
PEOPLE = [(205, 1342, 352, 1395), (352, 1345, 388, 1395), (388, 1348, 418, 1395), (436, 1345, 474, 1395),
          (510, 1345, 548, 1395), (580, 1345, 652, 1395), (652, 1345, 716, 1395), (728, 1345, 758, 1395),
          (950, 1345, 1000, 1395), (1083, 1350, 1110, 1395), (1153, 1352, 1180, 1395), (1182, 1350, 1208, 1395),
          (1228, 1340, 1278, 1395), (1285, 1352, 1310, 1395), (1315, 1352, 1335, 1395),
          (1825, 1365, 1845, 1395), (1860, 1365, 1880, 1395)]
pic = cv2.imread(SRC)
mask = np.zeros(pic.shape[:2], np.uint8)
for l, t, r, b in PEOPLE: mask[t:b, l:r] = 255
# the hall's base (below the people's heads) rebuilt whole: the green zellige
# dado (a clean stretch of it, px 1426..1457, repeated), a dark joint, the
# stone skirting; above it (heads), the boxes inpainted
clean = pic.copy()
DADO = (1426, 1343, 1457, 1359)
dado = pic[DADO[1]:DADO[3], DADO[0]:DADO[2]]
x0, x1 = 140, 2160
reps = (x1 - x0) // dado.shape[1] + 1
clean[1343:1359, x0:x1] = np.tile(dado, (1, reps, 1))[:, :x1 - x0]
clean[1359:1361, x0:x1] = (30, 36, 42)
skirt = pic[1092:1103, 1080:1210].astype(np.float32) * 0.8          # (the foot block's plain masonry)
clean[1361:1372, x0:x1] = np.tile(skirt.astype(np.uint8), (1, (x1 - x0) // skirt.shape[1] + 1, 1))[:, :x1 - x0]
mask[1343:, x0:x1] = 0
clean = cv2.inpaint(clean, mask, 5, cv2.INPAINT_TELEA)
cv2.imwrite(os.path.join(OUT, 'picture_clean.jpg'), clean, [cv2.IMWRITE_JPEG_QUALITY, 94])
im = Image.fromarray(cv2.cvtColor(clean, cv2.COLOR_BGR2RGB))


def normal_map(rgb, strength, smooth, scale_px):
    """A tangent-space normal map (OpenGL, +y up) from the picture's luminance detail."""
    lum = rgb.astype(np.float32) @ np.array([0.2126, 0.7152, 0.0722], np.float32) / 255
    h = lum - gaussian_filter(lum, scale_px, mode='wrap')
    h = np.clip(h / (h.std() * 3 + 1e-6), -1, 1)
    h = gaussian_filter(h, smooth, mode='wrap')
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    nx, ny, nz = -dx * strength, dy * strength, np.ones_like(h)
    L = np.sqrt(nx * nx + ny * ny + nz * nz)
    return ((np.stack([nx / L, ny / L, nz / L], -1) * 0.5 + 0.5) * 255).astype(np.uint8)


def save(name, rgb, strength=None, smooth=1.0, scale_px=6, quality=92):
    Image.fromarray(rgb).save(os.path.join(OUT, name + '.jpg'), quality=quality)
    if strength:
        Image.fromarray(normal_map(rgb, strength, smooth, scale_px)).save(os.path.join(OUT, name + '_n.jpg'), quality=92)


def crop(box, max_side=2048):
    c = im.crop(box)
    s = min(max_side / c.size[0], max_side / c.size[1], 4)
    return np.asarray(c.resize((max(1, int(c.size[0] * s)), max(1, int(c.size[1] * s))), Image.LANCZOS))


# --- the front, by projection ---------------------------------------------------------------------
FRONT = (140, 900, 2460, 1372)
save('front', crop(FRONT, 4096), strength=6.0, smooth=1.2, scale_px=10)

# --- the minaret's faces per band, straightened, their windows ------------------------------------
# (the picture looks up at it: its bands' edges slope, up to 70 px at the top;
# each band of each face is taken as a quad: py of its top and bottom edges at
# the face's two sides, then made a rectangle)
L, C, R = 1078, 1230, 1352
BANDS = {  # top (at L, C, R), bottom (at L, C, R)
    'zellige': ((307, 237, 317), (395, 330, 402)),
    'arch': ((395, 330, 402), (600, 585, 600)),
    'lattice': ((600, 585, 600), (1000, 998, 1000)),
    'base': ((1000, 998, 1000), (1168, 1168, 1168)),
}
windows = {}
for band, (top, bot) in BANDS.items():
    for side, (a, b, ia, ib) in (('L', (L, C, 0, 1)), ('R', (C, R, 1, 2))):
        name = f'min_{side}_{band}'
        quad = (a, top[ia], a, bot[ia], b, bot[ib], b, top[ib])
        h = int(round((bot[ia] + bot[ib] - top[ia] - top[ib]) / 2))
        w = b - a
        rect_ = im.transform((w, h), Image.QUAD, quad, Image.BICUBIC)
        sc_ = min(2048 / w, 2048 / h, 4)
        rgb = np.asarray(rect_.resize((int(w * sc_), int(h * sc_)), Image.LANCZOS))
        save(name, rgb, strength=5.0, smooth=1.0, scale_px=8)
        # (windows: near-black blobs, taller than wide, small, not on the edges)
        if band in ('base', 'arch'):
            src = np.asarray(rect_.convert('L'), np.float32)
            lab, n = label(src < 48)
            boxes = []
            H, W = src.shape
            for sl in find_objects(lab):
                hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
                if hh * ww < 25 or hh < 1.3 * ww or ww > 0.2 * W or hh > 0.45 * H: continue
                if sl[1].start < 3 or sl[1].stop > W - 3: continue
                boxes.append([round(sl[1].start / W, 4), round(sl[1].stop / W, 4), round(1 - sl[0].stop / H, 4), round(1 - sl[0].start / H, 4)])
            windows[name] = boxes
for side, box in (('L', (1140, 132, 1228, 202)), ('R', (1228, 132, 1300, 202))):
    save(f'lan_{side}', crop(box), strength=4.0, smooth=1.0, scale_px=8)
json.dump(windows, open(os.path.join(OUT, 'windows.json'), 'w'), indent=1)
print('windows', {k: len(v) for k, v in windows.items()})


def seam(a, axis):
    n = a.shape[axis]; k = n // 6
    ramp = np.linspace(0, 1, k).reshape((-1, 1, 1) if axis == 0 else (1, -1, 1))
    head = a.take(range(k), axis); tail = a.take(range(n - k, n), axis)
    return np.concatenate([head * ramp + tail * (1 - ramp), a.take(range(k, n - k), axis)], axis)


# --- plain masonry (the minaret's foot, below its windows), seamless ----------------------------------
stone = np.asarray(im.crop((1078, 1092, 1214, 1150)), np.float32)
stone = seam(seam(stone, 0), 1)
stone = np.asarray(Image.fromarray(stone.clip(0, 255).astype(np.uint8)).resize((1024, 512), Image.LANCZOS))
save('stone', stone, strength=4.0, smooth=1.5, scale_px=12)
# --- the green glazed tiles, seamless; their ridges strong in the normal map ---------------------------
roof = np.asarray(im.crop((520, 905, 840, 975)), np.float32)
roof = seam(seam(roof, 0), 1)
roof = np.asarray(Image.fromarray(roof.clip(0, 255).astype(np.uint8)).resize((512, 128), Image.LANCZOS))
save('roof_tiles', roof, strength=9.0, smooth=0.8, scale_px=6)
# --- the esplanade's marble paving --------------------------------------------------------------------
pave = np.asarray(im.crop((300, 1560, 900, 1690)), np.float32)
pave = seam(seam(pave, 0), 1) * 0.82
save('paving', np.asarray(Image.fromarray(pave.clip(0, 255).astype(np.uint8)).resize((1024, 256), Image.LANCZOS)))
print('written', OUT)
