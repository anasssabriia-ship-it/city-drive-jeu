"""The corniche's one white wall on its land side (the user, 2026-11-03: red lines on top views 12-12 .. 12-19):
along the back edge of the sidewalks, turning into the side streets (as deep as DEPTH m from the corniche's middle
line), stopped where a building stands on its line (glued to it).
Read off the game tiles (0.25 m raster): street space = roads + sidewalks + the widened corniche's new road and
sidewalk (route_plan.json); the wall = the contour between street space and the lots, on the land side, within
DEPTH; map buildings (tiles) cut it (then main.js's landmarks are checked by tools/corniche_elargie/mur_check.mjs).
Output tools/corniche_elargie/mur_plan.json: polylines [[x, z], ...] in game coordinates.

    python3 tools/corniche_elargie/plan_mur.py
"""
import sys, os, json, math
import numpy as np
from skimage import measure
from scipy import ndimage
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import glb_reader

HERE = os.path.dirname(os.path.abspath(__file__))
DEPTH = float(os.environ.get('DEPTH', '50'))
START_U = int(os.environ.get('START_U', '96'))
RP = json.load(open(os.path.join(HERE, 'route_plan.json')))
p_ = np.array(RP['p']); n_ = np.array(RP['n']); c_ = np.array(RP['curb']); w_ = np.array(RP['sidewalk']); g_ = np.array(RP['gap'])
s_ = np.array(RP['sea_curb']); W = RP['widen']; I0, I1 = RP['start'], RP['end']
K = 4
lo_, hi_ = p_.min(0) - DEPTH - 20, p_.max(0) + DEPTH + 20
X0, Z0 = np.floor(lo_); X1, Z1 = np.ceil(hi_)
Wd, Hd = int((X1 - X0) * K), int((Z1 - Z0) * K)
street = np.zeros((Hd, Wd), bool); build = np.zeros((Hd, Wd), bool)


def fill(grid, tri):
    lo = np.clip(np.floor((tri.min(0) - [X0, Z0]) * K).astype(int), 0, [Wd - 1, Hd - 1])
    hi = np.clip(np.ceil((tri.max(0) - [X0, Z0]) * K).astype(int), 0, [Wd - 1, Hd - 1])
    ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
    px = np.dstack([xs + 0.5, ys + 0.5]) / K + [X0, Z0]
    a, b, c = tri
    d = lambda p, q, r: (p[..., 0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[..., 1] - r[1])
    e1, e2, e3 = d(px, a, b), d(px, b, c), d(px, c, a)
    ins = ~(((e1 < 0) | (e2 < 0) | (e3 < 0)) & ((e1 > 0) | (e2 > 0) | (e3 > 0)))
    grid[ys[ins], xs[ins]] = True


names = {f'tile_{tx}_{-tz - 1}' for tx in range(int(X0 // 1000), int(X1 // 1000) + 1) for tz in range(int(Z0 // 1000), int(Z1 // 1000) + 1)}
for t in sorted(names):
    path = f'assets/casablanca_tiles/{t}.glb'
    if not os.path.exists(path): continue
    for name, parts in glb_reader.read_meshes(path).items():
        g = street if ('roads' in name or name == 'sidewalks' or 'pedestrian' in name) else build if 'buildings' in name else None
        if g is None: continue
        for _, pos, idx in parts:
            T = pos[idx][:, :, [0, 2]]
            keep = (T[:, :, 0].max(1) >= X0) & (T[:, :, 0].min(1) <= X1) & (T[:, :, 1].max(1) >= Z0) & (T[:, :, 1].min(1) <= Z1)
            for tri in T[keep]: fill(g, tri)
    print('raster', t, flush=True)
# the widened corniche: its road and new sidewalk
for a in range(I0, I1 - 1):
    b = a + 1
    v1a = c_[a] + W + (0 if g_[a] else w_[a]); v1b = c_[b] + W + (0 if g_[b] else w_[b])
    q = np.array([p_[a] - n_[a] * s_[a], p_[b] - n_[b] * s_[b], p_[b] + n_[b] * v1b, p_[a] + n_[a] * v1a])
    fill(street, q[[0, 1, 2]]); fill(street, q[[0, 2, 3]])
street = ndimage.binary_closing(street, iterations=2)
street_big = street.copy()
# small holes in the street space (medians, islands): street too
lab, n = ndimage.label(~street)
sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
for i, sz in enumerate(sizes, 1):
    if sz / K / K < 400: street[lab == i] = True

# contours of the street space -> world, kept on the land side within DEPTH of the route, off the map's buildings
cs = measure.find_contours(street.astype(float), 0.5)
bdist = ndimage.distance_transform_edt(~build) / K
from scipy.spatial import cKDTree
tree = cKDTree(p_[I0:I1])
lines = []
for c in cs:
    P = np.c_[c[:, 1] / K + X0, c[:, 0] / K + Z0]
    d, i = tree.query(P); i = i + I0
    off = np.einsum('ij,ij->i', P - p_[i], n_[i])
    bi = np.clip((c[:, 0]).astype(int), 0, Hd - 1), np.clip((c[:, 1]).astype(int), 0, Wd - 1)
    ok = (off > 2.0) & (d < DEPTH) & (bdist[bi] > 0.6) & (i >= START_U)      # (from the hall's end: the user's first mark)
    # runs of kept points
    run = []
    for k_, pt in enumerate(P):
        if ok[k_]: run.append(pt)
        elif run:
            if len(run) > 8: lines.append(np.array(run))
            run = []
    if len(run) > 8: lines.append(np.array(run))


def simplify(P, tol=0.3):
    if len(P) < 3: return P
    a, b = P[0], P[-1]; ab = b - a; L = np.linalg.norm(ab)
    d = np.abs(np.cross(ab, P - a)) / L if L > 1e-6 else np.linalg.norm(P - a, axis=1)
    i = int(d.argmax())
    if d[i] > tol: return np.vstack([simplify(P[:i + 1], tol)[:-1], simplify(P[i:], tol)])
    return np.array([a, b])


out = []
for P in lines:
    Lp = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
    if Lp < 3: continue
    out.append(np.round(simplify(P), 2).tolist())
if not os.environ.get('PLAN_MUR_NO_WRITE'): json.dump({'_doc': __doc__, 'depth': DEPTH, 'lines': out}, open(os.path.join(HERE, 'mur_plan.json'), 'w'))
print('wall lines', len(out), 'length', round(sum(np.linalg.norm(np.diff(np.array(l), axis=0), axis=1).sum() for l in out)), 'm')
