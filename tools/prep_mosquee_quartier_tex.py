"""Textures of the neighbourhood mosque (tools/build_mosquee_quartier.py), cut out of
the user's picture tools/reality/sources/models8/mosquee_quartier.jpeg (2752 x 1536):
  porch_front   the ochre porch seen straight on (laid back on the model by
                projection: its x, z map linearly to this crop, see PORCH in the build)
  side_porch    the small side porch on the right wing, the same way
  sebka, zellige, frieze, roof, stone, white, stucco    seamless tiles of its
                materials (cross-faded at their edges)
  lattice, door, sdoor    a window's lattice, the main and the side doors (whole)
and for each a normal map <name>_n.jpg from its luminance (fine relief).

    python3 tools/prep_mosquee_quartier_tex.py
"""
import os, json
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

SRC = 'tools/reality/sources/models8/mosquee_quartier.jpeg'
OUT = 'assets/models8/mosquee_quartier'
os.makedirs(OUT, exist_ok=True)
pic = Image.open(SRC).convert('RGB')

# whole pieces (projected): crop boxes in the picture's pixels
WHOLE = {
    'porch_front': (150, 370, 1400, 1260),
    'side_porch': (1980, 660, 2450, 1160),
    'lattice': (1395, 600, 1452, 1148),
    'door': (948, 905, 1068, 1200),
    'sdoor': (2004, 922, 2068, 1148),
    'stucco': (640, 655, 780, 770),
}
# seamless tiles: crop box, output size
TILES = {
    'sebka': ((530, 700, 618, 880), (256, 512)),
    'zellige': ((1102, 1080, 1212, 1190), (512, 512)),
    'frieze': ((280, 566, 700, 624), (1024, 128)),
    'roof': ((460, 412, 800, 470), (1024, 256)),
    'stone': ((1745, 1222, 1925, 1300), (512, 256)),
    'white': ((1462, 700, 1558, 900), (256, 512)),
    'ochre': ((1342, 640, 1390, 900), (128, 512)),
}


def tileable(a, f=0.18):
    """Cross-fades the picture's edges into its middle (rolled by half): no seam when tiled."""
    h, w = a.shape[:2]
    r = np.roll(np.roll(a, h // 2, 0), w // 2, 1)
    wx = np.minimum(np.arange(w) / (f * w), 1)[None, :] * np.minimum((w - 1 - np.arange(w)) / (f * w), 1)[None, :]
    wy = np.minimum(np.arange(h) / (f * h), 1)[:, None] * np.minimum((h - 1 - np.arange(h)) / (f * h), 1)[:, None]
    m = (wx * wy)[..., None]
    return a * m + r * (1 - m)


def normal(a, strength=2.0, wrap=False):
    lum = (a[..., :3] @ np.array([0.2126, 0.7152, 0.0722])).astype(np.float32)
    mode = 'wrap' if wrap else 'nearest'
    h = lum - gaussian_filter(lum, max(2.0, min(lum.shape) / 40), mode=mode)
    h = gaussian_filter(h / (h.std() * 3 + 1e-6), 0.8, mode=mode)
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    n = np.stack([-dx * strength * 8, dy * strength * 8, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8))


meta = {}
for name, box in WHOLE.items():
    c = pic.crop(box)
    if c.size[0] < 512:            # (small ones upscaled: filtered in the game anyway)
        s = 512 / c.size[0]
        c = c.resize((512, int(c.size[1] * s)), Image.LANCZOS)
    c.save(os.path.join(OUT, name + '.jpg'), quality=92)
    normal(np.asarray(c, np.float32) / 255).save(os.path.join(OUT, name + '_n.jpg'), quality=92)
    meta[name] = box
for name, (box, size) in TILES.items():
    a = np.asarray(pic.crop(box).resize(size, Image.LANCZOS), np.float32) / 255
    if name == 'sebka': a = np.clip(a * 1.7, 0, 1)          # (in the porch's shade in the picture)
    t = tileable(a)
    Image.fromarray((np.clip(t, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name + '.jpg'), quality=92)
    normal(t, wrap=True).save(os.path.join(OUT, name + '_n.jpg'), quality=92)
    meta[name] = box
json.dump(meta, open(os.path.join(OUT, 'crops.json'), 'w'), indent=1)
print('written', len(meta), 'textures to', OUT)
