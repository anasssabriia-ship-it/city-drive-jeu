"""Traces the sea front in a zone of the city, for the iron railing along it
(src/railings.js).

Usage: python3 tools/build_railings.py assets/casablanca_tiles assets/railings.json minX maxX minZ maxZ

The land (every surface of the tiles but the sea) is rasterized at 25 cm.
The sea is the largest water area of the zone; its edge with the land,
smoothed and set back a little on the land, gives the railing's lines.
Each point gets the ground height under it.

Output (game coordinates, centimeters): { lines: [[x0, y0, z0, x1, y1, z1, ...]] }
"""
import sys, os, json, struct
import numpy as np
import cv2

tiles_dir, out = sys.argv[1], sys.argv[2]
min_x, max_x, min_z, max_z = (float(v) for v in sys.argv[3:7])
CELL = 0.25      # m per pixel
SETBACK = 0.45   # m from the water's edge to the railing's axis
MIN_LENGTH = 6   # m: shorter pieces are dropped
index = json.load(open(os.path.join(tiles_dir, 'tiles.json')))['tiles']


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
        name = node.get('name', '')
        if 'buildings' in name or 'markings' in name: continue
        mesh = j['meshes'][node['mesh']]
        for prim in mesh['primitives']:
            if prim.get('mode', 4) != 4: continue
            mat = j['materials'][prim['material']]['name'] if 'material' in prim else ''
            if 'Natural' in mat: continue
            pos = accessor(prim['attributes']['POSITION'])
            idx = accessor(prim['indices']).ravel() if 'indices' in prim else np.arange(len(pos))
            yield pos[idx.reshape(-1, 3)]


W = int((max_x - min_x) / CELL)
H = int((max_z - min_z) / CELL)
land = np.zeros((H, W), np.uint8)
height = np.full((H, W), -1e9, np.float32)
tris_all = []
for t in index:
    if t['maxX'] < min_x or t['minX'] > max_x or t['maxZ'] < min_z or t['minZ'] > max_z: continue
    for tris in read_glb(os.path.join(tiles_dir, t['file'])):
        keep = (tris[:, :, 0].max(1) > min_x) & (tris[:, :, 0].min(1) < max_x) & (tris[:, :, 2].max(1) > min_z) & (tris[:, :, 2].min(1) < max_z)
        tris = tris[keep]
        tris_all.append(tris)
tris = np.concatenate(tris_all)
# Lowest first: higher surfaces (sidewalks, curbs) overwrite the ground height
tris = tris[np.argsort(tris[:, :, 1].mean(1))]
pix = np.round(np.stack([(tris[:, :, 0] - min_x) / CELL, (tris[:, :, 2] - min_z) / CELL], 2) * 4).astype(np.int32)
for tri, y in zip(pix, tris[:, :, 1].mean(1)):
    cv2.fillConvexPoly(land, tri, 1, shift=2)
    cv2.fillConvexPoly(height, tri, float(y), shift=2)
print('triangles', len(tris))

# Sea: largest water area (closes hairline gaps between land surfaces first)
land = cv2.morphologyEx(land, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, labels, stats, _ = cv2.connectedComponentsWithStats((1 - land).astype(np.uint8), connectivity=4)
sea_label = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
sea = (labels == sea_label).astype(np.uint8)
# Smooth the shore (pixel steps, tiny inlets and piers narrower than 2 m)
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
sea = cv2.morphologyEx(cv2.morphologyEx(sea, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
# Set back on the land
grown = cv2.dilate(sea, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(SETBACK / CELL) + 1,) * 2))
contours, _ = cv2.findContours(grown, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)

# Ground height next to the railing (the highest surface around, on the land side)
ground = cv2.dilate(np.where(land > 0, height, -1e9).astype(np.float32), np.ones((9, 9), np.uint8))


def flush(run, lines):
    if len(run) < 2: return
    pts = np.array(run, np.float32)
    if np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() * CELL < MIN_LENGTH: return
    simple = cv2.approxPolyDP(pts.reshape(-1, 1, 2), 0.15 / CELL, False).reshape(-1, 2)
    line = []
    for px, pz in simple:
        i, j = int(round(pz)), int(round(px))
        y = float(ground[min(max(i, 0), H - 1), min(max(j, 0), W - 1)])
        if y < -1e8: y = 0.0
        line += [min_x + (px + 0.5) * CELL, y, min_z + (pz + 0.5) * CELL]
    lines.append([int(round(v * 100)) for v in line])


lines = []
border = 4
for c in contours:
    c = c.reshape(-1, 2)
    # Cut where the outline runs along the zone's border (not a shore)
    run = []
    for x, z in c:
        if x < border or z < border or x >= W - border or z >= H - border:
            flush(run, lines); run = []
        else:
            run.append((x, z))
    flush(run, lines)
total = sum(np.linalg.norm(np.diff(np.array(l).reshape(-1, 3)[:, [0, 2]], axis=0), axis=1).sum() for l in lines) / 100
print('lines', len(lines), 'length', round(total), 'm')
json.dump({'lines': lines}, open(out, 'w'), separators=(',', ':'))
print('written', out, os.path.getsize(out) // 1024, 'KB')
