"""The white villa of the user's picture tools/reality/sources/models6/
villa_blanche.jpeg (textures and cards: tools/prep_villa_blanche_tex.py),
at real size. Every part is placed from the picture: its pixel x maps to
meters along the facade (E: the facade recedes to the right, its scale and
foreshortening measured on the garage door, 2.4 m), its pixel y to a height
over the facade's ground line (Z). Built: the stepped white volumes (two
floors), the cantilevered upper box, the windows (glass, roller shutters,
from the picture), the balcony and its turned balusters, the slabs over the
garage and the entrance, the wooden garage door in its white frame, the
stone-clad garden wall, its pillars, lanterns and tall gate pillar, the
terracotta jars (turned, their profile from the picture), the low planters
and shrubs, the garden behind the wall (the picture's, as cards), the solar
water heater on the roof.
Model coordinates: x along the facade (left to right as seen from the
street), y back from the sidewalk's edge (Blender), z up.

    blender -b --python tools/build_villa_blanche.py -- assets/models6/villa_blanche.glb [--render out.png]
"""
import sys, os, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
TEX = os.path.abspath('assets/models6/villa_blanche')
SRC = os.path.abspath('tools/reality/sources/models6/villa_blanche.jpeg')
RNG = np.random.default_rng(5)
UP = Vector((0, 0, 1))
bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection

# --- The picture's pixels to meters ---------------------------------------------------------------
# (the facade recedes to a vanishing point far right, XV, the horizon at y = HZ: its
# lines through the ground and the roofs meet there; the eye 1.82 m over the ground)
XV, HZ, EYE = 7690.0, 1000.0, 1.82
C_E = 3.0 / (1 / (XV - 1695) - 1 / (XV - 1405))          # the garage door, 3 m wide


def pxm(x):
    """Pixels a meter (vertically) on the facade at picture x (the garage door: 2.35 m)."""
    return 118.0 * (XV - x) / (XV - 1550)


def gy(x):
    """The facade's ground line in the picture (px y)."""
    return HZ + EYE * pxm(x)


# the picture's camera (from those: the facade at 60 deg to the view, f = 3741 px)
CX, CY = 1200.0, 896.0
_ce = C_E
_th = math.asin(6490 / (118 / (XV - 1550) * _ce))
F_PX = 118 / (XV - 1550) * _ce * math.cos(_th)
_K = _ce * math.cos(_th)
_d0 = _K / (XV - 100); _X0 = (100 - CX) * _d0 / F_PX
FW = Vector((math.cos(_th), math.sin(_th), math.tan(math.atan((HZ - CY) / F_PX)))).normalized()
RT = Vector((math.sin(_th), -math.cos(_th), 0)).normalized()
UPV = RT.cross(FW).normalized()
CAM = Vector((-_X0 * RT.x - _d0 * math.cos(_th), -_X0 * RT.y - _d0 * math.sin(_th), EYE))
D = 0.0             # the depth (model y) of the plane the picture's pixels are taken on


def P3(u, v, yd):
    """The point of the plane y = yd seen at picture pixel (u, v)."""
    d = RT * ((u - CX) / F_PX) - UPV * ((v - CY) / F_PX) + FW
    return CAM + d * ((yd - CAM.y) / d.y)


def proj(p):
    """A model point to picture pixels (u, v)."""
    q = Vector(p) - CAM
    z = q.dot(FW)
    return CX + F_PX * q.dot(RT) / z, CY - F_PX * q.dot(UPV) / z


def E(x, yd=None):
    """Meters along the facade (model x) of picture column x on the plane y = yd."""
    return P3(x, HZ, D if yd is None else yd).x


def Z(x, y, yd=None):
    """The height of picture pixel (x, y) on the plane y = yd."""
    return P3(x, y, D if yd is None else yd).z


# --- Helpers ---------------------------------------------------------------------------------------------
def load(path):
    img = bpy.data.images.load(path); img.pack()
    return img


_tints = {}


def tinted(img, color):
    """A copy of an image multiplied by a color (the glTF export keeps no color node)."""
    key = (img.name, tuple(round(c, 3) for c in color))
    if key not in _tints:
        w, h = img.size
        px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)
        px[:, :, :3] *= np.array(color, np.float32)
        t = bpy.data.images.new(img.name + '_t%02x%02x%02x' % tuple(int(c * 255) for c in color), w, h)
        t.pixels.foreach_set(px.ravel()); t.pack()
        _tints[key] = t
    return _tints[key]


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None, alpha=False, cull=True, ext='REPEAT'):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = cull
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0: b.inputs['Specular IOR Level'].default_value = 0.2
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.extension = ext
        t.image = tinted(tex, color) if tuple(color) != (1, 1, 1) else tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            m.blend_method = 'CLIP'
    return m


meshes, MATS = {}, {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs=None, tile=1.0, want=None):
    bm = bm_of(key)
    vs = [bm.verts.new(Vector(p)) for p in pts]
    f = bm.faces.new(vs); f.normal_update()
    if want is not None and f.normal.dot(Vector(want)) < 0: f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    if uvs is None:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) > 0.7: uv = (c.x, c.y)
            else:
                hh = Vector((n.x, n.y, 0)).normalized()
                uv = (c.x * -hh.y + c.y * hh.x, c.z)
            l[lay].uv = (uv[0] / tile, uv[1] / tile)
    else:
        at = dict(zip(vs, uvs))
        for l in f.loops: l[lay].uv = at[l.vert]
    return f


def box(key, x0, x1, y0, y1, z0, z1, tile=1.0, skip=()):
    v = [Vector((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    c = sum(v, Vector()) / 8
    names = ('bottom', 'top', 'front', 'back', 'left', 'right')
    for name, f in zip(names, ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))):
        if name in skip: continue
        q = [v[i] for i in f]
        face(key, q, tile=tile, want=sum(q, Vector()) / 4 - c)


def bar(key, a, b, r=0.02, seg=10):
    a, b = Vector(a), Vector(b)
    ax = (b - a); ax.normalize()
    side = ax.cross(UP); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(ax).normalized()
    ring = lambda c: [c + (side * math.cos(2 * math.pi * i / seg) + up * math.sin(2 * math.pi * i / seg)) * r for i in range(seg)]
    r0, r1 = ring(a), ring(b)
    for i in range(seg):
        j = (i + 1) % seg
        face(key, [r0[i], r0[j], r1[j], r1[i]], want=(r0[i] + r0[j]) / 2 - a)


def lathe(key, cx, cy, z0, profile, seg=28, uv_front=None):
    """A turned shape: profile = [(z, r), ...] bottom to top; uv_front: the picture
    mapped on its front half (u across, v up), mirrored at the back."""
    bm = bm_of(key); lay = bm.loops.layers.uv.verify()
    rings = []
    for z, r in profile:
        rings.append([bm.verts.new((cx + r * math.sin(2 * math.pi * k / seg), cy - r * math.cos(2 * math.pi * k / seg), z0 + z)) for k in range(seg)])
    zmax = profile[-1][0]
    for i in range(len(rings) - 1):
        for k in range(seg):
            q = [rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]]
            f = bm.faces.new(q)
            for l, (ii, kk) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))):
                a = 2 * math.pi * kk / seg
                u = 0.5 + 0.5 * math.sin(a) if math.cos(a) >= 0 else 0.5 + 0.5 * math.sin(a)
                l[lay].uv = (u, profile[ii][0] / zmax)
    f = bm.faces.new(rings[-1][::-1] if False else rings[-1])
    for l in f.loops: l[lay].uv = (0.5, 0.98)


def card(name, key_tex, px_box, y, dz=0.0):
    """A cut-out of the picture standing in the plane y, placed where the picture shows it."""
    x0, y0, x1, y1 = px_box
    MATS[name] = mat('vb_' + name, (1, 1, 1), 0.9, tex=load(os.path.join(TEX, key_tex)), alpha=True, cull=False, ext='CLIP')
    xm = (x0 + x1) / 2
    face(name, [(E(x0, y), y, Z(xm, y1, y) + dz), (E(x1, y), y, Z(xm, y1, y) + dz), (E(x1, y), y, Z(xm, y0, y) + dz), (E(x0, y), y, Z(xm, y0, y) + dz)],
         uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


# --- Materials -------------------------------------------------------------------------------------------------
render = load(os.path.join(TEX, 'render.jpg'))
# (the tiled render: where the picture doesn't show the wall)
MATS['wall'] = mat('vb_wall', (1, 1, 1), 0.85, tex=render)
MATS['shade'] = mat('vb_shade', (0.80, 0.80, 0.80), 0.85, tex=render)
MATS['stone'] = mat('vb_stone', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'stone.jpg')))
MATS['pillar'] = mat('vb_pillar', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'stone.jpg')))
MATS['frame'] = mat('vb_frame', (0.62, 0.62, 0.60), 0.4, 0.6)
MATS['dark'] = mat('vb_dark', (0.12, 0.12, 0.12), 0.6)
MATS['glass'] = mat('vb_glass', (0.18, 0.2, 0.21), 0.15, 0.2)
MATS['lantern'] = mat('vb_lantern', (0.08, 0.08, 0.08), 0.5, 0.4)
MATS['lamp_glass'] = mat('vb_lamp_glass', (0.55, 0.38, 0.16), 0.15)
MATS['tank'] = mat('vb_tank', (0.85, 0.86, 0.86), 0.3, 0.5)
MATS['solar'] = mat('vb_solar', (0.10, 0.12, 0.16), 0.2, 0.4)
MATS['soil'] = mat('vb_soil', (0.22, 0.17, 0.12), 0.95)
MATS['leaf'] = mat('vb_leaf', (0.06, 0.09, 0.04), 0.95)
for w in ('win_slide', 'win_shutter', 'win_half', 'win_small', 'win_right', 'garage'):
    MATS[w] = mat('vb_' + w, (1, 1, 1), 0.6, tex=load(os.path.join(TEX, w + '.jpg')), ext='EXTEND')


def window(key, px, y, depth=0.12):
    """A window of the picture (x0, y0, x1, y1 px) on a wall in the plane y: its picture
    set back by depth, the reveal round it."""
    x0, y0, x1, y1 = px
    xm = (x0 + x1) / 2
    a, b = E(x0, y), E(x1, y)
    zb, zt = Z(xm, y1, y), Z(xm, y0, y)
    face(key, [(a, y + depth, zb), (b, y + depth, zb), (b, y + depth, zt), (a, y + depth, zt)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=(0, -1, 0))
    for q, w in (([(a, y, zb), (a, y + depth, zb), (a, y + depth, zt), (a, y, zt)], (1, 0, 0)),
                 ([(b, y, zb), (b, y + depth, zb), (b, y + depth, zt), (b, y, zt)], (-1, 0, 0)),
                 ([(a, y, zt), (b, y, zt), (b, y + depth, zt), (a, y + depth, zt)], (0, 0, -1)),
                 ([(a, y, zb), (b, y, zb), (b, y + depth, zb), (a, y + depth, zb)], (0, 0, 1))):
        face('shade', q, tile=1.5, want=w)
    return a, b, zb, zt


def wall_with_holes(key, x0, x1, y, z0, z1, holes, tile=2.0):
    """A wall face (the plane y, its outside toward -y) with rectangular holes (a, b, zb, zt)."""
    xs = sorted({x0, x1, *[h[0] for h in holes], *[h[1] for h in holes]})
    zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if any(a < cx < b and zb < cz < zt for a, b, zb, zt in holes): continue
            face(key, [(xs[i], y, zs[j]), (xs[i + 1], y, zs[j]), (xs[i + 1], y, zs[j + 1]), (xs[i], y, zs[j + 1])], tile=tile, want=(0, -1, 0))


def block(x0px, x1px, y, depth, z0, z1, holes=(), key='wall', skip=()):
    """A white volume: its front (with holes) in the plane y, depth back; sides and roof."""
    a, b = E(x0px, y), E(x1px, y)
    wall_with_holes(key, a, b, y, z0, z1, holes)
    box(key, a, b, y, y + depth, z0, z1, tile=2.0, skip=('front', 'bottom') + tuple(skip))
    return a, b


def parapet(a, b, y, depth, z):
    """The roof's parapet cap (a thin overhanging band)."""
    box('wall', a - 0.03, b + 0.03, y - 0.04, y + depth, z - 0.12, z, tile=2.0)


# --- The volumes -------------------------------------------------------------------------------------------
# heights: from the picture at each block's middle
YA, YB, YB2, YC, YD = 1.8, 1.4, 2.2, 0.2, 1.1
zA, zB, zB2 = Z(275, 240, YA), Z(580, 200, YB), Z(860, 212, YB2)
# block A (left): a sliding window upstairs, the ground floor behind the garden
h = [window('win_slide', (190, 418, 363, 563), YA)]
a, b = block(-500, 430, YA, 7.0, 0, zA, holes=h); parapet(a, b, YA, 7.0, zA)      # (the house goes on left of the picture)
# block B, a little forward: a shuttered window
h = [window('win_shutter', (497, 386, 662, 540), YB)]
a, b = block(430, 735, YB, 7.5, 0, zB, holes=h); parapet(a, b, YB, 7.5, zB)
# block B2, set back between B and C
a, b = block(735, 1000, YB2, 6.5, 0, zB2); parapet(a, b, YB2, 6.5, zB2)
# block C: the upper box cantilevered over the garden gate: its top sloping down to the
# right (the picture: 220 px at its left, 300 at its right), a deep slanted soffit under it
ca, cb = E(1000, YC), E(1535, YC)
zCl, zCr = Z(1000, 220, YC), Z(1535, 302, YC)
zCbl, zCbr = Z(1000, 683, YC), Z(1535, 700, YC)
win = window('win_half', (1125, 410, 1362, 580), YC)
# its front: the wall with the window's hole, under the sloped top (cut in two by the hole's sides)
ztop = lambda x: zCl + (zCr - zCl) * (x - ca) / (cb - ca)
zbot = lambda x: zCbl + (zCbr - zCbl) * (x - ca) / (cb - ca)
wa, wb, wzb, wzt = win
for x0, x1 in ((ca, wa), (wa, wb), (wb, cb)):
    if x0 == wa:
        face('wall', [(x0, YC, zbot(x0)), (x1, YC, zbot(x1)), (x1, YC, wzb), (x0, YC, wzb)], tile=2.0, want=(0, -1, 0))
        face('wall', [(x0, YC, wzt), (x1, YC, wzt), (x1, YC, ztop(x1)), (x0, YC, ztop(x0))], tile=2.0, want=(0, -1, 0))
    else:
        face('wall', [(x0, YC, zbot(x0)), (x1, YC, zbot(x1)), (x1, YC, ztop(x1)), (x0, YC, ztop(x0))], tile=2.0, want=(0, -1, 0))
CD = 6.0
face('wall', [(ca, YC, zCl), (cb, YC, zCr), (cb, YC + CD, zCr), (ca, YC + CD, zCl)], tile=2.0, want=(0, 0, 1))
for x, zt_, zb_ in ((ca, zCl, zCbl), (cb, zCr, zCbr)):
    face('wall', [(x, YC, zb_), (x, YC + CD, zb_ - 1.0), (x, YC + CD, zt_), (x, YC, zt_)], tile=2.0, want=(-1 if x == ca else 1, 0, 0))
# the soffit: from the front's bottom edge 1.6 m back and 1.0 m down to the ground floor's wall
SOF = 1.6
face('shade', [(ca, YC, zCbl), (cb, YC, zCbr), (cb, YC + SOF, zCbr - 1.0), (ca, YC + SOF, zCbl - 1.0)], tile=2.0, want=(0, -0.5, -1))
parapet(ca, cb, YC, CD, max(zCl, zCr))
box('wall', ca, cb, YC + SOF, YC + CD, 0, min(zCbl, zCbr) - 1.0, tile=2.0, skip=('bottom',))       # (its ground floor, behind)
zC = zCr
D = YD
zD = Z(1800, 404, YD)
# block D (right): two floors, the small protruding box with its sunshade, windows, a wall lamp
h = [window('win_small', (1652, 508, 1755, 570), YD), window('win_right', (1880, 545, 1996, 640), YD)]
a, b = block(1535, 2165, YD, 7.0, Z(1850, 905, YD), zD, holes=h); parapet(a, b, YD, 7.0, zD)
block(1535, 2165, YD, 7.0, 0, Z(1850, 905, YD))
block(2165, 2300, YD + 0.8, 6.0, 0, Z(2230, 900, YD + 0.8))      # (its ground floor goes on, lower)
PY = YD - 0.6
pa, pb = E(1520, PY), E(1630, PY)
box('wall', pa, pb, PY, YD, Z(1575, 600, PY), Z(1575, 345, PY), tile=2.0)
zs_ = Z(1680, 400)
box('wall', E(1625), E(1745), YD - 0.65, YD, zs_ - 0.1, zs_, tile=2.0)
box('lantern', E(1565), E(1578), YD - 0.12, YD, Z(1570, 500), Z(1570, 478))
# the balcony: its slab, its balustrade (turned balusters between a base and a rail)
ba, bb = E(1535), E(1900)
zbal = Z(1720, 690)
BY = YD - 1.25
box('wall', ba, bb, BY, YD, zbal - 0.22, zbal, tile=2.0)
box('wall', ba, bb, BY, BY + 0.18, zbal, zbal + 0.12, tile=2.0)
box('wall', ba, bb, BY, BY + 0.2, zbal + 0.78, zbal + 0.88, tile=2.0)
for k in range(int((bb - ba) / 0.19)):
    x = ba + 0.12 + k * 0.19
    lathe('wall', x, BY + 0.1, zbal + 0.12, [(0, 0.045), (0.08, 0.045), (0.12, 0.03), (0.25, 0.055), (0.4, 0.06), (0.55, 0.035), (0.62, 0.03), (0.66, 0.045)], seg=8)
# the small balustrade at the right end
ea, eb = E(2082), E(2160)
zbe = Z(2120, 735)
box('wall', ea, eb, YD - 0.5, YD, zbe - 0.15, zbe + 0.08, tile=2.0)
box('wall', ea, eb, YD - 0.5, YD - 0.32, zbe + 0.62, zbe + 0.7, tile=2.0)
for k in range(int((eb - ea) / 0.19)):
    lathe('wall', ea + 0.1 + k * 0.19, YD - 0.41, zbe + 0.08, [(0, 0.04), (0.1, 0.03), (0.3, 0.055), (0.48, 0.03), (0.54, 0.04)], seg=8)

# --- The ground floor on the right: the garage, its slab, the entrance ------------------------------------------
D = 0.0
ga, gb = E(1405), E(1695)
zg = Z(1550, 940)
box('wall', E(1355), ga, -0.05, 0.6, 0, Z(1400, 870), tile=2.0)          # its white frame (posts)
box('wall', gb, E(1705), -0.05, 0.6, 0, Z(1700, 870), tile=2.0)
box('wall', ga, gb, -0.05, 0.6, zg, Z(1550, 870), tile=2.0)
face('garage', [(ga, 0.15, 0), (gb, 0.15, 0), (gb, 0.15, zg), (ga, 0.15, zg)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=(0, -1, 0))
# the slab over it: thick at the wall, thinner at its edge
sa, sb = E(1350), E(1800)
zs1, zs0 = Z(1575, 865), Z(1575, 935)
box('wall', sa, sb, -1.3, 0.6, zs0, zs1, tile=2.0)
face('shade', [(sa, -1.3, zs0), (sb, -1.3, zs0), (sb, 0.0, zs0 - 0.25), (sa, 0.0, zs0 - 0.25)], tile=2.0, want=(0, 0, -1))
# the wall on the right of it, the entrance's recess and slab, the low planters
box('wall', E(1705), E(2300), -0.05, 0.6, 0, Z(2000, 905), tile=2.0)
box('dark', E(2040), E(2085), -0.1, -0.05, 0.05, Z(2060, 950), tile=1.0)
box('wall', E(1950), E(2200), -1.0, 0.6, Z(2075, 950), Z(2075, 890), tile=2.0)
box('wall', E(1780), E(2350), -0.65, -0.05, 0, Z(2000, 1128), tile=1.0)
box('soil', E(1790), E(2340), -0.6, -0.1, Z(2000, 1128), Z(2000, 1128) + 0.01)

# --- The garden wall: stone cladding, its pillars and lanterns, the tall gate pillar ----------------------------------
zw = Z(400, 1030)
box('stone', E(100), E(700), -0.35, 0.0, 0, zw, tile=1.6)
box('stone', E(95), E(705), -0.4, 0.05, zw, zw + 0.08, tile=1.6)
for x0, x1 in ((700, 820), (900, 990), (1060, 1190)):
    zp = Z((x0 + x1) / 2, 1020)
    box('pillar', E(x0), E(x1), -0.45, 0.1, 0, zp, tile=1.6)
    box('pillar', E(x0) - 0.04, E(x1) + 0.04, -0.49, 0.14, zp, zp + 0.07, tile=1.6)
    # the lantern: a black lamp on a short post
    lx = (E(x0) + E(x1)) / 2
    bar('lantern', (lx, -0.18, zp + 0.07), (lx, -0.18, zp + 0.3), 0.025, 8)
    box('lantern', lx - 0.13, lx + 0.13, -0.31, -0.05, zp + 0.3, zp + 0.36)
    box('lamp_glass', lx - 0.08, lx + 0.08, -0.26, -0.1, zp + 0.36, zp + 0.62)
    for dx in (-0.1, 0.1):                                                        # (its black corner posts)
        for dy in (-0.28, -0.08):
            box('lantern', lx + dx - 0.015, lx + dx + 0.015, dy - 0.015, dy + 0.015, zp + 0.36, zp + 0.62)
    box('lantern', lx - 0.15, lx + 0.15, -0.33, -0.03, zp + 0.62, zp + 0.68)
# low walls between them, the gates (dark)
for x0, x1 in ((820, 900), (990, 1060), (1190, 1215)):
    box('stone', E(x0), E(x1), -0.3, 0.0, 0, 0.35, tile=1.6)
zt = Z(1290, 775)
box('pillar', E(1215), E(1365), -0.5, 0.25, 0, zt - 0.2, tile=1.6)
box('pillar', E(1205), E(1375), -0.6, 0.35, zt - 0.2, zt, tile=1.6)
box('stone', E(100), E(1365), -0.45, -0.3, 0, 0.12, tile=1.6)            # (its plinth on the sidewalk)

# --- The terracotta jars: turned, their profile and their colour from the picture ----------------------------------------
import struct, zlib


def png_alpha_profile(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)
    rows = []
    for i in range(h):
        xs = np.nonzero(px[i, :, 3] > 0.5)[0]
        rows.append((xs.max() - xs.min() + 1) if len(xs) > 4 else 0)
    return img, np.array(rows, float), w, h


for name, (x0, y0, x1, y1), depth in (('jar1', (742, 1135, 833, 1250), -0.75), ('jar2', (958, 1090, 1062, 1245), -0.8),
                                      ('jar3', (1248, 1050, 1342, 1228), -0.85), ('jar4', (1328, 1015, 1402, 1228), -0.55)):
    img, widths, w, h = png_alpha_profile(os.path.join(TEX, name + '.png'))
    img.pack()
    MATS[name] = mat('vb_' + name, (1, 1, 1), 0.85, tex=img, ext='EXTEND')
    xm = (x0 + x1) / 2
    k = 1.0 / pxm(xm)
    H = (y1 - y0) * k
    prof = []
    for i in np.linspace(0, h - 1, 18):
        r = max(0.02, widths[int(h - 1 - i)] * k / 2 * 0.95)
        prof.append((i / (h - 1) * H, r))
    lathe(name, (E(x0) + E(x1)) / 2, depth, 0.0, prof, seg=24)

# --- The plants: the picture's garden behind the wall, its front plants, the shrubs, the slab's plants ---------------------
card('garden', 'garden.png', (100, 420, 1370, 1060), 1.0)
card('front_plants', 'front_plants.png', (100, 880, 1300, 1260), -0.55)
card('shrubs', 'shrubs.png', (1770, 1035, 2360, 1185), -0.7)
# the plants along the slabs: the picture's, cut out, on their front edges
card('slab_plants', 'slab_plants.png', (1440, 835, 1720, 882), -1.27, dz=Z(1575, 865) - Z(1575, 882) + 0.05)
card('slab_plants2', 'slab_plants2.png', (1990, 828, 2210, 890), -0.97, dz=0.05)

# --- The solar water heater on the roof (block C, near its right end) --------------------------------------------------------
sx0, sx1 = E(1415), E(1615)
zr = zC
bar('tank', (sx0, YC + 2.2, zr + 1.25), (sx1, YC + 2.2, zr + 1.25), 0.28, 16)
for xe in (sx0, sx1):
    bm_ = bmesh.new(); bmesh.ops.create_circle(bm_, cap_ends=True, segments=16, radius=0.28)
    bmesh.ops.rotate(bm_, verts=bm_.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    bmesh.ops.translate(bm_, vec=(xe, YC + 2.2, zr + 1.25), verts=bm_.verts)
    dst = bm_of('tank'); vm = {v: dst.verts.new(v.co) for v in bm_.verts}
    for f in bm_.faces: dst.faces.new([vm[v] for v in f.verts])
    bm_.free()
face('solar', [(sx0, YC + 2.6, zr + 0.3), (sx1, YC + 2.6, zr + 0.3), (sx1, YC + 4.0, zr + 1.0), (sx0, YC + 4.0, zr + 1.0)], want=(0, -0.5, 1))
for xe in (sx0 + 0.1, sx1 - 0.1):
    bar('frame', (xe, YC + 2.0, zr), (xe, YC + 2.2, zr + 1.0), 0.02, 6)
    bar('frame', (xe, YC + 4.0, zr), (xe, YC + 4.0, zr + 1.0), 0.02, 6)
    bar('frame', (xe, YC + 2.0, zr), (xe, YC + 4.0, zr), 0.02, 6)

# --- Run-off streaks: soft dark stains under the slabs, the sills and the parapets (an alpha decal
# laid 1 cm before the wall) ---------------------------------------------------------------------------------------
MATS['streaks'] = mat('vb_streaks', (1, 1, 1), 0.9, tex=load(os.path.join(TEX, 'streaks.png')), alpha=True, cull=False)


def streaks(a, b, y, z, h=0.8):
    """Streaks hanging from the edge at height z, from x = a to b, on the wall in the plane y."""
    n = max(1, round((b - a) / 1.0))
    face('streaks', [(a, y - 0.01, z - h), (b, y - 0.01, z - h), (b, y - 0.01, z), (a, y - 0.01, z)],
         uvs=[(0, 0), (n * 1.0, 0), (n * 1.0, 1), (0, 1)])


for px, yd in (((190, 418, 363, 563), YA), ((497, 386, 662, 540), YB), ((1125, 410, 1362, 580), YC),
               ((1652, 508, 1755, 570), YD), ((1880, 545, 1996, 640), YD)):
    x0, y0, x1, y1 = px
    streaks(E(x0, yd) - 0.05, E(x1, yd) + 0.05, yd, Z((x0 + x1) / 2, y1, yd), 0.7)
streaks(E(120, YA), E(430, YA), YA, zA - 0.12, 0.6)
streaks(E(430, YB), E(735, YB), YB, zB - 0.12, 0.9)
streaks(ca, cb, YC, min(zCl, zCr) - 0.12, 0.7)
streaks(E(1535, YD), E(1900, YD), YD, Z(1720, 690, YD) - 0.25, 0.8)          # (under the balcony)
streaks(E(1360, 0), E(1800, 0), 0.0 - 0.06, Z(1575, 935, 0) - 0.25, 0.6)        # (under the garage's slab)

# --- The pruned trees: gnarled branches (tapered, bent, dark bark), from the picture's -------------------------------
MATS['bark'] = mat('vb_bark', (0.16, 0.14, 0.12), 0.95)          # (the picture's dark grey-brown)
TY = 0.55                                                  # (in the garden, between its wall and the house)
TREES = [   # (picture px polylines, radius px at each point)
    [(310, 900, 9), (310, 760, 8), (300, 680, 7), (270, 570, 6), (240, 450, 5)],
    [(330, 905, 24), (340, 780, 21), (350, 710, 18), (400, 650, 15), (450, 620, 12)],
    [(450, 620, 11), (430, 560, 9), (415, 480, 8), (418, 462, 7)],
    [(450, 620, 9), (470, 570, 7), (500, 520, 6), (535, 505, 4)],
    [(380, 680, 10), (390, 580, 8), (372, 520, 6)],
    [(350, 800, 8), (450, 820, 6), (540, 822, 4)],
    [(710, 905, 16), (690, 830, 15), (670, 740, 14), (600, 710, 13), (570, 680, 12), (580, 640, 11), (575, 620, 9)],
    [(670, 740, 12), (730, 790, 11), (810, 840, 10), (860, 880, 9)],
    [(620, 650, 7), (620, 610, 6)],
    [(890, 905, 15), (920, 800, 14), (950, 710, 13), (980, 620, 11), (990, 605, 10)],
]
for line in TREES:
    pts = []
    for k, (u, v, r) in enumerate(line):
        p = P3(u, v, TY + RNG.uniform(-0.25, 0.25) * (k > 0))
        pts.append((p, r / pxm(u) * 0.7))
    # (twisting: each stretch cut in three, its middle points pushed aside)
    fine = []
    for (a_, r0), (b_, r1) in zip(pts, pts[1:]):
        for t in (0.0, 1 / 3, 2 / 3):
            q = a_.lerp(b_, t)
            if t: q = q + Vector((RNG.uniform(-1, 1), RNG.uniform(-1, 1), RNG.uniform(-0.5, 0.5))) * (b_ - a_).length * 0.08
            fine.append((q, r0 + (r1 - r0) * t))
    fine.append(pts[-1]); pts = fine
    # (the tips: thin)
    pts = [(p, r * (1 - 0.55 * k / max(1, len(pts) - 1))) for k, (p, r) in enumerate(pts)]
    for (a_, r0), (b_, r1) in zip(pts, pts[1:]):
        # a tapered, slightly bumpy segment
        ax = (b_ - a_); L = ax.length; ax.normalize()
        side = ax.cross(UP); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
        up = side.cross(ax).normalized(); seg = 9
        ring = lambda c, r: [c + (side * math.cos(2 * math.pi * i / seg) + up * math.sin(2 * math.pi * i / seg)) * r * RNG.uniform(0.85, 1.15) for i in range(seg)]
        R0, R1 = ring(a_, max(r0, 0.015)), ring(b_, max(r1, 0.012))
        for i in range(seg):
            j = (i + 1) % seg
            face('bark', [R0[i], R0[j], R1[j], R1[i]], uvs=[(i / seg, 0), ((i + 1) / seg, 0), ((i + 1) / seg, L), (i / seg, L)],
                 want=(R0[i] + R0[j]) / 2 - a_)
    # its cut ends: a cap
    p, r = pts[-1]
    face('bark', [p + Vector((math.cos(2 * math.pi * i / 9), 0, math.sin(2 * math.pi * i / 9))) * r * 0.9 for i in range(9)])

# --- Export ------------------------------------------------------------------------------------------------------------------
for key, bm in meshes.items():
    me = bpy.data.meshes.new('vb_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('vb_' + key, me))
for o in coll.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out, sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH'), 'faces; facade', round(E(2300), 1), 'm')

# --- The render: the street (for it only), the picture's camera ------------------------------------------------------------------
if RENDER:
    MATS['road'] = mat('vb_road', (0.85, 0.72, 0.55), 0.9, tex=load(os.path.abspath('assets/textures/road/asphalt.jpg')))
    MATS['pave'] = mat('vb_pave', (0.95, 0.85, 0.72), 0.9, tex=load(os.path.abspath('assets/textures/sidewalk/paving_grey.jpg')))
    MATS['curb'] = mat('vb_curb', (0.75, 0.74, 0.70), 0.9)
    extra = {}
    def add(key, q):
        bm = extra.setdefault(key, bmesh.new())
        vs = [bm.verts.new(p) for p in q]; f = bm.faces.new(vs); lay = bm.loops.layers.uv.verify()
        for l in f.loops: l[lay].uv = (l.vert.co.x / 6, l.vert.co.y / 6)
    add('pave', [(-5, -3.0, 0), (30, -3.0, 0), (30, 0.7, 0), (-5, 0.7, 0)])
    add('curb', [(-5, -3.15, -0.15), (30, -3.15, -0.15), (30, -3.0, 0), (-5, -3.0, 0)])
    add('road', [(-5, -14, -0.15), (30, -14, -0.15), (30, -3.15, -0.15), (-5, -3.15, -0.15)])
    for key, bm in extra.items():
        me = bpy.data.meshes.new('st_' + key); bm.to_mesh(me); bm.free(); me.materials.append(MATS[key])
        coll.objects.link(bpy.data.objects.new('st_' + key, me))
    # the camera: solved from points of the model and where the picture shows them
    import json
    cam_json = os.environ.get('VB_CAM')
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera = cam
    if cam_json:
        c = json.load(open(cam_json))
        cam.location = c['loc']
        if 'dir' in c: cam.rotation_euler = Vector(c['dir']).to_track_quat('-Z', 'Y').to_euler()
        else: cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = c['quat']
        cam.data.sensor_width = 36; cam.data.lens = c['f_px'] / 2400 * 36
        cam.data.shift_x = c.get('shift_x', 0); cam.data.shift_y = c.get('shift_y', 0)
    else:
        cam.location = (2.0, -14.0, 1.7); cam.data.lens = 30
        cam.rotation_euler = (Vector((12.0, 0.0, 3.5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    # (the picture's late sun: warm, from the front right, rather low)
    sun.data.energy = 3.0; sun.data.angle = 0.02; sun.data.color = (1.0, 0.88, 0.72)
    sun.rotation_euler = Vector((0.45, -0.9, 0.38)).to_track_quat('Z', 'Y').to_euler()
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    bgn = world.node_tree.nodes['Background']; bgn.inputs['Color'].default_value = (0.62, 0.68, 0.78, 1); bgn.inputs['Strength'].default_value = 0.55
    # (seen by the camera: white, as the picture's background)
    nt = world.node_tree; lp = nt.nodes.new('ShaderNodeLightPath'); wb = nt.nodes.new('ShaderNodeBackground')
    wb.inputs['Color'].default_value = (1, 1, 1, 1); wb.inputs['Strength'].default_value = 1.0
    mx = nt.nodes.new('ShaderNodeMixShader'); out_ = nt.nodes['World Output']
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bgn.outputs[0], mx.inputs[1]); nt.links.new(wb.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out_.inputs['Surface'])
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 96; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1195
    sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = os.path.abspath(RENDER)
    bpy.ops.render.render(write_still=True)
    print('rendered', RENDER)
