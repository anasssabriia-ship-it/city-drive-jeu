"""Plan of the Ain Diab corniche the user marked with palms in Godot
(tools/corniche_ain_diab_user.json, 2026-10-25), for
tools/build_corniche_ain_diab.py: across the user's line, every metre, read
off the game tiles (0.25 m raster) and the shore map (assets/map/shore.png):
  - sea_back: the sea-side sidewalk's edge away from the road (the
    promenade starts there);
  - curb: that sidewalk's road edge;
  - far_back: the far sidewalk's back edge across the road (the villas'
    wall stands there);
  - width: from sea_back to the shore (shore.png's edge), 12..34 m.
Lines smoothed, gaps (crossings) bridged; the user's line carried 15 m on
past its ends.

    python3 tools/plan_corniche_ain_diab.py tools/corniche_ain_diab_plan.json
    WIDTH_MAX=70 python3 tools/plan_corniche_ain_diab.py tools/corniche_ain_diab_sud_plan.json tools/corniche_ain_diab_sud_user.json
(the second: its continuation around the corner, 2026-11-01; the user's line there is 5..25 m off the
sidewalk, on its sea side)
"""
import sys, os, json, math
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb_reader

out = sys.argv[1]
U = np.array(json.load(open(sys.argv[2] if len(sys.argv) > 2 else 'tools/corniche_ain_diab_user.json'))['points'], float)
d0 = (U[0] - U[1]) / np.linalg.norm(U[0] - U[1]); d1 = (U[-1] - U[-2]) / np.linalg.norm(U[-1] - U[-2])
U = np.vstack([U[0] + d0 * 15, U, U[-1] + d1 * 15])
K = 4
lo_, hi_ = U.min(0) - 70, U.max(0) + 70
X0, Z0 = np.floor(lo_); X1, Z1 = np.ceil(hi_)
W_, H_ = int((X1 - X0) * K), int((Z1 - Z0) * K)
walk = np.zeros((H_, W_), bool); road = np.zeros((H_, W_), bool)
names = {f'tile_{int(math.floor(x / 1000))}_{-int(math.floor(z / 1000)) - 1}' for x in (X0, X1) for z in (Z0, Z1)}
for t in names:
    path = f'assets/casablanca_tiles/{t}.glb'
    if not os.path.exists(path): continue
    for name, parts in glb_reader.read_meshes(path).items():
        target = walk if name == 'sidewalks' else road if 'roads' in name else None
        if target is None: continue
        for _, pos, idx in parts:
            for tri in pos[idx][:, :, [0, 2]]:
                if tri[:, 0].max() < X0 or tri[:, 0].min() > X1 or tri[:, 1].max() < Z0 or tri[:, 1].min() > Z1: continue
                lo = np.clip(np.floor((tri.min(0) - [X0, Z0]) * K).astype(int), 0, [W_ - 1, H_ - 1])
                hi = np.clip(np.ceil((tri.max(0) - [X0, Z0]) * K).astype(int), 0, [W_ - 1, H_ - 1])
                ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
                px = np.dstack([xs + 0.5, ys + 0.5]) / K + [X0, Z0]
                a, b, c = tri
                d = lambda p, q, r: (p[..., 0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[..., 1] - r[1])
                e1, e2, e3 = d(px, a, b), d(px, b, c), d(px, c, a)
                ins = ~(((e1 < 0) | (e2 < 0) | (e3 < 0)) & ((e1 > 0) | (e2 > 0) | (e3 > 0)))
                target[ys[ins], xs[ins]] = True
walk &= ~road
MAP = json.load(open('assets/map/map.json'))
SHORE = np.asarray(Image.open('assets/map/shore.png').convert('L'), np.float32)
M_PX = MAP['size'] / SHORE.shape[0]


def cell(p):
    j, i = int((p[0] - X0) * K), int((p[1] - Z0) * K)
    if 0 <= i < H_ and 0 <= j < W_: return walk[i, j], road[i, j]
    return False, False


def sea(p):
    j, i = int((p[0] - MAP['minX']) / M_PX), int((p[1] - MAP['minZ']) / M_PX)
    return SHORE[i, j] > 0.5


def at(Q, s):
    for a, b in zip(Q, Q[1:]):
        l = float(np.linalg.norm(b - a))
        if s <= l: return a + (b - a) * s / l
        s -= l
    return Q[-1]


LU = float(sum(np.linalg.norm(b - a) for a, b in zip(U, U[1:])))
rows = []
for s in np.arange(0, LU + 0.01, 1.0):
    p = at(U, s)
    t = at(U, min(LU, s + 1)) - at(U, max(0, s - 1)); t /= np.linalg.norm(t)
    n = np.array([-t[1], t[0]])
    # n toward the sea: the side where the shore map says sea first
    a_ = any(sea(p + n * k) for k in range(5, 120, 3)); b_ = any(sea(p - n * k) for k in range(5, 120, 3))
    if b_ and not a_: n = -n
    elif a_ == b_ and rows and np.dot(n, rows[-1][1]) < 0: n = -n   # (no sea either side, or both: the same side as before)
    # inland from 25 m seaward: the first sidewalk run, then the road, then the far sidewalk
    k, state, r = -25.0, 0, {}
    while k < 90:
        w, rd = cell(p - n * k)
        if state == 0 and w: r['sea_back'] = k; state = 1
        elif state == 1 and rd: r['curb'] = k; state = 2
        elif state == 1 and not w: state = 0; r.pop('sea_back')     # (a stray piece of walk)
        elif state == 2 and w: r['far_curb'] = k; state = 3
        elif state == 3 and not w: r['far_back'] = k; break
        k += 0.1
    # the shore: from the sea_back edge seaward
    if 'sea_back' in r:
        q = p - n * r['sea_back']
        width = next((m for m in np.arange(0, 80, 0.5) if sea(q + n * m)), 80.0)
        r['width'] = width
    rows.append((p, n, r))
# (crossings and side streets: the readings far off the usual widths dropped, bridged after)
sw_m = np.median([r['curb'] - r['sea_back'] for _, _, r in rows if 'curb' in r and 'sea_back' in r])
rd_m = np.median([r['far_curb'] - r['curb'] for _, _, r in rows if 'far_curb' in r and 'curb' in r])
fs_m = np.median([r['far_back'] - r['far_curb'] for _, _, r in rows if 'far_back' in r and 'far_curb' in r])
for _, _, r in rows:
    if not ('curb' in r and 'sea_back' in r) or abs(r['curb'] - r['sea_back'] - sw_m) > 1.5:
        for k_ in ('sea_back', 'curb', 'width'): r.pop(k_, None)
    if not ('far_curb' in r and 'curb' in r) or abs(r['far_curb'] - r.get('curb', 0) - rd_m) > 3:
        for k_ in ('far_curb', 'far_back'): r.pop(k_, None)
    elif 'far_back' in r and abs(r['far_back'] - r['far_curb'] - fs_m) > 1.5: r.pop('far_back')
print('usual: sea sidewalk %.1f m, road %.1f m, far sidewalk %.1f m' % (sw_m, rd_m, fs_m))
found = {key: sum(key in r for _, _, r in rows) for key in ('sea_back', 'curb', 'far_curb', 'far_back', 'width')}
print('samples', len(rows), found)


def line(key):
    A = np.array([p - n * r[key] if key in r else (np.nan, np.nan) for p, n, r in rows], float)
    idx = np.arange(len(A)); ok = ~np.isnan(A[:, 0])
    for c in range(2): A[:, c] = np.interp(idx, idx[ok], A[ok, c])
    k = 6
    return np.array([A[max(0, i - k):i + k + 1].mean(0) for i in range(len(A))])


plan = {'_doc': open(__file__).read().split('"""')[1].strip().splitlines()[0]}
for key in ('sea_back', 'curb', 'far_back'):
    plan[key] = [[round(float(x), 2), round(float(z), 2)] for x, z in line(key)]
Wd = np.array([r.get('width', np.nan) for _, _, r in rows])
idx = np.arange(len(Wd)); ok = ~np.isnan(Wd)
Wd = np.interp(idx, idx[ok], Wd[ok])
Wd = np.clip(np.array([Wd[max(0, i - 15):i + 16].mean() for i in range(len(Wd))]) - 2.0, 12, float(os.environ.get('WIDTH_MAX', 34)))   # (WIDTH_MAX=70 for the second: its shore farther off)
plan['width'] = [round(float(w), 2) for w in Wd]
sw = [r['curb'] - r['sea_back'] for _, _, r in rows if 'curb' in r and 'sea_back' in r]
road_w = [r['far_curb'] - r['curb'] for _, _, r in rows if 'far_curb' in r and 'curb' in r]
print('sea sidewalk %.1f..%.1f m, road %.1f..%.1f m, promenade %.0f..%.0f m' % (min(sw), max(sw), min(road_w), max(road_w), Wd.min(), Wd.max()))
json.dump(plan, open(out, 'w'))
