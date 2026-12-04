"""The corner building of tools/build_immeuble_angle.py (assets/models8/
immeuble_angle.glb) bent so that its front follows the sidewalk's back edge
by the Megarama roundabout, as the user drew it (2026-10-25: « en demi
cercle, la forme du trottoir »): from the street running west, round the
roundabout, down the avenue south-east.

The sidewalk's back edge is read off the game tiles (a 0.25 m raster of
their 'sidewalks' against the rest), ordered round a point inside the lot.
Each vertex of the model is given its place along its own front (the two
wings: 45 m left = east, 55 m right = west, the corner between) and its
distance in front of it; the corner is set where the edge is nearest the
building's former corner, each wing laid along the edge at its real length.

    blender -b --python tools/bend_immeuble_angle.py -- assets/immeuble_angle_courbe.glb

Writes <out>.glb (game coordinates: a landmark at the origin) and <out>.json
(replace, noTrees: what stands under it).
"""
import sys, os, json, math
import numpy as np
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.abspath('tools'))
import glb_reader

out = sys.argv[sys.argv.index('--') + 1]
SRC = os.path.abspath('assets/models8/immeuble_angle.glb')
LAY = json.load(open('assets/models8/immeuble_angle/layout.json'))
OLD_CORNER = np.array([-3259.07, 1008.99])       # where the user had put its corner (Godot)
INSIDE = np.array([-3275.0, 1060.0])              # a point in the lot, to order the edge round
X0, X1, Z0, Z1, K = -3320.0, -3200.0, 990.0, 1060.0, 4
BACK = 0.3                                        # the front, behind the sidewalk's edge

# --- The sidewalk's back edge -------------------------------------------------------------------------
W_, H_ = int((X1 - X0) * K), int((Z1 - Z0) * K)
walk = np.zeros((H_, W_), bool)
road = np.zeros((H_, W_), bool)
for t in ('tile_-4_-1', 'tile_-4_-2'):
    for name, parts in glb_reader.read_meshes(f'assets/casablanca_tiles/{t}.glb').items():
        target = walk if name == 'sidewalks' else road if 'roads' in name else None
        if target is None: continue
        for _, pos, idx in parts:
            for tri in pos[idx][:, :, [0, 2]]:
                if tri[:, 0].max() < X0 or tri[:, 0].min() > X1 or tri[:, 1].max() < Z0 or tri[:, 1].min() > Z1: continue
                lo = np.floor((tri.min(0) - [X0, Z0]) * K).astype(int); hi = np.ceil((tri.max(0) - [X0, Z0]) * K).astype(int)
                lo = np.clip(lo, 0, [W_ - 1, H_ - 1]); hi = np.clip(hi, 0, [W_ - 1, H_ - 1])
                ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
                px = np.dstack([xs + 0.5, ys + 0.5]) / K + [X0, Z0]
                a, b, c = tri
                d = lambda p, q, r: (p[..., 0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[..., 1] - r[1])
                d1, d2, d3 = d(px, a, b), d(px, b, c), d(px, c, a)
                ins = ~(((d1 < 0) | (d2 < 0) | (d3 < 0)) & ((d1 > 0) | (d2 > 0) | (d3 > 0)))
                target[ys[ins], xs[ins]] = True
walk &= ~road
lot = ~walk & ~road
# edge pixels: sidewalk next to the lot, on the lot's side (the one INSIDE is in)
nb = np.zeros_like(walk)
for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    nb |= np.roll(np.roll(lot, dy, 0), dx, 1)
edge = walk & nb
ys, xs = np.nonzero(edge)
P = np.c_[xs + 0.5, ys + 0.5] / K + [X0, Z0]
# keep the edge facing INSIDE: per angle round it, the nearest edge point
ang = np.arctan2(P[:, 1] - INSIDE[1], P[:, 0] - INSIDE[0])
bins = np.round(ang / math.radians(0.5)).astype(int)
best = {}
for i, b in enumerate(bins):
    r = np.linalg.norm(P[i] - INSIDE)
    if b not in best or r < best[b][0]: best[b] = (r, i)
order = sorted(best)
E = np.array([P[best[b][1]] for b in order])
# the run from the street west to the avenue south-east: angles -150..-5 deg
a_e = np.degrees(np.arctan2(E[:, 1] - INSIDE[1], E[:, 0] - INSIDE[0]))
E = E[(a_e > -150) & (a_e < -5)]
# smoothed, every 0.5 m, set back BACK m into the lot
def resample(Q, step=0.5):
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    s = np.arange(0, S[-1], step)
    return np.c_[np.interp(s, S, Q[:, 0]), np.interp(s, S, Q[:, 1])]
E = resample(E)
for _ in range(3):
    E = np.array([E[max(0, i - 6):i + 7].mean(0) for i in range(len(E))])
E = resample(E)
T = np.gradient(E, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
Nrm = np.c_[-T[:, 1], T[:, 0]]
if np.dot(Nrm[len(E) // 2], INSIDE - E[len(E) // 2]) > 0: Nrm = -Nrm       # (toward the street)
E = E - Nrm * BACK
S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))])
print('EDGE %.0f m from (%.0f, %.0f) to (%.0f, %.0f)' % (S[-1], *E[0], *E[-1]))

# the corner: the edge's point nearest where it was; the wings each way at their length
ic = int(np.argmin(np.linalg.norm(E - OLD_CORNER, axis=1)))
sc = S[ic]
LEN_L, LEN_R = LAY['LEN']['L'], LAY['LEN']['R']
east_is_end = np.linalg.norm(E[-1] - [-3200, 1060]) < np.linalg.norm(E[0] - [-3200, 1060])
print('corner at (%.1f, %.1f), s %.1f of %.1f; room east %.1f, west %.1f' % (*E[ic], sc, S[-1], S[-1] - sc if east_is_end else sc, sc if east_is_end else S[-1] - sc))


def frame(s):
    s = min(max(s, 0), S[-1])
    i = min(int(np.searchsorted(S, s, side='right') - 1), len(S) - 2)
    f = (s - S[i]) / max(1e-9, S[i + 1] - S[i])
    p = E[i] * (1 - f) + E[i + 1] * f
    n = Nrm[i] * (1 - f) + Nrm[i + 1] * f
    if s <= 0: p = E[0] + (E[0] - E[1]) / np.linalg.norm(E[0] - E[1]) * (-(s))
    return p, n / np.linalg.norm(n)


def along(u):
    """u: m from the corner, + toward the left (east) wing, - toward the right (west) one."""
    s = sc + u if east_is_end else sc - u
    if s < 0 or s > S[-1]:                    # (past the edge's ends: straight on)
        e0, e1 = (E[0], E[1]) if s < 0 else (E[-1], E[-2])
        d = (e0 - e1) / np.linalg.norm(e0 - e1)
        p = e0 + d * (abs(s) if s < 0 else s - S[-1])
        _, n = frame(0 if s < 0 else S[-1])
        return p, n
    return frame(s)


# --- The model bent ------------------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
DIR = {k: np.array(v[:2]) for k, v in LAY['DIR'].items()}
NM = {k: np.array(v[:2]) for k, v in LAY['NORMAL'].items()}
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in meshes:
    o.data = o.data.copy()
    o.data.transform(o.matrix_world)
    o.parent = None; o.matrix_world.identity()
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o)
for o in meshes:
    co = np.array([v.co[:] for v in o.data.vertices])
    q = co[:, :2]
    sL, wL = q @ DIR['L'], q @ NM['L']
    sR, wR = q @ DIR['R'], q @ NM['R']
    useL = (wL >= wR)                                    # (the nearer front)
    u = np.where(useL, sL, -sR)
    w = np.where(useL, wL, wR)
    new = []
    for ui, wi, z in zip(u, w, co[:, 2]):
        p, n = along(ui)
        g = p + n * wi                                   # (game x, z)
        new.append((g[0], -g[1], z))
    for v, c in zip(o.data.vertices, new): v.co = c
    o.data.update()
# (the bend keeps the faces' side: game z is Blender -y in both the model's frame and the game's)
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('BENT written', out)

# --- What it replaces: its footprint ---------------------------------------------------------------
foot = []
for u in np.arange(-LEN_R, LEN_L + 0.1, 2.0):
    p, n = along(u); foot.append(p + n * 1.5)
for u in np.arange(LEN_L, -LEN_R - 0.1, -2.0):
    p, n = along(u); foot.append(p - n * 15.0)
json.dump({'_doc': 'tools/bend_immeuble_angle.py: the corner building by the Megarama roundabout, bent along the sidewalk',
           'replace': [[[round(float(x), 2), round(float(z), 2)] for x, z in foot]], 'noTrees': True},
          open(os.path.splitext(out)[0] + '.json', 'w'), indent=1)
