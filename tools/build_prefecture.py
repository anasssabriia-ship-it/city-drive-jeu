"""Builds the Préfecture de Police of Casablanca (boulevard Zerktouni, corner
of rue Ibnou Bouraid) for the game, from reference pictures: a cream central
body with grids of deep square windows around a stepped opening of blue
glass, six white columns rising in front of it, a pink stone portal with
three arches, the crest and "PREFECTURE DE POLICE / ولاية الأمن", wide
stairs; two towers on the sides, set back, with a column of eight-pointed
star rosettes on their fronts, running deep behind (U plan). Footprint from
OpenStreetMap (way 243446011), moved onto the city model (+3, -9 m here).

Also the fences of the block (traced on the city's sidewalks):
  - boulevard Zerktouni and rue Ibnou Bouraid, in front of the prefecture:
    a low stone curb and a light grey metal railing;
  - boulevard Brahim Roudani and the corner with Zerktouni, along the
    buildings next to it: a white wall with pillars and a tall hedge.

Run in Blender:

    blender -b --python tools/build_prefecture.py -- assets/prefecture.glb

Model units: meters, origin on the ground at game (ORIGIN_X, ORIGIN_Z) (the
landmark anchor in src/main.js), in the middle of the central body's front.
"""
import sys, math
import bpy, bmesh
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]

# Frame of the building: u along the boulevard (toward the south-east), v
# toward the boulevard (north-east), in game (x, z)
U = (0.8165388, 0.57729055)
V = (0.57729055, -0.8165388)
ORIGIN_X, ORIGIN_Z = 426.0, 2214.1  # footprint corner (445.2, 2227.7) - 23.5 u

FLOOR = 3.5
BODY_W = 22.5        # half width of the central body
BODY_FRONT, BODY_BACK = 7.6, -9.0
RECESS = 5.0         # depth of the glass opening
BODY_H = 40.0
TOWER = [(-36.5, -22.5), (22.5, 37.5)]  # X ranges
TOWER_FRONT, TOWER_BACK = 3.6, -38.0
TOWER_H = 37.0
# Stepped opening of the central body: (top height, half width), bottom up
STEPS = [(21.0, 14.0), (29.0, 8.0), (33.0, 3.2)]

# Fences, game (x, z), on the block's edge inside the sidewalks
ROUDANI = [(227.5, 2236.0), (343.6, 2104.2)]
ZERKTOUNI = [(343.6, 2104.2), (358.0, 2113.0), (483.2, 2204.1)]
IBNOU_BOURAID = [(483.2, 2204.1), (483.2, 2206.9), (366.0, 2368.5)]
HEDGE_END = (412.1, 2151.2)   # where the prefecture's railing starts on Zerktouni
GAPS = [((286.5, 2167.0), 7.0),   # parking between the buildings, Roudani
        ((451.0, 2178.8), 5.0),   # main entrance, Zerktouni
        ((431.0, 2276.0), 8.0)]   # cars, Ibnou Bouraid

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(11)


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


def render_tex(color, n=512, size=4.0, joints=True):
    """Painted render, 4 m x 4 m: grain, faint stains and, on the walls,
    joints every 3.5 m in height."""
    g = grain(n)
    v = 1.0 + 0.07 * (g - 0.5) - 0.06 * np.clip(noise(n, 4) - 0.55, 0, 1)
    if joints:
        yy = np.mgrid[0:n, 0:n][0] / (n / size)
        v = np.where(np.abs(((yy + 1.75) % 3.5) - 1.75) < 0.015, v * 0.86, v)
    return np.stack([v * color[0], v * color[1], v * color[2]], -1)


def glass_tex(w=512, h=1024, base=(0.16, 0.36, 0.62)):
    """Blue curtain wall, 6 m x 14 m: panes 1.5 m x 3.5 m with a sky
    gradient, a few blinds, thin mullions."""
    rgb = np.zeros((h, w, 3))
    rows, cols = 4, 4
    fh, cw = h // rows, w // cols
    for r in range(rows):
        for c in range(cols):
            t = np.linspace(0, 1, fh)[:, None]
            pane = np.array(base) * (0.7 + 0.5 * t) + RNG.normal(0, 0.025, 3)
            pane = np.broadcast_to(pane[:, None, :], (fh, cw, 3)).copy()
            if RNG.random() < 0.25:
                k = int(fh * RNG.uniform(0.3, 0.8))
                pane[k:] = pane[k:] * 0.5 + 0.25
            rgb[r * fh:(r + 1) * fh, c * cw:(c + 1) * cw] = pane
    yy, xx = np.mgrid[0:h, 0:w]
    rgb += 0.07 * (np.sin((xx * 0.7 + yy) / 41.0) > 0.88)[..., None]
    mull = ((xx % cw) < 4) | ((yy % fh) < 6)
    rgb[mull] = (0.78, 0.80, 0.80)
    return rgb


def window_tex(n=256):
    """One square window (1.5 m): dark blue glass, white frame and cross bar."""
    yy, xx = np.mgrid[0:n, 0:n] / n
    t = yy[..., None]
    rgb = np.array([0.10, 0.16, 0.34]) * (0.8 + 0.6 * t) + 0.03 * RNG.random((n, n, 1))
    frame = (xx < 0.06) | (xx > 0.94) | (yy < 0.06) | (yy > 0.94) | (np.abs(xx - 0.5) < 0.025)
    rgb[frame] = (0.86, 0.86, 0.82)
    return rgb


def hedge_tex(n=512, size=4.0):
    """Clipped hedge, 4 m x 4 m: dark green leaves, light and shade."""
    g = 0.45 * noise(n, 64) + 0.35 * noise(n, 160) + 0.2 * RNG.random((n, n))
    v = 0.55 + 0.6 * (g - 0.5) + 0.15 * (noise(n, 6) - 0.5)
    return np.stack([v * 0.16, v * 0.30, v * 0.11], -1)


def railing_tex(w=512, h=128):
    """Railing panel, 2.5 m x 1.2 m: top and bottom rails, vertical bars
    every 12 cm; alpha 0 between the bars."""
    a = np.zeros((h, w))
    xx = np.arange(w) / w * 2.5
    yy = np.arange(h) / h * 1.2
    bars = (xx % 0.12) < 0.025
    a[:, bars] = 1
    a[(yy < 0.06) | ((yy > 1.10)) | (np.abs(yy - 0.18) < 0.02)] = 1
    rgb = np.ones((h, w, 3)) * np.array([0.72, 0.74, 0.75])
    return rgb, a


def mat(name, color, rough, metal=0.0, tex=None, alpha=False, decal=False):
    """decal: single faces (glass, signs, panels), seen from both sides."""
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


CREAM = (0.94, 0.87, 0.62)
# Texture sizes in meters (u, v) for the planar UVs; window: one per face
TEX_SIZE = {'render': (4.0, 4.0), 'white': (4.0, 4.0), 'stone': (4.0, 4.0), 'curtain': (6.0, 14.0),
            'steps': (4.0, 4.0), 'hedge': (4.0, 4.0), 'wall': (4.0, 4.0), 'railing': (2.5, 1.2)}
MATS = {
    'render': mat('pref_render', (1, 1, 1), 0.85, tex=image('pref_render', render_tex(CREAM))),
    'white': mat('pref_white', (1, 1, 1), 0.6, tex=image('pref_white', render_tex((0.95, 0.95, 0.93), joints=False))),
    'stone': mat('pref_stone', (1, 1, 1), 0.7, tex=image('pref_stone', render_tex((0.80, 0.68, 0.62)))),
    'curtain': mat('pref_curtain', (1, 1, 1), 0.08, 0.6, tex=image('pref_curtain', glass_tex()), decal=True),
    'window': mat('pref_window', (1, 1, 1), 0.15, 0.4, tex=image('pref_window', window_tex()), decal=True),
    'arch': mat('pref_arch', (1, 1, 1), 0.08, 0.6, tex=image('pref_arch', glass_tex(256, 512, (0.20, 0.30, 0.42))), decal=True),
    'rosette': mat('pref_rosette', (0.30, 0.29, 0.28), 0.7, decal=True),
    'dark': mat('pref_dark', (0.12, 0.11, 0.10), 0.6, decal=True),
    'gold': mat('pref_gold', (0.78, 0.60, 0.22), 0.35, 0.8, decal=True),
    'red': mat('pref_red', (0.60, 0.08, 0.07), 0.5, decal=True),
    'green': mat('pref_green', (0.06, 0.32, 0.14), 0.5, decal=True),
    'steps': mat('pref_steps', (1, 1, 1), 0.85, tex=image('pref_steps', render_tex((0.78, 0.76, 0.72), joints=False))),
    'hedge': mat('pref_hedge', (1, 1, 1), 0.95, tex=image('pref_hedge', hedge_tex())),
    'wall': mat('pref_wall', (1, 1, 1), 0.85, tex=image('pref_wall', render_tex((0.92, 0.92, 0.90), joints=False))),
    'curb': mat('pref_curb', (0.62, 0.61, 0.58), 0.9),
    'metal': mat('pref_metal', (0.70, 0.72, 0.73), 0.35, 0.8),
    'railing': mat('pref_railing', (1, 1, 1), 0.35, 0.8, tex=image('pref_railing', *railing_tex()), alpha=True),
}
meshes = {k: bmesh.new() for k in MATS}
UP = Vector((0, 0, 1))
# Blender directions of u and v (Blender y = -game z)
Ub = Vector((U[0], -U[1], 0))
Vb = Vector((V[0], -V[1], 0))


def L(x, v, h=0.0):
    """Building frame (x along u from the origin, v, height) -> Blender."""
    return Ub * x + Vb * v + UP * h


def G(x, z, h=0.0):
    """Game (x, z) -> Blender, relative to the origin."""
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), h))


def box(key, origin, u, v, w):
    bm = meshes[key]
    c = [origin + u * i + v * j + w * k for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    vs = [bm.verts.new(p) for p in c]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


def lbox(key, x0, x1, v0, v1, h0, h1):
    """Box in the building frame."""
    box(key, L(x0, v0, h0), Ub * (x1 - x0), Vb * (v1 - v0), UP * (h1 - h0))


def quad(key, a, b, c, d, uv=None):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])
    if uv:
        lay = bm.loops.layers.uv.verify()
        for l, q in zip(f.loops, uv): l[lay].uv = q
    return f


def poly(key, pts):
    bm = meshes[key]
    return bm.faces.new([bm.verts.new(p) for p in pts])


def cylinder(key, base, r, h, n=16):
    bm = meshes[key]
    lo = [bm.verts.new(base + Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0))) for i in range(n)]
    hi = [bm.verts.new(v.co + UP * h) for v in lo]
    bm.faces.new(hi)
    bm.faces.new(lo[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


WINDOW_UV = ((0, 0), (1, 0), (1, 1), (0, 1))


def window(p, t, n, w, h, depth=0.45):
    """Deep square window on a wall: p = bottom-left on the wall, t along the
    wall, n out of it. Glass set back, reveals standing out around it."""
    quad('window', p + n * 0.01, p + t * w + n * 0.01, p + t * w + UP * h + n * 0.01, p + UP * h + n * 0.01, WINDOW_UV)
    f = 0.22
    box('render', p - t * f - UP * f, t * f, n * depth, UP * (h + 2 * f))
    box('render', p + t * w - UP * f, t * f, n * depth, UP * (h + 2 * f))
    box('render', p - UP * f, t * w, n * depth, UP * f)
    box('render', p + UP * h, t * w, n * depth, UP * f)


def window_grid(p0, t, n, x0, x1, z0, z1, pitch=3.0, w=1.7, h=1.8, floor=FLOOR):
    """Windows centered every `pitch` m from x0 to x1 along the wall, one row
    per floor from z0 up to z1."""
    k = int((x1 - x0) // pitch)
    if k < 1: return
    off = x0 + (x1 - x0 - k * pitch) / 2 + pitch / 2
    z = z0
    while z + h <= z1 + 0.01:
        for i in range(k):
            window(p0 + t * (off + i * pitch - w / 2) + UP * z, t, n, w, h)
        z += floor


def wall_windows(a, b, z0, z1, pitch=3.0, margin=1.5, **kw):
    """Windows on the outside of the wall from a to b (Blender points on the
    ground, the outside on the right going from a to b)."""
    t = (b - a)
    length = t.length
    t = t.normalized()
    n = Vector((t.y, -t.x, 0))
    window_grid(a, t, n, margin, length - margin, z0, z1, pitch, **kw)


# --- Central body ------------------------------------------------------------
W = BODY_W
recess_v = BODY_FRONT - RECESS
lbox('render', -W, W, BODY_BACK, recess_v, 0, BODY_H)            # behind the opening
prev = 0.0
for top, half in STEPS:                                           # front layer, around the opening
    lbox('render', -W, -half, recess_v, BODY_FRONT, prev, top)
    lbox('render', half, W, recess_v, BODY_FRONT, prev, top)
    prev = top
lbox('render', -W, W, recess_v, BODY_FRONT, prev, BODY_H)
lbox('render', -W - 0.4, W + 0.4, BODY_BACK - 0.4, BODY_FRONT + 0.4, BODY_H, BODY_H + 1.2)  # cornice
lbox('white', -9, 9, -6, 0, BODY_H + 1.2, BODY_H + 4.0)          # machine room
# Blue glass in the opening, its sides and soffits
prev = 0.0
for top, half in STEPS:
    pts = [L(-half, recess_v + 0.02, prev), L(half, recess_v + 0.02, prev), L(half, recess_v + 0.02, top), L(-half, recess_v + 0.02, top)]
    quad('curtain', *pts)
    prev = top
# Front windows: the shoulders beside the opening, then full rows above it
FRONT = L(-W, BODY_FRONT)
z = 6.0
while z + 1.8 <= BODY_H - 1.5:
    half = next((hw for top, hw in STEPS if z + 1.8 < top), 0.0)
    for side in (-1, 1):
        x0, x1 = (-W, -half - 0.6) if side < 0 else (half + 0.6, W)
        if half > 0.0 and x1 - x0 > 2.5:
            window_grid(L(x0, BODY_FRONT), Ub, Vb, 0, x1 - x0, z, z + 1.8)
    if half == 0.0:
        window_grid(L(-W, BODY_FRONT), Ub, Vb, 0, 2 * W, z, z + 1.8)
    z += FLOOR
# Back of the central body (courtyard)
wall_windows(L(-W, BODY_BACK), L(W, BODY_BACK), 6.0, BODY_H - 1.5)
# Ground floor glass behind the columns
# Columns: (x, height) in front of the opening
for x, h in ((-13.0, 21.0), (13.0, 21.0), (-7.0, 29.0), (7.0, 29.0), (-2.6, 33.0), (2.6, 33.0)):
    cylinder('white', L(x, recess_v + 1.6), 0.55, h)

# --- Portal --------------------------------------------------------------------
PF = BODY_FRONT + 3.4   # its front
PH = 15.0
lbox('stone', -7.0, 7.0, BODY_FRONT - 0.2, PF, 0.85, PH)
lbox('stone', -2.6, 2.6, BODY_FRONT - 0.2, PF, PH, PH + 2.4)       # raised middle for the crest
lbox('stone', -7.3, 7.3, BODY_FRONT - 0.2, PF + 0.3, PH - 0.5, PH)  # cornice


def arch(xc, half, spring, ring=0.35):
    """Arched glass on the portal's front (round top), in a dark frame."""
    for key, d, hw, extra in (('dark', 0.02, half + ring, ring), ('arch', 0.04, half, 0.0)):
        pts = [L(xc - hw, PF + d, 0.85)]
        for i in range(13):
            a = math.pi - math.pi * i / 12
            pts.append(L(xc + hw * math.cos(a), PF + d, spring + hw * math.sin(a)))
        pts.append(L(xc + hw, PF + d, 0.85))
        poly(key, pts)


arch(0.0, 1.8, 8.8)
arch(-4.4, 1.5, 7.0)
arch(4.4, 1.5, 7.0)
# Crest: green shield with a red heart, gold border, a crown on top
c = L(0, PF + 0.06, PH + 0.6)
shield = [Vector((-1.0, 0, 2.6)), Vector((1.0, 0, 2.6)), Vector((1.0, 0, 1.0)), Vector((0, 0, -0.1)), Vector((-1.0, 0, 1.0))]
rot = lambda p: L(p.x, 0, p.z) + c
poly('gold', [rot(p * 1.12 + Vector((0, 0, -0.1))) for p in shield])
quad('green', *(rot(Vector(p)) + Vb * 0.02 for p in ((-0.85, 0, 1.0), (0.85, 0, 1.0), (0.85, 0, 2.45), (-0.85, 0, 2.45))))
poly('red', [rot(Vector(p)) + Vb * 0.04 for p in ((-0.35, 0, 1.3), (0.35, 0, 1.3), (0.35, 0, 2.0), (0, 0, 2.25), (-0.35, 0, 2.0))])
lbox('gold', -0.8, 0.8, PF, PF + 0.15, PH + 3.2, PH + 3.6)

# Stairs and the landing in front of the entrance (0.85 m up)
lbox('steps', -16.0, 16.0, BODY_FRONT - 0.2, PF + 2.0, 0, 0.85)
for i in range(5):
    lbox('steps', -16.0, 16.0, PF + 2.0, PF + 2.0 + 0.4 * (5 - i), 0, 0.17 * (i + 1))
for x in (-16.0, 16.0):   # rails on the sides of the stairs
    lbox('metal', x - 0.04, x + 0.04, BODY_FRONT, PF + 4.0, 0.85, 1.85)

# --- Side towers -----------------------------------------------------------------
ROS_R = 1.75


def rosette(center, n_out):
    """Eight-pointed star (two squares) with a light ring and a dark hole."""
    t = Vector((n_out.y, -n_out.x, 0)) * -1
    for k, (key, r, d) in enumerate((('rosette', ROS_R, 0.05), ('white', ROS_R * 0.62, 0.08), ('dark', ROS_R * 0.38, 0.11))):
        if k == 0:
            pts = []
            for i in range(16):
                a = math.pi * i / 8 + math.pi / 16
                rr = r if i % 2 == 0 else r * 0.76
                pts.append(center + n_out * d + t * (rr * math.cos(a)) + UP * (rr * math.sin(a)))
            poly(key, pts)
        else:
            pts = [center + n_out * d + t * (r * math.cos(2 * math.pi * i / 16)) + UP * (r * math.sin(2 * math.pi * i / 16)) for i in range(16)]
            poly(key, pts)


for x0, x1 in TOWER:
    lbox('render', x0, x1, TOWER_BACK, TOWER_FRONT, 0, TOWER_H)
    lbox('render', x0 - 0.3, x1 + 0.3, TOWER_BACK - 0.3, TOWER_FRONT + 0.3, TOWER_H, TOWER_H + 1.0)
    lbox('render', x0 + 2.0, x1 - 2.0, TOWER_FRONT - 4.0, TOWER_FRONT - 1.5, TOWER_H + 1.0, TOWER_H + 3.0)  # crown
    xc = (x0 + x1) / 2
    # Groove down the front with the rosettes
    lbox('render', xc - 3.4, xc - 2.2, TOWER_FRONT, TOWER_FRONT + 0.5, 4.0, TOWER_H - 2.0)
    lbox('render', xc + 2.2, xc + 3.4, TOWER_FRONT, TOWER_FRONT + 0.5, 4.0, TOWER_H - 2.0)
    z = 9.0
    while z < TOWER_H - 3.5:
        rosette(L(xc, TOWER_FRONT, z), Vb)
        z += 4.4
    # Narrow windows near the front corners, grid along the long sides and the back
    outer = x0 if xc < 0 else x1
    inner = x1 if xc < 0 else x0
    for side_x in (outer, inner):
        s = 1 if side_x == x1 else -1
        front = BODY_BACK if side_x == inner else TOWER_FRONT  # beside the central body: only behind it
        a, b = (L(side_x, TOWER_BACK), L(side_x, front)) if s > 0 else (L(side_x, front), L(side_x, TOWER_BACK))
        wall_windows(a, b, 4.5, TOWER_H - 1.5, pitch=2.6, w=0.9, h=1.6)
    wall_windows(L(x0, TOWER_BACK), L(x1, TOWER_BACK), 4.5, TOWER_H - 1.5, pitch=2.6, w=0.9, h=1.6)
    # Entrance at the foot of the front
    quad('window', L(xc - 2.0, TOWER_FRONT + 0.01, 0), L(xc + 2.0, TOWER_FRONT + 0.01, 0), L(xc + 2.0, TOWER_FRONT + 0.01, 3.2), L(xc - 2.0, TOWER_FRONT + 0.01, 3.2), WINDOW_UV)


# --- Signs -----------------------------------------------------------------------
def text(body, x, h, size, font=None, align='CENTER'):
    bpy.ops.object.text_add(location=L(x, PF + 0.05, h))
    o = bpy.context.object
    o.data.body = body
    if font: o.data.font = bpy.data.fonts.load(font)
    o.data.align_x = align
    o.data.size = size
    o.data.extrude = 0.03
    o.rotation_euler = (math.pi / 2, 0, math.atan2(-Ub.y, -Ub.x))  # reads from the street
    o.data.materials.append(MATS['dark'])


BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
text('PREFECTURE DE POLICE', 4.0, 12.6, 0.62, BOLD)  # on the left seen from the street
# "ولاية الأمن", already shaped (presentation forms) and in visual order
text('ﻦﻣﻷﺍ ﺔﻳﻻﻭ', -4.0, 12.5, 0.8, BOLD)


# --- Fences ----------------------------------------------------------------------
def runs(points, start=None, end=None):
    """Polyline (game x, z), cut to [start, end] (points on it) and at the gaps."""
    P = [np.array(p, float) for p in points]

    def where(q):
        best = None
        acc = 0.0
        for i in range(len(P) - 1):
            d = P[i + 1] - P[i]
            ln = np.linalg.norm(d)
            t = np.clip(np.dot(np.array(q) - P[i], d) / ln ** 2, 0, 1)
            dist = np.linalg.norm(P[i] + d * t - q)
            if best is None or dist < best[0]: best = (dist, acc + t * ln)
            acc += ln
        return best

    total = sum(np.linalg.norm(P[i + 1] - P[i]) for i in range(len(P) - 1))
    s0 = where(start)[1] if start else 0.0
    s1 = where(end)[1] if end else total
    cuts = [(s0, s1)]
    for g, w in GAPS:
        d, s = where(g)
        if d > 6: continue
        cuts = [piece for a, b in cuts for piece in ((a, min(b, s - w / 2)), (max(a, s + w / 2), b)) if piece[1] - piece[0] > 0.5]

    def at(s):
        acc = 0.0
        for i in range(len(P) - 1):
            ln = np.linalg.norm(P[i + 1] - P[i])
            if s <= acc + ln: return P[i] + (P[i + 1] - P[i]) * (s - acc) / ln
            acc += ln
        return P[-1]

    res = []
    for a, b in cuts:
        knots = [a] + [s for s in np.cumsum([0] + [np.linalg.norm(P[i + 1] - P[i]) for i in range(len(P) - 1)]) if a < s < b] + [b]
        res.append([at(s) for s in knots])
    return res


def segments(points):
    for run in points:
        for p, q in zip(run, run[1:]):
            a, b = G(*p), G(*q)
            if (b - a).length > 0.2: yield a, b


def railing_fence(lines):
    """Stone curb, 2.5 m railing panels and square posts."""
    for a, b in segments(lines):
        t = (b - a).normalized()
        n = Vector((-t.y, t.x, 0))
        length = (b - a).length
        box('curb', a - n * 0.2 - UP * 0.3, b - a, n * 0.4, UP * 0.75)
        k = max(1, round(length / 2.5))
        step = (b - a) / k
        for i in range(k):
            p = a + step * i + UP * 0.45
            quad('railing', p, p + step, p + step + UP * 1.2, p + UP * 1.2, ((0, 0), (1, 0), (1, 1), (0, 1)))
            box('metal', p - t * 0.04 - n * 0.04, t * 0.08, n * 0.08, UP * 1.3)
        box('metal', b - t * 0.04 - n * 0.04 + UP * 0.45, t * 0.08, n * 0.08, UP * 1.3)
        box('metal', a - n * 0.03 + UP * 1.62, b - a, n * 0.06, UP * 0.05)


def hedge_fence(lines):
    """White wall with pillars every 6 m, a clipped hedge behind it."""
    for a, b in segments(lines):
        t = (b - a).normalized()
        n = Vector((t.y, -t.x, 0))   # toward the block (right of the line)
        length = (b - a).length
        box('wall', a - n * 0.15 - UP * 0.3, b - a, n * 0.3, UP * 1.25)
        box('wall', a - n * 0.2 + UP * 0.95, b - a, n * 0.4, UP * 0.08)   # coping
        k = max(1, round(length / 6.0))
        for i in range(k + 1):
            p = a + (b - a) * (i / k)
            box('wall', p - t * 0.3 - n * 0.3 - UP * 0.3, t * 0.6, n * 0.6, UP * 1.75)
        box('hedge', a + n * 0.2, b - a, n * 1.0, UP * 2.6)


# The lines go with the block on their right (fences face the street)
railing_fence(runs(ZERKTOUNI, start=HEDGE_END) + runs(IBNOU_BOURAID))
hedge_fence(runs(ROUDANI) + runs(ZERKTOUNI, end=HEDGE_END))


# --- Export ----------------------------------------------------------------------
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
    me = bpy.data.meshes.new('pref_' + key)
    if key not in ('railing', 'window'):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX_SIZE: planar_uvs(bm, *TEX_SIZE[key])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    o = bpy.data.objects.new('pref_' + key, me)
    coll.objects.link(o)
for o in list(coll.objects):
    if o.type == 'FONT':
        for x in coll.objects: x.select_set(False)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.convert(target='MESH')
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces)
