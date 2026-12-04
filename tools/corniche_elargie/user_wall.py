"""The user's red lines (register_user.py -> mur_user.json, world points of every red pixel) -> wall polylines:
all screenshots in one world raster (0.25 m), closed a little, skeleton, its graph; the arrowheads' wings (branches
ending free, shorter than SPUR m) pruned; paths between junctions/ends simplified; points within SNAP m of the street
space's edge (plan_mur.py's contour, computed here again) moved onto it (the user's hand lines are rough), the others
(across a street the user closed) kept as drawn. Writes mur_plan_cut.json for build_mur.py.
    python3 tools/corniche_elargie/user_wall.py
"""
import json, os, sys
import numpy as np
from scipy import ndimage
from skimage.morphology import skeletonize
from skimage import measure
HERE = 'tools/corniche_elargie'
SPUR, SNAP, K = 5.5, 2.5, 4
U = json.load(open(f'{HERE}/mur_user.json'))
pts = np.concatenate([np.array(v['points']) for v in U.values() if v['points']])
X0, Z0 = pts.min(0) - 10; X1, Z1 = pts.max(0) + 10
W, H = int((X1 - X0) * K), int((Z1 - Z0) * K)
g = np.zeros((H, W), bool)
ij = ((pts - [X0, Z0]) * K).astype(int)
g[ij[:, 1], ij[:, 0]] = True
g = ndimage.binary_closing(ndimage.binary_dilation(g, iterations=2), iterations=3)
sk = skeletonize(g)
# graph of the skeleton
ys, xs = np.nonzero(sk); S = set(zip(ys.tolist(), xs.tolist()))
NB = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
nbr = lambda p: [(p[0] + a, p[1] + b) for a, b in NB if (p[0] + a, p[1] + b) in S]
def walk(a, b):
    path = [a, b]
    while True:
        nx = [q for q in nbr(path[-1]) if q != path[-2] and q not in path[-3:]]
        if len(nbr(path[-1])) != 2 or not nx: return path
        path.append(nx[0])
for it in range(4):                                       # prune free branches shorter than SPUR (arrowheads), a few rounds
    ends = [p for p in S if len(nbr(p)) == 1]
    removed = 0
    for e in ends:
        if e not in S: continue
        path = [e]
        while True:
            nx = [q for q in nbr(path[-1]) if q not in path]
            if len(nx) != 1 or len(nbr(path[-1])) > 2: break
            path.append(nx[0])
        if len(path) / K < SPUR and len(nbr(path[-1])) > 2:
            for q in path[:-1]: S.discard(q); removed += 1
    if not removed: break
# paths between nodes (ends or junctions)
nodes = {p for p in S if len(nbr(p)) != 2}
seen = set(); paths = []
for n0 in nodes:
    for q in nbr(n0):
        if (n0, q) in seen: continue
        path = [n0, q]
        while path[-1] not in nodes:
            nx = [r for r in nbr(path[-1]) if r != path[-2] and r not in path]
            if not nx: break
            path.append(nx[0])
        seen.add((n0, q)); seen.add((path[-1], path[-2]))
        if len(path) > 2: paths.append(path)
# isolated loops
print('paths', len(paths))
to_w = lambda path: np.array([[x / K + X0, y / K + Z0] for y, x in path])
# the street space's edge (as plan_mur.py), to snap onto
sys.argv = ['plan_mur']
os.environ.setdefault('START_U', '0')
import importlib.util
spec = importlib.util.spec_from_file_location('pm', f'{HERE}/plan_mur.py'); pm = importlib.util.module_from_spec(spec)
os.environ['PLAN_MUR_NO_WRITE'] = '1'; spec.loader.exec_module(pm)
edge = np.concatenate([np.c_[c[:, 1] / pm.K + pm.X0, c[:, 0] / pm.K + pm.Z0] for c in measure.find_contours(pm.street.astype(float), 0.5)])
from scipy.spatial import cKDTree
et = cKDTree(edge)
def simplify(P, tol=0.35):
    if len(P) < 3: return P
    a, b = P[0], P[-1]; ab = b - a; L = np.linalg.norm(ab)
    d = np.abs(np.cross(ab, P - a)) / L if L > 1e-6 else np.linalg.norm(P - a, axis=1)
    i = int(d.argmax())
    if d[i] > tol: return np.vstack([simplify(P[:i + 1], tol)[:-1], simplify(P[i:], tol)])
    return np.array([a, b])
lines = []
for path in paths:
    P = to_w(path)
    d, i = et.query(P)
    Q = np.where((d < SNAP)[:, None], edge[i], P)
    # (smooth the switch between snapped and drawn parts)
    Q = ndimage.uniform_filter1d(Q, 5, axis=0, mode='nearest')
    if np.linalg.norm(np.diff(Q, axis=0), axis=1).sum() < 1.0: continue
    lines.append(np.round(simplify(Q), 2).tolist())
json.dump({'_doc': "user_wall.py: the user's red lines (2026-11-03 screenshots 12-12..12-19), snapped onto the sidewalks' edge", 'lines': lines}, open(f'{HERE}/mur_plan_cut.json', 'w'))
print('wall lines', len(lines), 'length', round(sum(np.linalg.norm(np.diff(np.array(l), axis=0), axis=1).sum() for l in lines)), 'm')
