"""Builds the road network (graph of road centerlines) from the city tiles,
for the traffic.

Usage: python3 tools/build_roads.py assets/casablanca_tiles assets/roads.json

The roads are surfaces in the tiles. They are rasterized at 1 m, thinned to
their skeleton (scikit-image), and the skeleton is turned into a graph:
nodes at junctions and dead ends, edges along the roads with their width and
class (major / minor). Dual carriageways (two parallel road strips with a
median) become one-way edges, driving on the right.

Output (game coordinates, decimeters): { nodes: [[x, z]], edges: [[a, b,
width_dm, major, oneway, x0, z0, x1, z1, ...]] }; oneway: 0 both ways, 1 from
a to b only, -1 from b to a only.
"""
import sys, os, json, struct, math
import numpy as np
import cv2
from skimage.morphology import skeletonize

tiles_dir, out = sys.argv[1], sys.argv[2]
CELL = 1.0       # m per pixel
MARGIN = 40      # m around each tile (skeletons are cut at the core)
DRIVABLE = ('trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'service', 'motorway')
MAJOR = ('trunk', 'primary', 'secondary', 'motorway')
index = json.load(open(os.path.join(tiles_dir, 'tiles.json')))['tiles']
gx0 = min(t['minX'] for t in index)
gz0 = min(t['minZ'] for t in index)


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
        if 'roads_' not in name: continue
        cls = next((c for c in DRIVABLE if f'roads_{c}' in name), None)
        if cls is None: continue
        for prim in j['meshes'][node['mesh']]['primitives']:
            pos = accessor(prim['attributes']['POSITION'])
            idx = accessor(prim['indices']).ravel() if 'indices' in prim else np.arange(len(pos))
            yield cls in MAJOR, pos[idx.reshape(-1, 3)][:, :, [0, 2]]


# --- Skeleton pixels, tile by tile ---------------------------------------------------
# global pixel (i = z index, j = x index) -> [half width (m), major]
skel = {}
road_tris = {t['file']: list(read_glb(os.path.join(tiles_dir, t['file']))) for t in index}
for k, t in enumerate(index):
    x0, z0 = t['minX'] - MARGIN, t['minZ'] - MARGIN
    size = int((t['maxX'] - t['minX'] + 2 * MARGIN) / CELL)
    road = np.zeros((size, size), np.uint8)
    major = np.zeros((size, size), np.uint8)
    for other in index:  # this tile and its neighbors
        if other['maxX'] < x0 or other['minX'] > x0 + size * CELL or other['maxZ'] < z0 or other['minZ'] > z0 + size * CELL: continue
        for is_major, tris in road_tris[other['file']]:
            pts = np.round(((tris - [x0, z0]) / CELL) * 4).astype(np.int32)
            for tri in pts:
                cv2.fillConvexPoly(road, tri, 1, shift=2)
                if is_major: cv2.fillConvexPoly(major, tri, 1, shift=2)
    if not road.any(): continue
    road = cv2.morphologyEx(road, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))  # seal hairline gaps
    sk = skeletonize(road > 0)
    dist = cv2.distanceTransform(road, cv2.DIST_L2, 5) * CELL
    core = slice(int(MARGIN / CELL), int(MARGIN / CELL) + int((t['maxX'] - t['minX']) / CELL))
    ii, jj = np.nonzero(sk[core, core])
    oi, oj = int((z0 - gz0) / CELL) + core.start, int((x0 - gx0) / CELL) + core.start
    for i, j in zip(ii, jj):
        a, b = i + core.start, j + core.start
        skel[(oi + i, oj + j)] = (float(dist[a, b]), int(major[a, b]))
    if k % 50 == 0: print('tiles', k, '/', len(index), 'skeleton px', len(skel), flush=True)
del road_tris
print('skeleton pixels', len(skel))

# --- Graph ---------------------------------------------------------------------------------
NB = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
def neighbors(p):
    return [(p[0] + di, p[1] + dj) for di, dj in NB if (p[0] + di, p[1] + dj) in skel]

degree = {p: len(neighbors(p)) for p in skel}
# Junction clusters -> one node each
node_of = {}
nodes = []
for p, d in degree.items():
    if (d >= 3 or d == 1) and p not in node_of:
        stack, cluster = [p], []
        node_of[p] = len(nodes)
        while stack:
            q = stack.pop(); cluster.append(q)
            if degree[q] < 3: continue
            for r in neighbors(q):
                if r not in node_of and degree[r] >= 3:
                    node_of[r] = len(nodes); stack.append(r)
        ci = sum(c[0] for c in cluster) / len(cluster); cj = sum(c[1] for c in cluster) / len(cluster)
        nodes.append([gx0 + (cj + 0.5) * CELL, gz0 + (ci + 0.5) * CELL])
print('nodes', len(nodes))

edges = []
visited = set()
for p, n in list(node_of.items()):
    for q in neighbors(p):
        if q in node_of or (p, q) in visited: continue
        path = [p, q]
        visited.add((p, q))
        prev, cur = p, q
        while cur not in node_of:
            nxt = [r for r in neighbors(cur) if r != prev and r not in path[-3:]]
            if not nxt: break
            # prefer a node if one is adjacent (junction cluster edge)
            nxt.sort(key=lambda r: (r not in node_of, abs(r[0] - cur[0]) + abs(r[1] - cur[1])))
            prev, cur = cur, nxt[0]
            path.append(cur)
            if len(path) > 200000: break
        if cur not in node_of: continue
        visited.add((cur, path[-2]))
        a, b = node_of[p], node_of[cur]
        if a == b and len(path) < 30: continue
        half = [skel[x][0] for x in path]
        maj = [skel[x][1] for x in path]
        edges.append({'a': a, 'b': b, 'px': path, 'width': 2 * float(np.median(half)), 'major': int(np.mean(maj) > 0.5)})
print('edges', len(edges))

# Prune skeleton spurs: short edges to a dead end
deg_node = [0] * len(nodes)
for e in edges:
    deg_node[e['a']] += 1; deg_node[e['b']] += 1
def length(e): return len(e['px']) * CELL
edges = [e for e in edges if not ((deg_node[e['a']] == 1 or deg_node[e['b']] == 1) and length(e) < 1.3 * e['width'] + 4)]
print('edges after pruning spurs', len(edges))


def rdp(points, eps):
    if len(points) < 3: return points
    a, b = np.array(points[0]), np.array(points[-1])
    ab = b - a; L = np.linalg.norm(ab) + 1e-9
    d = [abs(np.cross(ab, np.array(p) - a)) / L for p in points[1:-1]]
    i = int(np.argmax(d)) + 1
    if d[i - 1] > eps: return rdp(points[:i + 1], eps)[:-1] + rdp(points[i:], eps)
    return [points[0], points[-1]]


for e in edges:
    pts = [[gx0 + (q[1] + 0.5) * CELL, gz0 + (q[0] + 0.5) * CELL] for q in e['px']]
    pts[0], pts[-1] = nodes[e['a']], nodes[e['b']]
    e['pts'] = rdp(pts, 0.6) if len(pts) < 5000 else pts[::4] + [pts[-1]]

# --- One-way detection: dual carriageways -------------------------------------------
pixel_edge = {}
for k, e in enumerate(edges):
    for q in e['px']: pixel_edge[q] = k
for k, e in enumerate(edges):
    e['oneway'] = 0
    if not e['major'] or length(e) < 30: continue
    votes = 0
    px = e['px']
    for u in (0.25, 0.5, 0.75):
        i = int(u * (len(px) - 1))
        a, b = np.array(px[max(0, i - 5)], float), np.array(px[min(len(px) - 1, i + 5)], float)
        t = b - a
        if np.linalg.norm(t) < 1e-6: continue
        t /= np.linalg.norm(t)
        left = np.array([-t[1], t[0]])  # in (i=z, j=x) pixel axes: rotated +90 deg
        hit = {}
        for side in (1, -1):
            for d in range(int(e['width'] / 2) + 2, int(e['width'] / 2) + 30):
                q = (int(round(a[0] + (b[0] - a[0]) / 2 + side * left[0] * d)), int(round(a[1] + (b[1] - a[1]) / 2 + side * left[1] * d)))
                o = pixel_edge.get(q)
                if o is not None and o != k and edges[o]['major']:
                    hit[side] = o; break
        if len(hit) == 1:
            votes += next(iter(hit))
    # partner on one side only: one carriageway of a dual road
    if abs(votes) >= 2:
        # pixel axes (i=z, j=x): side +1 above is the driver's left in game
        # axes (checked on the map). Driving on the right: the other
        # carriageway must be on the driver's left.
        e['oneway'] = 1 if votes > 0 else -1
print('one-way edges', sum(1 for e in edges if e['oneway']))

dm = lambda v: int(round(v * 10))
out_edges = []
for e in edges:
    flat = []
    for x, z in e['pts']: flat += [dm(x), dm(z)]
    out_edges.append([e['a'], e['b'], dm(e['width']), e['major'], e['oneway']] + flat)
json.dump({'nodes': [[dm(x), dm(z)] for x, z in nodes], 'edges': out_edges}, open(out, 'w'), separators=(',', ':'))
print('written', out, os.path.getsize(out) // 1024, 'KB')
