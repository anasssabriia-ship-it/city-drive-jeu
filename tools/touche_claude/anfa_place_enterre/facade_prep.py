"""The green line's garden frontage (the user's mark, 2026-10-31, after the reference board of the mall's
street front): its path on the walls 21..76 of region.json, smoothed, sampled each metre, and the room
free on each sample before the sunk mall's models (their points, mallpts.npy, from mallpts.py).
Writes facade.json for build.py."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
REG = json.loads((HERE / 'region.json').read_text())
FIRST, LAST = 21, 76
W = REG['walls'][FIRST:LAST + 1]
P = np.array([w['a'] for w in W] + [W[-1]['b']], float)
# ...and on to the Megarama railing's end (the user's red arrow, 2026-10-31: one continuous front),
# its last stretch tapered to that railing's garden wall (3.5 m behind it, 3.2 m high)
JOIN = np.array([-3030.3, 819.6])
P = np.vstack([P, P[-1] + (JOIN - P[-1]) * 0.5, JOIN])
L_WALLS = float(np.linalg.norm(np.diff(np.array([w['a'] for w in W] + [W[-1]['b']], float), axis=0), axis=1).sum())


def dp(P, eps):
    if len(P) < 3: return P
    a, b = P[0], P[-1]; t = b - a; L = np.linalg.norm(t)
    d = np.abs(np.cross(t, P - a)) / L if L > 0 else np.linalg.norm(P - a, axis=1)
    i = int(d.argmax())
    if d[i] <= eps: return np.array([a, b])
    return np.vstack([dp(P[:i + 1], eps)[:-1], dp(P[i:], eps)])


P = dp(P, 0.8)
for _ in range(3):                                     # Chaikin, the ends kept
    Q = [P[0]]
    for a, b in zip(P[:-1], P[1:]): Q += [a * .75 + b * .25, a * .25 + b * .75]
    Q.append(P[-1]); P = np.array(Q)
seg = np.linalg.norm(np.diff(P, axis=0), axis=1); U = np.r_[0, np.cumsum(seg)]
us = np.linspace(0, U[-1], int(U[-1] / 1.0) + 1)
S = np.c_[np.interp(us, U, P[:, 0]), np.interp(us, U, P[:, 1])]
T = np.gradient(S, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
OUT = np.c_[T[:, 1], -T[:, 0]]                          # (the outline counter-clockwise: outside on the right)

# room before the mall: its points over a height, by their projection on the inward normal (1.5 m aside)
M = np.load(sys.argv[1])


def room(lo):
    pts = M[M[:, 1] > lo][:, [0, 2]]; tree = cKDTree(pts); r = np.full(len(S), 99.0)
    for i, (p, o) in enumerate(zip(S, OUT)):
        idx = tree.query_ball_point(p - o * 10, 13.0)
        if not idx: continue
        d = pts[idx] - p; inward = -(d @ o); lateral = np.abs(d @ T[i])
        sel = (lateral < 1.5) & (inward > -0.5)
        if sel.any(): r[i] = float(inward[sel].min())
    return r


ROOM_HI = room(-2.0)          # what stands up to the street (the garden's own level)
ROOM_LO = room(-11.3)         # anything over the pit's floor (the garden's wall down to it)

# the stairs (build.py: along the wall from its head, 2 m landing, 61 steps, 2 landings): no garden over them
ST = REG['stair']; s_top = np.array(ST['top'])
stair_u = float(us[np.linalg.norm(S - s_top, axis=1).argmin()])
RP_ = json.loads((HERE.parents[2] / 'assets/anfa_place_enterre/route_pente.json').read_text())
_L = np.array(RP_['line'], float); _D = np.diff(_L, axis=0); _S = np.linalg.norm(_D, axis=1); _U = np.r_[0, np.cumsum(_S)[:-1]]


def _ss(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)


def warp(p):
    t = np.clip(((p - _L[:-1]) * _D).sum(1) / _S, 0, _S); f = _L[:-1] + _D / _S[:, None] * t[:, None]
    d = np.linalg.norm(f - p, axis=1); k = int(d.argmin()); u = _U[k] + t[k]
    return RP_['dip'] * _ss(0, RP_['ramp'], u) * _ss(0, RP_['ramp'], _S.sum() - u) * (1 - _ss(RP_['full'], RP_['full'] + RP_['fade'], d[k]))


n_steps = int(round((0.2 - warp(s_top) + REG['depth']) * 6))                 # (as build.py: 1/6 m each, landing every 24)
STAIR = (stair_u - 0.6, stair_u + 2.0 + n_steps * 0.30 + (n_steps // 24) * 1.3 + 0.6)

# the garden's width: the room up to the street less 0.4 m, 7.2 m at most, 1 m at least, eased
WMAX = 7.2
w = np.clip(ROOM_HI - 0.4, 1.0, WMAX)
k = 6
w = np.array([w[max(0, i - k):i + k + 1].min() for i in range(len(w))])
w = np.convolve(np.pad(w, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), mode='valid')
w = np.minimum(w, np.clip(ROOM_HI - 0.3, 0.6, WMAX))
# the join: from the pit's corner on, down to 3.85 m (the wall 3.5 m in, as the railing's garden wall)
u_join = float(us[np.linalg.norm(S - np.array(W[-1]['b']), axis=1).argmin()])
taper = np.clip((us - u_join) / max(1.0, us[-1] - u_join), 0, 1)
taper = taper * taper * (3 - 2 * taper)
w = w * (1 - taper) + 3.85 * taper
# down to the floor where nothing of the mall stands there, else a 1.2 m fascia (cantilevered)
deep = ROOM_LO > w + 0.3
deep = np.array([deep[max(0, i - 4):i + 5].all() for i in range(len(deep))])   # (no flicker: deep on 9 m at least)
in_stair = (us > STAIR[0]) & (us < STAIR[1])
json.dump({'_doc': __doc__, 'walls': [FIRST, LAST], 'u': us.round(3).tolist(), 'p': S.round(3).tolist(),
           'out': OUT.round(5).tolist(), 'w': w.round(3).tolist(), 'deep': deep.tolist(),
           'stair': in_stair.tolist(), 'taper': taper.round(3).tolist(), 'stair_u': [round(stair_u, 2), *STAIR],
           'room_hi': ROOM_HI.round(2).tolist(), 'room_lo': ROOM_LO.round(2).tolist()}, open(HERE / 'facade.json', 'w'))
print('length %.0f m' % U[-1], 'stairs u %.1f..%.1f' % STAIR)
for i in range(0, len(S), 10): print(int(us[i]), 'w %.1f' % w[i], 'deep' if deep[i] else 'fascia', 'STAIR' if in_stair[i] else '')
