"""Casablanca tramway for the game (src/tram.js), from OpenStreetMap: the
tracks (railway=tram), the four lines T1-T4 in both directions (route=tram
relations: their tracks in order and their stops) and a platform at every
stop.

    python3 tools/build_tram.py tools/osm/tram_casablanca.json tools/osm/roads_parts assets/casablanca_tiles assets/tram.json

The city model is off OpenStreetMap (geo.to_game) by up to ~80 m at the
edges of the city: an affine transform (0.76 degree turn, scale 1.0015 --
the UTM grid's convergence) to within ~2 m. It is measured once: every
450 m along the tracks, the OSM main roads (tools/osm/roads_parts/*.json,
Overpass "out geom") are matched against the road surfaces of the city tiles
(correlation of the two rasters, +-80 m), then fitted with RANSAC; the
result is kept in tools/osm_to_city.json.

Every point gets the height of the city's ground under it (roads,
squares; buildings left out), smoothed along the tracks.

Output (game coordinates, centimeters for the polylines):
  { tracks: [[x0, y0, z0, x1, y1, z1, ...]],
    routes: [{ ref, name, colour, from, to, path: [x, y, z, ...], stops: [{ name, s }] }],
    platforms: [{ name, lines, x, y, z, yaw, side }] }   yaw: track direction
    (atan2(dx, dz)); side: +1 / -1, the platform on the left / right of it.
"""
import sys, os, json, glob, struct, math
import numpy as np
import cv2

sys.path.insert(0, os.path.dirname(__file__))
from geo import to_game

tram_path, roads_dir, tiles_dir, out = sys.argv[1:5]
CELL = 1.0          # m per pixel for the matching
WIN = 320.0         # m: half size of the matching window
SEARCH = 80.0       # m: largest offset searched
SAMPLE = 450.0      # m between offset samples along the tracks
AFFINE_FILE = os.path.join(os.path.dirname(__file__), 'osm_to_city.json')
COLOURS = {'T1': '#F38230', 'T2': '#FFDB2F', 'T3': '#9B59B6', 'T4': '#2EAD5B'}
ROAD_WIDTH = {'motorway': 22, 'trunk': 20, 'primary': 16, 'secondary': 13, 'tertiary': 10}

data = json.load(open(tram_path))['elements']
# Elements come twice (with their tags, then bare from the recursion): keep the tags
nodes, ways = {}, {}
for e in data:
    d = nodes if e['type'] == 'node' else ways if e['type'] == 'way' else None
    if d is not None and (e['id'] not in d or 'tags' in e): d[e['id']] = {**d.get(e['id'], {}), **e}
rels = [e for e in data if e['type'] == 'relation' and e.get('tags', {}).get('route') == 'tram']
game = {i: to_game(n['lat'], n['lon']) for i, n in nodes.items()}

tram_ways = [w for w in ways.values() if w.get('tags', {}).get('railway') == 'tram' and w['tags'].get('service') != 'yard']
print('tracks', len(tram_ways), 'routes', len(rels))

# --- Offsets between OpenStreetMap and the city ------------------------------------
roads = []
for f in sorted(glob.glob(os.path.join(roads_dir, '*.json'))):
    for e in json.load(open(f))['elements']:
        hw = e.get('tags', {}).get('highway', '')
        width = ROAD_WIDTH.get(hw.replace('_link', ''), 10) * (0.6 if hw.endswith('_link') else 1)
        roads.append((np.array([to_game(p['lat'], p['lon']) for p in e['geometry']]), width))
road_boxes = np.array([[r[:, 0].min(), r[:, 0].max(), r[:, 1].min(), r[:, 1].max()] for r, _ in roads])
print('osm roads', len(roads))

index = json.load(open(os.path.join(tiles_dir, 'tiles.json')))['tiles']
_tile_roads = {}


def read_glb_roads(path):
    """Triangles (x, z) of the road surfaces of a city tile."""
    d = open(path, 'rb').read()
    n, = struct.unpack('<I', d[12:16])
    j = json.loads(d[20:20 + n])
    binary = d[20 + n + 8:]

    def accessor(i):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
        comps = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = bv.get('byteStride', 0) or np.dtype(dt).itemsize * comps
        raw = np.frombuffer(binary, np.uint8, a['count'] * stride, off).reshape(a['count'], stride)
        return raw[:, :np.dtype(dt).itemsize * comps].copy().view(dt).reshape(a['count'], comps)

    tris = []
    for node in j['nodes']:
        if 'mesh' not in node or 'roads' not in node.get('name', '') or 'service' in node.get('name', ''): continue
        for prim in j['meshes'][node['mesh']]['primitives']:
            pos = accessor(prim['attributes']['POSITION'])
            if 'translation' in node: pos = pos + np.array(node['translation'], np.float32)
            idx = accessor(prim['indices']).ravel() if 'indices' in prim else np.arange(len(pos))
            tris.append(pos[idx.reshape(-1, 3)][:, :, [0, 2]])
    return np.concatenate(tris) if tris else np.zeros((0, 3, 2), np.float32)


def tile_roads(t):
    if t['file'] not in _tile_roads: _tile_roads[t['file']] = read_glb_roads(os.path.join(tiles_dir, t['file']))
    return _tile_roads[t['file']]


def raster_city(cx, cz):
    n = int(2 * WIN / CELL)
    img = np.zeros((n, n), np.uint8)
    x0, z0 = cx - WIN, cz - WIN
    for t in index:
        if t['maxX'] < x0 or t['minX'] > cx + WIN or t['maxZ'] < z0 or t['minZ'] > cz + WIN: continue
        tris = tile_roads(t)
        if not len(tris): continue
        keep = (tris[:, :, 0].max(1) > x0) & (tris[:, :, 0].min(1) < cx + WIN) & (tris[:, :, 1].max(1) > z0) & (tris[:, :, 1].min(1) < cz + WIN)
        pix = np.round((tris[keep] - [x0, z0]) / CELL * 4).astype(np.int32)
        for tri in pix: cv2.fillConvexPoly(img, tri, 1, shift=2)
    return img


def raster_osm(cx, cz):
    n = int(2 * WIN / CELL)
    img = np.zeros((n, n), np.uint8)
    x0, z0 = cx - WIN, cz - WIN
    sel = np.where((road_boxes[:, 1] > x0) & (road_boxes[:, 0] < cx + WIN) & (road_boxes[:, 3] > z0) & (road_boxes[:, 2] < cz + WIN))[0]
    for i in sel:
        pts, width = roads[i]
        p = np.round((pts - [x0, z0]) / CELL * 4).astype(np.int32)
        cv2.polylines(img, [p], False, 1, max(1, int(width / CELL)), shift=2)
    return img


def match(cx, cz):
    """Offset (dx, dz) moving OSM onto the city here, and the match quality."""
    city = raster_city(cx, cz).astype(np.float32)
    osm = raster_osm(cx, cz).astype(np.float32)
    if osm.sum() < 2000 or city.sum() < 2000: return None
    m = int(SEARCH / CELL)
    tpl = osm[m:-m, m:-m]
    if tpl.sum() < 1000: return None
    r = cv2.matchTemplate(city, tpl, cv2.TM_CCOEFF_NORMED)
    _, peak, _, (px, pz) = cv2.minMaxLoc(r)
    # sharpness: the peak against the best offset farther than 6 m from it
    far = r.copy()
    k = int(6 / CELL)
    far[max(0, pz - k):pz + k + 1, max(0, px - k):px + k + 1] = -1
    second = far.max()
    return (px - m) * CELL, (pz - m) * CELL, float(peak), float(peak - second)


def resample(pts, step):
    pts = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    if s[-1] == 0: return pts[:1]
    t = np.arange(0, s[-1] + 1e-6, step)
    return np.stack([np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1])], 1)


if os.path.exists(AFFINE_FILE):
    A = np.array(json.load(open(AFFINE_FILE))['affine'])
else:
    samples = []
    for w in tram_ways:
        for p in resample([game[n] for n in w['nodes']], SAMPLE / 3):
            if all(math.hypot(p[0] - q[0], p[1] - q[1]) > SAMPLE for q in samples): samples.append(tuple(p))
    found = []
    for k, (x, z) in enumerate(samples):
        r = match(x, z)
        if r and r[2] > 0.4 and r[3] > 0.03 and max(abs(r[0]), abs(r[1])) < SEARCH - 1: found.append((x, z, r[0], r[1]))
        if k % 20 == 0: print(f'  {k}/{len(samples)}', flush=True)
    found = np.array(found, np.float32)
    A, inliers = cv2.estimateAffine2D(np.ascontiguousarray(found[:, :2]), np.ascontiguousarray(found[:, :2] + found[:, 2:]), ransacReprojThreshold=8, maxIters=5000)
    res = np.linalg.norm(found[:, :2] @ A[:, :2].T + A[:, 2] - found[:, :2] - found[:, 2:], axis=1)[inliers.ravel() > 0]
    print('matched', len(found), 'of', len(samples), 'inliers', int(inliers.sum()), 'residual median', round(float(np.median(res)), 2), 'm')
    json.dump({'_doc': 'OpenStreetMap (tools/geo.py to_game) -> city model: [x, z] -> A[:, :2] @ [x, z] + A[:, 2] (tools/build_tram.py)',
               'affine': A.round(8).tolist()}, open(AFFINE_FILE, 'w'), indent=1)


def to_city(x, z):
    return float(A[0, 0] * x + A[0, 1] * z + A[0, 2]), float(A[1, 0] * x + A[1, 1] * z + A[1, 2])


fixed = {i: to_city(x, z) for i, (x, z) in game.items()}


def arc(path):
    p = np.array(path)
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])


# --- Ground heights -----------------------------------------------------------------------
HCELL = 0.5


def read_glb_ground(path):
    """Triangles (x, y, z) of a city tile, buildings left out."""
    d = open(path, 'rb').read()
    n, = struct.unpack('<I', d[12:16])
    j = json.loads(d[20:20 + n])
    binary = d[20 + n + 8:]

    def accessor(i):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
        comps = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = bv.get('byteStride', 0) or np.dtype(dt).itemsize * comps
        raw = np.frombuffer(binary, np.uint8, a['count'] * stride, off).reshape(a['count'], stride)
        return raw[:, :np.dtype(dt).itemsize * comps].copy().view(dt).reshape(a['count'], comps)

    tris = []
    for node in j['nodes']:
        name = node.get('name', '')
        if 'mesh' not in node or 'building' in name or 'markings' in name: continue
        for prim in j['meshes'][node['mesh']]['primitives']:
            if prim.get('mode', 4) != 4: continue
            pos = accessor(prim['attributes']['POSITION'])
            if 'translation' in node: pos = pos + np.array(node['translation'], np.float32)
            idx = accessor(prim['indices']).ravel() if 'indices' in prim else np.arange(len(pos))
            tris.append(pos[idx.reshape(-1, 3)])
    return np.concatenate(tris) if tris else np.zeros((0, 3, 3), np.float32)


def heights(points):
    """Ground height under each (x, z) point (0 off the tiles)."""
    pts = np.asarray(points, float).reshape(-1, 2)
    out = np.zeros(len(pts))
    for t in index:
        inside = (pts[:, 0] >= t['minX']) & (pts[:, 0] < t['maxX']) & (pts[:, 1] >= t['minZ']) & (pts[:, 1] < t['maxZ'])
        if not inside.any(): continue
        tris = read_glb_ground(os.path.join(tiles_dir, t['file']))
        n = int((t['maxX'] - t['minX']) / HCELL)
        h = np.full((n, n), -1e9, np.float32)
        tris = tris[np.argsort(tris[:, :, 1].max(1))]
        pix = np.round((tris[:, :, [0, 2]] - [t['minX'], t['minZ']]) / HCELL * 4).astype(np.int32)
        for tri, y in zip(pix, tris[:, :, 1].max(1)): cv2.fillConvexPoly(h, tri, float(y), shift=2)
        h = cv2.erode(h, np.ones((3, 3), np.uint8))   # curbs' edges don't count
        i = np.clip(((pts[inside, 1] - t['minZ']) / HCELL).astype(int), 0, n - 1)
        j = np.clip(((pts[inside, 0] - t['minX']) / HCELL).astype(int), 0, n - 1)
        v = h[i, j]
        out[inside] = np.where(v < -1e8, 0, v)
    return out


def with_heights(lines):
    """Polylines (x, z) -> (x, y, z), their heights smoothed over ~20 m
    (all the points looked up at once: each tile read once)."""
    lines = [np.asarray(l, float) for l in lines]
    fines = [resample(p, 2.0) for p in lines]
    allh = heights(np.concatenate(fines))
    res, k0 = [], 0
    for p, fine in zip(lines, fines):
        hf = allh[k0:k0 + len(fine)]
        k0 += len(fine)
        k = min(len(hf), 11)
        hs = np.convolve(np.pad(hf, k // 2, mode='edge'), np.ones(k) / k, mode='valid')[:len(hf)]
        y = np.interp(arc(p), arc(fine), hs) if len(fine) > 1 else np.full(len(p), hs[0])
        res.append([(x, yy, z) for (x, z), yy in zip(p, y)])
    return res


def cm(points):
    return [int(round(v * 100)) for p in points for v in p]


# --- Tracks ------------------------------------------------------------------------------
tracks = [cm(l) for l in with_heights([[fixed[n] for n in w['nodes']] for w in tram_ways])]
print('track heights done', flush=True)


# --- Routes ------------------------------------------------------------------------------
def chain(way_ids):
    """The route's tracks end to end, each way turned to follow the previous."""
    segs = [np.array([fixed[n] for n in ways[w]['nodes']]) for w in way_ids]
    path = segs[0]
    for k, pts in enumerate(segs[1:]):
        if k == 0:  # the first way the right way round: its end toward the second
            if min(np.linalg.norm(path[0] - pts[0]), np.linalg.norm(path[0] - pts[-1])) < min(np.linalg.norm(path[-1] - pts[0]), np.linalg.norm(path[-1] - pts[-1])):
                path = path[::-1]
        if np.linalg.norm(pts[-1] - path[-1]) < np.linalg.norm(pts[0] - path[-1]): pts = pts[::-1]
        if np.linalg.norm(pts[0] - path[-1]) < 0.01: pts = pts[1:]
        path = np.concatenate([path, pts])
    return [tuple(p) for p in path]


def project(path, s_cum, q):
    p = np.array(path)
    a, b = p[:-1], p[1:]
    d = b - a
    t = np.clip(((q - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
    proj = a + d * t[:, None]
    dist = np.linalg.norm(proj - q, axis=1)
    i = int(np.argmin(dist))
    return s_cum[i] + t[i] * np.linalg.norm(d[i]), dist[i]


routes = []
stop_lines = {}
for r in rels:
    t = r['tags']
    wids = [m['ref'] for m in r['members'] if m['type'] == 'way' and m['role'] in ('', 'forward', 'backward') and m['ref'] in ways
            and ways[m['ref']].get('tags', {}).get('railway') == 'tram']
    path = chain(wids)
    s_cum = arc(path)
    stops = []
    for m in r['members']:
        if m['type'] != 'node' or not m['role'].startswith('stop') or m['ref'] not in nodes: continue
        n = nodes[m['ref']]
        s, dist = project(path, s_cum, np.array(fixed[m['ref']]))
        name = n.get('tags', {}).get('name', '?')
        if dist > 30: print('  stop off the route', t.get('ref'), name, round(dist))
        stops.append({'name': name, 's': round(float(s), 1)})
        stop_lines.setdefault(m['ref'], set()).add(t.get('ref'))
    # the stops in the order of travel (some relations list them unordered)
    stops.sort(key=lambda st: st['s'])
    gaps = np.linalg.norm(np.diff(np.array(path), axis=0), axis=1)
    print(f"{t.get('ref')} {t.get('from')} -> {t.get('to')}: {s_cum[-1] / 1000:.1f} km, {len(stops)} stops, largest step {gaps.max():.0f} m")
    routes.append({'ref': t.get('ref'), 'name': t.get('name'), 'colour': t.get('colour', COLOURS.get(t.get('ref'), '#d33')),
                   'from': t.get('from'), 'to': t.get('to'), 'path': path, 'stops': stops})

for r, line in zip(routes, with_heights([r['path'] for r in routes])): r['path'] = cm(line)

# --- Platforms -----------------------------------------------------------------------------
track_pts = [np.array([fixed[n] for n in w['nodes']]) for w in tram_ways]
stop_nodes = [i for i, n in nodes.items() if n.get('tags', {}).get('railway') == 'tram_stop' or i in stop_lines]
platforms = []
centers = []
PLATFORM_OFFSET = 3.2   # m from the track's axis to the platform's (src/tram.js)
for i in stop_nodes:
    q = np.array(fixed[i])
    # its own track (the closest) and its direction there
    best = None
    for k, pts in enumerate(track_pts):
        s_cum = arc(pts)
        if len(pts) < 2: continue
        s, dist = project(pts, s_cum, q)
        if best is None or dist < best[0]: best = (dist, k, s)
    dist, k, s = best
    if dist > 15: continue
    pts = track_pts[k]
    s_cum = arc(pts)
    j = min(max(np.searchsorted(s_cum, s) - 1, 0), len(pts) - 2)
    d = pts[j + 1] - pts[j]
    d = d / np.linalg.norm(d)
    left = np.array([d[1], -d[0]])   # left of the direction of travel (x east, z south)
    # the platform on the side away from the other track
    # the closest point of the other tracks (on their segments, not their nodes)
    near = min(((project(p, arc(p), q), p) for kk, p in enumerate(track_pts) if kk != k and len(p) > 1), key=lambda r: r[0][1])
    (s_o, dist_o), p_o = near
    if dist_o < 12:
        c = arc(p_o)
        jo = min(max(np.searchsorted(c, s_o) - 1, 0), len(p_o) - 2)
        o = p_o[jo] + (p_o[jo + 1] - p_o[jo]) * ((s_o - c[jo]) / max(c[jo + 1] - c[jo], 1e-9))
        side = -1 if np.dot(o - q, left) > 0 else 1
    else:
        side = -1  # single track: platform on the right
    name = nodes[i].get('tags', {}).get('name', '')
    lines = sorted(stop_lines.get(i, []))
    # same station, same side already (stop_position and tram_stop both mapped)
    center = q + left * side * PLATFORM_OFFSET
    if any(math.hypot(c[0] - center[0], c[1] - center[1]) < 4 for c in centers):
        continue
    centers.append(center)
    platforms.append({'name': name, 'lines': lines, 'x': round(float(q[0]), 2), 'z': round(float(q[1]), 2),
                      'yaw': round(math.atan2(d[0], d[1]), 4), 'side': side})
# the lines of the platforms that only have the tram_stop node: from the routes' stops nearby
for p in platforms:
    if not p['lines']:
        p['lines'] = sorted({r['ref'] for r in routes for st in r['stops'] if st['name'] == p['name']})
# no line stops there (end of the tracks, station not open): no platform
platforms = [p for p in platforms if p['lines']]
# one platform per station and direction (stop_position and tram_stop a few m apart)
kept = []
for p in platforms:
    if any(k['name'] == p['name'] and math.hypot(k['x'] - p['x'], k['z'] - p['z']) < 30 and math.cos(k['yaw'] - p['yaw']) > 0.9 for k in kept): continue
    kept.append(p)
platforms = kept
for p, y in zip(platforms, heights([(p['x'], p['z']) for p in platforms])): p['y'] = round(float(y), 2)
print('platforms', len(platforms))

json.dump({'tracks': tracks, 'routes': routes, 'platforms': platforms}, open(out, 'w'), separators=(',', ':'), ensure_ascii=False)
print('written', out, os.path.getsize(out) // 1024, 'KB')
