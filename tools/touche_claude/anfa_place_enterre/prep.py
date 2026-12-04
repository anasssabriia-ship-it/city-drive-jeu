"""Anfa Place sunk, the user's marks of 2026-10-31 (zones.json, annotations_utilisateur.png) and
answers: the whole block on the sea side of the corniche goes down 12 m (the mall, the row of
flats), the corniche itself stays; the ground starts going down at the yellow circle; a ramp at
the red circle goes down from the road to the NE side (blue), low under the railing.

This step (plain python: numpy, cv2) reads the game's ground (releve.json -> sol_lab.npy, 0.5 m
from x -3150, z 300: 1 terrain 2 vegetation 3 footway 4 sidewalk 5 road 6 building) and the
aerial view (comparaisons/anfa_place_aerien_20261031/aerien_0.png: the sea) and writes
region.json: the block's outline, its depth along the SW slope, the ramp, the stairs, the
retaining walls' runs (with which side is high), and the sea's dry mask (pit, no water there).

    python3 tools/touche_claude/anfa_place_enterre/prep.py
"""
import json
from pathlib import Path
import numpy as np, cv2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'comparaisons/anfa_place_enterre_20261031'
X0, Z0, R = -3150.0, 300.0, 0.5
LAB = np.load(HERE / 'sol_lab.npy'); H, W = LAB.shape
Z = json.loads((HERE / 'zones.json').read_text())
DEPTH = 12.0
xs = X0 + (np.arange(W) + .5) * R; zs = Z0 + (np.arange(H) + .5) * R
GX, GZ = np.meshgrid(xs, zs)
px = lambda q: np.int32(np.round((np.array(q, float) - [X0, Z0]) / R - .5))

# --- the sea, from the aerial view (camera (-2840, 520, 600) straight down, fov 55, north up) ----
k = 1080 / (2 * 520 * np.tan(np.radians(27.5)))
aer = cv2.imread(str(ROOT / 'comparaisons/anfa_place_aerien_20261031/aerien_0.png')).astype(int)
u = ((GX + 2840) * k + 960).astype(np.float32); v = ((GZ - 600) * k + 540).astype(np.float32)
A = cv2.remap(aer.astype(np.uint8), u, v, cv2.INTER_LINEAR, borderValue=(0, 0, 0)).astype(int)
inview = (u >= 0) & (u < 1920) & (v >= 0) & (v < 1080)
b, g, r = A[..., 0], A[..., 1], A[..., 2]
water = inview & (b > r + 2)                     # (the pale shallows too: b - r ~ 20; ground, sand, roofs: r > b)
water = cv2.morphologyEx(water.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
n, lab = cv2.connectedComponents(water)
big = [i for i in range(1, n) if (lab == i).sum() > 20000]
water = np.isin(lab, big)
# (the sea beyond the view: west and north of the coast)
water |= ~inview & (GZ < 640) & (GX < -2900)

# --- the block: flood from the mall, stopped by roads, sidewalks, the sea and the drawn limits ----
# (a sidewalk patch with no road within 4 m: round a map building that the mall replaced, not the street's)
road_near = cv2.dilate((LAB == 5).astype(np.uint8), np.ones((17, 17), np.uint8)) > 0
side = (LAB == 4).astype(np.uint8)
n_s, lab_s = cv2.connectedComponents(side)
street_side = np.isin(lab_s, np.unique(lab_s[(side > 0) & road_near]))
blocked = ((LAB == 4) & street_side) | (LAB == 5) | water
# SW limit: through the yellow circle across to the coast (the ground starts going down there)
Y = np.array(Z['yellow']['center'])
SW_DIR = np.array([-3148.0, 628.0]) - Y; SW_DIR /= np.linalg.norm(SW_DIR)     # (to the coast, inside the surveyed grid)
SW_N = np.array([SW_DIR[1], -SW_DIR[0]])                       # into the block (north-east)
if np.dot(np.array([-2900, 600]) - Y, SW_N) < 0: SW_N = -SW_N
s_sw = (GX - Y[0]) * SW_N[0] + (GZ - Y[1]) * SW_N[1]
blocked |= s_sw < 0
# NE limits: the white railing that stays up on top of the retaining wall (tools/dunes_lines.py:
# the McDonald's beach railing, then the user's lines down to the mall's east corner); the pit's
# edge 0.6 m inside it, everything beyond (the beach's sand, the hedge, the road) stays
import sys
sys.path.insert(0, str(ROOT / 'tools'))
import dunes_lines as DL
_mc = DL.corniche_mcdo()
_beach = _mc['BEACH']; _beach = _beach[_beach[:, 1] > 378][::-1]          # (from the mall's N corner east)
RAIL = np.vstack([_beach, _mc['users'][1], _mc['users'][2][1:], _mc['users'][3][1:]])
RAIL = RAIL[np.r_[True, np.linalg.norm(np.diff(RAIL, axis=0), axis=1) > 0.3]]
# (from the mall's north corner: the beach railing's west end, round to the mall's east corner)
_n = np.diff(RAIL, axis=0); _n = np.stack([_n[:, 1], -_n[:, 0]], 1); _n /= np.linalg.norm(_n, axis=1)[:, None]
if np.dot(np.array([-2790, 470]) - RAIL[len(RAIL) // 3], _n[len(RAIL) // 3]) < 0: _n = -_n      # (toward the pit)
NE_LINE = np.vstack([RAIL[:-1] + _n * 0.6, RAIL[-1:] + _n[-1:] * 0.6])
cut = np.zeros_like(LAB); cv2.polylines(cut, [px(NE_LINE)], False, 1, 2)
beyond = np.zeros_like(LAB)
_ends = [NE_LINE[-1] + (NE_LINE[-1] - NE_LINE[-2]) / np.linalg.norm(NE_LINE[-1] - NE_LINE[-2]) * 8, (-2600, 640), (-2600, 300), (-2880, 300),
         NE_LINE[0] + (NE_LINE[0] - NE_LINE[1]) / np.linalg.norm(NE_LINE[0] - NE_LINE[1]) * 30]
cv2.fillPoly(beyond, [px(np.vstack([NE_LINE, np.array(_ends)]))], 1)
blocked |= (cut > 0) | (beyond > 0)
free = (~blocked).astype(np.uint8)
n, lab = cv2.connectedComponents(free, connectivity=4)
seed = px((-2880, 560))
block = (lab == lab[seed[1], seed[0]])
# (the mall's front between it and the corniche: the old map building's sidewalk ring there is
# joined to the street's; taken in, kept 4 m off the road)
FRONT = [(-2835, 565), (-2772, 578), (-2776, 600), (-2795, 640), (-2835, 645)]
front = np.zeros_like(LAB); cv2.fillPoly(front, [px(FRONT)], 1)
# (its own little drive inside counts: kept 4 m off the corniche's road only)
main_near = cv2.dilate(((LAB == 5) & (front == 0)).astype(np.uint8), np.ones((17, 17), np.uint8)) > 0
block |= (front > 0) & ~main_near & ~water
block = cv2.morphologyEx(block.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
block = cv2.morphologyEx(block.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
n, lab = cv2.connectedComponents(block.astype(np.uint8), connectivity=4)
block = lab == np.argmax(np.bincount(lab[lab > 0])) if n > 2 else block
print('block %.1f ha' % (block.sum() * R * R / 1e4))

# --- depth: 0 on the SW limit, 12 m from 42 m on (eased), the row of flats all at full depth ----
SLOPE = 35.0     # (the row of flats from 37 m on: all on the flat)
t = np.clip(s_sw / SLOPE, 0, 1)
depth = DEPTH * (t * t * (3 - 2 * t) * 0.35 + t * 0.65)

# --- the ramp at the red circle: from the road at the block's south tip, north-east along the hedge,
# down to the floor (7 m wide, its outer side on the block's edge) -------------------------------
RAMP_W = 6.5
# (its mouth across the user's short railing piece between the hedge and the corniche, removed there;
# then along the user's railing north-east, its outer side 0.6 m inside it)
_m0, _m1 = np.array(_mc['users'][2][0]), np.array(_mc['users'][2][-1])
_u1 = np.array(_mc['users'][1])
_k = int(np.argmax(_u1[:, 0]))                                         # (the chain's east apex)
rt = _u1[_k] - _u1[-1]; rt = rt / np.linalg.norm(rt)                     # (from the mouth north-east: down)
RL = 80.0
rn = np.array([-rt[1], rt[0]])
if np.dot(np.array([-2790, 470]) - _u1[-1], rn) < 0: rn = -rn            # (into the lot)
ramp_a = (_m0 + _m1) / 2 + rn * 0.6
ramp_b = ramp_a + rt * RL
MOUTH = [(_m0 - rt * 1.5 - rn * 2).tolist(), (_m1 + rt * 1.5 - rn * 2).tolist(), (_m1 + rt * 1.5 + rn * 2).tolist(), (_m0 - rt * 1.5 + rn * 2).tolist()]
ru = (GX - ramp_a[0]) * rt[0] + (GZ - ramp_a[1]) * rt[1]
rv = (GX - ramp_a[0]) * rn[0] + (GZ - ramp_a[1]) * rn[1]
on_ramp = block & (ru >= -6) & (ru <= RL) & (rv >= -3) & (rv <= RAMP_W)
ramp_depth = DEPTH * np.clip(ru / RL, 0, 1)

# --- the stairs: down from the corniche's sidewalk by the mall's entrance (south-east side) --------
# (along the retaining wall, 3 m wide, 72 steps of 1/6 m, a landing every 24)
# its head: the block's edge cell nearest the middle of the mall's SE side, (-2796, 614)
edge = block & (cv2.dilate((~block).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
ey, ex = np.nonzero(edge & (cv2.dilate(((LAB == 4) & street_side).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0))
j = np.argmin(np.hypot(GX[ey, ex] + 2796, GZ[ey, ex] - 614))
STAIR_TOP = np.array([GX[ey[j], ex[j]], GZ[ey[j], ex[j]]])

json.dump({
    '_doc': 'tools/touche_claude/anfa_place_enterre/prep.py: the sunk block (0.5 m grid from x %g, z %g)' % (X0, Z0),
    'grid': {'x0': X0, 'z0': Z0, 'res': R, 'w': W, 'h': H}, 'depth': DEPTH,
    'yellow': Y.tolist(), 'sw_dir': SW_DIR.tolist(), 'sw_n': SW_N.tolist(), 'slope': SLOPE,
    'ramp': {'a': ramp_a.tolist(), 'b': ramp_b.tolist(), 'width': RAMP_W, 'n': rn.tolist(), 't': rt.tolist(), 'length': RL, 'mouth': MOUTH},
    'rail': RAIL.round(2).tolist(),
    'stair_top': STAIR_TOP.tolist(),
}, open(HERE / 'region.json', 'w'), indent=1)
np.save(HERE / 'block.npy', block)
np.save(HERE / 'water.npy', water)

# a control picture: the block over the aerial view, depth bands
vis = A.astype(np.uint8).copy()
tint = vis.copy(); tint[block] = (np.array([60, 60, 220]) * 0.5 + tint[block] * 0.5).astype(np.uint8)
tint[on_ramp] = (0, 200, 255)
cs, _ = cv2.findContours(block.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
cv2.drawContours(tint, cs, -1, (0, 0, 255), 2)
for dd in (2, 4, 6, 8, 10):
    m = ((depth >= dd) & block).astype(np.uint8)
    c2, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(tint, c2, -1, (255, 255, 255), 1)
cv2.circle(tint, tuple(px(Y)), 12, (0, 255, 255), 2); cv2.circle(tint, tuple(px(Z['red']['center'])), 10, (0, 0, 255), 2)
cv2.circle(tint, tuple(px(STAIR_TOP)), 6, (255, 0, 255), -1)
cv2.imwrite(str(OUT / 'plan_bloc.png'), tint)

# === geometry for build.py (blender's python has no cv2) =========================================
def to_world(c):
    return (c.reshape(-1, 2) + .5) * R + [X0, Z0]


# the outline (counter-clockwise in x, z), simplified to 0.35 m
cs, _ = cv2.findContours(block.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
c = max(cs, key=cv2.contourArea)
OUTLINE = to_world(cv2.approxPolyDP(c, 0.7, True))
if 0.5 * np.sum(OUTLINE[:, 0] * np.roll(OUTLINE[:, 1], -1) - np.roll(OUTLINE[:, 0], -1) * OUTLINE[:, 1]) < 0: OUTLINE = OUTLINE[::-1]
print('outline', len(OUTLINE), 'points')

# the floor's grid mask: the block grown 1.5 m (the floor runs on under the walls)
grown = cv2.dilate(block.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
np.save(HERE / 'grown.npy', grown)


def depth_at(x, z):
    s = (x - Y[0]) * SW_N[0] + (z - Y[1]) * SW_N[1]
    t = np.clip(s / SLOPE, 0, 1)
    return DEPTH * (t * t * (3 - 2 * t) * 0.35 + t * 0.65)


# the walls: each outline edge, its kind by what lies outside it (2 m out): the sea, the white
# railing (stays: no balustrade of ours), else the corniche's sidewalk
RAILP = RAIL
def near_rail(p):
    a, b = RAILP[:-1], RAILP[1:]; ab = b - a
    t = np.clip(((p - a) * ab).sum(1) / (ab * ab).sum(1), 0, 1)
    return np.min(np.linalg.norm(p - (a + ab * t[:, None]), axis=1))


segs = []
for i in range(len(OUTLINE)):
    a, b = OUTLINE[i], OUTLINE[(i + 1) % len(OUTLINE)]
    t = b - a; L = np.linalg.norm(t)
    if L < 1e-3: continue
    out = np.array([t[1], -t[0]]) / L                  # (counter-clockwise: the right is outside)
    m = (a + b) / 2; q = m + out * 2.0
    i_, j_ = int((q[1] - Z0) / R), int((q[0] - X0) / R)
    wet = 0 <= i_ < H and 0 <= j_ < W and water[i_, j_]
    kind = 'sea' if wet else 'rail' if near_rail(m) < 1.6 else 'road'
    segs.append({'a': a.round(3).tolist(), 'b': b.round(3).tolist(), 'kind': kind})
print('walls', {k: sum(1 for s_ in segs if s_['kind'] == k) for k in ('sea', 'rail', 'road')})

# the map's ground cut out: the outline in triangles (ear clipping; convex pieces for cutHoles)
def ears(P):
    P = [tuple(p) for p in P]; idx = list(range(len(P))); tris = []
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    def inside(p, a, b, c):
        return cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0
    guard = 0
    while len(idx) > 3 and guard < 100000:
        guard += 1; done = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = P[i0], P[i1], P[i2]
            if cross(a, b, c) <= 1e-9: continue
            if any(inside(P[j], a, b, c) for j in idx if j not in (i0, i1, i2)): continue
            tris.append([a, b, c]); idx.pop(k); done = True; break
        if not done: break
    if len(idx) == 3: tris.append([P[i] for i in idx])
    return tris


CUT = [[[round(x, 2), round(z, 2)] for x, z in t] for t in ears(OUTLINE)]
print('cut triangles', len(CUT))

# the flat part (full depth): what stands there sinks with it (map buildings, Godot models)
flat = (block & (depth_at(GX, GZ) >= DEPTH - 0.05)).astype(np.uint8)
cf, _ = cv2.findContours(flat, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
SINK = [to_world(cv2.approxPolyDP(max(cf, key=cv2.contourArea), 1.0, True)).round(2).tolist()]

# the sea's dry mask: no water drawn over the block (the ocean's fragments there discarded), nor over
# the corniche let down by it (route_pente.json: the ground there under the sea's level)
RPJ = ROOT / 'assets/anfa_place_enterre/route_pente.json'
dry_area = block.copy()
if RPJ.exists():
    rp = json.load(open(RPJ)); LP = np.array(rp['line'], float); SEG = np.diff(LP, axis=0); SL = np.linalg.norm(SEG, axis=1)
    SU = np.r_[0, np.cumsum(SL)[:-1]]; LT = SL.sum(); REACH = rp['full'] + rp['fade']
    Q = np.stack([GX.ravel(), GZ.ravel()], 1); best = np.full(len(Q), np.inf); uu = np.zeros(len(Q))
    for k in range(len(SEG)):
        t = np.clip(((Q - LP[k]) @ SEG[k]) / SL[k], 0, SL[k]); d = np.linalg.norm(LP[k] + SEG[k] / SL[k] * t[:, None] - Q, axis=1)
        m = d < best; best[m] = d[m]; uu[m] = SU[k] + t[m]
    ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    wv = rp['dip'] * ss(0, rp['ramp'], uu) * ss(0, rp['ramp'], LT - uu) * (1 - ss(rp['full'], REACH, best))
    dry_area |= (wv.reshape(GX.shape) > 0.3) & ~water
ys_, xs_ = np.nonzero(dry_area)
i0, i1, j0, j1 = max(0, ys_.min() - 4), ys_.max() + 5, max(0, xs_.min() - 4), xs_.max() + 5
dry = (dry_area[i0:i1, j0:j1] * 255).astype(np.uint8)
ASSETS = ROOT / 'assets/anfa_place_enterre'; ASSETS.mkdir(exist_ok=True)
cv2.imwrite(str(ASSETS / 'dry.png'), dry)
json.dump({'_doc': 'tools/touche_claude/anfa_place_enterre/prep.py: the sunk block and the corniche let down by it, no sea drawn there (src/ocean.js addDry)',
           'image': 'dry.png', 'minX': X0 + j0 * R, 'minZ': Z0 + i0 * R, 'sizeX': (j1 - j0) * R, 'sizeZ': (i1 - i0) * R},
          open(ASSETS / 'dry.json', 'w'), indent=1)

# the stairs: from the head on the wall, along it toward the longer straight side
k = int(np.argmin(np.linalg.norm(OUTLINE - STAIR_TOP, axis=1)))
tan = OUTLINE[(k + 3) % len(OUTLINE)] - OUTLINE[k - 3]; tan /= np.linalg.norm(tan)
inn = np.array([-tan[1], tan[0]])                     # (left of a counter-clockwise outline: inside)
STAIR = {'top': OUTLINE[k].round(3).tolist(), 'along': tan.round(5).tolist(), 'in': inn.round(5).tolist()}

reg = json.load(open(HERE / 'region.json'))
reg.update({'outline': OUTLINE.round(3).tolist(), 'walls': segs, 'cut': CUT, 'sink': SINK, 'stair': STAIR})
json.dump(reg, open(HERE / 'region.json', 'w'), indent=1)

# the models placed in Godot that go down: their box's middle in the block (releve.json), by url and
# origin (the mall's east half has its origin just past the block's corner)
from matplotlib.path import Path as MPath
BP = MPath(OUTLINE)
SINK_MODELS = []
for l in json.load(open(HERE / 'releve.json'))['landmarks']:
    if not l['matrix'] or not l['url'].startswith('assets/godot/'): continue
    x0_, x1_, _, _, z0_, z1_ = l['box']
    if x1_ - x0_ > 1000: continue                                     # (the McDonald's plate)
    if BP.contains_point(((x0_ + x1_) / 2, (z0_ + z1_) / 2)):
        SINK_MODELS.append({'url': l['url'], 'at': [round(l['matrix'][0], 2), round(l['matrix'][2], 2)]})
print('models sunk:', [(m['url'].split('/')[-1], m['at']) for m in SINK_MODELS])
reg = json.load(open(HERE / 'region.json')); reg['sinkModels'] = SINK_MODELS
json.dump(reg, open(HERE / 'region.json', 'w'), indent=1)
