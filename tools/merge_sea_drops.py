"""Several sea drops (tools/build_corniche_ain_diab.py's <out>.sea.json + image) as one, for
src/ocean.js addDrop (it takes one): the union of their boxes, 2 m a pixel, the deepest drop of
them at each pixel (each read bilinearly, 0 outside its box).

    python3 tools/merge_sea_drops.py assets/corniche_ain_diab_mer.sea.json assets/corniche_ain_diab.sea.json assets/corniche_ain_diab_sud.sea.json
"""
import sys, os, json
import numpy as np
from PIL import Image

out, srcs = sys.argv[1], sys.argv[2:]
PX = 2.0
infos = []
for s in srcs:
    j = json.load(open(s))
    a = np.asarray(Image.open(os.path.join(os.path.dirname(s), j['image'])).convert('L'), np.float32) / 255 * j['maxDrop']
    infos.append((j, a))
x0 = min(j['minX'] for j, _ in infos); z0 = min(j['minZ'] for j, _ in infos)
x1 = max(j['minX'] + j['sizeX'] for j, _ in infos); z1 = max(j['minZ'] + j['sizeZ'] for j, _ in infos)
nx, nz = int(np.ceil((x1 - x0) / PX)), int(np.ceil((z1 - z0) / PX))
gx, gz = np.meshgrid(x0 + (np.arange(nx) + 0.5) * PX, z0 + (np.arange(nz) + 0.5) * PX)
drop = np.zeros((nz, nx), np.float32)
for j, a in infos:
    h, w = a.shape
    fx = (gx - j['minX']) / (j['sizeX'] / w) - 0.5; fz = (gz - j['minZ']) / (j['sizeZ'] / h) - 0.5
    inside = (fx >= 0) & (fx <= w - 1) & (fz >= 0) & (fz <= h - 1)
    fx = np.clip(fx, 0, w - 1.001); fz = np.clip(fz, 0, h - 1.001)
    i, k = fx.astype(int), fz.astype(int); u, v = fx - i, fz - k
    val = a[k, i] * (1 - u) * (1 - v) + a[k, i + 1] * u * (1 - v) + a[k + 1, i] * (1 - u) * v + a[k + 1, i + 1] * u * v
    drop = np.maximum(drop, np.where(inside, val, 0))
M = max(j['maxDrop'] for j, _ in infos)
base = os.path.splitext(os.path.splitext(out)[0])[0]
Image.fromarray(np.clip(np.round(drop / M * 255), 0, 255).astype(np.uint8)).save(base + '_sea.png')
json.dump({'_doc': 'tools/merge_sea_drops.py: ' + ', '.join(srcs) + " as one; the image's pixel (i, j) at x = minX + (i + 0.5) * sizeX / width, z = minZ + (j + 0.5) * sizeZ / height",
           'image': os.path.basename(base) + '_sea.png', 'minX': round(float(x0), 2), 'minZ': round(float(z0), 2),
           'sizeX': nx * PX, 'sizeZ': nz * PX, 'maxDrop': M}, open(out, 'w'), indent=1)
print('merged', nx, nz, 'px, max %.2f m' % drop.max())
