"""The Centre de Formation dans les Métiers de l'Hôtellerie et du Tourisme
(CFMHT) of El Hank, rue de Sidi Bennour, modelled in 3D after the user's
picture of its front (tools/reality/sources/cfmht/facade.jpeg, straight on,
after the photo facade_photo.png; its parts measured on it): the central
block with its sign, its loggia of twelve arches and the lower sign over the
porch's pillars and glass doors; the wings either side along the whole
street, white arched fins before their light blue walls and windows; the
white street wall with its railing, the gates' white-blue grids, the stone
pier with its plaque; the Moroccan flag. The signs and the plaque are cut
out of the picture; the rest is geometry. Plot: map.png, fitted to the game
(0.32 m/px).
Only the front is the picture's: the rest is plain (not seen from outside).

The plot is the block between rue de Sidi Bennour and the street east of
it, pulled in off every street, sidewalk and footway of the map
(tools/street_mask.py 'kinds': assets/cfmht_mask.npz) and off the bare soil
of tools/plan_hank_soil.py; it is written to tools/cfmht.json, which
tools/plan_hank_soil.py keeps its lawn off.

    blender -b --python tools/build_cfmht.py -- assets/cfmht.glb

Writes <out>.glb (game coordinates), <out>.props.json, <out>.json (replace, closedRoads).
"""
import sys, os, json, math
import bpy, bmesh
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]
SRC = os.path.abspath('tools/reality/sources/cfmht')
RNG = np.random.default_rng(29)
UP = Vector((0, 0, 1))

# the block (map.png fitted), its front on rue de Sidi Bennour from its west (W) to its south (S) corner
W_, N_, E_, S_ = map(np.array, [(-2062.1, -138.2), (-1997.0, -199.3), (-1926.5, -121.2), (-2001.2, -63.4)])
m = np.load('assets/cfmht_mask.npz')
G, (X0, Z0) = m['grid'], m['origin']


def street(p):
    i, j = int(p[1] - Z0), int(p[0] - X0)
    return 0 <= i < G.shape[0] and 0 <= j < G.shape[1] and G[i, j] > 0


soil = [np.array(z['outline']) for z in json.load(open('tools/hank_soil.json'))['zones'] if z['kind'] == 'soil']


def in_poly(poly, p):
    r = False
    for i in range(len(poly)):
        (x1, z1), (x2, z2) = poly[i], poly[i - 1]
        if (z1 > p[1]) != (z2 > p[1]) and p[0] < (x2 - x1) * (p[1] - z1) / (z2 - z1) + x1: r = not r
    return r


def blocked(p):
    return street(p) or any(in_poly(s, p) for s in soil)


# each side pulled in (parallel) until 1.2 m clear of the streets and the soil
C = (W_ + N_ + E_ + S_) / 4
quad = [W_, N_, E_, S_]
lines = []
for i in range(4):
    a, b = quad[i], quad[(i + 1) % 4]
    t = (b - a) / np.linalg.norm(b - a); n = np.array([-t[1], t[0]])
    if np.dot(C - a, n) < 0: n = -n
    d = 0.0
    while d < 40 and any(blocked(a + (b - a) * u + n * (d + e)) for u in np.linspace(0.1, 0.9, 30) for e in (0.0, -1.2)): d += 0.25
    lines.append((a + n * d, t))
PLOT = []
for i in range(4):
    (p, t), (q, s) = lines[i - 1], lines[i]
    k = np.linalg.solve(np.array([t, -s]).T, q - p)[0]
    PLOT.append(p + t * k)
W, N, E, S = PLOT
json.dump({'_doc': 'tools/build_cfmht.py: the CFMHT plot', 'plot': [[round(float(x), 2), round(float(z), 2)] for x, z in PLOT]},
          open('tools/cfmht.json', 'w'), indent=1)

F = (S - W) / np.linalg.norm(S - W)                     # along the front, the viewer's right
OUTN = np.array([-F[1], F[0]])
if np.dot(OUTN, C - W) > 0: OUTN = -OUTN                # out of the front (toward the street)
FRONT_L = float(np.linalg.norm(S - W))

bpy.ops.wm.read_factory_settings(use_empty=True)


def image(name, rgb, alpha=None):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    px = np.ones((h, w, 4), np.float32); px[:, :, :3] = np.clip(rgb, 0, 1)
    if alpha is not None: px[:, :, 3] = alpha
    img.pixels.foreach_set(px.ravel()); img.pack()
    return img


def load(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    return np.array(im.pixels[:], np.float32).reshape(h, w, im.channels)[:, :, :3].copy()   # row 0 at the bottom


pic = load(os.path.join(SRC, 'facade.jpeg'))
PH, PW = pic.shape[:2]
K = PW / 2000.0                                           # (the picture's pixels below measured on a 2000 px wide view)
MPP = 0.0185 / K                                          # m per pixel of the picture
TOP_PX, GROUND_PX = int(190 * K), int(962 * K)            # (rows from the top) the central block's top, the sidewalk
part = lambda x0, x1, y0, y1: pic[PH - int(y1 * K) if y1 not in (TOP_PX, GROUND_PX) else PH - y1:PH - (int(y0 * K) if y0 not in (TOP_PX, GROUND_PX) else y0), int(x0 * K):int(x1 * K)].copy()
front = pic[PH - GROUND_PX:PH - TOP_PX, :].copy()
FW, FH = PW * MPP, (GROUND_PX - TOP_PX) * MPP             # 37 m x 14.3 m
wing = part(1460, 1990, 330, 770)                         # a wing's fins and blue wall, above the street wall
WING_W, WING_H, WING_Z = (1990 - 1460) * K * MPP, (770 - 330) * K * MPP, (GROUND_PX - 770 * K) * MPP
WALL_H = (GROUND_PX - 800 * K) * MPP                          # the street wall (3.0 m)


def noise(n, m_, cells):
    g = RNG.random((cells + 1, cells + 1))
    y = np.linspace(0, cells, n, endpoint=False); x = np.linspace(0, cells, m_, endpoint=False)
    iy, ix = y.astype(int), x.astype(int); fy, fx = y - iy, x - ix
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[iy][:, ix] * (1 - fx) + g[iy][:, ix + 1] * fx
    b = g[iy + 1][:, ix] * (1 - fx) + g[iy + 1][:, ix + 1] * fx
    return a * (1 - fy)[:, None] + b * fy[:, None]


def render_tex(col, n=256):
    return np.ones((n, n, 3)) * np.array(col) * (0.96 + 0.05 * noise(n, n, 12))[..., None]


def rail_tex(w=256, h=128):
    """The railing over the street wall: thin grey bars, a top and a bottom rail (cut-out), 2 m x 1 m."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    a = np.zeros((h, w))
    a[((xx * 20) % 1) < 0.08] = 1
    a[(yy < 0.06) | (yy > 0.92) | (np.abs(yy - 0.5) < 0.03)] = 1
    return np.ones((h, w, 3)) * np.array([0.72, 0.74, 0.78]), a


def crop(x0, x1, y0, y1):
    """The picture's part (pixels of its 2000 px view, from the top-left), row 0 at the bottom."""
    return pic[PH - int(y1 * K):PH - int(y0 * K), int(x0 * K):int(x1 * K)].copy()


def window_tex(w=128, h=128):
    """A window: dark glass, a light frame, a mullion, light curtains behind (1.6 x 1.3 m)."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.ones((h, w, 3)) * np.array([0.20, 0.24, 0.28]) * (0.85 + 0.3 * yy)[..., None]
    curt = (np.abs(xx - 0.3) < 0.12) | (np.abs(xx - 0.72) < 0.1)
    rgb[curt] = rgb[curt] * 0.5 + np.array([0.75, 0.75, 0.78]) * 0.5
    frame = (xx < 0.05) | (xx > 0.95) | (yy < 0.06) | (yy > 0.94) | (np.abs(xx - 0.5) < 0.025)
    rgb[frame] = (0.85, 0.86, 0.88)
    return rgb


def grid_tex(w=128, h=128):
    """The gates' grid: square white-blue bars (cut-out), 1 m x 1 m, 5 x 5 cells."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    a = ((((xx * 5) % 1) < 0.12) | (((yy * 5) % 1) < 0.12) | (xx > 0.96) | (yy > 0.96)).astype(np.float32)
    return np.ones((h, w, 3)) * np.array([0.80, 0.84, 0.95]), a


def mat(name, col=(1, 1, 1), rough=0.8, metal=0.0, tex=None, decal=False, alpha=False):
    m_ = bpy.data.materials.new(name); m_.use_nodes = True
    m_.use_backface_culling = False
    b = m_.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = m_.node_tree.nodes.new('ShaderNodeTexImage'); t.image = tex
        t.extension = 'EXTEND' if decal else 'REPEAT'
        m_.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            r = m_.node_tree.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
            m_.node_tree.links.new(t.outputs['Alpha'], r.inputs[0]); m_.node_tree.links.new(r.outputs[0], b.inputs['Alpha'])
            m_.blend_method = 'CLIP'
    return m_


flag = bpy.data.images.load(os.path.abspath('tools/reality/sources/annexe_casaanfa/flag.jpg')); flag.pack()
pav = bpy.data.images.load(os.path.abspath('assets/textures/sidewalk/paving_grey.jpg')); pav.pack()
MATS = {
    'white': mat('cfmht_white', tex=image('cfmht_white', render_tex((0.93, 0.93, 0.92)))),
    'blue': mat('cfmht_blue', tex=image('cfmht_blue', render_tex((0.74, 0.82, 0.90)))),
    'rail': mat('cfmht_rail', rough=0.5, metal=0.5, tex=image('cfmht_rail', *rail_tex()), alpha=True),
    'metal': mat('cfmht_metal', (0.75, 0.75, 0.78), 0.4, 0.6),
    'flag': mat('cfmht_flag', tex=flag, decal=True),
    'yard': mat('cfmht_yard', tex=pav),
    # the 3D front (the picture's parts measured, 0.0185 m a pixel of its 2000 px view)
    'sign_top': mat('cfmht_sign_top', tex=image('cfmht_sign_top', crop(585, 1395, 208, 298)), decal=True),
    'sign_low': mat('cfmht_sign_low', tex=image('cfmht_sign_low', crop(612, 1312, 553, 650)), decal=True),
    'plaque': mat('cfmht_plaque', tex=image('cfmht_plaque', crop(1345, 1452, 708, 795)), decal=True),
    'stone': mat('cfmht_stone', tex=image('cfmht_stone', crop(1318, 1490, 800, 950))),
    'window': mat('cfmht_window', rough=0.25, metal=0.1, tex=image('cfmht_window', window_tex())),
    'grid': mat('cfmht_grid', rough=0.5, metal=0.4, tex=image('cfmht_grid', *grid_tex()), alpha=True),
    'glass': mat('cfmht_glass', (0.18, 0.22, 0.26), 0.15, 0.3),
    'recess': mat('cfmht_recess', tex=image('cfmht_recess', render_tex((0.78, 0.85, 0.92)))),
}
meshes = {k: bmesh.new() for k in MATS}


def V(p, h=0.0): return Vector((float(p[0]), float(-p[1]), h))


def quadf(key, pts, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    lay = bm.loops.layers.uv.verify()
    for l, q in zip(f.loops, uv): l[lay].uv = q


def face(key, p0, p1, h0, h1, tile=None):
    L = float(np.linalg.norm(np.array(p1) - np.array(p0)))
    u = L / tile[0] if tile else 1.0
    v0, v1 = (h0 / tile[1], h1 / tile[1]) if tile else (0.0, 1.0)
    quadf(key, [V(p0, h0), V(p1, h0), V(p1, h1), V(p0, h1)], ((0, v0), (u, v0), (u, v1), (0, v1)))


def box(key, o, a, b, h0, h1):
    bm = meshes[key]
    vs = [bm.verts.new(V(o + a * i + b * j, h0 + (h1 - h0) * k)) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


# --- The front, in 3D: measured on the picture (2000 px view, 0.0185 m a px, its
# column 1000 = u 0, its row 962 = the ground), u along the street (the viewer's
# right), v out toward the street (the street wall at v 0) -------------------------------------
mid = W + F * FRONT_L * 0.45
PX = 0.0185
U = lambda col: (col - 1000) * PX
Z = lambda row: (962 - row) * PX


def FP(u, v): return mid + F * u + OUTN * v


def ubox(key, u0, u1, v0, v1, h0, h1):
    box(key, FP(u0, v0), F * (u1 - u0), OUTN * (v1 - v0), h0, h1)


def uface(key, u0, u1, v, h0, h1, tile=None):
    face(key, FP(u0, v), FP(u1, v), h0, h1, tile)


def arch(key, u0, u1, v, h0, h1, rise, n=6):
    """A wall face with an arched opening's top: the solid part over the arch (from h1 down to the arc)."""
    c = (u0 + u1) / 2; r = (u1 - u0) / 2
    bm = meshes[key]
    pts = [(u0 + (u1 - u0) * k / n, h1 - rise + rise * math.sin(math.pi * k / n) ** 0.5) for k in range(n + 1)]
    for (ua, ha), (ub, hb) in zip(pts, pts[1:]):
        f = bm.faces.new([bm.verts.new(V(FP(ua, v), ha)), bm.verts.new(V(FP(ub, v), hb)), bm.verts.new(V(FP(ub, v), h1)), bm.verts.new(V(FP(ua, v), h1))])


CB0, CB1 = U(555), U(1430)                 # the central block, 16.2 m
CB_H = Z(195)                              # 14.2 m
CB_V = -2.5                                # its face, behind the street wall
WING_H = Z(265)                            # 12.9 m
FIN_V, BLUE_V = -3.6, -5.2                 # the wings' fins and their blue wall
DEP = 16.0
# the central block: its upper part (the sign), the arcade floor, the porch below
ubox('white', CB0, CB1, CB_V - DEP, CB_V, Z(400), CB_H)                       # over the arcade
uface('sign_top', U(585), U(1395), CB_V + 0.03, Z(298), Z(208))
ubox('white', CB0, CB1, CB_V - DEP, CB_V - 1.6, Z(650), Z(400))               # the floor behind the arcade
ubox('white', CB0, CB1, CB_V - 0.2, CB_V, Z(500), Z(470))                     # the arcade's parapet
ubox('white', CB0, CB1, CB_V - 1.6, CB_V, Z(515), Z(500))
# the arcade: 12 arched openings between piers, set into the block's face
ARC0, ARC1, NA = 590, 1392, 12
step = (ARC1 - ARC0) / NA
for k in range(NA + 1):
    c = ARC0 + k * step
    ubox('white', U(c - 9), U(c + 9), CB_V - 1.6, CB_V, Z(500), Z(400))         # the piers
for k in range(NA):
    a0, a1 = ARC0 + k * step + 9, ARC0 + (k + 1) * step - 9
    arch('white', U(a0), U(a1), CB_V, Z(500), Z(400), (a1 - a0) * PX * 0.45)
    uface('window', U(a0 + 6), U(a1 - 6), CB_V - 1.55, Z(500), Z(425))         # the windows at the back of the loggia
# the lower sign on its band, over the porch
ubox('white', U(600), U(1325), CB_V - 0.4, CB_V + 1.2, Z(650), Z(553))
uface('sign_low', U(612), U(1312), CB_V + 1.23, Z(650), Z(553))
# the porch: the entrance recess between pillars, the glass doors
ubox('white', CB0, U(690), CB_V - DEP, CB_V, 0.0, Z(650))                     # the block's left foot
ubox('white', U(1235), CB1, CB_V - DEP, CB_V, 0.0, Z(650))                    # and right
uface('recess', U(690), U(1235), CB_V - 3.0, 0.0, Z(650))
uface('glass', U(965), U(1085), CB_V - 2.95, 0.0, Z(755))
for col in (700, 840, 1110, 1220):
    ubox('white', U(col - 14), U(col + 14), CB_V - 0.5, CB_V + 0.3, 0.0, Z(650))  # the porch's pillars
ubox('white', U(690), U(1235), CB_V - 3.0, CB_V + 1.2, Z(650) - 0.05, Z(650) + 0.02)   # its ceiling
# the wings, both sides along the whole front: the blue wall with its windows, the white
# fins in front (arched tops joining them), a white cornice
for u0, u1 in ((-float(np.dot(mid - W, F)) + 2.0, CB0), (CB1, float(np.dot(S - mid, F)) - 2.0)):
    if u1 - u0 < 1: continue
    ubox('white', u0, u1, BLUE_V - (DEP - 3), BLUE_V, 0.0, WING_H - 0.6)
    uface('blue', u0, u1, BLUE_V + 0.01, 0.0, WING_H - 0.6, tile=(4.0, 4.0))
    ubox('white', u0, u1, FIN_V - 1.8, FIN_V, WING_H - 0.6, WING_H)            # the cornice over the fins
    for row0, row1 in ((470, 540), (720, 800)):                                 # two rows of windows
        x = u0 + 0.8
        while x + 1.6 < u1 - 0.3:
            uface('window', x, x + 1.6, BLUE_V + 0.02, Z(row1), Z(row0))
            x += 3.4
    FS = 90 * PX                                                                # a fin every 1.7 m
    x = u0
    while x < u1 - 0.1:
        ubox('white', x, x + 0.6, FIN_V - 0.25, FIN_V, 0.0, WING_H - 0.6)
        x += FS
    x = u0
    while x + FS < u1 + 0.05:
        arch('white', x + 0.6, x + FS, FIN_V, Z(400), WING_H - 0.6, (FS - 0.6) * 0.5)
        x += FS
# the flag on the central block
mast = FP(-0.2, CB_V - 4.0)
box('metal', mast - F * 0.05 - OUTN * 0.05, F * 0.1, OUTN * 0.1, CB_H, CB_H + 8.0)
quadf('flag', [V(mast, CB_H + 6.0), V(mast + F * 2.6, CB_H + 6.0), V(mast + F * 2.6, CB_H + 7.8), V(mast, CB_H + 7.8)])

# --- The street wall along the front (white, railing over it), its gates and the stone pier ----
WALL_TOP = Z(830)                          # 2.4 m, the railing to 3.5 m
RAIL_TOP = Z(770)
GATES = [(735, 965, 712), (1085, 1195, 712), (440, 570, 770)]   # (col0, col1, top row): the two main leaves, the side gate
PIER = (1310, 1495, 678)
openings = sorted([(U(a), U(b)) for a, b, _ in GATES] + [(U(PIER[0]), U(PIER[1]))])
front_u0, front_u1 = -float(np.dot(mid - W, F)), float(np.dot(S - mid, F))
x = front_u0
for a_, b_ in openings + [(front_u1, front_u1)]:
    if a_ - x > 0.1:
        ubox('white', x, a_, -0.3, 0.0, 0.0, WALL_TOP)
        uface('rail', x, a_, -0.15, WALL_TOP, RAIL_TOP, tile=(2.0, RAIL_TOP - WALL_TOP))
        k = x
        while k < a_:
            ubox('white', k, k + 0.25, -0.35, 0.05, 0.0, RAIL_TOP + 0.1); k += 3.2
    x = b_
for a_, b_, top in GATES:
    ubox('white', U(a_) - 0.35, U(a_), -0.45, 0.1, 0.0, Z(top) + 0.3)         # the gate's posts
    ubox('white', U(b_), U(b_) + 0.35, -0.45, 0.1, 0.0, Z(top) + 0.3)
    uface('grid', U(a_), U(b_), -0.15, 0.0, Z(top), tile=(1.0, 1.0))
    ubox('metal', U(a_), U(b_), -0.2, -0.1, Z(top) - 0.06, Z(top))
ubox('white', U(965), U(1085), -0.2, -0.1, Z(712) - 0.06, Z(712))              # (the open middle of the main gate: its lintel)
ubox('stone', U(PIER[0]), U(PIER[1]), -0.8, 0.2, 0.0, Z(PIER[2]))             # the stone pier, its plaque
uface('plaque', U(1345), U(1452), 0.22, Z(795), Z(708))
# the wall's returns down to the wings, at both ends of the front
for u in (front_u0, front_u1):
    pass

# --- The street wall round the plot (not where the picture stands), its railing ---------------------
ring = PLOT + [PLOT[0]]
for a_, b_ in zip(ring, ring[1:]):
    L = float(np.linalg.norm(b_ - a_))
    t = (b_ - a_) / L
    n_ = np.array([-t[1], t[0]])
    segs = [(0.0, L)]
    if abs(np.dot(mid - a_, n_)) < 0.5: continue          # (the front: its own wall and gates, above)
    for s0, s1 in segs:
        if s1 - s0 < 0.2: continue
        q0, q1 = a_ + t * s0, a_ + t * s1
        box('white', q0 - n_ * 0.15, t * (s1 - s0), n_ * 0.3, 0.0, WALL_H * 0.62)
        face('rail', q0, q1, WALL_H * 0.62, WALL_H, tile=(2.0, WALL_H * 0.38))
        for k in range(int((s1 - s0) // 3.2) + 2):
            q = q0 + t * min(s1 - s0, k * 3.2)
            box('white', q - t * 0.15 - n_ * 0.2, t * 0.3, n_ * 0.4, 0.0, WALL_H)

# the yard (grey paving) inside
bm = meshes['yard']
f = bm.faces.new([bm.verts.new(V(p, 0.12)) for p in PLOT])
f.normal_update()
if f.normal.z < 0: f.normal_flip()
lay = bm.loops.layers.uv.verify()
for l in f.loops: l[lay].uv = (l.vert.co.x / 3.0, l.vert.co.y / 3.0)

PROPS = []
for u_ in (U(1560), U(1560) + 9.0, U(300)):
    q = FP(u_, -1.4)
    PROPS.append(['palm_small_free', round(float(q[0]), 2), 0.0, round(float(q[1]), 2), 0.0])
for k in range(6):
    q = N + (E - N) * (0.12 + k * 0.15) + OUTN * 0 + (C - N) * 0.12
    PROPS.append(['palm_la_free', round(float(q[0]), 2), 0.0, round(float(q[1]), 2), 0.0])

coll = bpy.context.scene.collection
for key, bm in meshes.items():
    if not bm.faces: continue
    if key in ('white', 'metal', 'stone', 'recess'):
        uv = bm.loops.layers.uv.verify()
        for f in bm.faces:
            if any(l[uv].uv.length_squared > 0 for l in f.loops): continue
            f.normal_update(); nn = f.normal
            for l in f.loops:
                c = l.vert.co
                l[uv].uv = (c.x / 4, c.y / 4) if abs(nn.z) > 0.7 else ((c.x * -nn.y + c.y * nn.x) / 4, c.z / 4)
    me = bpy.data.meshes.new('cfmht_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('cfmht_' + key, me))
for o in coll.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
base = os.path.splitext(out)[0]
json.dump(PROPS, open(base + '.props.json', 'w'))
plot = [[round(float(x), 2), round(float(z), 2)] for x, z in PLOT]
json.dump({'_doc': 'tools/build_cfmht.py: its plot', 'replace': [plot], 'closedRoads': [plot], 'noTrees': True}, open(base + '.json', 'w'), indent=1)
print('written', out, 'faces', sum(len(o.data.polygons) for o in coll.objects), 'front', round(FRONT_L, 1))
