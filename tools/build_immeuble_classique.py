"""The classical two-floor building of the user's picture
tools/reality/sources/models6/immeuble_classique.jpeg (textures:
tools/prep_immeuble_classique_tex.py), at real size, measured on the picture
(its near corner: ~142 px a metre):
  - two end pavilions (3.4 m, 10 m high) a little forward of the centre
    (12 m, 9.5 m high), their stepped cornices round the top, a cornice band;
  - the windows: architraves, sills, hoods with a keystone, their glass and
    curtains (the picture's), wrought-iron French balconies (cut-out);
  - the porch: four columns with their capitals on pedestals carrying the
    entablature over the ground floor; the arched entrance door and its moulding;
  - the basement's brick band and its dark windows, a water table over it;
  - the low wall in front: white pillars with caps, iron panels with their
    medallions, the gate, its return along the side;
  - the blind side wall with its two narrow openings.
Model coordinates: x along the front (left to right), y back from the street,
z up; the pavilions' front at y = 0, the ground at z = 0.

    blender -b --python tools/build_immeuble_classique.py -- <out.glb> [--render shot.png]
"""
import sys, os, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
TEX = os.path.abspath('assets/models6/immeuble_classique')
UP = Vector((0, 0, 1))
bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection


def load(path):
    img = bpy.data.images.load(path); img.pack()
    return img


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None, alpha=False, cull=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = cull
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0: b.inputs['Specular IOR Level'].default_value = 0.2
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            m.blend_method = 'CLIP'
    return m


meshes, MATS = {}, {}
WALL_TILE = (3.0, 3.0)        # metres a repeat of the picture's render (plaster.jpg: 3 m x 3 m)


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs=None, tile=1.0, want=None):
    bm = bm_of(key)
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs); f.normal_update()
    if want is not None and f.normal.dot(Vector(want)) < 0: f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    if uvs is None:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) > 0.7: uv = (c.x, c.y)
            elif abs(n.x) > abs(n.y): uv = (c.y, c.z)
            else: uv = (c.x, c.z)
            tu, tv = (tile, tile) if not isinstance(tile, tuple) else tile
            if key in ('wall', 'trim') and not isinstance(tile, tuple): tu, tv = WALL_TILE
            l[lay].uv = (uv[0] / tu, uv[1] / tv)
    else:
        at = dict(zip(vs, uvs))
        for l in f.loops: l[lay].uv = at[l.vert]
    return f


def box(key, x0, x1, y0, y1, z0, z1, tile=3.0, skip=()):
    v = [Vector((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    ctr = sum(v, Vector()) / 8
    names = ('bottom', 'top', 'front', 'back', 'left', 'right')
    for nm, f in zip(names, ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))):
        if nm in skip: continue
        q = [v[i] for i in f]
        face(key, q, tile=tile, want=sum(q, Vector()) / 4 - ctr)


def cyl(key, x, y, z0, z1, r0, r1, seg=20, uv=None):
    for k in range(seg):
        a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        q = [Vector((x + r0 * math.cos(a0), y + r0 * math.sin(a0), z0)), Vector((x + r0 * math.cos(a1), y + r0 * math.sin(a1), z0)),
             Vector((x + r1 * math.cos(a1), y + r1 * math.sin(a1), z1)), Vector((x + r1 * math.cos(a0), y + r1 * math.sin(a0), z1))]
        u0, u1 = k / seg * 2, (k + 1) / seg * 2
        face(key, q, uvs=[(u0, 0), (u1, 0), (u1, 1), (u0, 1)] if uv else [(u0, z0 / 2), (u1, z0 / 2), (u1, z1 / 2), (u0, z1 / 2)],
             want=Vector((math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0)))


# --- Materials ------------------------------------------------------------------------------------
plaster = load(os.path.join(TEX, 'plaster.jpg'))
MATS['wall'] = mat('ic_wall', (1, 1, 1), 0.9, tex=plaster)
MATS['trim'] = mat('ic_trim', (1, 1, 1), 0.85, tex=plaster)            # (mouldings: the same render)
MATS['glass'] = mat('ic_glass', (1, 1, 1), 0.55, tex=load(os.path.join(TEX, 'window.jpg')))
MATS['door'] = mat('ic_door', (1, 1, 1), 0.35, tex=load(os.path.join(TEX, 'door.jpg')))
MATS['capital'] = mat('ic_capital', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'capital.jpg')))
MATS['brick'] = mat('ic_brick', (1, 1, 1), 0.9, tex=load(os.path.join(TEX, 'brick.jpg')))
MATS['dark'] = mat('ic_dark', (0.05, 0.05, 0.06), 0.6)
MATS['frame'] = mat('ic_frame', (0.07, 0.07, 0.08), 0.5)
for k in ('railing', 'fence', 'gate'):
    MATS[k] = mat('ic_' + k, (1, 1, 1), 0.5, 0.6, tex=load(os.path.join(TEX, k + '.png')), alpha=True, cull=False)

# --- The blocks ---------------------------------------------------------------------------------------
L, D = 18.56, 12.6              # (solved with the camera from the picture: tools/solve in the render notes)
PW = 3.44                      # pavilions' width
PH, CH = 10.3, 10.1            # heights: pavilions, centre
CY = 0.35                      # the centre's front, behind the pavilions'
HOLES = {}                     # front plane y -> openings (x0, x1, z0, z1); the walls drawn round them at the end
FRONTS = [(0, PW, 0.0, 1.35, PH - 0.9), (L - PW, L, 0.0, 1.35, PH - 0.9), (PW, L - PW, CY, 1.35, CH - 0.9)]
box('wall', 0, PW, 0, D, 1.35, PH - 0.9, skip=('front',))
box('wall', L - PW, L, 0, D, 1.35, PH - 0.9, skip=('front',))
box('wall', PW, L - PW, CY, D, 1.35, CH - 0.9, skip=('front', 'left', 'right'))
# (the pavilions' returns toward the centre: their own boxes' sides)
# the basement, a white water table over it (two steps), a rusticated band under the ground floor
box('wall', -0.03, L + 0.03, -0.03, D, 0.0, 1.35)
box('trim', -0.06, L + 0.06, -0.06, D, 1.28, 1.36)
box('trim', -0.1, L + 0.1, -0.1, D, 1.36, 1.46)


def front_wall(x0, x1, y, z0, z1):
    """A front face with its openings cut out (a grid of cells round them)."""
    hs = [h for h in HOLES.get(y, []) if h[1] > x0 and h[0] < x1]
    xs = sorted({x0, x1} | {min(max(v, x0), x1) for h in hs for v in h[:2]})
    zs = sorted({z0, z1} | {min(max(v, z0), z1) for h in hs for v in h[2:]})
    for xa, xb in zip(xs, xs[1:]):
        for za, zb in zip(zs, zs[1:]):
            cx, cz = (xa + xb) / 2, (za + zb) / 2
            if any(h[0] < cx < h[1] and h[2] < cz < h[3] for h in hs): continue
            face('wall', [Vector((xa, y, za)), Vector((xb, y, za)), Vector((xb, y, zb)), Vector((xa, y, zb))], want=(0, -1, 0))


def cornice(x0, x1, yf, top):
    """A stepped cornice on a block (front and both sides): architrave bands, frieze,
    dentil course, cove (in steps), drip, crown, coping."""
    tiers = [(0.05, top - 1.05, top - 0.95), (0.09, top - 0.95, top - 0.9), (0.04, top - 0.9, top - 0.6),      # bands, frieze
             (0.10, top - 0.6, top - 0.55), (0.15, top - 0.55, top - 0.5),                                       # bed mouldings
             (0.20, top - 0.5, top - 0.44), (0.27, top - 0.44, top - 0.39), (0.34, top - 0.39, top - 0.35),      # the cove
             (0.42, top - 0.35, top - 0.31), (0.50, top - 0.31, top - 0.22),                                     # corona
             (0.54, top - 0.22, top - 0.17), (0.46, top - 0.17, top - 0.1), (0.36, top - 0.1, top)]               # cymatium, coping
    for o, z0, z1 in tiers:
        box('trim', x0 - o, x1 + o, yf - o, D + 0.0, z0, z1, tile=3.0)


cornice(0, PW, 0, PH)
cornice(L - PW, L, 0, PH)
cornice(PW, L - PW, CY, CH)

# --- Windows -----------------------------------------------------------------------------------------
REV = 0.25                     # the walls' depth at the openings: glass set back


def window(xc, z0, w, h, yf, rail=True, keystone=True):
    """A window: its opening, reveals, glass and curtains set back; architrave in two
    steps, a sill in two steps on corbels, a hood (frieze, three steps, keystone),
    its French balcony in front."""
    x0, x1, z1 = xc - w / 2, xc + w / 2, z0 + h
    HOLES.setdefault(yf, []).append((x0, x1, z0, z1))
    gy = yf + REV
    face('glass', [Vector((x0, gy, z0)), Vector((x1, gy, z0)), Vector((x1, gy, z1)), Vector((x0, gy, z1))], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=(0, -1, 0))
    for (ax, az), (bx, bz), n in (((x0, z0), (x0, z1), (1, 0, 0)), ((x1, z0), (x1, z1), (-1, 0, 0)), ((x0, z1), (x1, z1), (0, 0, -1)), ((x0, z0), (x1, z0), (0, 0, 1))):
        face('wall', [Vector((ax, yf, az)), Vector((bx, yf, bz)), Vector((bx, gy, bz)), Vector((ax, gy, az))], tile=1.0, want=n)
    box('frame', x0, x1, gy - 0.06, gy, z0, z0 + 0.05); box('frame', x0, x1, gy - 0.06, gy, z1 - 0.05, z1)      # its frame
    box('frame', x0, x0 + 0.05, gy - 0.06, gy, z0, z1); box('frame', x1 - 0.05, x1, gy - 0.06, gy, z0, z1)
    box('frame', xc - 0.03, xc + 0.03, gy - 0.06, gy, z0, z1)
    for a, d in ((0.2, 0.05), (0.11, 0.1)):              # architrave: two steps (no two faces in one plane: no black seams)
        box('trim', x0 - a, x0, yf - d, yf, z0, z1, skip=('back',))
        box('trim', x1, x1 + a, yf - d, yf, z0, z1, skip=('back',))
        box('trim', x0 - a, x1 + a, yf - d, yf, z1, z1 + a, skip=('back',))
    box('trim', x0 - 0.3, x1 + 0.3, yf - 0.16, yf, z0 - 0.08, z0, skip=('back',))      # sill: two steps
    box('trim', x0 - 0.36, x1 + 0.36, yf - 0.22, yf, z0 - 0.15, z0 - 0.08, skip=('back',))
    for cx in (x0 - 0.18, x1 + 0.18):                     # its corbels
        box('trim', cx - 0.09, cx + 0.09, yf - 0.14, yf, z0 - 0.42, z0 - 0.15, skip=('back',))
    hz = z1 + 0.2                                         # hood: frieze, then three steps out
    box('trim', x0 - 0.2, x1 + 0.2, yf - 0.08, yf, hz, hz + 0.16, skip=('back',))
    for o, d0, d1 in ((0.26, 0.16, 0.22), (0.32, 0.22, 0.3), (0.38, 0.3, 0.38), (0.34, 0.38, 0.42)):
        box('trim', x0 - o, x1 + o, yf - o * 0.8, yf, hz + d0, hz + d1, skip=('back',))
    if keystone: box('trim', xc - 0.12, xc + 0.12, yf - 0.16, yf, z1 - 0.05, hz + 0.26, skip=('back',))
    if rail:
        ry = yf - 0.14
        face('railing', [Vector((x0 + 0.02, ry, z0)), Vector((x1 - 0.02, ry, z0)), Vector((x1 - 0.02, ry, z0 + 0.95)), Vector((x0 + 0.02, ry, z0 + 0.95))],
             uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


GZ, GH_ = 1.85, 2.45           # ground floor windows: sill, height (as tall as the upper ones)
UZ, UH = 5.8, 2.45             # upper floor
for xc in (PW / 2, L - PW / 2):
    window(xc, GZ, 1.75, GH_, 0.0)
    window(xc, UZ - 0.1, 1.75, UH, 0.0)
BW = (L - 2 * PW) / 3                           # (three bays of ~3.9 m)
BAYS = [PW + BW / 2, PW + 1.5 * BW, PW + 2.5 * BW]
for k, xc in enumerate(BAYS):
    if k != 1: window(xc, GZ, 1.95, GH_, CY)
    window(xc, UZ, 1.95, UH, CY)
# the basement's brick band behind the low wall, all along the front
face('brick', [Vector((0.0, -0.035, 0.25)), Vector((L, -0.035, 0.25)), Vector((L, -0.035, 1.26)), Vector((0.0, -0.035, 1.26))], tile=1.6, want=(0, -1, 0))
# the basement's windows under the ground floor's: dark, behind the low wall
for xc, w, yf in ((PW / 2, 1.4, 0.0), (L - PW / 2, 1.4, 0.0), (BAYS[0], 1.6, CY), (BAYS[2], 1.6, CY)):
    y_ = min(yf, 0.0) - 0.035
    face('dark', [Vector((xc - w / 2, y_ - 0.01, 0.35)), Vector((xc + w / 2, y_ - 0.01, 0.35)), Vector((xc + w / 2, y_ - 0.01, 1.12)),
                  Vector((xc - w / 2, y_ - 0.01, 1.12))], want=(0, -1, 0))

# --- The arched door: its opening, reveal, the door set back, its moulding ----------------------------------
DX, DW, DZ0, DZS = BAYS[1], 1.6, 1.46, 3.55
R = DW / 2
top = DZS + R
HOLES.setdefault(CY, []).append((DX - R, DX + R, DZ0, top))
arc = [Vector((DX + R * math.cos(math.pi * k / 16), 0, DZS + R * math.sin(math.pi * k / 16))) for k in range(17)]
for k in range(16):                                     # the spandrels over the arch, in the wall's plane
    a, b = arc[k], arc[k + 1]
    corner = Vector((DX + R if a.x > DX else DX - R, 0, top)) if abs(a.x - DX) > 1e-6 or abs(b.x - DX) > 1e-6 else None
    cx = DX + R if (a.x + b.x) / 2 > DX else DX - R
    face('wall', [Vector((a.x, CY, a.z)), Vector((b.x, CY, b.z)), Vector((cx, CY, top))], want=(0, -1, 0))
for k in range(16):                                     # the arch's reveal
    a, b = arc[k], arc[k + 1]
    face('wall', [Vector((a.x, CY, a.z)), Vector((b.x, CY, b.z)), Vector((b.x, CY + 0.3, b.z)), Vector((a.x, CY + 0.3, a.z))], tile=1.0,
         want=Vector((DX, 0, DZS)) - (a + b) / 2)
for x, n in ((DX - R, 1), (DX + R, -1)):
    face('wall', [Vector((x, CY, DZ0)), Vector((x, CY, DZS)), Vector((x, CY + 0.3, DZS)), Vector((x, CY + 0.3, DZ0))], tile=1.0, want=(n, 0, 0))
pts = [Vector((DX - R, CY + 0.3, DZ0)), Vector((DX + R, CY + 0.3, DZ0))] + [Vector((p.x, CY + 0.3, p.z)) for p in arc]
face('door', pts, uvs=[((p.x - (DX - R)) / DW, (p.z - DZ0) / (top - DZ0)) for p in pts], want=(0, -1, 0))
for k in range(16):                                     # the moulding round it: three steps
    a0, a1 = math.pi * k / 16, math.pi * (k + 1) / 16
    for r0, r1, d in ((R, R + 0.12, 0.16), (R + 0.12, R + 0.24, 0.11), (R + 0.24, R + 0.34, 0.06)):
        q = [Vector((DX + r0 * math.cos(a0), CY - d, DZS + r0 * math.sin(a0))), Vector((DX + r1 * math.cos(a0), CY - d, DZS + r1 * math.sin(a0))),
             Vector((DX + r1 * math.cos(a1), CY - d, DZS + r1 * math.sin(a1))), Vector((DX + r0 * math.cos(a1), CY - d, DZS + r0 * math.sin(a1)))]
        face('trim', q, tile=1.0, want=(0, -1, 0))
        q2 = [Vector((DX + r1 * math.cos(a0), CY - d, DZS + r1 * math.sin(a0))), Vector((DX + r1 * math.cos(a1), CY - d, DZS + r1 * math.sin(a1))),
              Vector((DX + r1 * math.cos(a1), CY, DZS + r1 * math.sin(a1))), Vector((DX + r1 * math.cos(a0), CY, DZS + r1 * math.sin(a0)))]
        face('trim', q2, tile=1.0, want=Vector((math.cos((a0 + a1) / 2), 0, math.sin((a0 + a1) / 2))))
for sx in (-1, 1):
    for w_, d in ((0.12, 0.16), (0.24, 0.11), (0.34, 0.06)):
        xa = DX + sx * R
        box('trim', min(xa, xa + sx * w_), max(xa, xa + sx * w_), CY - d, CY, DZ0, DZS, skip=('back',))
box('trim', DX - 0.18, DX + 0.18, CY - 0.22, CY, top - 0.05, top + 0.42, skip=('back',))     # keystone
box('trim', DX - R - 0.45, DX + R + 0.45, CY - 0.9, CY, 1.3, 1.46)                          # the step

# --- The porch: columns on pedestals, the entablature over them --------------------------------------------
YC = -1.25
COLS = [PW + 0.35, PW + BW, PW + 2 * BW, L - PW - 0.35]
for x in COLS:
    box('wall', x - 0.33, x + 0.33, YC - 0.33, YC + 0.33, 0.0, 1.35, tile=1.0)           # pedestal
    box('trim', x - 0.36, x + 0.36, YC - 0.36, YC + 0.36, 1.35, 1.45, tile=1.0)
    cyl('trim', x, YC, 1.45, 1.53, 0.31, 0.31, seg=24)
    cyl('trim', x, YC, 1.53, 1.6, 0.29, 0.26, seg=24)
    cyl('trim', x, YC, 1.6, 1.66, 0.26, 0.245, seg=24)
    cyl('wall', x, YC, 1.66, 4.15, 0.24, 0.205, seg=24, uv=False)
    cyl('trim', x, YC, 4.08, 4.16, 0.23, 0.23)
    cyl('capital', x, YC, 4.16, 4.52, 0.21, 0.31, seg=24, uv=True)
    box('trim', x - 0.36, x + 0.36, YC - 0.36, YC + 0.36, 4.52, 4.62, tile=1.0)
EX0, EX1 = COLS[0] - 0.45, COLS[-1] + 0.45                  # (the entablature: over the columns only)
box('trim', EX0, EX1, YC - 0.45, CY, 4.62, 4.78, tile=3.0)                              # architrave
box('trim', EX0 + 0.04, EX1 - 0.04, YC - 0.41, CY, 4.78, 5.12, tile=3.0)                # frieze
for o, z0, z1 in ((0.08, 5.12, 5.18), (0.16, 5.18, 5.24), (0.26, 5.24, 5.3), (0.38, 5.3, 5.42), (0.46, 5.42, 5.56), (0.4, 5.56, 5.62)):
    box('trim', EX0 - o, EX1 + o, YC - 0.45 - o, CY, z0, z1, tile=3.0)                  # its cornice, the balcony's slab
box('trim', EX0 - 0.05, EX1 + 0.05, YC - 0.5, CY, 4.55, 4.62, tile=3.0)

# --- The side wall's two narrow openings ---------------------------------------------------------------------
for y, z0 in ((6.4, 6.1), (6.9, 2.3)):
    face('dark', [Vector((-0.01, y - 0.25, z0)), Vector((-0.01, y + 0.25, z0)), Vector((-0.01, y + 0.25, z0 + 1.6)), Vector((-0.01, y - 0.25, z0 + 1.6))],
         want=(-1, 0, 0))
    box('trim', -0.12, 0.0, y - 0.35, y + 0.35, z0 - 0.08, z0, tile=1.0)

# --- The low wall, its pillars, iron panels and gate ------------------------------------------------------------
YF = YC
FX1 = L + 1.6
box('wall', -0.25, FX1, YF - 0.16, YF + 0.16, 0, 0.32, tile=2.0)
box('wall', -0.41, -0.09, YF, 0.0, 0, 0.32, tile=2.0)                                   # its return along the side


def pillar(x, y):
    box('wall', x - 0.24, x + 0.24, y - 0.24, y + 0.24, 0, 1.5, tile=1.0)
    box('trim', x - 0.28, x + 0.28, y - 0.28, y + 0.28, 1.5, 1.6, tile=1.0)
    t = Vector((x, y, 1.83))
    c = [Vector((x - 0.26, y - 0.26, 1.6)), Vector((x + 0.26, y - 0.26, 1.6)), Vector((x + 0.26, y + 0.26, 1.6)), Vector((x - 0.26, y + 0.26, 1.6))]
    for i in range(4):
        face('trim', [c[i], c[(i + 1) % 4], t], tile=1.0, want=(c[i] + c[(i + 1) % 4]) / 2 - Vector((x, y, 1.5)))


def panel(key, xa, xb, y, z0=0.32, z1=1.42):
    face(key, [Vector((xa, y, z0)), Vector((xb, y, z0)), Vector((xb, y, z1)), Vector((xa, y, z1))], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


PIL = [0.55, L - 1.6, FX1 - 0.1]
for x in PIL: pillar(x, YF)
pillar(-0.25, 0.0)
supports = sorted([-0.25] + PIL + COLS)
for xa, xb in zip(supports, supports[1:]):
    a, b = xa + 0.3, xb - 0.3
    if b - a < 0.3: continue
    panel('gate' if abs(xa - COLS[-1]) < 0.01 else 'fence', a, b, YF)
face('fence', [Vector((-0.25, YF + 0.3, 0.32)), Vector((-0.25, -0.3, 0.32)), Vector((-0.25, -0.3, 1.35)), Vector((-0.25, YF + 0.3, 1.35))],
     uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

for x0_, x1_, y_, z0_, z1_ in FRONTS: front_wall(x0_, x1_, y_, z0_, z1_)

# --- Export -------------------------------------------------------------------------------------------------
objs = []
for key, bm in meshes.items():
    me = bpy.data.meshes.new('ic_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    ob = bpy.data.objects.new('ic_' + key, me); coll.objects.link(ob); objs.append(ob)
for o in coll.objects: o.select_set(o in objs)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out, sum(len(o.data.polygons) for o in objs), 'faces')

# --- The render, from the picture's viewpoint (a street drawn for it) ---------------------------------------------
if RENDER:
    sm = mat('ic_side', (0.55, 0.55, 0.55), 0.9)
    rd = mat('ic_road', (0.33, 0.30, 0.26), 0.9)
    cb = mat('ic_curb', (0.62, 0.58, 0.45), 0.9)
    def plane(m, x0, x1, y0, y1, z):
        me = bpy.data.meshes.new('p'); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
        me.materials.append(m); ob = bpy.data.objects.new('p', me); coll.objects.link(ob)
    plane(sm, -6, 26, -4.6, D, -0.001)
    plane(cb, -6, 26, -4.9, -4.6, -0.001)
    plane(rd, -6, 26, -16, -4.9, -0.15)
    me = bpy.data.meshes.new('pole'); bmp = bmesh.new(); bmesh.ops.create_cone(bmp, cap_ends=True, segments=12, radius1=0.09, radius2=0.07, depth=10)
    bmesh.ops.translate(bmp, vec=(3.0, -4.2, 5.0), verts=bmp.verts); bmp.to_mesh(me); me.materials.append(MATS['frame'])
    coll.objects.link(bpy.data.objects.new('pole', me))
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam)
    # the picture's camera, solved from its corners and columns (focal, position, axes)
    import json
    cj = json.load(open(os.environ.get('IC_CAMJSON', 'tools/immeuble_classique_cam.json')))
    fwd, up = Vector(cj['fwd']).normalized(), Vector(cj['up']).normalized()
    right = fwd.cross(up).normalized(); up = right.cross(fwd).normalized()
    M = Matrix((right, up, -fwd)).transposed().to_4x4(); M.translation = Vector(cj['C'])
    cam.matrix_world = M; cam.data.lens = cj['f_mm']; cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'
    sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 4.6; sun.data.angle = 0.03
    sun.rotation_euler = (-Vector((-0.55, 0.8, -0.33))).to_track_quat('Z', 'Y').to_euler()     # (from the front right, warm, low: shadows to the left)
    sun.data.color = (1.0, 0.97, 0.93)
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.78, 0.82, 0.9, 1); bg.inputs['Strength'].default_value = 0.8
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 96; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1195       # (the picture's 2400 x 1792)
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -0.85
    sc.render.film_transparent = True                                 # (on white, as the picture)
    sc.render.filepath = os.path.abspath(RENDER)
    bpy.ops.render.render(write_still=True)
    print('rendered', RENDER)
