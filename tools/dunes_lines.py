"""The corniche's sea-side lines, as tools/place_corniche_sw.py and
tools/place_corniche_mcdo.py lay them (numpy only, no Blender): the railing
from the Cabestan's wall past the Cascade to the police station (CORN, game
x, z, south-west to north-east), the police station's footprint, the beach
railing by the McDonald's (BEACH, north to south) and the user's lines.
Used by tools/build_dunes_corniche.py.
"""
import json, os
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def P(*a): return os.path.join(ROOT, *a)


def smooth(Q, k=5):
    R = Q.copy()
    for i in range(len(Q)):
        R[i] = Q[max(0, i - k):i + k + 1].mean(0)
    return R


def length(Q):
    return float(sum(np.linalg.norm(b - a) for a, b in zip(Q, Q[1:])))


def at(Q, s):
    for a, b in zip(Q, Q[1:]):
        L = float(np.linalg.norm(b - a))
        if s <= L: return a + (b - a) * s / L
        s -= L
    return Q[-1]


# --- tools/place_corniche_sw.py -------------------------------------------------------------
def corniche_sw():
    MK = np.load(P('assets/corniche_sw_mask.npz'))
    G, (X0, Z0) = MK['grid'], MK['origin']
    WALL_END = np.array([-2252.6, -168.6])

    def back(r, off, lo, hi, axis):
        xs = np.nonzero(r == 1)[0]
        xs = xs[(xs + off > lo) & (xs + off < hi)] if lo is not None else xs
        i = xs.min()
        while i > 0 and r[i - 1] in (2, 4): i -= 1
        return i

    def back_edge_x(x):
        c = G[:, int(x - X0)]
        zs = np.nonzero(c == 1)[0]; i = zs.min()
        while i > 0 and c[i - 1] in (2, 4): i -= 1
        return np.array([x, Z0 + i - 0.3])

    def back_edge_z(z, lo, hi):
        r = G[int(z - Z0)]
        return np.array([X0 + back(r, X0, lo, hi, 0) - 0.3, z])

    CORN = smooth(np.array([back_edge_x(x) for x in np.arange(-2478, -2252, 1.0)]))
    CORN = np.vstack([CORN, WALL_END])
    SOUTH = smooth(np.array([back_edge_z(z, -2700, -2520) for z in np.arange(330, 232, -1.0)]))
    MARK = np.array([-2563.1, 254.7])
    iM = int(np.argmin([np.linalg.norm(p - MARK) for p in SOUTH]))
    MID = smooth(np.array([back_edge_z(z, -2570, -2440) for z in np.arange(232, 86, -1.0)]))
    CORN = np.vstack([SOUTH[iM:], MID, CORN])
    L = length(CORN)
    S_CAS = L - 50.0 - 9.0
    SOUTH = SOUTH[:iM + 1]
    L2 = length(SOUTH)
    return dict(CORN=CORN, L=L, cascade=(S_CAS - 24.6, S_CAS + 9.0), SOUTH=SOUTH,
                station=(L2 - 28.0, L2))


# --- tools/place_corniche_mcdo.py -----------------------------------------------------------
def corniche_mcdo():
    MAP = json.load(open(P('assets/map/map.json')))
    try:
        from PIL import Image
        SH = np.asarray(Image.open(P('assets/map/shore.png')))
        SH = (SH[..., 0] if SH.ndim == 3 else SH).astype(np.float32)
    except ImportError:                                   # (in Blender: no PIL)
        import bpy
        im = bpy.data.images.load(P('assets/map/shore.png')); im.colorspace_settings.name = 'Non-Color'
        SH = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], -1)[::-1, :, 0] * 255.0
        bpy.data.images.remove(im)
    M_PX = MAP['size'] / SH.shape[0]

    def shore(x, z):
        u, v = (x - MAP['minX']) / M_PX - 0.5, (z - MAP['minZ']) / M_PX - 0.5
        i, j = int(np.floor(v)), int(np.floor(u))
        fu, fv = u - j, v - i
        s = SH[i:i + 2, j:j + 2]
        return (s[0, 0] * (1 - fu) + s[0, 1] * fu) * (1 - fv) + (s[1, 0] * (1 - fu) + s[1, 1] * fu) * fv

    def coast(z):
        x = -2400.0
        while shore(x, z) < 0.5: x -= 0.25
        return np.array([x, z])

    left = lambda t: np.array([-t[1], t[0]])
    C = smooth(np.array([coast(z) for z in np.arange(245.0, 440.0, 1.0)]), 6)
    B = []
    for i, p in enumerate(C):
        a, b = C[max(0, i - 3)], C[min(len(C) - 1, i + 3)]
        n = left((b - a) / np.linalg.norm(b - a))
        if n[0] < 0: n = -n
        B.append(p + n * 4.0)
    B = np.array(B)
    GAPS = np.array(json.load(open(P('tools/corniche_mcdo_gaps.json')))['gaps'])
    B[:, 0] -= np.clip(np.interp(B[:, 1], GAPS[:, 0], GAPS[:, 1]) - 5.0, 0, None)
    B = smooth(B, 12)
    U = json.load(open(P('tools/corniche_mcdo_user.json')))
    users = []
    for c in U['chains']:
        pts = [g['a'] for g in c if g['a'][0] < 0] + ([c[-1]['b']] if c[-1]['a'][0] < 0 else [])
        if len(pts) > 1: users.append(np.array(pts))
    return dict(BEACH=B, users=users)


if __name__ == '__main__':
    a, b = corniche_sw(), corniche_mcdo()
    print(len(a['CORN']), a['L'], a['cascade'], a['station'], b['BEACH'][[0, -1]], [u[[0, -1]] for u in b['users']])
