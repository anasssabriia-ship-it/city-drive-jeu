"""Bakes the animated sea of a Sketchfab GLB into a texture atlas for src/ocean.js.

The model is a square patch of water (101 x 101 grid, seamless edges) whose
waves are 100 morph targets played one after the other (12 per second). Each
target becomes one frame of the atlas: R, G = slope of the surface along x
and z, B = height. The animation doesn't loop, so its last frames fade into
the first ones.

    python3 tools/build_ocean_waves.py ~/Téléchargements/animated_ocean_scene_tutorial_example_1.glb

Writes assets/ocean/waves.png and assets/ocean/waves.json.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

FADE = 19      # frames blended at the end so the animation loops
COLS = 10      # frames per atlas row

src = Path(sys.argv[1])
out = Path(__file__).resolve().parent.parent / 'assets' / 'ocean'
data = src.read_bytes()
json_len = struct.unpack('<I', data[12:16])[0]
gltf = json.loads(data[20:20 + json_len])
bin_start = 20 + json_len + 8


def accessor(i):
    a = gltf['accessors'][i]
    view = gltf['bufferViews'][a['bufferView']]
    n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    assert a['componentType'] == 5126
    start = bin_start + view.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = view.get('byteStride', 4 * n)
    flat = np.frombuffer(data, np.float32, count=(a['count'] - 1) * stride // 4 + n, offset=start)
    return np.lib.stride_tricks.as_strided(flat, (a['count'], n), (stride, 4)).copy()


prim = gltf['meshes'][0]['primitives'][0]
pos = accessor(prim['attributes']['POSITION'])
# The patch lies in the model's xy plane; z is up. Scale from the root node.
scale = float(np.linalg.norm(gltf['nodes'][0]['matrix'][8:11]))
xs = np.unique(np.round(pos[:, 0], 3))
ys = np.unique(np.round(pos[:, 1], 3))
ix = np.searchsorted(xs, np.round(pos[:, 0], 3))
iy = np.searchsorted(ys, np.round(pos[:, 1], 3))
frames = []
for target in prim['targets']:
    h = np.zeros((len(ys), len(xs)), np.float32)
    h[iy, ix] = accessor(target['POSITION'])[:, 2]
    frames.append(h[:-1, :-1])  # last row/column repeat the first ones
H = np.stack(frames) * scale
# Morph targets are played in order; drop repeated frames (the first two match)
keep = [0] + [i for i in range(1, len(H)) if np.abs(H[i] - H[i - 1]).mean() > 1e-4]
H = H[keep]
n = len(H) - FADE
loop = H[:n].copy()
for i in range(FADE):
    t = (i + 1) / (FADE + 1)
    loop[i] = H[n + i] * (1 - t) + H[i] * t
loop -= loop.mean()

period = float((xs[-1] - xs[0]) * scale)
res = loop.shape[1]
cell = period / res
sx = (np.roll(loop, -1, 2) - np.roll(loop, 1, 2)) / (2 * cell)
sz = (np.roll(loop, -1, 1) - np.roll(loop, 1, 1)) / (2 * cell)
slope = float(np.ceil(max(np.abs(sx).max(), np.abs(sz).max()) * 10) / 10)
height = float(np.ceil(np.abs(loop).max() * 10) / 10)
times = accessor(gltf['animations'][0]['samplers'][0]['input'])[:, 0]
fps = round((len(prim['targets']) - 1) / float(times[-1]))

rows = -(-len(loop) // COLS)
atlas = np.zeros((rows * res, COLS * res, 3), np.uint8)
enc = lambda v, m: np.clip(np.round((v / m * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)
for f in range(len(loop)):
    r, c = divmod(f, COLS)
    tile = np.stack([enc(sx[f], slope), enc(sz[f], slope), enc(loop[f], height)], -1)
    atlas[r * res:(r + 1) * res, c * res:(c + 1) * res] = tile
out.mkdir(parents=True, exist_ok=True)
Image.fromarray(atlas).save(out / 'waves.png', optimize=True)
info = {'frames': len(loop), 'columns': COLS, 'resolution': res, 'period': round(period, 3),
        'fps': fps, 'slope': slope, 'height': height}
(out / 'waves.json').write_text(json.dumps(info, indent=1) + '\n')
print(info, 'atlas', atlas.shape, 'rms height %.2f m' % float(np.sqrt((loop ** 2).mean())))
