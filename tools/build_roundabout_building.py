"""Builds the office building south-west of the roundabout by the Hassan II
Mosque (west of the mosque), from a reference photo: white plaster pillars
standing out of blue glass curtain walls, white moucharabieh panels
(eight-pointed stars) over the glass, a narrow slot of stacked windows with
beige panels, white "crowns" with a recessed dark top floor and cantilevered
roof slabs, a beige stone pilaster and plinth, the entrance under a small
canopy. Footprint from the city tiles (OpenStreetMap); height from the photo
(ground floor + 7 floors). Run in Blender:

    blender -b --python tools/build_roundabout_building.py -- assets/roundabout_building.glb

Model units: meters, origin on the ground at game (ORIGIN_X, ORIGIN_Z) (the
landmark anchor in src/main.js). Game coordinates (x, z) below; Blender's
x is game x, Blender's y is -z, Blender's z is up.
"""
import sys, math
import bpy, bmesh
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]

# Footprint corners (game x, z), from the tiles: north side (facing the
# roundabout) A -> B, then the east side along the boulevard B -> C
A, B_, C, D = (-94.3, -146.8), (-72.6, -152.8), (-63.6, -120.1), (-85.3, -114.1)
ORIGIN_X = (A[0] + B_[0] + C[0] + D[0]) / 4
ORIGIN_Z = (A[1] + B_[1] + C[1] + D[1]) / 4

GROUND = 4.5        # ground floor height
FLOOR = 3.3
FLOORS = 6          # floors under the crown
CROWN = GROUND + FLOORS * FLOOR   # 24.3: fascia under the top floor
TOP = CROWN + 3.1                 # roof slab
CORE = 1.2          # the walls behind the glass stand this far in

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(11)


# --- Textures ------------------------------------------------------------------------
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


def image(name, rgba):
    """numpy (h, w, 3 or 4) 0..1, row 0 at the bottom -> packed Blender image."""
    h, w, c = rgba.shape
    img = bpy.data.images.new(name, w, h, alpha=(c == 4))
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :c] = np.clip(rgba, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def plaster_texture(n=512):
    """Smooth white render, 4 m x 4 m: faint grain and stains."""
    g = grain(n)
    v = 0.79 + 0.035 * (g - 0.5) - 0.03 * np.clip(noise(n, 3) - 0.65, 0, 1)
    return np.stack([v, v * 0.975, v * 0.935], -1)


def stone_texture(n=512, size=3.0):
    """Beige stone slabs, 3 m x 3 m: 1.5 m x 0.6 m courses, veins."""
    g = grain(n)
    ppm = n / size
    yy, xx = np.mgrid[0:n, 0:n] / ppm
    row = (yy // 0.6).astype(int)
    v = 0.74 + 0.06 * (g - 0.5) + 0.03 * np.sin(xx * 9 + noise(n, 6) * 8)
    v += 0.03 * ((row * 7919) % 5 - 2) / 2
    joint = (np.abs(((yy + 0.3) % 0.6) - 0.3) < 0.008) | (np.abs(((xx + row * 0.75 + 0.75) % 1.5) - 0.75) < 0.008)
    v = np.where(joint, v * 0.8, v)
    return np.stack([v * 1.0, v * 0.88, v * 0.72], -1)


GLASS_SIZE = (6.0, 13.2)   # 4 panes x 8 half-floors


def glass_texture(w=512, h=1024):
    """Blue curtain wall, 6 m x 13.2 m: 1.5 m x 1.65 m panes (two per floor)
    with thin light mullions, sky reflection brighter toward the top of each
    pane, a few darker or lighter panes."""
    rgb = np.zeros((h, w, 3))
    cols, rows = 4, 8
    cw, rh = w // cols, h // rows
    for r in range(rows):
        for c in range(cols):
            t = np.linspace(0, 1, rh)[:, None]  # 0 bottom -> 1 top
            base = np.array([0.2, 0.3, 0.4]) * (0.8 + 0.35 * t) + np.array([0.06, 0.07, 0.07]) * t ** 3
            base = base + RNG.normal(0, 0.015, 3)
            if RNG.random() < 0.12:
                base = base * 0.75
            pane = np.broadcast_to(base[:, None, :], (rh, cw, 3)).copy()
            rgb[r * rh:(r + 1) * rh, c * cw:(c + 1) * cw] = pane
    yy, xx = np.mgrid[0:h, 0:w]
    # Soft diagonal reflections (palms and sky)
    rgb += 0.05 * np.sin((xx * 0.6 + yy) / 53.0)[..., None]
    mull = ((xx % cw) < 2) | ((xx % cw) > cw - 2) | ((yy % rh) < 2) | ((yy % rh) > rh - 2)
    rgb[mull] = [0.52, 0.56, 0.6]
    return rgb


MOUCH_SIZE = 1.25  # one star cell (m)


def moucharabieh_texture(n=512):
    """White lattice of eight-pointed stars (two overlapping squares), a
    ring around each and the cell borders; transparent between the bars.
    One cell, tiled."""
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n - 0.5   # -0.5 .. 0.5
    ax, ay = np.abs(xx), np.abs(yy)
    r = 0.27
    # Outline of the eight-pointed star: the union of a square and the same
    # square turned 45 degrees (signed distances, min = union)
    star = np.abs(np.minimum(np.maximum(ax, ay) - r, (ax + ay) / math.sqrt(2) - r))
    octagon = np.abs(np.maximum(np.maximum(ax, ay), (ax + ay) / math.sqrt(2)) - 0.44)  # octagon around
    border = np.minimum(0.5 - ax, 0.5 - ay)             # cell edges
    tips = np.where(np.maximum(ax, ay) > 0.44, np.minimum(ax, ay), 1)  # bars from the octagon to the edges
    d = np.minimum.reduce([star, octagon, border, tips])
    bar = d < 0.028
    v = 0.9 + 0.04 * (grain(n) - 0.5)
    rgba = np.zeros((n, n, 4))
    rgba[..., 0] = v
    rgba[..., 1] = v * 0.99
    rgba[..., 2] = v * 0.97
    rgba[..., 3] = bar.astype(float)
    return rgba


def mat(name, color, rough, metal=0.0, tex=None, alpha_clip=False, emission=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    b = nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = nodes.new('ShaderNodeTexImage')
        t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha_clip:
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            m.blend_method = 'CLIP'
            m.alpha_threshold = 0.5
            m.use_backface_culling = False
    if emission:
        b.inputs['Emission Color'].default_value = (*emission, 1)
        b.inputs['Emission Strength'].default_value = 4.0
    return m


TEX_SIZE = {'plaster': (4.0, 4.0), 'stone': (3.0, 3.0), 'glass': GLASS_SIZE, 'mouch': (MOUCH_SIZE, MOUCH_SIZE)}
MATS = {
    'plaster': mat('rb_plaster', (1, 1, 1), 0.8, tex=image('rb_plaster', plaster_texture())),
    'stone': mat('rb_stone', (1, 1, 1), 0.7, tex=image('rb_stone', stone_texture())),
    'glass': mat('rb_glass', (1, 1, 1), 0.12, 0.25, tex=image('rb_glass', glass_texture())),
    'mouch': mat('rb_moucharabieh', (1, 1, 1), 0.7, tex=image('rb_moucharabieh', moucharabieh_texture()), alpha_clip=True),
    'dark': mat('rb_dark', (0.1, 0.11, 0.12), 0.45),
    'panel': mat('rb_panel', (0.62, 0.52, 0.42), 0.6),
    'light': mat('rb_light', (1, 0.95, 0.85), 0.4, emission=(1, 0.92, 0.75)),
}
meshes = {k: bmesh.new() for k in MATS}


# --- Geometry helpers ---------------------------------------------------------------------
def G(x, z, y=0.0):
    """Game (x, z) and height y -> Blender, relative to the origin."""
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), y))


UP = Vector((0, 0, 1))
CENTER = Vector((0, 0, 0))


class Face:
    """A side of the building from a to b (game points): s along the side,
    e outward from the footprint line, z up."""

    def __init__(self, a, b):
        self.a = G(*a)
        self.t = (G(*b) - self.a).normalized()
        n = Vector((self.t.y, -self.t.x, 0))
        mid = (self.a + G(*b)) / 2
        self.n = n if n.dot(mid - CENTER) > 0 else -n
        self.w = (G(*b) - self.a).length

    def p(self, s, e, z):
        return self.a + self.t * s + self.n * e + UP * z

    def box(self, key, s0, s1, e0, e1, z0, z1):
        bm = meshes[key]
        vs = [bm.verts.new(self.p(s, e, z)) for z in (z0, z1) for e in (e0, e1) for s in (s0, s1)]
        for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
            bm.faces.new([vs[i] for i in f])

    def quad(self, key, s0, s1, e, z0, z1):
        """Upright rectangle facing out."""
        bm = meshes[key]
        corners = [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]
        if self.t.cross(UP).dot(self.n) < 0:
            corners.reverse()  # wound so the normal points out
        bm.faces.new([bm.verts.new(self.p(s, e, z)) for s, z in corners])


def inset(pts, d):
    n = len(pts)
    lines = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        t = (b - a).normalized()
        nrm = Vector((-t.y, t.x, 0))
        lines.append((a + nrm * d, t))
    res = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        den = t1.x * t2.y - t1.y * t2.x
        s = ((p2.x - p1.x) * t2.y - (p2.y - p1.y) * t2.x) / den
        res.append(p1 + t1 * s)
    return res


def prism(key, pts, z0, z1):
    bm = meshes[key]
    lo = [bm.verts.new((p.x, p.y, z0)) for p in pts]
    hi = [bm.verts.new((p.x, p.y, z1)) for p in pts]
    bm.faces.new(hi)
    bm.faces.new(lo[::-1])
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


def ccw(poly):
    pts = [G(x, z) for x, z in poly]
    area = sum(pts[i].x * pts[i - 1].y - pts[i - 1].x * pts[i].y for i in range(len(pts)))
    return pts if area < 0 else pts[::-1]


# --- Building elements ----------------------------------------------------------------------
def glass_bay(f, s0, s1, top, mouch=None, ground_glass=True):
    """Curtain wall from the plinth to `top`, set back 0.4 m; ground floor
    shop glass behind a stone plinth; moucharabieh panel (s0, s1, z0, z1)
    0.25 m in front of the glass."""
    f.quad('glass', s0, s1, -0.4, GROUND, top)
    if ground_glass:
        f.quad('glass', s0, s1, -0.6, 0.6, GROUND - 0.3)
        f.box('stone', s0, s1, -0.6, -0.25, 0.0, 0.6)
    f.box('plaster', s0, s1, -0.6, 0.0, GROUND - 0.3, GROUND)  # slab over the shops
    if mouch:
        m0, m1, z0, z1 = mouch
        f.quad('mouch', m0, m1, 0.25, z0, z1)
        f.box('plaster', m0 - 0.08, m1 + 0.08, -0.4, 0.3, z0 - 0.15, z0)   # thin frame
        f.box('plaster', m0 - 0.08, m1 + 0.08, -0.4, 0.3, z1, z1 + 0.15)


def crown(f, s0, s1, out=1.2):
    """White crown over a glass bay: thick fascia, recessed dark top floor
    with downlights, cantilevered roof slab."""
    f.box('plaster', s0, s1, -0.4, out, CROWN - 0.9, CROWN)
    f.quad('dark', s0, s1, -0.8, CROWN, TOP)
    f.box('plaster', s0 - 0.2, s1 + 0.2, -CORE, out + 0.3, TOP, TOP + 0.8)
    n = max(2, int((s1 - s0) / 1.8))
    for i in range(n):
        s = s0 + (s1 - s0) * (i + 0.5) / n
        f.box('light', s - 0.12, s + 0.12, out - 0.6, out - 0.36, TOP - 0.03, TOP)


def pillar(f, s0, s1, out, top):
    f.box('plaster', s0, s1, -CORE, out, 0.0, top)


def window_slot(f, s0, s1):
    """Narrow recessed slot: one window per floor over a beige panel,
    slab edges between."""
    f.quad('dark', s0, s1, -1.15, 0.0, GROUND)
    z = GROUND
    while z < TOP - 0.1:
        f.quad('panel', s0, s1, -1.0, z, z + 0.9)
        f.quad('glass', s0, s1, -1.05, z + 0.9, z + FLOOR - 0.3)
        f.box('plaster', s0, s1, -1.2, -0.2, z + FLOOR - 0.3, z + FLOOR)
        z += FLOOR


def punched_wall(f, s0, s1):
    """Plain white wall with a window per floor every 3.2 m."""
    f.box('plaster', s0, s1, -CORE, 0.0, 0.0, TOP + 0.8)
    n = int((s1 - s0 - 1.0) / 3.2)
    for k in range(n):
        s = s0 + (s1 - s0) * (k + 0.5) / n
        z = GROUND
        while z < CROWN:
            f.quad('glass', s - 0.8, s + 0.8, 0.02, z + 0.9, z + 2.6)
            f.box('plaster', s - 0.95, s + 0.95, 0.0, 0.12, z + 0.75, z + 0.9)  # sill
            z += FLOOR


# Core block behind the glass, and the roof
core = inset(ccw([A, B_, C, D]), CORE)
prism('plaster', core, 0.0, TOP)
prism('plaster', inset(ccw([A, B_, C, D]), 0.3), TOP, TOP + 0.8)

# North side (main front, toward the roundabout and the mosque), as in the
# photo from left (west) to right (east)
north = Face(B_, A)  # left (east) to right (west), as seen from the roundabout
W = north.w  # 22.5 m
glass_bay(north, 0.0, 5.0, CROWN - 0.9, mouch=(1.5, 3.5, 8.0, 21.0))
crown(north, 0.0, 5.0, out=0.9)
pillar(north, 5.0, 9.5, 0.8, TOP + 2.0)
window_slot(north, 9.5, 12.0)
pillar(north, 12.0, 14.4, 0.5, TOP + 0.8)
north.quad('dark', 14.4, 15.0, -0.6, 0.0, CROWN)
glass_bay(north, 15.0, W, CROWN - 0.9, mouch=(17.3, 19.8, 9.0, 22.0))
crown(north, 14.4, W + 0.4, out=1.4)
north.box('stone', 19.6, 21.0, -0.4, 0.5, 0.0, 11.0)          # stone pilaster
# Entrance: door at the foot of the window slot, canopy, steps
north.quad('dark', 9.7, 11.8, -1.1, 0.0, 2.9)
north.box('plaster', 9.4, 12.1, -1.2, 0.9, 3.0, 3.25)
for k in range(3):
    north.box('stone', 9.2 - k * 0.3, 12.3 + k * 0.3, 0.0, 0.4 + (2 - k) * 0.35 + 0.35, 0.0, 0.15 * (3 - k))

# East side, along the boulevard: two glass bays with moucharabieh, a
# pillar between, white corners
east = Face(B_, C)
WE = east.w  # 33.9 m
pillar(east, 0.0, 1.2, 0.2, TOP + 0.8)
glass_bay(east, 1.2, 14.6, CROWN - 0.9, mouch=(6.4, 8.9, 8.0, 21.0))
crown(east, 1.2, 14.6, out=1.2)
pillar(east, 14.6, 19.2, 0.8, TOP + 2.0)
glass_bay(east, 19.2, WE - 1.2, CROWN - 0.9, mouch=(24.9, 27.4, 8.0, 21.0))
crown(east, 19.2, WE - 1.2, out=1.2)
pillar(east, WE - 1.2, WE, 0.2, TOP + 0.8)

# South and west sides: white walls with windows
punched_wall(Face(C, D), 0.0, Face(C, D).w)
punched_wall(Face(D, A), 0.0, Face(D, A).w)


# --- UVs and export -------------------------------------------------------------------------
def planar_uvs(bm, su, sv):
    """UVs in meters: walls by their horizontal direction and height (the
    curtain wall panes line up with the floors), tops seen from above."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        if abs(n.z) > 0.7:
            for l in f.loops:
                l[uv].uv = (l.vert.co.x / su, l.vert.co.y / sv)
        else:
            t = Vector((-n.y, n.x, 0)).normalized()
            for l in f.loops:
                l[uv].uv = (l.vert.co.dot(t) / su, (l.vert.co.z - GROUND) / sv)


coll = bpy.context.scene.collection
for key, bm in meshes.items():
    if not bm.faces:
        continue
    me = bpy.data.meshes.new('rb_' + key)
    if key not in ('glass', 'dark', 'panel', 'mouch'):  # open quads: already facing out
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX_SIZE:
        planar_uvs(bm, *TEX_SIZE[key])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    o = bpy.data.objects.new('rb_' + key, me)
    coll.objects.link(o)
for o in coll.objects:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')
print('written', out, 'faces', sum(len(o.data.polygons) for o in coll.objects), 'origin', round(ORIGIN_X, 2), round(ORIGIN_Z, 2))
