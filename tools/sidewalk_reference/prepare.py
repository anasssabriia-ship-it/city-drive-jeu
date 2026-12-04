"""Extract repeatable concrete surfaces from the user's SIDEWALK GLB atlas.

Usage: python3 tools/sidewalk_reference/prepare.py /path/to/sidewalk.glb
No geometry is imported into the game. Original atlas and source stay untouched.
"""
import hashlib
import io
import json
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/textures/sidewalk/reference'
REPORT = ROOT / 'render-backups/sidewalk_reference_20261110'


def periodic(image, band=12):
    """Match opposite edges without mirroring the four distinct photographed slabs."""
    a = np.asarray(image, dtype=np.float32).copy()
    for axis in (0, 1):
        b = np.swapaxes(a, 0, axis)
        edge = (b[0].copy() + b[-1].copy()) * .5
        for i in range(band):
            weight = (1 - i / band) ** 2
            b[i] = b[i] * (1 - weight) + edge * weight
            b[-1-i] = b[-1-i] * (1 - weight) + edge * weight
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


def write_surface(image, name):
    image = periodic(image)
    image.save(OUT / f'{name}.jpg', quality=90, subsampling=0)
    lum = np.asarray(image.convert('L'), dtype=np.float32) / 255
    # Conservative photo-derived relief, not displacement. Same UV field as colour.
    height = gaussian_filter(lum, 1, mode='wrap') - gaussian_filter(lum, 10, mode='wrap')
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 5
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 5
    normal = np.stack([-dx, dy, np.ones_like(lum)], axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    Image.fromarray(np.uint8(np.clip(normal * .5 + .5, 0, 1) * 255)).save(
        OUT / f'{name}_n.jpg', quality=90, subsampling=0)
    rough = .8 + .13 * (1 - gaussian_filter(lum, 2, mode='wrap'))
    orm = np.stack([np.ones_like(lum), rough, np.zeros_like(lum)], axis=-1)
    Image.fromarray(np.uint8(orm * 255)).save(OUT / f'{name}_orm.jpg', quality=90, subsampling=0)


def main():
    source = Path(sys.argv[1])
    data = source.read_bytes()
    magic, version, length = struct.unpack_from('<III', data)
    assert magic == 0x46546c67 and version == 2 and length == len(data)
    n = struct.unpack_from('<I', data, 12)[0]
    gltf = json.loads(data[20:20+n])
    blob = data[28+n:]
    mat = next(m for m in gltf['materials'] if m['name'] == 'PLAIN_SIDEWALK')
    texture = gltf['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]
    view = gltf['bufferViews'][gltf['images'][texture['source']]['bufferView']]
    offset = view.get('byteOffset', 0)
    atlas = Image.open(io.BytesIO(blob[offset:offset+view['byteLength']])).convert('RGB')
    assert atlas.size == (2048, 2048), 'Recheck crop coordinates for a different source atlas'
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    # Bottom atlas island: four concrete slabs, joints on the crop's boundaries.
    # Top island: curb concrete only, excluding the black atlas gutters.
    crops = {'paving': ((35, 542, 2006, 1992), (1024, 1024)),
             'curb': ((38, 24, 2004, 500), (512, 128))}
    for name, (box, size) in crops.items():
        write_surface(atlas.crop(box).resize(size, Image.Resampling.LANCZOS), name)
    files = []
    for p in sorted(OUT.glob('*.jpg')):
        im = Image.open(p)
        im.verify()
        w, h = im.size
        files.append({'file': str(p.relative_to(ROOT)), 'size': [w, h],
                      'bytes': p.stat().st_size, 'rgba8_mip_bytes_estimate': w*h*4*4/3})
    report = {'source': str(source), 'source_sha256': hashlib.sha256(data).hexdigest(),
              'source_bytes': len(data), 'source_triangles': sum(
                  gltf['accessors'][p['indices']]['count']//3
                  for m in gltf['meshes'] for p in m['primitives']),
              'source_attribution': gltf['asset'].get('extras'),
              'crops': crops, 'files': files, 'total_bytes': sum(p['bytes'] for p in files),
              'rgba8_mip_bytes_estimate': sum(p['rgba8_mip_bytes_estimate'] for p in files),
              'added_triangles': 0, 'added_draw_calls': 0}
    (REPORT / 'textures.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
