"""Plan of the corniche from the green cross past the hotel Val d'Anfa's roundabout to the Aksal mall
(the user, 2026-11-02, tools/corniche_mall_user.json: the boulevard's sea-side edge, rough), for
tools/build_corniche_mall.py: every metre along the user's line, read off the game tiles (0.25 m raster):
  - curb: the boulevard's sea-side edge (the first road met marching inland from 30 m seaward),
    side roads (much nearer the sea than the line around) dropped and bridged, the line smoothed;
  - shore: from the curb to the sea (assets/map/shore.png), up to 120 m;
  - gaps: where a road crosses the corniche's band (0..BAND m seaward of the curb), in u (m along the curb).

    python3 tools/plan_corniche_mall.py tools/corniche_mall_plan.json
"""
import sys, os, json, math
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb_reader

out = sys.argv[1]
BAND = 15.5
UJ = json.load(open('tools/corniche_mall_user.json'))
U = np.array(UJ['points'], float); UW = np.array(UJ['width'], float)
UL = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(U, axis=0), axis=1))])
K = 4
lo_, hi_ = U.min(0) - 60, U.max(0) + 60
X0, Z0 = np.floor(lo_); X1, Z1 = np.ceil(hi_)
W_, H_ = int((X1 - X0) * K), int((Z1 - Z0) * K)
road = np.zeros((H_, W_), bool)
main = np.zeros((H_, W_), bool)                       # (the boulevard: primary and secondary roads only, for the curb)
names = {f'tile_{tx}_{-tz - 1}' for tx in range(int(X0 // 1000), int(X1 // 1000) + 1) for tz in range(int(Z0 // 1000), int(Z1 // 1000) + 1)}
for t in sorted(names):
    path = f'assets/casablanca_tiles/{t}.glb'
    if not os.path.exists(path): continue
    for name, parts in glb_reader.read_meshes(path).items():
        if 'roads' not in name: continue
        big = 'primary' in name or 'secondary' in name or 'trunk' in name
        for _, pos, idx in parts:
            T = pos[idx][:, :, [0, 2]]
            keep = (T[:, :, 0].max(1) >= X0) & (T[:, :, 0].min(1) <= X1) & (T[:, :, 1].max(1) >= Z0) & (T[:, :, 1].min(1) <= Z1)
            for tri in T[keep]:
                lo = np.clip(np.floor((tri.min(0) - [X0, Z0]) * K).astype(int), 0, [W_ - 1, H_ - 1])
                hi = np.clip(np.ceil((tri.max(0) - [X0, Z0]) * K).astype(int), 0, [W_ - 1, H_ - 1])
                ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
                px = np.dstack([xs + 0.5, ys + 0.5]) / K + [X0, Z0]
                a, b, c = tri
                d = lambda p, q, r: (p[..., 0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[..., 1] - r[1])
                e1, e2, e3 = d(px, a, b), d(px, b, c), d(px, c, a)
                ins = ~(((e1 < 0) | (e2 < 0) | (e3 < 0)) & ((e1 > 0) | (e2 > 0) | (e3 > 0)))
                road[ys[ins], xs[ins]] = True
                if big: main[ys[ins], xs[ins]] = True
    print('raster', t, flush=True)
MAP = json.load(open('assets/map/map.json'))
SHORE = np.asarray(Image.open('assets/map/shore.png').convert('L'), np.float32)
M_PX = MAP['size'] / SHORE.shape[0]


def is_road(p, grid=None):
    grid = road if grid is None else grid
    j, i = int((p[0] - X0) * K), int((p[1] - Z0) * K)
    return 0 <= i < H_ and 0 <= j < W_ and grid[i, j]


def sea(p):
    return SHORE[int((p[1] - MAP['minZ']) / M_PX), int((p[0] - MAP['minX']) / M_PX)] > 0


def at(Q, s):
    for a, b in zip(Q, Q[1:]):
        l = float(np.linalg.norm(b - a))
        if s <= l: return a + (b - a) * s / l
        s -= l
    return Q[-1]


LU = float(sum(np.linalg.norm(b - a) for a, b in zip(U, U[1:])))
rows = []
prev = None
for s in np.arange(0, LU + 0.01, 1.0):
    p = at(U, s)
    t = at(U, min(LU, s + 2)) - at(U, max(0, s - 2)); t /= np.linalg.norm(t)
    n = np.array([-t[1], t[0]])                                    # (n toward the sea)
    a_ = any(sea(p + n * k) for k in range(5, 160, 3)); b_ = any(sea(p - n * k) for k in range(5, 160, 3))
    if b_ and not a_: n = -n
    elif a_ == b_ and prev is not None and np.dot(n, prev) < 0: n = -n
    prev = n
    # (the user's line is the boulevard's middle: its sea-side edge, the first ground off the road seaward,
    # looked for about half its width away; none at a crossing)
    hw = float(np.interp(s, UL, UW)) / 2
    m = next((m for m in np.arange(max(1.0, hw - 5), hw + 9, 0.25) if not is_road(p + n * m)), None)
    k = None if m is None else -m                                                        # (k: inland of p)
    rows.append((p, n, k))
ks = np.array([np.nan if k is None else k for _, _, k in rows])
med = np.array([np.nanmedian(ks[max(0, i - 20):i + 21]) for i in range(len(ks))])
ok = np.abs(ks - med) < 2.0
print('curb found %d / %d' % (ok.sum(), len(ks)))
idx = np.arange(len(ks))
kk = np.interp(idx, idx[ok], ks[ok])
for _ in range(4):                                     # (side roads' corners, parking loops: off a smooth run over +-40 m, dropped)
    sm = np.array([kk[max(0, i - 40):i + 41].mean() for i in range(len(kk))])
    ok &= np.abs(ks - sm) < 1.5
    kk = np.interp(idx, idx[ok], ks[ok])
print('curb kept %d / %d' % (ok.sum(), len(ks)))
C = np.array([p - n * k for (p, n, _), k in zip(rows, kk)])
C = np.array([C[max(0, i - 8):i + 9].mean(0) for i in range(len(C))])
S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
N = np.array([n for _, n, _ in rows]); NN = np.c_[-T[:, 1], T[:, 0]]
NN *= np.sign(np.einsum('ij,ij->i', NN, N))[:, None]
shore = [next((m for m in np.arange(0, 120, 0.5) if sea(c + n * m)), 120.0) for c, n in zip(C, NN)]
hit = [sum(is_road(c + n * v) for v in np.arange(0.75, BAND, 0.5)) >= 3 for c, n in zip(C, NN)]
gaps, cur = [], None
for i, h in enumerate(hit):
    if h and cur is None: cur = S[i]
    if not h and cur is not None: gaps.append([round(float(cur) - 1.5, 1), round(float(S[i]) + 1.5, 1)]); cur = None
if cur is not None: gaps.append([round(float(cur) - 1.5, 1), round(float(S[-1]), 1)])
json.dump({'_doc': open(__file__).read().split('"""')[1].strip().splitlines()[0],
           'curb': [[round(float(x), 2), round(float(z), 2)] for x, z in C], 'sea': [[round(float(x), 3), round(float(z), 3)] for x, z in NN],
           'shore': [round(float(w), 1) for w in shore], 'gaps': gaps}, open(out, 'w'))
print('length %.0f m, shore %.0f..%.0f m, %d gaps: %s' % (S[-1], min(shore), max(shore), len(gaps), gaps))
