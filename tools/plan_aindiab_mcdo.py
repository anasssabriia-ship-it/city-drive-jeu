"""The block by the police station at Ain Diab's corner where the user wants a McDonald's (2026-11-02, the user's
maps: red the McDonald's, green the green wall closing the block all round, blue the police station left alone,
yellow the steel balls on the sidewalk in front of the hedge; the little roads inside the block removed), for
tools/build_aindiab_mcdo.py. The block lies between two streets (assets/roads.json, coordinates in dm):
  - the coast road round its north and west, on south to where it meets the diagonal street (edges 8586-8497,
    8497-8498);
  - the diagonal street on its south-east (edges 8588-8590, 8590-8589, 8589-8496 major, 8496-8498);
everything between them is the block (its little loop, the parallel road, the police station's dead end: gone).
Each street's sidewalk's back edge on the block's side, read off the tiles (0.25 m raster) across the street's
middle line every metre (off the road, then off its sidewalk); where another road comes in (the little ones
now gone) it is interpolated, and the sidewalk carried over their mouths ('mouths'). Then:
  - zone: the two back edges, joined at the south-west tip, round the police station's footprint (1 m off);
  - hedge: the zone's edge 0.7 m in, every metre, with its outward normal, all round but by the police station;
  - balls: on the diagonal street's sidewalk, 0.45 m off its curb, every 2.6 m.

    python3 tools/plan_aindiab_mcdo.py tools/aindiab_mcdo_plan.json
"""
import sys, os, json, math
import numpy as np
import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb_reader

out = sys.argv[1]
X0, X1, Z0, Z1, K = -4240.0, -4040.0, 880.0, 1080.0, 4
W_, H_ = int((X1 - X0) * K), int((Z1 - Z0) * K)
road = np.zeros((H_, W_), np.uint8); walk = np.zeros((H_, W_), np.uint8)
for t in ('tile_-5_-1', 'tile_-5_-2', 'tile_-4_-1', 'tile_-4_-2'):
    path = f'assets/casablanca_tiles/{t}.glb'
    if not os.path.exists(path): continue
    for name, parts in glb_reader.read_meshes(path).items():
        grid = walk if name == 'sidewalks' else road if 'roads' in name else None
        if grid is None: continue
        for _, pos, idx in parts:
            for tri in pos[idx][:, :, [0, 2]]:
                if tri[:, 0].max() < X0 or tri[:, 0].min() > X1 or tri[:, 1].max() < Z0 or tri[:, 1].min() > Z1: continue
                cv2.fillPoly(grid, [np.round((tri - [X0, Z0]) * K).astype(np.int32)], 1)
SITE = np.array([-4151.5, 964.0])                        # (the user's red square's middle)
# the police station placed in Godot (commissariat_3d_v2 at -4081, 940): its footprint, left alone
POLICE_FP = np.array([[-4077.4, 927.9], [-4079.0, 942.0], [-4090.6, 939.0], [-4086.7, 924.1]])
POLICE = POLICE_FP.mean(0)


def at(grid, p):
    j, i = int((p[0] - X0) * K), int((p[1] - Z0) * K)
    return 0 <= i < H_ and 0 <= j < W_ and grid[i, j] > 0


R = json.load(open('assets/roads.json'))


def chain(pairs, major=None):
    pts = []
    for a_, b_ in pairs:
        e = next(e for e in R['edges'] if {e[0], e[1]} == {a_, b_} and (major is None or e[3] == major))
        q = np.c_[np.array(e[5::2]), np.array(e[6::2])] / 10.0
        if e[0] != a_: q = q[::-1]
        pts += list(q if not pts else q[1:])
    P = np.array(pts)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    u = np.arange(0, S[-1], 1.0)
    L = np.c_[np.interp(u, S, P[:, 0]), np.interp(u, S, P[:, 1])]
    # (smoothed, 7 m: the short edges at the crossings turned the normals along the street)
    L = np.array([L[max(0, k - 7):k + 8].mean(0) if 7 <= k < len(L) - 7 else L[k] for k in range(len(L))])
    T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    return L, T


def back_edge(L, T, toward):
    """Across the street from its middle toward the block: (curb, back edge, open) every metre; open where a road
    goes on past the sidewalk (a little road's mouth): there both interpolated from the others."""
    Nn = np.c_[-T[:, 1], T[:, 0]]
    Nn *= np.sign(np.einsum('ij,ij->i', toward(L) - L, Nn))[:, None]
    cu, bk, op = [], [], []
    for p, n in zip(L, Nn):
        m = 0.0
        while m < 25 and at(road, p + n * m): m += 0.25
        c_ = m
        while m < 25 and at(walk, p + n * m) and not at(road, p + n * m): m += 0.25
        cu.append(c_); bk.append(m)
        op.append(c_ > 9.0 or at(road, p + n * (m + 0.5)) or m - c_ > 7.0 or m - c_ < 0.75)
    cu, bk, op = np.array(cu), np.array(bk), np.array(op)
    # (at the crossings the march runs off into the other street: far off the usual, dropped too)
    med = lambda a: np.array([np.median(a[max(0, k - 10):k + 11]) for k in range(len(a))])
    op = op | (np.abs(cu - med(cu)) > 1.5) | (np.abs(bk - med(bk)) > 1.5)
    for _ in range(2):                                      # (widened by 2 m each side)
        op = op | np.roll(op, 1) | np.roll(op, -1)
    i = np.arange(len(L)); ok = ~op
    cu_i = np.interp(i, i[ok], cu[ok]); bk_i = np.interp(i, i[ok], bk[ok])
    cu_i = np.array([cu_i[max(0, k - 2):k + 3].mean() for k in range(len(cu_i))])
    bk_i = np.array([bk_i[max(0, k - 2):k + 3].mean() for k in range(len(bk_i))])
    return L, Nn, cu_i, bk_i, op


# the coast road, police station end first, then round west and south to the diagonal street's meeting
CL, CT = chain([(8586, 8497), (8497, 8498)])
coast = back_edge(CL, CT, lambda L: SITE + 0 * L)
# (its south part: toward the diagonal street, not the McDonald's)
DL, DT = chain([(8588, 8590), (8590, 8589), (8589, 8496), (8496, 8498)], major=1)
from scipy.spatial import cKDTree
dtree = cKDTree(DL)


def toward_block(L):
    t = np.tile(SITE, (len(L), 1)).astype(float)
    far = L[:, 1] > 995.0                                    # (the strip down to the tip: between the two streets)
    if far.any():
        _, k = dtree.query(L[far]); t[far] = DL[k]
    return t


coast = back_edge(CL, CT, toward_block)
diag = back_edge(DL, DT, lambda L: np.array([cKDTree(CL).data[cKDTree(CL).query(q)[1]] for q in L]))
cb = coast[0] + coast[1] * coast[3][:, None]                 # (back edge points)
db = diag[0] + diag[1] * diag[3][:, None]
# the two back edges meet at the south-west tip: each cut where it comes nearest the other
dc, kd = cKDTree(db).query(cb)
tip_c = int(np.argmin(np.where(np.arange(len(cb)) > len(cb) // 2, dc, 1e9)))
tip_d = int(kd[tip_c])
cb_, db_ = cb[:tip_c + 1], db[:tip_d + 1]
ZONE = np.vstack([cb_, db_[::-1]])                          # (police end -> round -> tip -> diagonal back up)


def in_poly(p, P):
    c = False
    for (x1, z1), (x2, z2) in zip(P, np.roll(P, -1, 0)):
        if (z1 > p[1]) != (z2 > p[1]) and p[0] < x1 + (p[1] - z1) * (x2 - x1) / (z2 - z1): c = not c
    return c


def dist_poly(p, P):
    d = min(np.linalg.norm(p - (a + np.clip(np.dot(p - a, b - a) / np.dot(b - a, b - a), 0, 1) * (b - a))) for a, b in zip(P, np.roll(P, -1, 0)))
    return 0.0 if in_poly(p, P) else d


ZONE = np.array([q for q in ZONE if dist_poly(q, POLICE_FP) > 1.0])
ZONE = cv2.approxPolyDP(np.round(ZONE * 100).astype(np.int32).reshape(-1, 1, 2), 30, True)[:, 0, :] / 100.0
area = 0.5 * abs(np.dot(ZONE[:, 0], np.roll(ZONE[:, 1], 1)) - np.dot(ZONE[:, 1], np.roll(ZONE[:, 0], 1)))
print('zone %d points, %.0f m2' % (len(ZONE), area))

# the hedge: the zone's two street sides, 0.7 m in (its normal: out of the block), all along, short of the police station
hedge = []
for (L_, Nn, cu, bk, op), n_end in ((coast, tip_c), (diag, tip_d)):
    for k in range(n_end + 1):
        q = L_[k] + Nn[k] * (bk[k] + 0.7)
        if dist_poly(q, POLICE_FP) < 1.6: continue
        hedge.append([round(float(q[0]), 2), round(float(q[1]), 2), round(float(-Nn[k][0]), 3), round(float(-Nn[k][1]), 3), 1])
# the sidewalk carried over the little roads' mouths, from the curb to the back edge
mouths = []
for (L_, Nn, cu, bk, op), n_end in ((coast, tip_c), (diag, tip_d)):
    for k in range(n_end + 1):
        if op[k]: mouths.append([(L_[k] + Nn[k] * cu[k]).round(2).tolist(), (L_[k] + Nn[k] * bk[k]).round(2).tolist()])
# the balls along the diagonal street
balls, last = [], -9
L_, Nn, cu, bk, op = diag
for k in range(tip_d + 1):
    q = L_[k] + Nn[k] * (cu[k] + 0.45)
    if dist_poly(q, POLICE_FP) < 4.0 or k - last < 2.6: continue
    balls.append([round(float(q[0]), 2), round(float(q[1]), 2)]); last = k
print('hedge %d m, mouths %d m, balls %d' % (len(hedge), len(mouths), len(balls)))
json.dump({'_doc': open(__file__).read().split('"""')[1].strip().splitlines()[0], 'site': SITE.tolist(), 'police': POLICE.tolist(),
           'police_footprint': POLICE_FP.tolist(), 'zone': [[round(float(x), 2), round(float(z), 2)] for x, z in ZONE],
           'outline': [[round(float(x), 2), round(float(z), 2)] for x, z in ZONE],
           'hedge': hedge, 'mouth': mouths, 'balls': balls}, open(out, 'w'))
if os.environ.get('PLAN_PNG'):
    img = np.dstack([road * 90 + walk * 170, road * 90 + walk * 170, road * 90 + walk * 170]).astype(np.uint8)
    cv2.fillPoly(img, [np.round((ZONE - [X0, Z0]) * K).astype(np.int32)], (0, 70, 0))
    for x, z, *_ in hedge: cv2.circle(img, (int((x - X0) * K), int((z - Z0) * K)), 2, (0, 255, 0), -1)
    for a, b in mouths: cv2.line(img, tuple(int(v) for v in (np.array(a) - [X0, Z0]) * K), tuple(int(v) for v in (np.array(b) - [X0, Z0]) * K), (200, 200, 255), 1)
    for x, z in balls: cv2.circle(img, (int((x - X0) * K), int((z - Z0) * K)), 3, (0, 255, 255), -1)
    cv2.polylines(img, [np.round((POLICE_FP - [X0, Z0]) * K).astype(np.int32)], True, (255, 0, 0), 2)
    cv2.imwrite(os.environ['PLAN_PNG'], img)
