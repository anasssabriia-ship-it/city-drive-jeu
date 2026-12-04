"""Builds the Lycée Chaouki (Chawki) on boulevard Zerktouni for the game, from
photos of its front, the aerial photo and the generated model of its
entrance (Hi3D): the long white front building of the school along the
boulevard (3 floors, rows of steel-framed windows, grey shutters on the
first floor, barred windows on the ground floor, a beige plinth), its wing
going back toward the courtyard, the stair tower pierced with a grid of
small square openings at the south-east end; in front, a yard behind a
white wall with blue railings near the gate. The campus runs on to
boulevard Brahim Roudani (aerial photo): an asphalt yard with the running
track around a handball court and a blue court, behind the same white wall
along both boulevards.

The trees (date palms in the front yard, leafy trees inside the walls) are
not in the model: they are written to <out>.props.json, placed by the game
like the city's trees (extraProps in src/main.js).

The entrance is taken as is from the Hi3D model (its mesh and textures): the
blue door in its yellow frame and green trellis, the yellow canopy, the
sign "الثانوية التأهيلية شوقي", the flag and the first floor windows above;
and its blue gate with the railing on each side. The rest of that model
(its roof, a palm, a billboard, people) is left out.

Footprint: the city tiles' outline of the building (as rebuilt in
assets/zerktouni_buildings.glb, now excluded there), checked on the aerial
photo; the school is "Lycée Chaouki" in OpenStreetMap (tools/osm/chaouki.osm).

Run in Blender:

    blender -b --python tools/build_lycee_chaouki.py -- <Hi3D model>.glb assets/lycee_chaouki.glb

Model units: meters, origin on the ground at game (ORIGIN_X, ORIGIN_Z) (the
landmark anchor in src/main.js), in the middle of the front, at the
entrance. Blender x = game x, Blender y = -game z.
"""
import sys, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

src, out = sys.argv[sys.argv.index('--') + 1:][:2]

# Frame of the building: u along the boulevard (toward the south-east) from
# the north-west corner of the front, v toward the boulevard (south-west)
U = (0.7912, 0.6116)
V = (-0.6116, 0.7912)
# The tile outline's front north-west corner is (483.5, 2154.2): the building
# stands OUT m beyond the outline on every side, so that the tile building's
# walls (one piece with the whole campus, not removable as a whole) end up
# inside it, where the game removes what the landmark covers
OUT = 0.4
CORNER = (483.5 - (U[0] - V[0]) * OUT, 2154.2 - (U[1] - V[1]) * OUT)
ENTRANCE_U = 50.0
ORIGIN_X, ORIGIN_Z = CORNER[0] + U[0] * ENTRANCE_U, CORNER[1] + U[1] * ENTRANCE_U

DEPTH = 10.0
FLOORS = [0.0, 5.6, 9.2]        # floor levels (ground floor taller)
ROOF = 12.9
PARAPET = 13.6
TOWER = (93.0, 101.7, -10.4, 0.4, 16.6)   # u0, u1, v0, v1, height
WING = (83.1, 95.4, -51.2, -DEPTH)        # back wing: u0, u1, v0, v1


def fence_v(u):
    """Just inside the sidewalk's inner edge (16.2 m from the tile outline's
    front at its north-west end, 11 m at its south-east end)."""
    return 16.6 - 0.052 * (u - OUT) - 0.3


# Pieces of the Hi3D model (its units): box (x0, x1, y0, y1, z0, z1), the
# point put on the frame and where. Its front faces -y; door 2.2 m high.
HI3D_SCALE = 15.5
HI3D_GROUND = -0.372
HI3D_X = 0.11                   # middle of the entrance bay
ENTRANCE_BOX = (-0.095, 0.34, 0.19, 0.5, -0.38, 0.155)
ENTRANCE_Y, ENTRANCE_V = 0.345, 0.6     # its wall's front, 0.6 m out of ours
GATE_BOX = (-0.175, 0.33, -0.315, -0.245, -0.38, -0.15)
GATE_Y = -0.28                  # on the fence line
GATE_U = (ENTRANCE_U + HI3D_SCALE * (GATE_BOX[0] - HI3D_X), ENTRANCE_U + HI3D_SCALE * (GATE_BOX[1] - HI3D_X))
RAILINGS = 14.0                 # blue railings this far on each side of the gate, then a plain wall

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(7)


# --- Textures --------------------------------------------------------------------
def noise(n, cells):
    g = RNG.random((cells, cells))
    x = np.arange(n) * cells / n
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    j = (i + 1) % cells
    a = g[i][:, i] * (1 - f)[None, :] + g[i][:, j] * f[None, :]
    b = g[j][:, i] * (1 - f)[None, :] + g[j][:, j] * f[None, :]
    return a * (1 - f)[:, None] + b * f[:, None]


def grain(n):
    return 0.5 * noise(n, 8) + 0.3 * noise(n, 32) + 0.2 * RNG.random((n, n))


def image(name, rgb, alpha=None):
    """numpy (h, w, 3) sRGB 0..1, row 0 at the bottom -> packed Blender image."""
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    if alpha is not None: px[:, :, 3] = alpha
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def render_tex(color, n=512, stains=0.08):
    """Painted render, 4 m x 4 m: grain, faint grey stains running down."""
    g = grain(n)
    run = noise(n, 6)[:, :1] * 0 + noise(n, 12)   # streaks
    v = 1.0 + 0.05 * (g - 0.5) - stains * np.clip(run - 0.6, 0, 1) * 2
    return np.stack([v * color[0], v * color[1], v * color[2]], -1)


GLASS = np.array([0.13, 0.16, 0.20])
FRAME = np.array([0.55, 0.57, 0.58])


def window_tex(kind, w=512, h=256):
    """Steel-framed window, 4 m x 1.8 m: five lights of two rows of panes and
    a transom, grey frames. 'shutters': two lights covered by grey louvered
    shutters; 'bars': white bars in front (ground floor)."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    t = yy[..., None]
    rgb = GLASS * (0.7 + 0.7 * t) + 0.04 * RNG.random((h, w, 1))
    rgb += 0.08 * (np.sin((xx * 9 + yy * 3)) > 0.7)[..., None]          # sky reflections
    lights = 5
    lx = (xx * lights) % 1
    frame = (lx < 0.04) | (lx > 0.96) | (yy < 0.05) | (yy > 0.95) | (np.abs(yy - 0.72) < 0.02)
    frame |= (np.abs(lx - 0.5) < 0.015) & (yy < 0.72)
    frame |= (np.abs(yy - 0.36) < 0.012)
    rgb[frame] = FRAME
    if kind == 'shutters':
        for k in RNG.choice(lights, 2, replace=False):
            m = (xx * lights >= k) & (xx * lights < k + 1) & (yy < 0.95) & (yy > 0.05)
            louver = 0.55 + 0.1 * (((yy * h) % 9) < 3)
            rgb[m] = (np.array([0.62, 0.63, 0.63]) * louver[m][:, None])
    if kind == 'bars':
        bars = ((xx * w) % 26 < 4) | (np.abs(yy - 0.5) < 0.012)
        rgb[bars] = (0.90, 0.90, 0.88)
    return rgb


def claustra_tex(n=512, size=3.5):
    """Grid of small square openings, 3.5 m x 3.5 m: 35 cm holes every 70 cm."""
    yy, xx = np.mgrid[0:n, 0:n] / n * size
    hole = ((xx % 0.7) > 0.175) & ((xx % 0.7) < 0.525) & ((yy % 0.7) > 0.175) & ((yy % 0.7) < 0.525)
    rgb = render_tex((0.95, 0.95, 0.93), n, 0.03)
    rgb[hole] = (0.10, 0.10, 0.11)
    return rgb


def railing_tex(w=512, h=256):
    """Blue railing panel, 2.5 m x 1.5 m: bars every 13 cm with spear tips,
    two rails; alpha 0 between the bars."""
    a = np.zeros((h, w))
    xx = np.arange(w)[None, :] / w * 2.5 * np.ones((h, 1))
    yy = np.arange(h)[:, None] / h * 1.5 * np.ones((1, w))
    bx = xx % 0.13
    bars = (bx < 0.022) & (yy < 1.36)
    tip = (yy >= 1.36) & (yy < 1.5) & (np.abs(bx - 0.011) < 0.04 * (1.5 - yy) / 0.14)
    a[bars | tip] = 1
    a[(np.abs(yy - 0.12) < 0.03) | (np.abs(yy - 1.25) < 0.03)] = 1
    rgb = np.ones((h, w, 3)) * np.array([0.13, 0.42, 0.72])
    return rgb, a


def flowers_tex(n=256):
    """Bougainvillea: clusters of magenta bracts among dark green leaves."""
    g = 0.55 * noise(n, 20) + 0.45 * RNG.random((n, n))
    shade = 0.75 + 0.5 * RNG.random((n, n))
    leaf = np.stack([0.09 * shade, 0.22 * shade, 0.07 * shade], -1)
    flower = np.stack([0.62 * shade, 0.10 * shade, 0.36 * shade], -1)
    return np.where((g > 0.52)[..., None], flower, leaf)


def asphalt_tex(n=512):
    """School yard asphalt, 6 m x 6 m: grey grain, patches, faint cracks."""
    g = grain(n)
    v = 0.40 + 0.08 * (g - 0.5) + 0.05 * (noise(n, 5) - 0.5)
    v -= 0.06 * (np.abs(noise(n, 14) - 0.5) < 0.008)
    return np.stack([v, v * 1.0, v * 1.02], -1)


TRACK = (420.5, 2075.5, 19.5, 32.5, 3.2)   # game x, z of the middle, outer half width, half length, ring width
SPORTS_PX = 16                              # texture pixels per meter


def sports_tex():
    """The running track (tan, four lanes) around the handball court (grey
    asphalt, white lines: 40 m x 20 m, goal areas, 9 m lines, middle line),
    seen from above over the track's bounding box; alpha 0 outside."""
    _, _, hw, hl, ring = TRACK
    w, h = int(2 * hw * SPORTS_PX), int(2 * hl * SPORTS_PX)
    yy, xx = np.mgrid[0:h, 0:w] / SPORTS_PX
    x, y = xx - hw, yy - hl                       # from the middle, meters
    r = hw                                        # ends are half circles
    dy = np.clip(np.abs(y) - (hl - r), 0, None)
    d = np.sqrt(x ** 2 + dy ** 2)                 # distance from the middle line
    outer = d <= r
    inner = d <= r - ring
    rgb = np.zeros((h, w, 3))
    g = grain(max(w, h))[:h, :w]
    rgb[:] = np.array([0.62, 0.46, 0.33])[None, None, :] * (0.92 + 0.16 * g[..., None])
    for k in range(1, 4):                         # lane lines
        rgb[np.abs(d - (r - ring * k / 4)) < 0.03] = (0.93, 0.92, 0.88)
    a = np.where(outer, 1.0, 0.0)
    court = (0.36 + 0.06 * (g - 0.5))[..., None] * np.array([1.0, 1.0, 1.03])
    rgb[inner] = court[inner]
    line = np.zeros((h, w), bool)
    L_, W_ = 20.0, 10.0                           # half length, half width
    line |= (np.abs(np.abs(y) - L_) < 0.05) & (np.abs(x) <= W_)
    line |= (np.abs(np.abs(x) - W_) < 0.05) & (np.abs(y) <= L_)
    line |= (np.abs(y) < 0.05) & (np.abs(x) <= W_)
    for sgn in (-1, 1):                           # goal areas: 6 m, dashed 9 m
        gy = L_ - np.abs(y)
        q = np.sqrt(np.clip(np.abs(x) - 1.5, 0, None) ** 2 + gy ** 2)
        side = (np.sign(y) == sgn) & (gy >= 0)
        line |= side & (np.abs(q - 6.0) < 0.05)
        line |= side & (np.abs(q - 9.0) < 0.05) & (((np.arctan2(gy, x) * 9) % 1) < 0.5)
    line &= inner
    rgb[line] = (0.93, 0.93, 0.90)
    return rgb[::-1], a[::-1]                      # row 0 at the bottom (south)


def blue_court_tex(w=320, h=640):
    """Light blue court, 10 m x 20 m, white edge and middle line."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    g = grain(h)[:, :w]
    rgb = np.array([0.42, 0.62, 0.74])[None, None, :] * (0.92 + 0.12 * g[..., None])
    line = (xx < 0.012) | (xx > 0.988) | (yy < 0.006) | (yy > 0.994) | (np.abs(yy - 0.5) < 0.004)
    rgb[line] = (0.92, 0.93, 0.92)
    return rgb


def gravel_tex(n=256):
    g = grain(n)
    v = 0.62 + 0.15 * (g - 0.5)
    return np.stack([v, v * 0.98, v * 0.94], -1)


def mat(name, color, rough, metal=0.0, tex=None, alpha=False, decal=False):
    """decal: single faces (windows, panels), seen from both sides."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not (decal or alpha)
    nodes = m.node_tree.nodes
    b = nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = nodes.new('ShaderNodeTexImage')
        t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            m.blend_method = 'CLIP'
    return m


WHITE = (0.95, 0.95, 0.93)
# Texture sizes in meters (u, v) for the planar UVs; windows: one per face
TEX_SIZE = {'render': (4.0, 4.0), 'plinth': (4.0, 4.0), 'wall': (4.0, 4.0), 'roof': (6.0, 6.0),
            'claustra': (3.5, 3.5), 'railing': (2.5, 1.5), 'flowers': (2.0, 2.0), 'asphalt': (6.0, 6.0)}
MATS = {
    'render': mat('lycee_render', (1, 1, 1), 0.85, tex=image('lycee_render', render_tex(WHITE))),
    'plinth': mat('lycee_plinth', (1, 1, 1), 0.85, tex=image('lycee_plinth', render_tex((0.80, 0.76, 0.66), stains=0.05))),
    'wall': mat('lycee_wall', (1, 1, 1), 0.85, tex=image('lycee_wall', render_tex((0.93, 0.93, 0.90), stains=0.15))),
    'roof': mat('lycee_roof', (1, 1, 1), 0.95, tex=image('lycee_roof', gravel_tex())),
    'claustra': mat('lycee_claustra', (1, 1, 1), 0.85, tex=image('lycee_claustra', claustra_tex())),
    'window': mat('lycee_window', (1, 1, 1), 0.2, 0.3, tex=image('lycee_window', window_tex('plain')), decal=True),
    'shutters': mat('lycee_shutters', (1, 1, 1), 0.3, 0.2, tex=image('lycee_shutters', window_tex('shutters')), decal=True),
    'barred': mat('lycee_barred', (1, 1, 1), 0.3, 0.2, tex=image('lycee_barred', window_tex('bars')), decal=True),
    'railing': mat('lycee_railing', (1, 1, 1), 0.4, 0.5, tex=image('lycee_railing', *railing_tex()), alpha=True),
    'blue': mat('lycee_blue', (0.13, 0.42, 0.72), 0.4, 0.5),
    'flowers': mat('lycee_flowers', (1, 1, 1), 0.9, tex=image('lycee_flowers', flowers_tex())),
    'asphalt': mat('lycee_asphalt', (1, 1, 1), 0.9, tex=image('lycee_asphalt', asphalt_tex()), decal=True),
    'sports': mat('lycee_sports', (1, 1, 1), 0.85, tex=image('lycee_sports', *sports_tex()), alpha=True),
    'bluecourt': mat('lycee_bluecourt', (1, 1, 1), 0.7, tex=image('lycee_bluecourt', blue_court_tex()), decal=True),
}
meshes = {k: bmesh.new() for k in MATS}
UP = Vector((0, 0, 1))
Ub = Vector((U[0], -U[1], 0))
Vb = Vector((V[0], -V[1], 0))
ONE = ((0, 0), (1, 0), (1, 1), (0, 1))


def L(u, v, h=0.0):
    """Building frame -> Blender (relative to the origin, at u = ENTRANCE_U)."""
    return Ub * (u - ENTRANCE_U) + Vb * v + UP * h


def box(key, origin, a, b, c):
    bm = meshes[key]
    pts = [origin + a * i + b * j + c * k for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    vs = [bm.verts.new(p) for p in pts]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


def lbox(key, u0, u1, v0, v1, h0, h1):
    box(key, L(u0, v0, h0), Ub * (u1 - u0), Vb * (v1 - v0), UP * (h1 - h0))


def quad(key, a, b, c, d, uv=None):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])
    if uv:
        lay = bm.loops.layers.uv.verify()
        for l, q in zip(f.loops, uv): l[lay].uv = q
    return f


def blob(key, center, radii):
    """Bush: an icosphere scaled to radii, its surface made lumpy."""
    bm = meshes[key]
    m = Matrix.Translation(center) @ Matrix.Diagonal((*radii, 1))
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=m)
    for v in res['verts']:
        d = v.co - center
        v.co = center + d * RNG.uniform(0.8, 1.12)


# --- Building ----------------------------------------------------------------------
def block(u0, u1, v0, v1, top):
    """Body with its plinth, roof and parapet."""
    lbox('render', u0, u1, v0, v1, 0, top)
    lbox('roof', u0 + 0.3, u1 - 0.3, v0 + 0.3, v1 - 0.3, top, top + 0.02)
    for a0, a1, b0, b1 in ((u0, u1, v0, v0 + 0.25), (u0, u1, v1 - 0.25, v1), (u0, u0 + 0.25, v0, v1), (u1 - 0.25, u1, v0, v1)):
        lbox('render', a0, a1, b0, b1, top, top + (PARAPET - ROOF))
    lbox('plinth', u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, 0, 0.9)


def window_row(p, t, n, x0, x1, z, pitch=5.4, w=4.0, h=1.8, skip=(), kinds=('window',)):
    """Windows centered every `pitch` m from x0 to x1 along a wall (p: its
    start on the ground, t along it, n out of it), at height z, with a
    projecting sill and a shallow reveal. skip: (x0, x1) ranges left plain."""
    k = int((x1 - x0) // pitch)
    if k < 1: return
    off = x0 + (x1 - x0 - k * pitch) / 2 + pitch / 2
    for i in range(k):
        c = off + i * pitch
        if any(a - w / 2 < c < b + w / 2 for a, b in skip): continue
        a = p + t * (c - w / 2) + UP * z
        key = kinds[i % len(kinds)]
        quad(key, a + n * 0.01, a + t * w + n * 0.01, a + t * w + UP * h + n * 0.01, a + UP * h + n * 0.01, ONE)
        box('render', a - t * 0.12 + n * 0.0 - UP * 0.12, t * (w + 0.24), n * 0.16, UP * 0.12)   # sill
        box('render', a + UP * h, t * w, n * 0.12, UP * 0.1)                                   # lintel
        for s in (-0.1, w):
            box('render', a + t * s, t * 0.1, n * 0.12, UP * h)


def facade(a, b, skip=(), ground='barred'):
    """Rows of windows on the outside of the wall from a to b (Blender points
    on the ground; the outside is on the right going from a to b)."""
    t = (b - a)
    length = t.length
    t.normalize()
    n = Vector((t.y, -t.x, 0))
    window_row(a, t, n, 1.5, length - 1.5, 1.6, h=2.2, skip=skip, kinds=(ground,))
    window_row(a, t, n, 1.5, length - 1.5, FLOORS[1] + 1.0, skip=skip, kinds=('shutters', 'window', 'shutters'))
    window_row(a, t, n, 1.5, length - 1.5, FLOORS[2] + 1.0, skip=skip, kinds=('window',))
    for z in FLOORS[1:]:   # floor bands
        box('render', a + n * 0.0 + UP * (z - 0.08), t * length, n * 0.1, UP * 0.16)


u_t0 = TOWER[0]
block(0.0, u_t0, -DEPTH, 0.0, ROOF)
block(WING[0], WING[1], WING[2], WING[3], ROOF)
block(TOWER[0], TOWER[1], TOWER[2], TOWER[3], TOWER[4])
# Front (toward the boulevard): leave the entrance bay plain
half = HI3D_SCALE * (ENTRANCE_BOX[1] - ENTRANCE_BOX[0]) / 2 + 0.6
facade(L(0.0, 0.0), L(u_t0, 0.0), skip=((ENTRANCE_U - half, ENTRANCE_U + half),))
facade(L(u_t0, -DEPTH), L(0.0, -DEPTH))                       # courtyard side
facade(L(0.0, -DEPTH), L(0.0, 0.0), ground='window')           # north-west end
# Back wing: both long sides and its end
facade(L(WING[0], WING[3]), L(WING[0], WING[2]))
facade(L(WING[1], WING[2]), L(WING[1], WING[3]))
facade(L(WING[0], WING[2]), L(WING[1], WING[2]))
# Stair tower: grid of openings on its front and its side, a door at the foot
u0, u1, v0, v1, th = TOWER


def claustra(a, t, n, x0, x1, z0, z1):
    p = a + n * 0.02
    quad('claustra', p + t * x0 + UP * z0, p + t * x1 + UP * z0, p + t * x1 + UP * z1, p + t * x0 + UP * z1,
         ((x0 / 3.5, z0 / 3.5), (x1 / 3.5, z0 / 3.5), (x1 / 3.5, z1 / 3.5), (x0 / 3.5, z1 / 3.5)))


claustra(L(u0, v1), Ub, Vb, 1.4, u1 - u0 - 1.4, 4.2, th - 1.4)
claustra(L(u1, v1), -Vb, Ub, 1.4, v1 - v0 - 1.4, 4.2, th - 1.4)
quad('barred', L(u0 + 2.5, v1 + 0.01, 0.3), L(u1 - 2.5, v1 + 0.01, 0.3), L(u1 - 2.5, v1 + 0.01, 3.2), L(u0 + 2.5, v1 + 0.01, 3.2), ONE)

# --- Front yard: wall, railings, palms, bougainvillea --------------------------
def fence_point(u):
    return L(u, fence_v(u))


def wall_run(ua, ub, railing):
    """Along the fence line from u = ua to ub: a white wall 2.4 m high, or a
    low wall with blue railing panels and posts with blue caps."""
    a, b = fence_point(ua), fence_point(ub)
    t = (b - a).normalized()
    n = Vector((-t.y, t.x, 0))
    length = (b - a).length
    if not railing:
        box('wall', a - n * 0.15 - UP * 0.2, b - a, n * 0.3, UP * 2.6)
        box('wall', a - n * 0.2 + UP * 2.4, b - a, n * 0.4, UP * 0.1)
        return
    box('wall', a - n * 0.15 - UP * 0.2, b - a, n * 0.3, UP * 0.9)
    k = max(1, round(length / 2.5))
    step = (b - a) / k
    for i in range(k + 1):
        p = a + step * i
        box('wall', p - t * 0.25 - n * 0.25 - UP * 0.2, t * 0.5, n * 0.5, UP * 2.6)   # pillar
        box('blue', p - t * 0.1 - n * 0.1 + UP * 2.4, t * 0.2, n * 0.2, UP * 0.25)    # cap
        if i < k:
            q = p + UP * 0.7
            quad('railing', q + t * 0.25, q + step - t * 0.25, q + step - t * 0.25 + UP * 1.5, q + t * 0.25 + UP * 1.5, ONE)


g0, g1 = GATE_U
wall_run(-1.0, g0 - RAILINGS, False)
wall_run(g0 - RAILINGS, g0, True)
wall_run(g1, g1 + RAILINGS, True)
wall_run(g1 + RAILINGS, TOWER[1], False)
# Bougainvillea over the wall on each side of the gate, as on the photos
for u in (g1 + 3.0, g0 - 8.0, 12.0, 78.0):
    p = fence_point(u)
    for du, dv, h, r in ((-1.2, -0.7, 2.5, 0.8), (0.0, -0.9, 2.8, 1.0), (1.3, -0.6, 2.4, 0.7), (0.4, -1.6, 1.4, 0.9), (-0.8, -1.5, 1.0, 0.8)):
        blob('flowers', p + Ub * du + Vb * dv + UP * h, (r * 1.2, r * 0.8, r * 0.75))

# --- Campus up to boulevard Brahim Roudani (aerial photo) ---------------------
def G(x, z, h=0.0):
    """Game (x, z) -> Blender, relative to the origin."""
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), h))


def game_of(u, v):
    return (CORNER[0] + U[0] * u + V[0] * v, CORNER[1] + U[1] * u + V[1] * v)


LYCEE_WALL_START = game_of(-1.0, fence_v(-1.0))
# The sidewalks' inner edge (city tiles), 0.3 m in: boulevard Zerktouni from
# the crossing to the front yard's wall, boulevard Brahim Roudani from the
# corner of the building north of the track to the crossing
ZERKTOUNI_WALL = [(361.5, 2083.1), (446.6, 2147.2), LYCEE_WALL_START]
ROUDANI_WALL = [(398.3, 2033.6), (362.4, 2080.6), (361.5, 2083.1)]


def solid_wall(points):
    for p, q in zip(points, points[1:]):
        a, b = G(*p), G(*q)
        t = (b - a).normalized()
        n = Vector((-t.y, t.x, 0))
        box('wall', a - n * 0.15 - UP * 0.2, b - a, n * 0.3, UP * 2.6)
        box('wall', a - n * 0.2 + UP * 2.4, b - a, n * 0.4, UP * 0.1)
        k = max(1, round((b - a).length / 5.0))
        for i in range(k + 1):
            c = a + (b - a) * (i / k)
            box('wall', c - t * 0.25 - n * 0.25 - UP * 0.2, t * 0.5, n * 0.5, UP * 2.75)


solid_wall(ZERKTOUNI_WALL)
solid_wall(ROUDANI_WALL)
# Asphalt yard inside the walls, the buildings stand on it
YARD = [(363.5, 2084.0), (398.6, 2036.6), (452.0, 2036.0), (470.0, 2048.0), (445.0, 2100.0), (412.0, 2112.0), (396.0, 2108.0)]
f = meshes['asphalt'].faces.new([meshes['asphalt'].verts.new(G(x, z, 0.03)) for x, z in YARD])
# Running track and handball court (one textured quad, alpha outside the oval)
tx, tz, hw, hl, _ = TRACK
quad('sports', G(tx - hw, tz + hl, 0.05), G(tx + hw, tz + hl, 0.05), G(tx + hw, tz - hl, 0.05), G(tx - hw, tz - hl, 0.05), ONE)
# Blue court along the white wing, 10 m x 20 m
c = Vector((448.5, 2072.5)); d = Vector((-0.48, 0.88)); w_ = Vector((0.88, 0.48))
pts = [c - d * 10 - w_ * 5, c - d * 10 + w_ * 5, c + d * 10 + w_ * 5, c + d * 10 - w_ * 5]
quad('bluecourt', *(G(p.x, p.y, 0.05) for p in pts), ONE)

# Trees, written for the game (kind, x, y, z, yaw): palms in the front
# yard, leafy trees in rows inside the walls
PROPS = []
for u, v in ((9.0, 7.0), (24.0, 6.5), (40.0, 6.0), (61.0, 5.5), (73.0, 5.0), (86.0, 5.0)):
    x, z = game_of(u, v)
    PROPS.append(['palm_free', round(x, 2), 0.0, round(z, 2), 0.0])


def tree_row(points, inset, step):
    for p, q in zip(points, points[1:]):
        p, q = np.array(p), np.array(q)
        t = (q - p) / np.linalg.norm(q - p)
        n = np.array([-t[1], t[0]])          # left of the line (inside the campus)
        k = int(np.linalg.norm(q - p) // step)
        for i in range(k):
            x, z = p + t * (step * (i + 0.5)) + n * inset
            PROPS.append(['ficus_free', round(float(x), 2), 0.0, round(float(z), 2), 0.0])


tree_row([(362.4, 2080.6), (398.3, 2033.6)], 3.5, 6.5)          # along Roudani (the campus on the left going north)
tree_row(ZERKTOUNI_WALL[:2], -3.5, 7.0)                         # along Zerktouni, in front of the buildings
for x, z in ((388.0, 2050.0), (384.0, 2068.0), (392.0, 2094.0), (378.0, 2082.0)):  # thicket west of the track
    PROPS.append(['ficus_free', x, 0.0, z, 0.0])
import json, os
json.dump(PROPS, open(os.path.splitext(out)[0] + '.props.json', 'w'))
print('props', len(PROPS))

# --- Mesh objects ------------------------------------------------------------------
def planar_uvs(bm, su, sv):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if any(l[uv].uv.length_squared > 0 for l in f.loops): continue  # set already
        n = f.normal
        if abs(n.z) > 0.7:
            for l in f.loops: l[uv].uv = (l.vert.co.x / su, l.vert.co.y / sv)
        else:
            t = Vector((-n.y, n.x, 0)).normalized()
            for l in f.loops: l[uv].uv = (l.vert.co.dot(t) / su, l.vert.co.z / sv)


coll = bpy.context.scene.collection
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('lycee_' + key)
    if key in ('asphalt', 'sports', 'bluecourt'):     # ground: facing up
        for f in bm.faces:
            f.normal_update()
            if f.normal.z < 0: f.normal_flip()
    elif key not in ('railing', 'window', 'shutters', 'barred', 'claustra'):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX_SIZE: planar_uvs(bm, *TEX_SIZE[key])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('lycee_' + key, me))

# --- Entrance and gate from the Hi3D model (mesh and textures as they are) --
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=src)
hi3d = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
mw = hi3d.matrix_world.copy()
hi3d.data.transform(mw)
for o in [o for o in bpy.data.objects if o not in before and o is not hi3d]:
    bpy.data.objects.remove(o)
hi3d.parent = None
hi3d.matrix_world = Matrix.Identity(4)


def piece(name, bx, y_ref, v_at, u_at=ENTRANCE_U, sink=0.03):
    """Copy of the faces of the Hi3D model inside box bx, scaled and put on the
    frame: the model's x = HI3D_X at u_at, its y = y_ref at v_at (its -y
    toward the boulevard), its ground on ours."""
    me = hi3d.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    x0, x1, y0, y1, z0, z1 = bx
    dead = [f for f in bm.faces if not (lambda c: x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1)(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(me)
    bm.free()
    s = HI3D_SCALE
    m = Matrix.Identity(4)
    m.col[0][:3] = Ub * s
    m.col[1][:3] = -Vb * s
    m.col[2][:3] = UP * s
    o3 = L(u_at, v_at, -sink) - Ub * (s * HI3D_X) + Vb * (s * y_ref) - UP * (s * HI3D_GROUND)
    m.col[3][:3] = o3
    me.transform(m)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    print(name, 'triangles', sum(len(p.vertices) - 2 for p in me.polygons))
    return o


piece('lycee_entrance', ENTRANCE_BOX, ENTRANCE_Y, ENTRANCE_V)
piece('lycee_gate', GATE_BOX, GATE_Y, fence_v(ENTRANCE_U))
# Roof over the cut entrance bay
top = HI3D_SCALE * (ENTRANCE_BOX[5] - HI3D_GROUND) - 0.03
bm = bmesh.new()
meshes['render'] = bm
lbox('render', ENTRANCE_U + HI3D_SCALE * (ENTRANCE_BOX[0] - HI3D_X), ENTRANCE_U + HI3D_SCALE * (ENTRANCE_BOX[1] - HI3D_X),
     -0.2, ENTRANCE_V + 0.1, top, top + 0.25)
me = bpy.data.meshes.new('lycee_entrance_cap')
planar_uvs(bm, 4.0, 4.0)
bm.to_mesh(me)
bm.free()
me.materials.append(MATS['render'])
coll.objects.link(bpy.data.objects.new('lycee_entrance_cap', me))
bpy.data.objects.remove(hi3d)

for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces, 'origin', ORIGIN_X, ORIGIN_Z)
