"""Textures of the green line's garden frontage, after the user's reference board (Anfa Place's street
front): the light stone of the planters (blocks 60 x 30 cm), the mall's perforated bronze (its holes cut
out for the parapet, dark for the pit's cladding, panels of 1.5 m) and an opaque hedge (the Cabestan's
hedge leaves heaped). Writes assets/anfa_place_enterre/tex/."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'assets/anfa_place_enterre/tex'; OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(31)
N = 512


def noise(n, scale):
    small = rng.normal(0, 1, (n // scale, n // scale))
    img = Image.fromarray(((small - small.min()) / np.ptp(small) * 255).astype('uint8')).resize((n, n), Image.BICUBIC)
    return np.asarray(img, float) / 255 - .5


# stone: 512 px = 1.2 m, blocks 256 x 128 px staggered, each its shade, fine grain, joints
yy, xx = np.mgrid[:N, :N]
row = yy // 128; col = (xx + (row % 2) * 128) // 256
shade = rng.normal(0, 7, (8, 4))[row % 8, col % 4]
base = np.array([214, 196, 163], float)
img = base + shade[..., None] + 14 * noise(N, 8)[..., None] + 6 * rng.normal(0, 1, (N, N))[..., None]
joint = ((yy % 128) < 3) | (((xx + (row % 2) * 128) % 256) < 3)
img[joint] *= .78
Image.fromarray(np.clip(img, 0, 255).astype('uint8')).save(OUT / 'pierre.jpg', quality=92)

# bronze: 512 px = 1.5 m, square holes on the diagonal every 32 px (9 cm), a panel joint on the edges
B = np.array([168, 104, 58], float)
u = (xx + yy) % 32 - 16; v = (xx - yy) % 32 - 16
hole = (np.abs(u) + np.abs(v)) < 9
metal = B + 18 * noise(N, 32)[..., None] + 5 * rng.normal(0, 1, (N, N))[..., None]
edge = (xx < 4) | (yy < 4)
rgba = np.dstack([np.clip(metal, 0, 255), np.where(hole & ~edge, 0, 255)]).astype('uint8')
Image.fromarray(rgba, 'RGBA').save(OUT / 'bronze_ajoure.png')
clad = metal.copy(); clad[hole] = [52, 36, 26]; clad[edge] *= .6
Image.fromarray(np.clip(clad, 0, 255).astype('uint8')).save(OUT / 'bronze_bardage.jpg', quality=90)

# hedge: 512 px = 1 m, dark green, the hedge leaves stamped at random (tileable: wrapped)
leaf = Image.open(ROOT / 'assets/cabestan_leaves_hedge.png').convert('RGBA')
canvas = Image.new('RGBA', (N * 2, N * 2), (34, 58, 24, 255))
for k in range(70):
    s = int(rng.uniform(180, 300)); im = leaf.resize((s, s)).rotate(rng.uniform(0, 360))
    x, y = int(rng.uniform(0, N)), int(rng.uniform(0, N))
    for dx in (0, N):
        for dy in (0, N): canvas.alpha_composite(im, (x + dx - s // 2 + N // 2, y + dy - s // 2 + N // 2))
tile = canvas.crop((N // 2, N // 2, N // 2 + N, N // 2 + N)).convert('RGB')
Image.fromarray(np.clip(np.asarray(tile, float) * 1.05, 0, 255).astype('uint8')).save(OUT / 'haie.jpg', quality=90)
print('textures in', OUT)
