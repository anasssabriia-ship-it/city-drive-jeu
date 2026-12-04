"""Draws the map of the whole city from above, from the streaming tiles.

Usage: python3 tools/build_map.py assets/casablanca_tiles assets/map [meters_per_pixel]

Writes <out>/map.jpg, <out>/shore.png (distance from water to the nearest
land, 1 gray level = 1 m up to 255 m, at twice the map's meters per pixel; used
by the ocean waves) and <out>/map.json ({ minX, minZ, size, pixels }: the
image covers x in [minX, minX + size] and z in [minZ, minZ + size], north up).
"""
import sys, os, json, struct
import numpy as np
import cv2

src, out = sys.argv[1], sys.argv[2]
mpp = float(sys.argv[3]) if len(sys.argv) > 3 else 2.5
os.makedirs(out, exist_ok=True)
index = json.load(open(os.path.join(src, 'tiles.json')))['tiles']
min_x = min(t['minX'] for t in index); max_x = max(t['maxX'] for t in index)
min_z = min(t['minZ'] for t in index); max_z = max(t['maxZ'] for t in index)
size = max(max_x - min_x, max_z - min_z)
px = int(size / mpp)
print('map', px, 'px for', size, 'm')

# Layers, drawn in this order (BGR colors)
STYLE = [
    ('water', (120, 86, 38)),
    ('terrain', (206, 222, 230)),
    ('vegetation', (120, 186, 140)),
    ('areas', (196, 210, 222)),
    ('paths', (232, 238, 242)),
    ('sidewalks', (214, 222, 228)),
    ('minor', (255, 255, 255)),
    ('major', (110, 200, 250)),
    ('buildings', (168, 174, 186)),
]
ORDER = {name: i for i, (name, _) in enumerate(STYLE)}


def layer(mesh_name, material_name):
    n = mesh_name + ' ' + material_name
    if 'Natural' in material_name: return 'water'
    if 'Terrain' in n: return 'terrain'
    if 'vegetation' in n or 'forest' in n: return 'vegetation'
    if 'buildings' in n: return 'buildings'
    if 'sidewalks' in n: return 'sidewalks'
    if 'markings' in n: return None
    if any(f'roads_{k}' in n for k in ('trunk', 'primary', 'secondary', 'motorway')): return 'major'
    if 'roads_' in n: return 'minor'
    if 'paths' in n or 'pedestrian' in n: return 'paths'
    if 'areas' in n: return 'areas'
    return None


def read_glb(path):
    data = open(path, 'rb').read()
    n, = struct.unpack('<I', data[12:16])
    j = json.loads(data[20:20 + n])
    binary = data[20 + n + 8:]

    def accessor(i):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
        comps = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = bv.get('byteStride', 0) or np.dtype(dt).itemsize * comps
        raw = np.frombuffer(binary, np.uint8, a['count'] * stride, off).reshape(a['count'], stride)
        return raw[:, :np.dtype(dt).itemsize * comps].copy().view(dt).reshape(a['count'], comps)

    for node in j['nodes']:
        if 'mesh' not in node: continue
        mesh = j['meshes'][node['mesh']]
        for prim in mesh['primitives']:
            if prim.get('mode', 4) != 4: continue
            mat = j['materials'][prim['material']]['name'] if 'material' in prim else ''
            kind = layer(node.get('name', '') + ' ' + mesh.get('name', ''), mat)
            if kind is None: continue
            pos = accessor(prim['attributes']['POSITION'])
            idx = accessor(prim['indices']).ravel() if 'indices' in prim else np.arange(len(pos))
            yield kind, pos, idx.reshape(-1, 3)


canvas = np.full((px, px, 3), STYLE[0][1], np.uint8)  # sea everywhere first
water = np.full((px, px), 255, np.uint8)  # 255 = water, 0 = land
polys = {name: [] for name, _ in STYLE}
for k, t in enumerate(index):
    for kind, pos, tris in read_glb(os.path.join(src, t['file'])):
        xy = np.stack([(pos[:, 0] - min_x) / mpp, (pos[:, 2] - min_z) / mpp], 1)
        polys[kind].append(np.round(xy[tris] * 4).astype(np.int32))  # 2 bits of subpixel
    if k % 50 == 0: print('read', k, '/', len(index))
for name, color in STYLE:
    if not polys[name]: continue
    tris = np.concatenate(polys[name])
    # One call per triangle: fillPoly on many polygons uses the even-odd rule,
    # so overlapping triangles would cancel out
    for tri in tris:
        cv2.fillConvexPoly(canvas, tri, color, lineType=cv2.LINE_AA, shift=2)
        if name != 'water': cv2.fillConvexPoly(water, tri, 0, shift=2)
    print('drew', name, len(tris))
cv2.imwrite(os.path.join(out, 'map.jpg'), canvas, [cv2.IMWRITE_JPEG_QUALITY, 85])
shore = np.minimum(cv2.distanceTransform(water, cv2.DIST_L2, 5) * mpp, 255).astype(np.uint8)
cv2.imwrite(os.path.join(out, 'shore.png'), cv2.resize(shore, (px // 2, px // 2), interpolation=cv2.INTER_AREA))
json.dump({'minX': min_x, 'minZ': min_z, 'size': size, 'pixels': px}, open(os.path.join(out, 'map.json'), 'w'))
print('done', os.path.getsize(os.path.join(out, 'map.jpg')) // 1024, 'KB')
