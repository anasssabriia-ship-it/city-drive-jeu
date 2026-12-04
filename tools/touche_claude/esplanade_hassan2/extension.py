"""2026-10-31: extends the esplanade paving (assets/textures/esplanade_hassan2/layout.json)
to the kerbs the user outlined in green on tools/reality/sources/esplanade_trace_20261031.png,
and plants a row of ficus on the lawn strip of the pink arrow (assets/zone_mosquee/rangee_rue.props.json).

sol_mask.npy: the game's ground at 0.5 m from x=-220, z=-580 (1 road, 2 sidewalk, 3 lawn,
4 pedestrian, 5 building), rasterised from the triangles that releve_sol.js returns (CITY_DRIVE_EVAL).
calage_satellite.json: the outline in world x,z (picture -> world similarity from both roundabouts).
The old outline is kept whole; new paving stays 1 m off roads and sidewalks; the open-air
tunnel mouth stays a hole (even/odd bridge). Run from the repo root with the old layout as argument:
    python3 tools/touche_claude/esplanade_hassan2/extension.py old/src_20261031/esplanade_layout_avant_extension.json
"""
import sys, json, random
from pathlib import Path as P
import numpy as np, cv2
from matplotlib.path import Path

HERE = P(__file__).parent
R, X0, Z0 = 0.5, -220, -580
m = np.load(HERE / 'sol_mask.npy'); H, W = m.shape
reg = json.load(open(HERE / 'calage_satellite.json'))
old = json.load(open(sys.argv[1]))['polygon']
xs, zs = np.meshgrid(X0 + (np.arange(W) + .5) * R, Z0 + (np.arange(H) + .5) * R)
pts = np.c_[xs.ravel(), zs.ravel()]
oi = Path(old).contains_points(pts).reshape(H, W)
px = lambda a: np.int32(np.round((np.array(a) - [X0, Z0]) / R))

# region: inside the (closed, 4 m slack) green outline, off roads/sidewalks, joined to the old paving
g = np.zeros_like(m); cv2.fillPoly(g, [px(reg['green'])], 1)
g = cv2.dilate(g, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
blocked = ((m == 1) | (m == 2)).astype(np.uint8)
near = cv2.dilate(blocked, np.ones((5, 5), np.uint8)) > 0
k = ((g > 0) & ~near) | oi
k = cv2.morphologyEx(k.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) | oi.astype(np.uint8)
n, lab = cv2.connectedComponents(k, connectivity=4)
k = (np.isin(lab, np.unique(lab[oi])) & (k > 0)).astype(np.uint8)

cs, h = cv2.findContours(k, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
simp = lambda c: ((cv2.approxPolyDP(c, 0.7, True).reshape(-1, 2) + .5) * R + [X0, Z0]).tolist()
O = simp(max([c for c, hh in zip(cs, h[0]) if hh[3] < 0], key=cv2.contourArea))
for c, hh in zip(cs, h[0]):
    if hh[3] < 0 or cv2.contourArea(c) * R * R <= 2: continue
    Hh = simp(c)
    _, i, j = min((np.hypot(o[0] - q[0], o[1] - q[1]), i, j) for i, o in enumerate(O) for j, q in enumerate(Hh))
    O = O[:i + 1] + Hh[j:] + Hh[:j + 1] + O[i:]
O = [[round(x, 2), round(z, 2)] for x, z in O]
p = 'assets/textures/esplanade_hassan2/layout.json'; L = json.load(open(p))
L['polygon'] = O; a = np.array(O)
L['bounds'] = [float(a[:, 0].min()), float(a[:, 0].max()), float(a[:, 1].min()), float(a[:, 1].max())]
json.dump(L, open(p, 'w'), separators=(',', ':'))
print(len(O), 'points', L['bounds'])

# trees: every 7.5 m along the lawn strip under the pink arrow, at its widest cell
v = (m == 3).astype(np.uint8); n, lab = cv2.connectedComponents(v)
comp = (lab == lab[int((-147 - Z0) / R), int((7 - X0) / R)]).astype(np.uint8)
d = cv2.distanceTransform(comp, cv2.DIST_L2, 5) * R
ys, xs_ = np.nonzero(comp); Q = np.c_[X0 + (xs_ + .5) * R, Z0 + (ys + .5) * R]; D = d[ys, xs_]
ax = np.subtract(reg['pink'][0], reg['pink'][1]); ax /= np.linalg.norm(ax); s = Q @ ax
N = int((s.max() - s.min() - 4) // 7.5) + 1; off = (s.max() - s.min() - (N - 1) * 7.5) / 2
random.seed(7); props = []
for t in range(N):
    sel = np.abs(s - (s.min() + off + t * 7.5)) < .6; j = np.argmax(np.where(sel, D, -1))
    if D[j] >= 1.5:
        props.append(['ficus_villa_free' if t % 2 == 0 else 'ficus_villa_small_free',
                      round(float(Q[j][0]), 2), 0.06, round(float(Q[j][1]), 2), round(random.uniform(0, 6.283), 3)])
json.dump(props, open('assets/zone_mosquee/rangee_rue.props.json', 'w'))
print(len(props), 'trees')
