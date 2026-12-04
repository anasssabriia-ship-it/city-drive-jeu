"""The annexe of the Préfecture d'arrondissements Casa-Anfa (El Hank, on the
road to the Atlantique Club, just north of it), after the user's pictures
(tools/reality/sources/annexe_casaanfa/: facade.png, its front; fence.png,
the railing round its grounds; map.png, the plot): a two-floor cream
building with green glazed tiles along its eaves, its front toward the road:
the picture's front straightened onto the wall, a porch under a green tiled
canopy on two columns with steps, the recessed wing beside it, the black
sign on the roof (its name in Arabic and French, ANNEXE) and the Moroccan
flag; its grounds (packed earth, a lawn bed) walled by the picture's railing:
wavy steel bars on a kerb between concrete piers, the gate on the road.
Only the front is the picture's: the other sides are plain (not seen).

The building stands on the city map's footprint (tile_-2_0); the plot runs
from the road's sidewalk (never beyond it: assets/atlantique_mask.npz) to the
promenade, its south side a few metres north of the club's fence
(tools/atlantique.json).

    blender -b --python tools/build_annexe_casaanfa.py -- assets/annexe_casaanfa.glb

Writes <out>.glb (game coordinates: a landmark anchored at the origin),
<out>.props.json (palms) and <out>.json (replace, closedRoads).
"""
import sys, os, json, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
SRC = os.path.abspath('tools/reality/sources/annexe_casaanfa')
RNG = np.random.default_rng(23)
UP = Vector((0, 0, 1))

# --- Where --------------------------------------------------------------------------------
# the map's footprint: its west (front) side from the north end to the south end
N_END, S_END = np.array([-1649.1, -558.7]), np.array([-1634.3, -523.3])
E_N, E_S = np.array([-1636.5, -564.0]), np.array([-1621.6, -528.6])
F = (S_END - N_END) / np.linalg.norm(S_END - N_END)      # along the front, north to south (the viewer's right)
OUTN = np.array([-F[1], F[0]])                           # out of the front (west)
if np.dot(OUTN, N_END - E_N) < 0: OUTN = -OUTN
DEPTH = float(np.dot(N_END - E_N, OUTN))                 # the building's depth
LEN = float(np.linalg.norm(S_END - N_END))
H = 7.6                                                   # two floors
# the front: the main part (the picture's) then the wing, set back
MAIN, BACK = 16.9, 1.8

# the club's frame (tools/plan_atlantique.py)
P0, A, R = np.array([-1628.3, -401.5]), np.array([0.892, -0.452]), np.array([-0.455, -0.89])
m = np.load('assets/atlantique_mask.npz')
G, (X0, Z0) = m['grid'], m['origin']


def street(p):
    i, j = int(p[1] - Z0), int(p[0] - X0)
    return 0 <= i < G.shape[0] and 0 <= j < G.shape[1] and G[i, j] in (1, 2, 3)


def P(s, t): return P0 + A * s + R * t


def _dilate(b, n):
    for _ in range(n):
        c = b.copy(); c[1:] |= b[:-1]; c[:-1] |= b[1:]; c[:, 1:] |= b[:, :-1]; c[:, :-1] |= b[:, 1:]; b = c
    return b


# the main road and its sidewalks (not the administration's own driveway: a
# parking loop off the road, fenced inside its grounds)
MAIN_ST = (G == 1) | ((G == 2) & _dilate(G == 1, 4))


def main_street(p):
    i, j = int(p[1] - Z0), int(p[0] - X0)
    return 0 <= i < G.shape[0] and 0 <= j < G.shape[1] and MAIN_ST[i, j]


def west_edge(t):
    s = 40.0
    while s > -40 and not main_street(P(s, t)): s -= 0.25
    return s + 1.4


def road_back(z):
    """The main road's sidewalk back at z (game): walking west from the
    building to the road's asphalt, then back east over its sidewalk."""
    x = -1650.0
    while x > -1720 and not (0 <= int(z - Z0) < G.shape[0] and G[int(z - Z0), int(x - X0)] == 1): x -= 0.25
    while G[int(z - Z0), int(x - X0)] in (1, 2, 4): x += 0.25
    return x + 1.2


# the plot (the user's map, fitted on the building): its south side ~10 m north of
# the club's fence, its north side by the road to the restaurants, the promenade's lawn east
NE, SE = np.array([-1625.8, -574.0]), np.array([-1608.5, -535.4])
Z_N, Z_S = -568.0, -511.0
west = [(road_back(z), z) for z in np.arange(Z_S, Z_N - 0.1, -2.0)]
# (at the crossings, the driveway's mouth and the road to the restaurants, the
# walk finds other asphalt: there the line fitted on the others)
_x = np.array([x for x, z in west]); _z = np.array([z for x, z in west])
_ok = np.abs(_x - np.median(_x)) < 3.0
_k = np.polyfit(_z[_ok], _x[_ok], 1)
west = [(float(x) if ok else float(np.polyval(_k, z)), float(z)) for x, z, ok in zip(_x, _z, _ok)]


def off_street(x, z):
    """Pushed east off any road, sidewalk or path (the driveway's mouth), 1 m clear."""
    while G[int(z - Z0), int(x - X0)] in (1, 2, 4) or G[int(z - Z0), int(x + 1.0 - X0)] in (1, 2, 4): x += 0.25
    return x


west = [(off_street(x, z), z) for x, z in west]
# (the driveway's own kerbs at its mouth are inside the grounds: no spike round them)
_x = [x for x, z in west]
for i in range(1, len(_x) - 1):
    if _x[i] > min(_x[i - 1], _x[i + 1]) + 2.5: _x[i] = max(_x[i - 1], _x[i + 1])
west = [(x, z) for x, (_, z) in zip(_x, west)]
PLOT = [np.array([x, z]) for x, z in west] + [NE, SE]
# the gate: where the driveway (the map's service loop) meets the road
_dw = np.argwhere(G == 3)
_dw = np.array([[X0 + j + 0.5, Z0 + i + 0.5] for i, j in _dw])
_dw = _dw[np.linalg.norm(_dw - np.array([-1660.0, -545.0]), axis=1) < 18]
bpy.ops.wm.read_factory_settings(use_empty=True)


def image(name, rgb, alpha=None):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    if alpha is not None: px[:, :, 3] = alpha
    img.pixels.foreach_set(px.ravel()); img.pack()
    return img


def load(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    return np.array(im.pixels[:], np.float32).reshape(h, w, im.channels)[:, :, :3].copy()   # row 0 at the bottom


def noise(n, m, cells):
    g = RNG.random((cells + 1, cells + 1))
    y = np.linspace(0, cells, n, endpoint=False); x = np.linspace(0, cells, m, endpoint=False)
    iy, ix = y.astype(int), x.astype(int); fy, fx = y - iy, x - ix
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[iy][:, ix] * (1 - fx) + g[iy][:, ix + 1] * fx
    b = g[iy + 1][:, ix] * (1 - fx) + g[iy + 1][:, ix + 1] * fx
    return a * (1 - fy)[:, None] + b * fy[:, None]


def warp(src, quad, w, h):
    """The picture's part inside quad (its pixels: TL, TR, BR, BL from the top-left) straightened to w x h."""
    H_, W_ = src.shape[:2]
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = quad
    dst = np.array([[0, 0], [w, 0], [w, h], [0, h]], float)
    srcq = np.array(quad, float)
    Am = []
    for (u, v), (x, y) in zip(dst, srcq):
        Am.append([u, v, 1, 0, 0, 0, -u * x, -v * x, -x]); Am.append([0, 0, 0, u, v, 1, -u * y, -v * y, -y])
    Hm = np.linalg.svd(np.array(Am))[2][-1].reshape(3, 3)
    vv, uu = np.mgrid[0:h, 0:w] + 0.5
    q = np.stack([uu, vv, np.ones_like(uu)], -1) @ Hm.T
    xs, ys = q[..., 0] / q[..., 2], q[..., 1] / q[..., 2]
    xi = np.clip(xs.astype(int), 0, W_ - 1); yi = np.clip((H_ - 1 - ys).astype(int), 0, H_ - 1)
    return src[yi, xi][::-1]                              # (row 0 at the bottom)


photo = load(os.path.join(SRC, 'facade.png'))
PPM = 40
# the main front, the picture's wall from its left edge to the wing (the car at its foot left aside: the
# wall's foot repeated there), and the wing
front = warp(photo, [(12, 142), (442, 196), (442, 452), (12, 486)], int(MAIN * PPM), int(H * PPM))
wing = warp(photo, [(452, 212), (600, 232), (600, 440), (452, 445)], int(5.0 * PPM), int(H * PPM))
CREAM = np.median(front.reshape(-1, 3), 0)


def render_tex(col, n=256):
    return np.ones((n, n, 3)) * np.array(col) * (0.96 + 0.06 * noise(n, n, 12))[..., None]


def tiles_tex(w=256, h=96):
    """Green glazed roof tiles, rows of rounded ends."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    u, v = (xx * 16) % 1, (yy * 4) % 1
    shade = 0.75 + 0.35 * np.sin(u * math.pi) * (0.6 + 0.4 * v)
    rgb = np.array([0.12, 0.38, 0.24]) * shade[..., None]
    rgb[v < 0.08] *= 0.55
    return rgb


def bars_tex(w=256, h=256):
    """The railing: wavy vertical steel bars (cut-out), 2 m wide x 1.7 m tall, two rails."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    a = np.zeros((h, w))
    for k in range(18):
        xc = (k + 0.5) / 18 + 0.008 * np.sin(yy * 9 + k * 1.7)
        a[np.abs(xx - xc) < 0.006] = 1
    a[(np.abs(yy - 0.12) < 0.01) | (np.abs(yy - 0.85) < 0.01)] = 1
    return np.ones((h, w, 3)) * np.array([0.42, 0.42, 0.42]), a


def earth_tex(n=256):
    return np.ones((n, n, 3)) * np.array([0.62, 0.50, 0.38]) * (0.88 + 0.2 * noise(n, n, 16) + 0.05 * RNG.random((n, n)))[..., None]


def mat(name, col=(1, 1, 1), rough=0.8, metal=0.0, tex=None, decal=False, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = not (decal or alpha)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = tex
        t.extension = 'EXTEND' if decal else 'REPEAT'
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            r = m.node_tree.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
            m.node_tree.links.new(t.outputs['Alpha'], r.inputs[0]); m.node_tree.links.new(r.outputs[0], b.inputs['Alpha'])
            m.blend_method = 'CLIP'
    return m


grass = bpy.data.images.load(os.path.abspath('assets/textures/road/grass.jpg')); grass.pack()
MATS = {
    'front': mat('casa_front', tex=image('casa_front', front), decal=True),
    'wing': mat('casa_wing', tex=image('casa_wing', wing)),
    'cream': mat('casa_cream', tex=image('casa_cream', render_tex(CREAM))),
    'tiles': mat('casa_tiles', rough=0.35, tex=image('casa_tiles', tiles_tex())),
    'column': mat('casa_column', (0.62, 0.62, 0.60), 0.7),
    'step': mat('casa_step', (0.70, 0.66, 0.60), 0.85),
    'sign': mat('casa_sign', tex=image('casa_sign', load(os.path.join(SRC, 'sign.jpg'))), decal=True),
    'flag': mat('casa_flag', tex=image('casa_flag', load(os.path.join(SRC, 'flag.jpg'))), decal=True),
    'metal': mat('casa_metal', (0.30, 0.31, 0.32), 0.5, 0.6),
    'bars': mat('casa_bars', rough=0.5, metal=0.6, tex=image('casa_bars', *bars_tex()), alpha=True),
    'pier': mat('casa_pier', tex=image('casa_pier', render_tex((0.72, 0.71, 0.68)))),
    'earth': mat('casa_earth', tex=image('casa_earth', earth_tex())),
    'lawn': mat('casa_lawn', (0.92, 0.95, 0.85), 0.95, tex=grass),
    'kerb': mat('casa_kerb', (0.75, 0.74, 0.72), 0.8),
}
for k in ('wing', 'cream', 'tiles', 'step', 'kerb', 'pier', 'column', 'metal'): MATS[k].use_backface_culling = False   # (open shells: seen from both sides)
meshes = {k: bmesh.new() for k in MATS}


def V(p, h=0.0): return Vector((float(p[0]), float(-p[1]), h))


def quad(key, pts, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    lay = bm.loops.layers.uv.verify()
    for l, q in zip(f.loops, uv): l[lay].uv = q
    return f


def box(key, o, a, b, c, uvs=None):
    """A box at o (game xz, height in o.z) with edges a, b (game xz vectors) and height c."""
    bm = meshes[key]
    o3 = V(o[:2], o[2]); a3 = Vector((a[0], -a[1], 0)); b3 = Vector((b[0], -b[1], 0)); c3 = UP * c
    vs = [bm.verts.new(o3 + a3 * i + b3 * j + c3 * k) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


def wall(key, p0, p1, h0, h1, u_scale=None):
    """A vertical face from p0 to p1 (game xz), facing OUTN's side (the viewer's right = p1)."""
    L = float(np.linalg.norm(np.array(p1) - np.array(p0)))
    us = L / u_scale if u_scale else 1.0
    quad(key, [V(p0, h0), V(p1, h0), V(p1, h1), V(p0, h1)], ((0, h0 / H if u_scale else 0), (us, h0 / H if u_scale else 0), (us, h1 / H if u_scale else 1), (0, h1 / H if u_scale else 1)))


# --- The building ----------------------------------------------------------------------------
# footprint: front main (N_END .. MAIN), wing set back BACK; back side E_N .. E_S
f0, f1 = N_END, N_END + F * MAIN
w0, w1 = f1 - OUTN * BACK, S_END - OUTN * BACK
back_n, back_s = N_END - OUTN * DEPTH, S_END - OUTN * DEPTH
wall('front', f0, f1, 0, H)                                            # the picture's front
wall('wing', w0, w1, 0, H, u_scale=5.0)                                # the wing (its picture repeated)
wall('cream', f1, w0, 0, H, u_scale=4.0)                               # the step back
wall('cream', w1, back_s, 0, H, u_scale=4.0)                           # south end
wall('cream', back_s, back_n, 0, H, u_scale=4.0)                       # back
wall('cream', back_n, f0, 0, H, u_scale=4.0)                           # north end
roof = [f0, f1, w0, w1, back_s, back_n]
bm = meshes['cream']
fr = bm.faces.new([bm.verts.new(V(p, H)) for p in roof])
fr.normal_update()
if fr.normal.z < 0: fr.normal_flip()
# green tiles along the eaves: a sloped strip all round, 0.9 m out
ring = roof + [roof[0]]
c_ = np.mean(roof, 0)
for a_, b_ in zip(ring, ring[1:]):
    a_, b_ = np.array(a_), np.array(b_)
    t = (b_ - a_) / np.linalg.norm(b_ - a_); n = np.array([-t[1], t[0]])
    if np.dot(n, (a_ + b_) / 2 - c_) < 0: n = -n
    L = np.linalg.norm(b_ - a_)
    quad('tiles', [V(a_ + n * 0.9 - t * 0.9, H - 0.35), V(b_ + n * 0.9 + t * 0.9, H - 0.35), V(b_ + t * 0.0, H + 0.3), V(a_ - t * 0.0, H + 0.3)],
         ((0, 0), (L / 2.0, 0), (L / 2.0, 1), (0, 1)))
# a low band of patterned tiles at the foot of the front (the picture's)
# the porch: a green-tiled canopy on two columns, steps up to it
pa, pb = N_END + F * 5.0, N_END + F * MAIN
PH, PD = 4.2, 3.2
for k in (8.6, 16.2):
    c = N_END + F * k + OUTN * (PD - 0.5)
    box('column', np.array([*(c - F * 0.18 - OUTN * 0.18), 0.45]), F * 0.36, OUTN * 0.36, PH - 0.45)
box('cream', np.array([*(pa - OUTN * 0.1), PH]), pb - pa, OUTN * (PD + 0.1), 0.3)
quad('tiles', [V(pa + OUTN * (PD + 0.5) - F * 0.5, PH + 0.1), V(pb + OUTN * (PD + 0.5) + F * 0.3, PH + 0.1),
               V(pb + OUTN * 0.2, PH + 1.0), V(pa + OUTN * 0.2, PH + 1.0)], ((0, 0), (6, 0), (6, 1), (0, 1)))
for k, (d, h) in enumerate(((PD + 1.2, 0.15), (PD + 0.6, 0.3), (PD, 0.45))):
    box('step', np.array([*(pa - F * 0.6), 0.0]), (pb - pa) + F * 0.9, OUTN * d, h)
# the sign on the roof, its posts, the flag on its mast
sc = N_END + F * 8.0
SW, SH = 9.0, 2.8
quad('sign', [V(sc - F * SW / 2 + OUTN * 0.3, H + 1.0), V(sc + F * SW / 2 + OUTN * 0.3, H + 1.0),
              V(sc + F * SW / 2 + OUTN * 0.3, H + 1.0 + SH), V(sc - F * SW / 2 + OUTN * 0.3, H + 1.0 + SH)])
for k in (-SW / 2 + 0.6, 0, SW / 2 - 0.6):
    box('metal', np.array([*(sc + F * k - OUTN * 0.2), H]), F * 0.08, OUTN * 0.08, 1.2)
mast = sc + F * 1.5 - OUTN * 2.0
box('metal', np.array([*mast, H]), F * 0.07, OUTN * 0.07, 6.5)
quad('flag', [V(mast + OUTN * 0.04, H + 5.0), V(mast + OUTN * 0.04 + F * 1.8 * -1, H + 5.0), V(mast + OUTN * 0.04 + F * -1.8, H + 6.3), V(mast + OUTN * 0.04, H + 6.3)])

# --- The grounds and the railing ----------------------------------------------------------------
def flat(key, poly, y, tile):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(V(p, y)) for p in poly])
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    lay = bm.loops.layers.uv.verify()
    for l in f.loops: l[lay].uv = (l.vert.co.x / tile, l.vert.co.y / tile)


flat('earth', PLOT, 0.12, 6.0)
# a lawn bed with a red and white kerb before the front, south of the porch (the picture's)
bed = [N_END + F * 17.5 + OUTN * 2.5, N_END + F * 30 + OUTN * 2.5, N_END + F * 30 + OUTN * 7.0, N_END + F * 17.5 + OUTN * 7.0]
flat('lawn', bed, 0.2, 4.0)
for a_, b_ in zip(bed, bed[1:] + bed[:1]):
    box('kerb', np.array([*a_, 0.12]), b_ - a_, np.array([0.15, 0.15]) * 0 + (np.array(b_) - np.array(a_))[::-1] * np.array([-1, 1]) / np.linalg.norm(np.array(b_) - np.array(a_)) * 0.15, 0.2)
ring = PLOT + [PLOT[0]]
GATE_W = 6.0
gate_done = False
_wp = np.array([[x_, z_] for x_, z_ in west])
gate_c = _wp[np.argmin([np.min(np.linalg.norm(_dw - q, axis=1)) for q in _wp])] if len(_dw) else _wp[len(_wp) // 2]
for a_, b_ in zip(ring, ring[1:]):
    a_, b_ = np.array(a_), np.array(b_)
    L = float(np.linalg.norm(b_ - a_))
    if L < 0.05: continue
    t = (b_ - a_) / L
    n_ = np.array([-t[1], t[0]])
    # (the gate: no railing within GATE_W / 2 of it)
    segs = [(0.0, L)]
    d0 = float(np.dot(gate_c - a_, t)); off = abs(float(np.dot(gate_c - a_, n_)))
    if off < 1.0 and -GATE_W / 2 < d0 < L + GATE_W / 2:
        segs = [(0.0, max(0.0, d0 - GATE_W / 2)), (min(L, d0 + GATE_W / 2), L)]
        if 0 <= d0 <= L and not gate_done:
            # the gate: two leaves of the same railing in a dark steel frame, between two tall piers
            g0, g1 = a_ + t * (d0 - GATE_W / 2), a_ + t * (d0 + GATE_W / 2)
            for q in (g0, g1):
                box('pier', np.array([*(q - t * 0.3 - n_ * 0.3), 0.0]), t * 0.6, n_ * 0.6, 2.7)
                box('pier', np.array([*(q - t * 0.36 - n_ * 0.36), 2.7]), t * 0.72, n_ * 0.72, 0.15)
            for k in range(2):
                l0 = g0 + t * (0.3 + k * (GATE_W / 2 - 0.3)); l1 = l0 + t * (GATE_W / 2 - 0.35)
                quad('bars', [V(l0, 0.12), V(l1, 0.12), V(l1, 2.25), V(l0, 2.25)], ((0, 0), (1.4, 0), (1.4, 1), (0, 1)))
                for h0, hh in ((0.08, 0.08), (2.2, 0.08), (1.1, 0.06)):
                    box('metal', np.array([*(l0 - n_ * 0.03), h0]), l1 - l0, n_ * 0.06, hh)
                for e in (l0, l1):
                    box('metal', np.array([*(e - t * 0.04 - n_ * 0.03), 0.08]), t * 0.08, n_ * 0.06, 2.2)
            gate_done = True
    for s0, s1 in segs:
        if s1 - s0 < 0.1: continue
        p0, p1 = a_ + t * s0, a_ + t * s1
        box('kerb', np.array([*(p0 - n_ * 0.15), 0.0]), p1 - p0, n_ * 0.3, 0.35)
        Ls = s1 - s0
        quad('bars', [V(p0, 0.35), V(p1, 0.35), V(p1, 2.05), V(p0, 2.05)], ((0, 0), (Ls / 2.0, 0), (Ls / 2.0, 1), (0, 1)))
        for k in range(int(Ls // 9.0) + 2):
            q = p0 + t * min(Ls, k * 9.0)
            box('pier', np.array([*(q - t * 0.22 - n_ * 0.22), 0.0]), t * 0.44, n_ * 0.44, 2.3)

PROPS = []
for k in range(6):
    z_ = Z_S - 4 - k * 9.0
    q = np.array([road_back(z_) + 2.5, z_])
    PROPS.append(['palm_la_free' if k % 3 else 'palm_la_tall_free', round(float(q[0]), 2), 0.0, round(float(q[1]), 2), 0.0])
for k in range(4):
    q = N_END + F * (4 + k * 10) + OUTN * 14
    PROPS.append(['palm_la_free', round(float(q[0]), 2), 0.0, round(float(q[1]), 2), 0.0])
q = N_END + F * 31 + OUTN * 4.5
PROPS.append(['ficus_villa_small_free', round(float(q[0]), 2), 0.0, round(float(q[1]), 2), 0.0])

# --- Export ---------------------------------------------------------------------------------------
coll = bpy.context.scene.collection
for key, bm in meshes.items():
    if not bm.faces: continue
    if key in ('cream', 'column', 'step', 'metal', 'pier', 'kerb'):
        uv = bm.loops.layers.uv.verify()
        for f in bm.faces:
            if any(l[uv].uv.length_squared > 0 for l in f.loops): continue
            f.normal_update(); nn = f.normal
            for l in f.loops:
                c = l.vert.co
                l[uv].uv = (c.x / 4, c.y / 4) if abs(nn.z) > 0.7 else ((c.x * -nn.y + c.y * nn.x) / 4, c.z / 4)
    me = bpy.data.meshes.new('casa_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('casa_' + key, me))
for o in coll.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
base = os.path.splitext(out)[0]
json.dump(PROPS, open(base + '.props.json', 'w'))
plot = [[round(float(x), 2), round(float(z), 2)] for x, z in PLOT]
json.dump({'_doc': 'tools/build_annexe_casaanfa.py: its plot', 'replace': [plot], 'closedRoads': [plot], 'noTrees': True}, open(base + '.json', 'w'), indent=1)
bad = sum(main_street(np.array(p)) for p in PLOT)
print('written', out, 'faces', sum(len(o.data.polygons) for o in coll.objects), 'plot points on streets', bad, 'gate', gate_c.round(1))
