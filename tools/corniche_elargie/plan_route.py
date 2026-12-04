"""Widening of the corniche road by one lane (WIDEN m) on its land side (the Opera's: left of travel from the
Megarama roundabout), to the Val d'Anfa roundabout (the user, 2026-11-03): read off the game tiles (0.25 m
raster of the road, sidewalk and white-marking meshes) every metre along route.json's middle line:
  - c: the land-side curb (the first non-road pixel from the middle line, at most 12 m out);
  - ws: the sidewalk's width there (sidewalk pixels from the curb, at most 9 m);
  - gap: a side street's mouth (road again within the new band, or no sidewalk): asphalt, no sidewalk.
The curb is smoothed (robust median); output tools/corniche_elargie/route_plan.json for build_route.py.

    python3 tools/corniche_elargie/plan_route.py
"""
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import glb_reader

HERE = os.path.dirname(os.path.abspath(__file__))
WIDEN = float(os.environ.get('WIDEN', '7.0'))      # 2026-11-03: 3.5, then the user: 3.5 more (2 x 2 lanes)
R = json.load(open(os.path.join(HERE, 'route.json')))
L = np.array(R['line'], float); WD = np.array(R['width'], float)
K = 4
lo_, hi_ = L.min(0) - 40, L.max(0) + 40
X0, Z0 = np.floor(lo_); X1, Z1 = np.ceil(hi_)
W_, H_ = int((X1 - X0) * K), int((Z1 - Z0) * K)
grids = {k: np.zeros((H_, W_), bool) for k in ('road', 'side', 'mark')}
names = {f'tile_{tx}_{-tz - 1}' for tx in range(int(X0 // 1000), int(X1 // 1000) + 1) for tz in range(int(Z0 // 1000), int(Z1 // 1000) + 1)}
for t in sorted(names):
    path = f'assets/casablanca_tiles/{t}.glb'
    if not os.path.exists(path): continue
    for name, parts in glb_reader.read_meshes(path).items():
        kind = 'road' if 'roads' in name else 'side' if name == 'sidewalks' else 'mark' if name == 'markings_white' else None
        if not kind: continue
        g = grids[kind]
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
                g[ys[ins], xs[ins]] = True
    print('raster', t, flush=True)


def at(g, p):
    j, i = int((p[0] - X0) * K), int((p[1] - Z0) * K)
    return 0 <= i < H_ and 0 <= j < W_ and g[i, j]


# samples every metre along the line
cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
U = np.arange(0, cum[-1], 1.0)
P = np.c_[np.interp(U, cum, L[:, 0]), np.interp(U, cum, L[:, 1])]
Wd = np.interp(U, cum, WD)
# the middle line smoothed (roads.json's polylines step back a little at their junctions: the normals
# flipped there, the new edges came out saw-toothed); its ends kept
def smooth(A, r):
    k = np.ones(2 * r + 1) / (2 * r + 1)
    pad = np.r_[np.repeat(A[:1], r, 0), A, np.repeat(A[-1:], r, 0)]
    return np.c_[np.convolve(pad[:, 0], k, 'valid'), np.convolve(pad[:, 1], k, 'valid')]
for _ in range(3): P = smooth(P, 4)
T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
N = np.c_[T[:, 1], -T[:, 0]]                # left of travel = (dz, -dx): the land side
c, ws, gap, cs_ = [], [], [], []
for p, n, w in zip(P, N, Wd):
    s2 = 0.0                                   # the sea-side curb (the road resurfaced from it)
    while s2 < 10 and (at(grids['road'], p - n * s2) or s2 < w / 2 - 1): s2 += 0.25
    cs_.append(min(s2, w / 2 + 0.5))
    s = 0.0
    while s < 14 and (at(grids['road'], p + n * s) or s < w / 2 - 1): s += 0.25
    k = s
    while k < s + 9 and at(grids['side'], p + n * k): k += 0.25
    # road again further out within the new band (a side street), or no sidewalk at all
    again = any(at(grids['road'], p + n * (k + e)) for e in np.arange(0.25, WIDEN + 0.5, 0.25))
    c.append(s); ws.append(k - s); gap.append(bool(again or k - s < 1.0 or s >= 13.9))
c, ws, gap = np.array(c), np.array(ws), np.array(gap)
# robust smoothing of the curb where it's a real curb
cs = c.copy()
for i in range(len(c)):
    sl = slice(max(0, i - 6), i + 7)
    ok = ~gap[sl]
    if ok.any(): cs[i] = np.median(c[sl][ok])
wss = ws.copy()
for i in range(len(ws)):
    sl = slice(max(0, i - 10), i + 11); ok = ~gap[sl]
    if ok.any(): wss[i] = np.median(ws[sl][ok])
# gaps: grow by 2 m, drop isolated non-gaps shorter than 4 m
g = gap.copy()
for i in np.where(gap)[0]: g[max(0, i - 2):i + 3] = True
# the ends: off the roundabouts
START, END = 2, len(U) - 8           # (the user: the same width from the roundabout on)
print('length', round(cum[-1]), 'curb median', round(float(np.median(cs[~g])), 2), 'sidewalk median', round(float(np.median(wss[~g])), 2), 'gap metres', int(g.sum()))
cs_ = np.array(cs_); css = cs_.copy()
for i in range(len(cs_)): css[i] = np.median(cs_[max(0, i - 25):i + 26])        # (lane lines follow it: kept steady)
k_ = np.ones(21) / 21; css = np.convolve(np.r_[np.repeat(css[:1], 10), css, np.repeat(css[-1:], 10)], k_, 'valid')
json.dump({'_doc': __doc__, 'widen': WIDEN, 'sea_curb': css.round(2).tolist(), 'start': START, 'end': END, 'u': U.tolist(), 'p': P.round(3).tolist(), 'n': N.round(5).tolist(),
           'curb': cs.round(2).tolist(), 'curb_raw': c.round(2).tolist(), 'sidewalk': wss.round(2).tolist(), 'gap': g.tolist(), 'width': Wd.round(2).tolist()},
          open(os.path.join(HERE, 'route_plan.json'), 'w'))
