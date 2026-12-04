"""Replaces the map buildings of a zone by rows of detailed building models.

Usage: python3 tools/place_buildings.py <tiles_dir> <buildings_dir> <out.json> <minX> <maxX> <minZ> <maxZ>
  e.g. python3 tools/place_buildings.py assets/casablanca_tiles assets/buildings \\
         assets/buildings/zone_medina.json -1112 -548 172 444
   or: python3 tools/place_buildings.py <tiles_dir> <buildings_dir> <out.json> <zones.json>
  zones.json: { "zones": [polygon...], "exclude": [polygon or rectangle...],
                "models": { name: { height, front, sides, weight?, minDepth? } } }
  (polygon = [[x, z], ...], rectangle = [minX, maxX, minZ, maxZ]). weight: how
  often the model is picked; minDepth: share of its depth the plot must
  have (towers: no thin slices of them).
  Optional: "lower": height (m) — the map buildings of the zones are not
  removed but cut at that height (lower than every model), and the models
  stand "frontOffset" m (default 0.4) in front of their walls; the lowered
  blocks fill in behind and between the models.

Every wall of a map building in the zone that faces open space (street,
square, courtyard) gets a row of models, picked at random, front on the wall
line. Models are scaled uniformly (facades keep their exact proportions,
the rows are fitted to the wall length within +-20 %); only their depth can
be shortened to fit a shallow plot. At convex corners the longer wall keeps
the corner and, when possible, ends with a model detailed on that side.

Writes { zone: [minX, maxX, minZ, maxZ], instances: [[model, x, z, yaw, s, k]] }
in game coordinates: instance matrix = T(x, 0, z) R(yaw) S(s, s, s*k) R(frontYaw).
"""
import sys, os, json, math, random, struct
import numpy as np
import cv2

tiles_dir, bdir, out = sys.argv[1:4]
rnd = random.Random(7)

# Real size and orientation of each model (meters). front: side of the model
# that is its main facade; sides: other sides with details (for corners).
MODELS = {
    'stylized_building':        {'height': 17.0, 'front': '+z', 'sides': ['-x']},
    'auto_repair_facade':       {'height': 17.0, 'front': '+z', 'sides': []},
    'moroccan_urban_apartment': {'height': 17.0, 'front': '+z', 'sides': ['-x']},
    'moroccan_storefronts':     {'height': 6.5,  'front': '+z', 'sides': []},
    'moroccan_urban_block':     {'height': 13.0, 'front': '+z', 'sides': ['-x']},
    'moroccan_mixed_facade':    {'height': 12.0, 'front': '+z', 'sides': ['-x']},
    'stylized_house':           {'height': 11.0, 'front': '-x', 'sides': []},
    'stylized_house(1)':        {'height': 13.0, 'front': '+z', 'sides': ['+x']},
}


def inside(poly, x, z):
    """Point in a polygon [[x, z], ...] or a rectangle [minX, maxX, minZ, maxZ]."""
    if not isinstance(poly[0], (list, tuple)):
        return poly[0] <= x <= poly[1] and poly[2] <= z <= poly[3]
    res = False
    j = len(poly) - 1
    for i in range(len(poly)):
        (xi, zi), (xj, zj) = poly[i], poly[j]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi: res = not res
        j = i
    return res


if sys.argv[4].endswith('.json'):
    config = json.load(open(sys.argv[4]))
    # "boulevard": more zones, written by tools/build_boulevard_zones.py
    ZONES, EXCLUDE = config['zones'] + config.get('boulevard', []), config.get('exclude', [])
    LOWER = config.get('lower')
    FRONT_OFFSET = config.get('frontOffset', 0.4) if LOWER else 0.0
    MODELS = config['models']
    pts = [p for poly in ZONES for p in poly]
    zone = [min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)]
else:
    zone = [float(v) for v in sys.argv[4:8]]  # minX maxX minZ maxZ
    ZONES, EXCLUDE = [zone], []
    LOWER, FRONT_OFFSET = None, 0.0
FRONT_YAW = {'+z': 0.0, '-x': math.pi / 2, '+x': -math.pi / 2, '-z': math.pi}
manifest = json.load(open(os.path.join(bdir, 'buildings.json')))
for name, m in MODELS.items():
    sx, sy, sz = manifest[name]['size']
    k = m['height'] / sy
    turned = m['front'] in ('-x', '+x')
    m['w'] = (sz if turned else sx) * k   # along the facade
    m['d'] = (sx if turned else sz) * k   # depth
    m['scale'] = k
    m['frontYaw'] = FRONT_YAW[m['front']]
    print(f"{name:26s} {m['w']:5.1f} m wide, {m['d']:5.1f} deep, {m['height']:4.1f} high")
NAMES = list(MODELS)
WEIGHTED = any('weight' in m for m in MODELS.values())
TOP = max(m.get('weight', 1) for m in MODELS.values())
# Rare models cost a little in the choice of a row, so they stay rare
RARITY = {n: 0.03 * (TOP / m.get('weight', 1) - 1) for n, m in MODELS.items()}

MIN_WALL = 3.5      # m: shorter walls are left as they are
FIT = (0.8, 1.2)    # allowed uniform scale range when fitting a row
CELL = 0.5          # m, footprint raster
MARGIN = 60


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
            pos = accessor(prim['attributes']['POSITION']).astype(np.float64)
            idx = accessor(prim['indices']).ravel() if 'indices' in prim else np.arange(len(pos))
            yield node.get('name', '') + ' ' + mesh.get('name', ''), pos[idx.reshape(-1, 3)]


def piece_in_zone(tris):
    """Per triangle: does its building (connected piece, vertices welded by
    position) have its bounding-box center in the zone? Same rule as the
    game's city loader (replaceZones)."""
    v = np.round(tris.reshape(-1, 3), 5)
    _, ids = np.unique(v, axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    label = np.arange(ids.max() + 1)
    while True:  # min-label propagation over triangles
        m = label[ids].min(1)
        new = label.copy()
        np.minimum.at(new, ids.ravel(), np.repeat(m, 3))
        new = new[new]
        if np.array_equal(new, label): break
        label = new
    tri_piece = label[ids[:, 0]]
    out = np.zeros(len(tris), bool)
    for piece in np.unique(tri_piece):
        sel = tri_piece == piece
        pts = tris[sel].reshape(-1, 3)
        cx = (pts[:, 0].min() + pts[:, 0].max()) / 2
        cz = (pts[:, 2].min() + pts[:, 2].max()) / 2
        out[sel] = in_zone((cx, cz))
    return out


def in_zone(p):
    return any(inside(z, *p) for z in ZONES) and not any(inside(z, *p) for z in EXCLUDE)


# --- Map geometry around the zone ------------------------------------------------
index = json.load(open(os.path.join(tiles_dir, 'tiles.json')))['tiles']
gx0, gz0 = zone[0] - MARGIN, zone[2] - MARGIN
W = int((zone[1] - zone[0] + 2 * MARGIN) / CELL); H = int((zone[3] - zone[2] + 2 * MARGIN) / CELL)
building = np.zeros((H, W), np.uint8)
road = np.zeros((H, W), np.uint8)
walls = []
for t in index:
    if t['maxX'] < gx0 or t['minX'] > zone[1] + MARGIN or t['maxZ'] < gz0 or t['minZ'] > zone[3] + MARGIN: continue
    for name, tris in read_glb(os.path.join(tiles_dir, t['file'])):
        if 'roads_' in name:
            for tri in tris:
                pts = np.round(((tri[:, [0, 2]] - [gx0, gz0]) / CELL) * 4).astype(np.int32)
                cv2.fillConvexPoly(road, pts, 1, shift=2)
            continue
        if 'buildings' not in name: continue
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        ln = np.linalg.norm(n, axis=1) + 1e-12
        ny = n[:, 1] / ln
        # Footprints: roofs seen from above
        for tri in tris[(ny > 0.9) & (tris[:, :, 1].min(1) > 2)]:
            pts = np.round(((tri[:, [0, 2]] - [gx0, gz0]) / CELL) * 4).astype(np.int32)
            cv2.fillConvexPoly(building, pts, 1, shift=2)
        # Wall bottoms of the buildings being replaced: vertical triangles
        # with two vertices on the base
        sel = (np.abs(ny) < 0.2) & piece_in_zone(tris)
        for tri, nn, l in zip(tris[sel], n[sel], ln[sel]):
            low = tri[tri[:, 1] < tri[:, 1].min() + 0.05]
            if len(low) != 2 or tri[:, 1].min() > 0: continue
            a, b = low[0, [0, 2]], low[1, [0, 2]]
            walls.append((a, b, np.array([nn[0], nn[2]]) / math.hypot(nn[0], nn[2])))
print('walls', len(walls), 'footprint cells', int(building.sum()))


def occupied(p):
    i, j = int((p[1] - gz0) / CELL), int((p[0] - gx0) / CELL)
    return 0 <= i < H and 0 <= j < W and building[i, j] > 0




# --- Wall segments facing open space ----------------------------------------------
segments = []
for a, b, n in walls:
    mid = (a + b) / 2
    if np.linalg.norm(b - a) < 0.5: continue
    # Outward normal: open space on that side, the building on the other
    if occupied(mid + n * 1.0) and not occupied(mid - n * 1.0): n = -n
    if not occupied(mid - n * 1.0): continue
    segments.append([a, b, n])

# Merge collinear neighbors (same normal, shared end)
def key(p): return (round(p[0] * 2), round(p[1] * 2))
merged = True
while merged:
    merged = False
    ends = {}
    for i, s in enumerate(segments):
        if s is None: continue
        for e in (0, 1): ends.setdefault(key(s[e]), []).append((i, e))
    for i, s in enumerate(segments):
        if s is None: continue
        for e in (0, 1):
            for j, f in ends.get(key(s[e]), []):
                if j == i or segments[j] is None or segments[i] is None: continue
                t = segments[j]
                if np.dot(s[2], t[2]) < 0.995: continue
                # s end e touches t end f: new segment from the far ends
                p, q = s[1 - e], t[1 - f]
                segments[i] = [p, q, s[2]]
                segments[j] = None
                merged = True
                break
segments = [s for s in segments if s is not None]

def faces_open(s):
    a, b, n = s
    for u in (0.25, 0.5, 0.75):
        p = a + (b - a) * u
        if occupied(p + n * 2.5) or occupied(p + n * 6): return False
    return True

segments = [s for s in segments if np.linalg.norm(s[1] - s[0]) >= MIN_WALL and faces_open(s)]
print('facade walls', len(segments), 'total length', round(sum(np.linalg.norm(s[1] - s[0]) for s in segments)), 'm')


def depth_inside(a, b, n, shared=False):
    """Free depth behind the wall, inside the footprint (m). shared: when the
    other side of the plot also opens on a street (it gets its own row),
    only half of it."""
    best = 40.0
    for u in (0.15, 0.5, 0.85):
        p = a + (b - a) * u
        d = 0.0
        while d < 40 and occupied(p - n * (d + CELL)): d += CELL
        if shared and d < 40 and not occupied(p - n * (d + 3)) and not occupied(p - n * (d + 6)):
            d /= 2
        best = min(best, d)
    return best


# --- Corners ------------------------------------------------------------------------------
# For each segment end: trim (start, end) in meters, and wanted detailed side
for s in segments: s += [0.0, 0.0, None, None]   # trimA, trimB, sideA, sideB
ends = {}
for i, s in enumerate(segments):
    for e in (0, 1): ends.setdefault(key(s[e]), []).append((i, e))
for group in ends.values():
    if len(group) != 2: continue
    (i, e), (j, f) = group
    si, sj = segments[i], segments[j]
    # Convex corner: the other wall's outward normal points away from this wall's interior
    inward_i = si[1 - e] - si[e]
    if np.dot(sj[2], inward_i) > 0: continue  # concave (courtyard corner): nothing to do
    li, lj = np.linalg.norm(si[1] - si[0]), np.linalg.norm(sj[1] - sj[0])
    (p, pe), (q, qe) = ((i, e), (j, f)) if li >= lj else ((j, f), (i, e))
    primary, other = segments[p], segments[q]
    depth = min(12.0, depth_inside(primary[0], primary[1], primary[2]))
    other[3 + qe] = depth             # trim the other wall by the primary's depth
    primary[5 + pe] = 'corner'


# --- Rows of models ------------------------------------------------------------------------
def detailed(name, side):
    return side in MODELS[name]['sides']


instances = []
for a, b, n, trimA, trimB, cornerA, cornerB in segments:
    t = (b - a) / np.linalg.norm(b - a)
    a2, b2 = a + t * trimA, b - t * trimB
    L = np.dot(b2 - a2, t)
    if L < MIN_WALL: continue
    D = depth_inside(a, b, n, shared=True)
    yaw = math.atan2(n[0], n[1])
    # local +x of a model facing n: (n.z, -n.x); which wall end it points to
    xdir = np.array([n[1], -n[0]])
    plus_x_at_b = np.dot(xdir, t) > 0
    # Models deep enough for the plot (towers are not cut into thin slices)
    fits = [m for m in NAMES if D <= 0 or MODELS[m]['d'] * MODELS[m].get('minDepth', 0) <= D]
    # Random rows of models; keep the one that needs the least resizing
    def random_row():
        row, total = [], 0.0
        while total < L:
            choices = [m for m in fits if not row or m != row[-1]] or fits
            if WEIGHTED: name = rnd.choices(choices, [MODELS[m].get('weight', 1) for m in choices])[0]
            else: name = rnd.choice(choices)
            sc = rnd.uniform(0.95, 1.05)
            row.append([name, sc]); total += MODELS[name]['w'] * sc
            if abs(L / total - 1) < 0.08: break
        # One model too many?
        if len(row) > 1 and abs(L / (total - MODELS[row[-1][0]]['w'] * row[-1][1]) - 1) < abs(L / total - 1):
            total -= MODELS[row[-1][0]]['w'] * row[-1][1]; row.pop()
        return row, total
    candidates = [random_row() for _ in range(40)]
    # Single models: any model that fits the wall, best fit first
    candidates += [([[m, 1.0]], MODELS[m]['w']) for m in fits]
    # Best fit, with a small penalty for the narrow house (it would repeat a
    # lot) and for rare models
    row, total = min(candidates, key=lambda c: abs(math.log(L / c[1])) + 0.04 * sum(m == 'stylized_house' for m, _ in c[0])
                     + sum(RARITY[m] for m, _ in c[0]))
    f = L / total
    if f < 0.55: continue  # nothing fits (very short wall between big ones)
    f = min(FIT[1], f)
    # Corner ends: prefer a model detailed on that side
    for end, flag in ((0, cornerA), (len(row) - 1, cornerB)):
        if flag is None: continue
        at_b = end == len(row) - 1
        side = '+x' if (plus_x_at_b == at_b) else '-x'
        good = [m for m in fits if detailed(m, side)]
        if good and not detailed(row[end][0], side):
            old = MODELS[row[end][0]]['w'] * row[end][1]
            row[end][0] = rnd.choice(good)
            row[end][1] = old / MODELS[row[end][0]]['w']
    widths = [MODELS[m]['w'] * s * f for m, s in row]
    start = (L - sum(widths)) / 2
    pos = start
    for (name, s), w in zip(row, widths):
        m = MODELS[name]
        scale = m['scale'] * s * f
        depth = m['d'] * s * f
        k = 1.0 if depth <= D or D <= 0 else max(0.25, max(D, 2.5) / depth)
        center = a2 + t * (pos + w / 2) - n * (depth * k / 2 - FRONT_OFFSET)
        instances.append([name, round(float(center[0]), 3), round(float(center[1]), 3),
                          round(yaw, 4), round(scale, 4), round(k, 3)])
        pos += w

def footprint_cells(inst, inset=1.0):
    name, x, z, yaw, s, k = inst
    m = MODELS[name]; f = s / m['scale']
    w, d = m['w'] * f - 2 * inset, m['d'] * f * k - 2 * inset
    if w <= 0 or d <= 0: return 0
    n = np.array([math.sin(yaw), math.cos(yaw)]); xd = np.array([n[1], -n[0]]); c = np.array([x, z])
    poly = [c + xd * w / 2 + n * d / 2, c - xd * w / 2 + n * d / 2, c - xd * w / 2 - n * d / 2, c + xd * w / 2 - n * d / 2]
    mask = np.zeros_like(road)
    cv2.fillConvexPoly(mask, np.round(((np.array(poly) - [gx0, gz0]) / CELL) * 4).astype(np.int32), 1, shift=2)
    return int((mask & road).sum())

# Models crossing a road: make them shallower (front stays on the wall),
# or drop them
fixed, dropped = 0, 0
for inst in list(instances):
    if footprint_cells(inst) == 0: continue
    name, x, z, yaw, s, k = inst
    m = MODELS[name]; f = s / m['scale']
    n = np.array([math.sin(yaw), math.cos(yaw)])
    front = np.array([x, z]) + n * (m['d'] * f * k / 2)
    for k2 in np.linspace(k * 0.85, 0.25, 8):
        c = front - n * (m['d'] * f * k2 / 2)
        trial = [name, round(float(c[0]), 3), round(float(c[1]), 3), yaw, s, round(float(k2), 3)]
        if footprint_cells(trial) == 0:
            inst[:] = trial; fixed += 1
            break
    else:
        instances.remove(inst); dropped += 1
print('crossing a road: fixed', fixed, 'dropped', dropped)
counts = {m: sum(1 for i in instances if i[0] == m) for m in NAMES}
print('instances', len(instances), counts)
removal = {'lower': {'zones': ZONES, 'height': LOWER}} if LOWER else {'replace': ZONES} if ZONES != [zone] else {}
json.dump({'zone': zone, **removal, 'models': {m: {'file': manifest[m]['file'], 'frontYaw': MODELS[m]['frontYaw'],
                                        'size': manifest[m]['size']} for m in NAMES},
           'instances': instances}, open(out, 'w'))

# Optional debug drawing: PLACE_DEBUG=out.png
if os.environ.get('PLACE_DEBUG'):
    K = 4  # px per cell
    img = np.full((H * K, W * K, 3), 235, np.uint8)
    img[np.kron(building, np.ones((K, K), np.uint8)) > 0] = (175, 175, 175)
    P = lambda x, z: (int((x - gx0) / CELL * K), int((z - gz0) / CELL * K))
    for name, x, z, yaw, s, k in instances:
        m = MODELS[name]
        w, d = m['w'] * s / m['scale'] * m['scale'] * 0 + m['w'] * (s / m['scale']) * m['scale'] / 1, None
        f = s / m['scale']
        w, d = m['w'] * f, m['d'] * f * k
        n = np.array([math.sin(yaw), math.cos(yaw)]); xd = np.array([n[1], -n[0]])
        c = np.array([x, z])
        corners = [c + xd * w / 2 + n * d / 2, c - xd * w / 2 + n * d / 2, c - xd * w / 2 - n * d / 2, c + xd * w / 2 - n * d / 2]
        col = tuple(int(v) for v in np.array(cv2.cvtColor(np.uint8([[[NAMES.index(name) * 22, 200, 230]]]), cv2.COLOR_HSV2BGR)[0, 0]))
        cv2.fillPoly(img, [np.array([P(*q) for q in corners])], col)
        cv2.polylines(img, [np.array([P(*q) for q in corners])], True, (40, 40, 40), 1)
        cv2.line(img, P(*corners[0]), P(*corners[1]), (0, 0, 255), 3)
    cv2.rectangle(img, P(zone[0], zone[2]), P(zone[1], zone[3]), (255, 0, 0), 2)
    cv2.imwrite(os.environ['PLACE_DEBUG'], img)
