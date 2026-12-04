"""The white wall from the Opera to the building before the hotel Val d'Anfa (the user's marks of
2026-11-01 over the aerial captures 02 and 07): its line, the sawtooth hall (Codex's
halle_dents_de_scie, the pink zone) set in it, the open garden of California palms (the green mark).

- the line: the user's red marks read off the captures (marks: SIFT onto them, rays to the ground)
  as control points, joined by the avenue between them (the user: one continuous wall), sampled
  each metre and set on the back edge of the map's sidewalk (the tiles' sidewalks and roads, as
  tools/place_garde_corps_arbres.py), the lot side; where no sidewalk is near, the user's line;
- glued to the Opera (its corner) and to the hall: the hall's street facade on that edge between
  the Opera and the roundabout, its NW gable toward the Opera, the wall stopping at its corners
  and going on from its back SE corner, south along the garden to the avenue;
- the garden: the green mark (lawn), Washingtonias (palm_la_free) on it.

    python3 tools/touche_claude/opera_val_anfa/plan.py   ->   plan.json
"""
import json, math, os, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
import glb_reader

# --- the user's line (game x, z) ---------------------------------------------------------------------
OPERA_CORNER = np.array([-3436.0, 871.5])
HALL_LEN, HALL_W = 64.28, 17.37
A = [OPERA_CORNER, [-3405, 886], [-3375, 902]]                  # (Opera -> the hall, along the road)
HALL_END = np.array([-3313.0, 935.0])                             # (its SE end on the street edge, the pink mark's)
B = [[-3322, 960], [-3335, 978], [-3346, 992]]                    # (from its back SE corner south to the avenue)
C = [[-3346, 992], [-3420, 1030], [-3537, 1150], [-3700, 1232], [-3850, 1300], [-4003.5, 1363.5]]   # (the avenue)
D = [[-4003.5, 1363.5], [-4043, 1382.4], [-4081.6, 1393.0], [-4099, 1388.2], [-4116.7, 1351.6], [-4123.5, 1340.5]]
GARDEN = [[-3312, 944], [-3290, 952], [-3263, 970], [-3285, 977.5], [-3317, 976]]

# --- the map's sidewalks and roads, rasterised (4 px a metre) --------------------------------------------
K = 4
pts = np.array(A + B + C + D + [HALL_END], float)
lo_, hi_ = pts.min(0) - 40, pts.max(0) + 40
X0, Z0 = np.floor(lo_); X1, Z1 = np.ceil(hi_)
W_, H_ = int((X1 - X0) * K), int((Z1 - Z0) * K)
walk = np.zeros((H_, W_), bool); road = np.zeros((H_, W_), bool)
names = {f'tile_{int(math.floor(x / 1000))}_{-int(math.floor(z / 1000)) - 1}' for x in np.arange(X0, X1 + 1000, 1000) for z in np.arange(Z0, Z1 + 1000, 1000)}
for t in sorted(names):
    path = ROOT / f'assets/casablanca_tiles/{t}.glb'
    if not path.exists(): continue
    for name, parts in glb_reader.read_meshes(str(path)).items():
        target = walk if name == 'sidewalks' else road if 'roads' in name else None
        if target is None: continue
        for _, pos, idx in parts:
            tris = pos[idx][:, :, [0, 2]]
            keep = (tris[:, :, 0].max(1) >= X0) & (tris[:, :, 0].min(1) <= X1) & (tris[:, :, 1].max(1) >= Z0) & (tris[:, :, 1].min(1) <= Z1)
            for tri in tris[keep]:
                lo = np.clip(np.floor((tri.min(0) - [X0, Z0]) * K).astype(int), 0, [W_ - 1, H_ - 1])
                hi = np.clip(np.ceil((tri.max(0) - [X0, Z0]) * K).astype(int), 0, [W_ - 1, H_ - 1])
                ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
                px = np.dstack([xs + 0.5, ys + 0.5]) / K + [X0, Z0]
                a, b, c = tri
                d = lambda p, q, r: (p[..., 0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[..., 1] - r[1])
                d1, d2, d3 = d(px, a, b), d(px, b, c), d(px, c, a)
                ins = ~(((d1 < 0) | (d2 < 0) | (d3 < 0)) & ((d1 > 0) | (d2 > 0) | (d3 > 0)))
                target[ys[ins], xs[ins]] = True
walk &= ~road
print('tiles', sorted(names), 'sidewalk cells', int(walk.sum()))


def cell(p):
    j, i = int((p[0] - X0) * K), int((p[1] - Z0) * K)
    if 0 <= i < H_ and 0 <= j < W_: return (2 if road[i, j] else 1 if walk[i, j] else 0)
    return 0


def resample(P, step=1.0):
    P = np.array(P, float); seg = np.linalg.norm(np.diff(P, axis=0), axis=1); U = np.r_[0, np.cumsum(seg)]
    us = np.linspace(0, U[-1], max(2, int(U[-1] / step) + 1))
    return np.c_[np.interp(us, U, P[:, 0]), np.interp(us, U, P[:, 1])]


def snap(P, reach=14.0):
    """Each point onto the lot-side edge of the sidewalk nearest across the line (+ the side of the road)."""
    S = resample(P)
    if len(S) > 30:                                                 # (corners rounded over ~15 m)
        for _ in range(4): S[1:-1] = (S[:-2] + S[1:-1] * 2 + S[2:]) / 4
        for _ in range(6): S[7:-7] = np.array([S[i - 7:i + 8].mean(0) for i in range(7, len(S) - 7)])
    T = np.gradient(S, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.c_[-T[:, 1], T[:, 0]]
    out, side, ok = [], [], []
    for p, n in zip(S, N):
        best = None
        for sgn in (1, -1):
            ts = np.arange(-reach, reach, 0.25)
            cls = np.array([cell(p + sgn * n * t) for t in ts])
            hit = np.nonzero(cls == 2)[0]                      # (the road, nearest the line)
            if not len(hit): continue
            k = hit[np.abs(ts[hit]).argmin()]
            # back from the road away from it (toward -t) through the sidewalk to the lot
            j = k
            while j > 0 and cls[j - 1] != 0: j -= 1
            if cls[k] == 2 and j < k and cls[j:k].any():
                cand = p + sgn * n * (ts[j] - 0.3)
                if best is None or abs(ts[j]) < best[1]: best = (cand, abs(ts[j]), sgn * n)
        if best is None: out.append(np.nan); ok.append(False)
        else: out.append(float(np.dot(best[0] - p, n))); ok.append(True)
    off = np.array(out)
    # (the offset across the line filtered: a median over 21 m drops the jumps at the crossings, the gaps
    # without a sidewalk take their neighbours'; then a running mean over 9 m)
    med = np.array([np.nanmedian(off[max(0, i - 20):i + 21]) if np.isfinite(off[max(0, i - 20):i + 21]).any() else 0.0 for i in range(len(off))])
    good = np.isfinite(off) & (np.abs(off - med) < 1.0)
    off = np.where(good, off, med)
    for _ in range(3): off = np.array([off[max(0, i - 8):i + 9].mean() for i in range(len(off))])   # (no step: one continuous wall)
    return S + N * off[:, None], None, np.array(ok)


# --- the hall: its street facade on the snapped edge of the road from the Opera to the roundabout ---------
FA, _, okA = snap([A[-1], HALL_END.tolist()])
d_hall = FA[-1] - FA[0]; d_hall /= np.linalg.norm(d_hall)
street_n = np.array([d_hall[1], -d_hall[0]])                       # (the road NE of the line)
if np.dot(street_n, np.array([-3360.0, 900.0]) - FA[0]) < 0: street_n = -street_n
H_SE = FA[-1]                                                       # (its SE street corner)
H_NW = H_SE - d_hall * HALL_LEN
H_SE_BACK = H_SE - street_n * HALL_W
# model (Codex): origin at the front facade's middle, the building toward -z (GLB), front +z; its long
# side +x/-x. In the game: the front (NW gable, the windows' block) faces the Opera, the side +x on the street
front_mid = H_NW - street_n * HALL_W / 2
fwd = -d_hall                                                       # (the model's +z: out of its front)
xax = np.array([fwd[1], -fwd[0]])                                   # (model +x, game: right of the front facing out)
if np.dot(xax, street_n) < 0: flip = True; xax = -xax
else: flip = False
yaw = math.atan2(fwd[0], fwd[1])
hall = {'front_mid': front_mid.round(3).tolist(), 'yaw': yaw, 'mirror_x': flip,
        'corners': [H_NW.tolist(), H_SE.tolist(), H_SE_BACK.tolist(), (H_NW - street_n * HALL_W).tolist()]}

# --- the wall: Opera -> the hall's NW street corner; the hall's SE back corner -> south -> avenue -> Val d'Anfa
W1, s1, ok1 = snap([A[1], H_NW.tolist()])
W1[-1] = H_NW
W1 = np.vstack([resample([OPERA_CORNER.tolist(), W1[0].tolist()]), W1[1:]])    # (straight from the Opera's corner, over the path)
W2 = resample([H_SE_BACK.tolist()] + B)                               # (along the garden: the user's line)
W3, s3, ok3 = snap(C + D[1:])
W3[-1] = np.array(D[-1])
# straight where the avenue's edge is straight but a side street's sidewalk pulled the snap aside
# (the user's arrow, 2026-11-01: the bulge at x -3400..-3430): onto the line, eased over 6 m at its ends
for a_, b_ in [((-3346.0, 992.0), (-3460.0, 1080.8))]:
    a_, b_ = np.array(a_), np.array(b_); t_ = b_ - a_; L_ = np.linalg.norm(t_); t_ /= L_
    for i, q in enumerate(W3):
        u_ = float(np.dot(q - a_, t_))
        if -6 < u_ < L_ + 6:
            w_ = min(1.0, (u_ + 6) / 6, (L_ + 6 - u_) / 6)
            W3[i] = q * (1 - w_) + (a_ + t_ * np.clip(u_, 0, L_)) * w_
runs = [W1, np.vstack([W2, W3[1:]])]
# openings where a street or a path crosses the line (the wall at the sidewalks' back edge: lot there)
def gaps(R):
    T = np.gradient(R, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    g = np.array([cell(p) != 0 for p in R])
    g = np.array([g[max(0, i - 2):i + 3].any() for i in range(len(g))])          # (1.5 m either side)
    g[:3] = False; g[-3:] = False
    # (none after all: the user, 2026-11-01, « ne mets pas les routes en considération, on va les supprimer »)
    return [False] * len(R)
print('wall runs', [round(float(np.linalg.norm(np.diff(r, axis=0), axis=1).sum()), 1) for r in runs],
      'snapped %d/%d' % (int(ok1.sum() + ok3.sum()), len(ok1) + len(ok3)))
# (the street side of each point of the runs, for the wall's faces: from the sidewalk side out)
def streetside(R):
    T = np.gradient(R, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]
    sgn = []
    for p, n in zip(R, N):
        a = sum(cell(p + n * t) for t in np.arange(0.5, 12, 0.5)); b = sum(cell(p - n * t) for t in np.arange(0.5, 12, 0.5))
        sgn.append(1 if a >= b else -1)
    sgn = np.array(sgn); s = 1 if (sgn > 0).sum() >= (sgn < 0).sum() else -1
    return (N * s).round(4).tolist()

palms = []
G = np.array(GARDEN); rng = np.random.default_rng(1101)
def inside(poly, x, z):
    c = False
    for i in range(len(poly)):
        (x1, z1), (x2, z2) = poly[i], poly[i - 1]
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1: c = not c
    return c
for x in np.arange(G[:, 0].min() + 3, G[:, 0].max() - 2, 7.0):
    for z in np.arange(G[:, 1].min() + 3, G[:, 1].max() - 2, 7.0):
        q = np.array([x, z]) + rng.uniform(-1.5, 1.5, 2)
        if inside(G, *q): palms.append(['palm_la_tall_free' if rng.random() < .35 else 'palm_la_free', round(float(q[0]), 2), 0.12, round(float(q[1]), 2), round(float(rng.uniform(0, 6.28)), 3)])

json.dump({'_doc': __doc__, 'runs': [r.round(3).tolist() for r in runs], 'gaps': [gaps(r) for r in runs], 'street': [streetside(r) for r in runs],
           'hall': hall, 'garden': GARDEN, 'palms': palms}, open(HERE / 'plan.json', 'w'))
print('hall front', hall['front_mid'], 'yaw %.3f' % yaw, 'mirror', flip, '| palms', len(palms))
