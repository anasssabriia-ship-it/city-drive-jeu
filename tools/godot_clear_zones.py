"""Zones cleared round the models the user placed in Godot (assets/godot/edits.json
'added'): what was there before goes (the user's word: the old villas under
and against them): the map's buildings and street trees, the villa quarter's
houses, its garden walls and its placed trees and palms
(src/main.js CITY.clearZones). Each model's footprint (its glb's bounds
placed by its matrix) grown by MARGIN m; the given extra polygons added.

    python3 tools/godot_clear_zones.py [name ...]

name: part of the added models' urls to clear round (default: the models6
ones). Writes assets/godot_clear.json ({ replace, noTrees, clear }).

Fences (FENCES: the user's concrete fence pieces): the enclosure they make (the
convex hull of the pieces' ends, grown by FENCE_MARGIN m so the villas whose
front stands on the fence's line go too) is cleared whole; the trees round it
(the hull grown by FENCE_TREES m) too ('clearTrees').
"""
import sys, json, struct
import numpy as np

MARGIN = 3.0
FENCES = 'old_concrete_fence'
FENCE_MARGIN = 2.5
FENCE_TREES = 8.0      # (the trees round the fences go too: the sidewalks' along them)
names = sys.argv[1:] or ['immeuble_classique', 'villa_haris', 'villa_blanche']
edits = json.load(open('assets/godot/edits.json'))


def bounds(path):
    """The glb's bounds (its node tree's transforms applied)."""
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])

    def local(nd):
        if 'matrix' in nd: return np.array(nd['matrix']).reshape(4, 4).T
        x, y, z, w = nd.get('rotation', [0, 0, 0, 1])
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        M = np.eye(4); M[:3, :3] = R * np.array(nd.get('scale', [1, 1, 1]))[None, :]; M[:3, 3] = nd.get('translation', [0, 0, 0])
        return M
    mn, mx = np.full(3, 1e9), np.full(3, -1e9)

    def walk(i, P):
        nonlocal mn, mx
        nd = j['nodes'][i]; M = P @ local(nd)
        if 'mesh' in nd:
            for p in j['meshes'][nd['mesh']]['primitives']:
                a = j['accessors'][p['attributes']['POSITION']]
                c = np.array([[x, y, z, 1] for x in (a['min'][0], a['max'][0]) for y in (a['min'][1], a['max'][1]) for z in (a['min'][2], a['max'][2])]) @ M.T
                mn = np.minimum(mn, c[:, :3].min(0)); mx = np.maximum(mx, c[:, :3].max(0))
        for k in nd.get('children', []): walk(k, M)
    for r in j['scenes'][j.get('scene', 0)]['nodes']: walk(r, np.eye(4))
    return mn, mx


polys = []
for a in edits['added']:
    if not any(n in a['url'] for n in names): continue
    mn, mx = bounds(a['url'])
    M = np.array(a['matrix']).reshape(4, 4).T
    pts = [M @ np.array([x, 0, z, 1]) for x, z in ((mn[0] - MARGIN, mn[2] - MARGIN), (mx[0] + MARGIN, mn[2] - MARGIN),
                                                   (mx[0] + MARGIN, mx[2] + MARGIN), (mn[0] - MARGIN, mx[2] + MARGIN))]
    polys.append([[round(float(p[0]), 2), round(float(p[2]), 2)] for p in pts])
    print('clear round', a['url'].split('/')[-1])


def hull(pts):
    """Convex hull (counter-clockwise in x, z), monotone chain."""
    pts = sorted(set(pts))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def grown(poly, d):
    """The convex polygon's edges moved out by d (its corners mitred)."""
    P = np.array(poly); n = len(P); out = []
    sign = 1 if sum(P[i, 0] * P[(i + 1) % n, 1] - P[(i + 1) % n, 0] * P[i, 1] for i in range(n)) > 0 else -1
    norm = lambda e: sign * np.array([e[1], -e[0]]) / np.linalg.norm(e)
    for i in range(n):
        n0 = norm(P[i] - P[i - 1]); n1 = norm(P[(i + 1) % n] - P[i])
        m = n0 + n1; m = m / np.linalg.norm(m)
        out.append(P[i] + m * d / max(0.3, float(m @ n0)))
    return [[round(float(x), 2), round(float(z), 2)] for x, z in out]


ends = []
for a in edits['added']:
    if FENCES not in a['url']: continue
    mn, mx = bounds(a['url'])
    M = np.array(a['matrix']).reshape(4, 4).T
    # (the piece's long side: its local z; its line at the middle of its thickness)
    xm = (mn[0] + mx[0]) / 2
    for z in (mn[2], mx[2]):
        p = M @ np.array([xm, 0, z, 1]); ends.append((round(float(p[0]), 2), round(float(p[2]), 2)))
if len(ends) >= 6:
    polys.append(grown(hull(ends), FENCE_MARGIN))
    print('clear the fences\' enclosure', polys[-1])
    trees = [grown(hull(ends), FENCE_TREES)]
else:
    trees = []
json.dump({'_doc': 'tools/godot_clear_zones.py: what goes round the models the user placed in Godot',
           'replace': polys, 'noTrees': True, 'clear': polys, 'clearTrees': trees}, open('assets/godot_clear.json', 'w'), indent=1)
