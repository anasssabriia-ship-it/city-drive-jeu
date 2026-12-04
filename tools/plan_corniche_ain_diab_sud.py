"""The plan of the Ain Diab corniche's continuation around the corner (the user's green arrows,
2026-11-01, tools/corniche_ain_diab_sud_user.json), for tools/build_corniche_ain_diab.py
(CORNICHE_CFG=tools/corniche_ain_diab_sud_cfg.json): tools/plan_corniche_ain_diab.py's plan
(tools/corniche_ain_diab_sud_plan.json) trimmed at its ends (the old corniche's end by the
commissariat, the roundabout by the hotel Val d'Anfa), its lines smoothed more (the side streets'
corners), and the gaps: where a road crosses the promenade's band (0..SIDE m seaward of the
sidewalk), read off the tiles (0.25 m raster) -> in u along the trimmed sea_back line.

    WIDTH_MAX=70 python3 tools/plan_corniche_ain_diab.py tools/corniche_ain_diab_sud_plan.json tools/corniche_ain_diab_sud_user.json
    python3 tools/plan_corniche_ain_diab_sud.py
"""
import sys, os, json, math
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb_reader

CFG = 'tools/corniche_ain_diab_sud_cfg.json'
cfg = json.load(open(CFG))
plan = json.load(open('tools/corniche_ain_diab_sud_plan.json'))
a, b = cfg['trim']
K_SM = cfg['smooth']


def smooth(A):
    A = np.array(A, float)
    return np.array([A[max(0, i - K_SM):i + K_SM + 1].mean(0) for i in range(len(A))])


lines = {k: smooth(plan[k])[a:len(plan[k]) - b] for k in ('sea_back', 'curb', 'far_back')}
width = np.array(plan['width'])[a:len(plan['width']) - b]
B = lines['sea_back']
S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))])
T = np.gradient(B, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
N = np.c_[-T[:, 1], T[:, 0]]
N *= np.sign(np.einsum('ij,ij->i', B - lines['curb'], N))[:, None]

# the roads under the band
K = 4
lo_, hi_ = B.min(0) - 40, B.max(0) + 40
X0, Z0 = np.floor(lo_); X1, Z1 = np.ceil(hi_)
W_, H_ = int((X1 - X0) * K), int((Z1 - Z0) * K)
road = np.zeros((H_, W_), bool)
names = {f'tile_{int(math.floor(x / 1000))}_{-int(math.floor(z / 1000)) - 1}' for x in (X0, X1) for z in (Z0, Z1)}
for t in names:
    path = f'assets/casablanca_tiles/{t}.glb'
    if not os.path.exists(path): continue
    for name, parts in glb_reader.read_meshes(path).items():
        if 'roads' not in name: continue
        for _, pos, idx in parts:
            for tri in pos[idx][:, :, [0, 2]]:
                if tri[:, 0].max() < X0 or tri[:, 0].min() > X1 or tri[:, 1].max() < Z0 or tri[:, 1].min() > Z1: continue
                lo = np.clip(np.floor((tri.min(0) - [X0, Z0]) * K).astype(int), 0, [W_ - 1, H_ - 1])
                hi = np.clip(np.ceil((tri.max(0) - [X0, Z0]) * K).astype(int), 0, [W_ - 1, H_ - 1])
                ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
                px = np.dstack([xs + 0.5, ys + 0.5]) / K + [X0, Z0]
                p0, p1, p2 = tri
                d = lambda p, q, r: (p[..., 0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[..., 1] - r[1])
                e1, e2, e3 = d(px, p0, p1), d(px, p1, p2), d(px, p2, p0)
                ins = ~(((e1 < 0) | (e2 < 0) | (e3 < 0)) & ((e1 > 0) | (e2 > 0) | (e3 > 0)))
                road[ys[ins], xs[ins]] = True
hit = []
for i in range(len(B)):
    n = 0
    for v in np.arange(0.5, cfg['side'], 0.5):
        p = B[i] + N[i] * v
        j, k = int((p[0] - X0) * K), int((p[1] - Z0) * K)
        n += bool(road[k, j]) if 0 <= k < H_ and 0 <= j < W_ else 0
    hit.append(n >= 3)
gaps, cur = [], None
for i, h in enumerate(hit):
    if h and cur is None: cur = S[i]
    if not h and cur is not None: gaps.append([round(float(cur) - 1.5, 1), round(float(S[i]) + 1.5, 1)]); cur = None
if cur is not None: gaps.append([round(float(cur) - 1.5, 1), round(float(S[-1]), 1)])
out = {'_doc': open(__file__).read().split('"""')[1].strip().splitlines()[0]}
for k, A in lines.items(): out[k] = [[round(float(x), 2), round(float(z), 2)] for x, z in A]
out['width'] = [round(float(w), 2) for w in width]
out['gaps'] = gaps
json.dump(out, open(cfg['plan'], 'w'))
print('length %.0f m, gaps %s' % (S[-1], gaps))
for u in range(0, int(S[-1]), 25):
    i = int(np.searchsorted(S, u)); print(u, np.round(B[i]))
