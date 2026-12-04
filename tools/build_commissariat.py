"""The Sûreté Nationale police station of the user's picture
tools/reality/sources/models6/commissariat.png, at real size (measured with
the picture's solved camera, tools/commissariat_camera.py; textures:
tools/prep_commissariat_tex.py):
  - a single-storey box, 27.5 m along the street, 8.3 m on its short side,
    a cut corner beyond it, clad in dark grey stone panels on a plinth;
  - the thick roof slab (1.6 m) standing out 0.45 m all round;
  - the band of Moroccan mashrabiya screen (1.47 m tall) all along both
    facades and round the cut corner, a dark recess behind its openings;
  - the white sign « SÛRETÉ NATIONALE / الأمن الوطني » on the slab;
  - the entrance at the left end: its stone pillar and lamp, the recessed
    dark glass doors, the landing, the steps and the ramp with steel rails;
  - wall lamps, the flag on its pole on the roof.
Model frame: x along the long facade (its left end at 0), y back into the
building, z up (Blender); the long facade's foot at y = 0.

    blender -b --python tools/build_commissariat.py -- <out.glb> [--render shot.png]
"""
import sys, os, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commissariat_camera as K

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
TEX = os.path.abspath('assets/models6/commissariat')
RNG = np.random.default_rng(5)
UP = Vector((0, 0, 1))

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection


def load(path):
    img = bpy.data.images.load(path); img.pack()
    return img


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None, alpha=False, cull=True, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = cull
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0:
        b.inputs['Specular IOR Level'].default_value = 0.15
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 4.0
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = tex
        if tuple(color) != (1, 1, 1):          # (the render's ground only: the exported ones keep plain textures)
            mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1.0; mx.inputs[7].default_value = (*color, 1)
            m.node_tree.links.new(t.outputs['Color'], mx.inputs[6]); m.node_tree.links.new(mx.outputs[2], b.inputs['Base Color'])
        else:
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


def box(key, x0, x1, y0, y1, z0, z1, tile=1.0):
    v = [Vector((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    ctr = sum(v, Vector()) / 8
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        q = [v[i] for i in f]
        face(key, q, tile=tile, want=sum(q, Vector()) / 4 - ctr)


def bar(key, a, b, r=0.02, seg=10):
    a, b = Vector(a), Vector(b)
    ax = (b - a); ax.normalize()
    side = ax.cross(UP); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    upv = side.cross(ax).normalized()
    ring = lambda c: [c + (side * math.cos(2 * math.pi * i / seg) + upv * math.sin(2 * math.pi * i / seg)) * r for i in range(seg)]
    r0, r1 = ring(a), ring(b)
    for i in range(seg):
        j = (i + 1) % seg
        face(key, [r0[i], r0[j], r1[j], r1[i]], want=(r0[i] + r0[j]) / 2 - a)


def strip(key, path, z0, z1, out_, tile_u, v0=0.0, v1=1.0, along=0.0):
    """Upright faces along a path of (x, y) points from z0 to z1, facing out_(normal 2d)
    away; u = distance along / tile_u (from along), v from v0 to v1."""
    s = along
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        L = math.hypot(bx - ax, by - ay)
        n = out_((ax + bx) / 2, (ay + by) / 2, (bx - ax) / L, (by - ay) / L)
        face(key, [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)],
             uvs=[(s / tile_u, v0), ((s + L) / tile_u, v0), ((s + L) / tile_u, v1), (s / tile_u, v1)], want=(n[0], n[1], 0))
        s += L
    return s


# --- Measures (the picture's camera) ---------------------------------------------------------------
LONG, SIDE = K.LONG, 10.2                        # 27.5 m; its short side to the picture's far end (u ~ 1605 px)
CH = 0.8                                         # the far corner cut at 45 deg
CUT = (LONG - CH, SIDE + CH)
DEPTH = SIDE + CH                                # the back wall
Z_BAND0, Z_BAND1, Z_SLAB0, Z_TOP = 1.32, 2.79, 3.02, 4.63
OVER = 0.45                                      # the slab beyond the walls
X_PIL0, X_PIL1 = 10.0, 11.3                      # the entrance's pillar
X_DOOR0, X_DOOR1, Y_REC = 3.4, 9.6, 1.3          # the recessed portico's glazing
Z_FLOOR = 0.42                                   # the entrance landing
out_ = lambda x, y, tx, ty: (ty, -tx)            # (paths run clockwise seen from above: out = right of travel)

# --- Materials ----------------------------------------------------------------------------------------
MATS['clad'] = mat('com_clad', tex=load(os.path.join(TEX, 'clad.jpg')), rough=0.75)
MATS['fascia'] = mat('com_fascia', tex=load(os.path.join(TEX, 'fascia_light.jpg')), rough=0.75)
MATS['screen'] = mat('com_screen', tex=load(os.path.join(TEX, 'screen.png')), alpha=True, cull=False, rough=0.7)
MATS['recess'] = mat('com_recess', (0.025, 0.026, 0.028), 0.9)
MATS['sign'] = mat('com_sign', tex=load(os.path.join(TEX, 'sign.jpg')), rough=0.6)
MATS['doors'] = mat('com_doors', tex=load(os.path.join(TEX, 'doors.jpg')), rough=0.12, metal=0.3)
MATS['soffit'] = mat('com_soffit', (0.2, 0.205, 0.21), 0.85)
MATS['roof'] = mat('com_roof', (0.32, 0.32, 0.31), 0.9)
MATS['plinth'] = mat('com_plinth', (0.16, 0.165, 0.17), 0.85)
MATS['concrete'] = mat('com_concrete', (0.42, 0.42, 0.41), 0.9)
MATS['steel'] = mat('com_steel', (0.72, 0.73, 0.74), 0.3, 0.9)
MATS['lamp'] = mat('com_lamp', (0.9, 0.85, 0.7), 0.4, emit=(1.0, 0.82, 0.55))
MATS['lampbox'] = mat('com_lampbox', (0.1, 0.1, 0.1), 0.5)
MATS['flag'] = mat('com_flag', tex=load(os.path.join(TEX, 'flag.png')), cull=False, rough=0.8)
MATS['pole'] = mat('com_pole', (0.55, 0.55, 0.55), 0.35, 0.8)

# --- The walls ---------------------------------------------------------------------------------------------
# the outline, clockwise from above (x right, y back): the long facade from the pillar to the corner,
# the short side, the cut corner, the back, the left end
FRONT = [(X_PIL1, 0.0), (LONG, 0.0), (LONG, SIDE), CUT, (0.0, DEPTH), (0.0, Y_REC)]
CLAD_U = 6.4 * 1024 / 1024 * (1.0 / (1024 / 196)) * (1024 / 196) / 1.0     # (the panels' tile: 6.4 m wide, 1.22 m tall)
CLAD_U = 6.4
for z0, z1, key in ((0.0, Z_BAND0, 'clad'), (Z_BAND1, Z_SLAB0, 'clad')):
    strip(key, FRONT, z0, z1, out_, CLAD_U, 0.0, (z1 - z0) / 1.22)
# behind the screen: the dark recess (set back 0.15 m)
inset = [(X_PIL1, 0.15), (LONG - 0.15, 0.15), (LONG - 0.15, SIDE - 0.06), (CUT[0] - 0.1, CUT[1] - 0.1), (0.3, DEPTH - 0.15)]
strip('recess', inset, Z_BAND0, Z_BAND1, out_, 6.4)
for (ax, ay), (bx, by), n in (((X_PIL1, 0), (X_PIL1, 0.15), (-1, 0)), ((CUT[0], CUT[1]), (CUT[0] - 0.1, CUT[1] - 0.1), (1, -1))):
    pass
# the screen, on the facade's plane (its tile 14.4 m wide / 2048 px)
SCR = [(X_PIL1, -0.02), (LONG + 0.02, -0.02), (LONG + 0.02, SIDE + 0.01), (CUT[0] + 0.01, CUT[1] + 0.02), (0.3, DEPTH + 0.02)]
strip('screen', SCR, Z_BAND0, Z_BAND1, out_, 14.4)
# (its thickness: a second sheet 4 cm behind, the openings read as depth)
strip('screen', [(x - 0.04 * (x > LONG - 1), y + 0.04 * (y < 0.5)) for x, y in SCR], Z_BAND0, Z_BAND1, out_, 14.4)
# the band's sill and head (thin stone ledges)
for z in (Z_BAND0 - 0.06, Z_BAND1):
    strip('plinth', [(X_PIL1, -0.05), (LONG + 0.05, -0.05), (LONG + 0.05, SIDE + 0.02), (CUT[0] + 0.02, CUT[1] + 0.05), (0.3, DEPTH + 0.05)], z, z + 0.06, out_, 4.0)
# the plinth
strip('plinth', [(-0.05, -0.05), (LONG + 0.05, -0.05), (LONG + 0.05, SIDE + 0.02), (CUT[0] + 0.02, CUT[1] + 0.05), (-0.05, DEPTH + 0.05)], 0.0, 0.14, out_, 4.0)

# --- The entrance ---------------------------------------------------------------------------------------------
box('clad', X_PIL0, X_PIL1, 0.0, Y_REC, 0.0, Z_SLAB0, tile=6.4)                 # its pillar
box('clad', -0.05, 0.6, 0.0, Y_REC, 0.0, Z_SLAB0, tile=6.4)                     # the left end's pier
# the recessed front: the wall, the glazing in it
face('clad', [(0.6, Y_REC, 0), (X_DOOR0, Y_REC, 0), (X_DOOR0, Y_REC, Z_SLAB0), (0.6, Y_REC, Z_SLAB0)], tile=6.4, want=(0, -1, 0))
face('clad', [(X_DOOR1, Y_REC, 0), (X_PIL0, Y_REC, 0), (X_PIL0, Y_REC, Z_SLAB0), (X_DOOR1, Y_REC, Z_SLAB0)], tile=6.4, want=(0, -1, 0))
face('clad', [(X_DOOR0, Y_REC, 2.65), (X_DOOR1, Y_REC, 2.65), (X_DOOR1, Y_REC, Z_SLAB0), (X_DOOR0, Y_REC, Z_SLAB0)], tile=6.4, want=(0, -1, 0))
for k in range(2):                                                              # two door bays
    a, b = X_DOOR0 + k * (X_DOOR1 - X_DOOR0) / 2 + 0.06, X_DOOR0 + (k + 1) * (X_DOOR1 - X_DOOR0) / 2 - 0.06
    face('doors', [(a, Y_REC - 0.01, Z_FLOOR), (b, Y_REC - 0.01, Z_FLOOR), (b, Y_REC - 0.01, 2.65), (a, Y_REC - 0.01, 2.65)],
         uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=(0, -1, 0))
    box('lampbox', a - 0.06, a, Y_REC - 0.05, Y_REC, Z_FLOOR, 2.65)
box('lampbox', X_DOOR1 - 0.06, X_DOOR1, Y_REC - 0.05, Y_REC, Z_FLOOR, 2.65)
# the landing under the slab, its steps down to the street, the ramp along the left
box('concrete', 0.6, X_PIL0, -2.2, Y_REC, 0.0, Z_FLOOR)
for k in range(3):
    zt = Z_FLOOR - (k + 1) * Z_FLOOR / 3
    box('concrete', 6.4, X_PIL0 + 0.6, -2.2 - (k + 1) * 0.32, -2.2 - k * 0.32, 0.0, zt + Z_FLOOR / 3 - 0.0)
RAMP_X0, RAMP_X1, RAMP_Y0, RAMP_Y1 = 0.6, 6.3, -3.7, -2.25
bmr = bm_of('concrete'); lay = bmr.loops.layers.uv.verify()
top = lambda x: Z_FLOOR * (RAMP_X1 - x) / (RAMP_X1 - RAMP_X0)
face('concrete', [(RAMP_X0, RAMP_Y0, Z_FLOOR), (RAMP_X1, RAMP_Y0, 0.0), (RAMP_X1, RAMP_Y1, 0.0), (RAMP_X0, RAMP_Y1, Z_FLOOR)], want=(0, 0, 1))
face('concrete', [(RAMP_X0, RAMP_Y0, 0.0), (RAMP_X1, RAMP_Y0, 0.0), (RAMP_X0, RAMP_Y0, Z_FLOOR)], want=(0, -1, 0))
face('concrete', [(RAMP_X0, RAMP_Y0, 0.0), (RAMP_X0, RAMP_Y1, 0.0), (RAMP_X0, RAMP_Y1, Z_FLOOR), (RAMP_X0, RAMP_Y0, Z_FLOOR)], want=(-1, 0, 0))
# the ramp's steel rails: posts every 1.4 m, two rails, both sides; along the landing's edge too
for y in (RAMP_Y0 + 0.08, RAMP_Y1 - 0.08):
    xs = np.linspace(RAMP_X0 + 0.1, RAMP_X1, 5)
    for x in xs: bar('steel', (x, y, top(x)), (x, y, top(x) + 1.0), 0.025, 8)
    for h in (0.5, 1.0):
        bar('steel', (RAMP_X0 + 0.1, y, top(RAMP_X0 + 0.1) + h), (RAMP_X1, y, h), 0.022, 8)
        bar('steel', (RAMP_X1, y, h), (RAMP_X1 + 0.35, y, h - 0.2), 0.022, 8)
for x in np.linspace(RAMP_X0 + 0.1, RAMP_X0 + 0.1, 1):
    bar('steel', (x, RAMP_Y0 + 0.08, Z_FLOOR + 1.0), (x, -0.4, Z_FLOOR + 1.0), 0.022, 8)
    bar('steel', (x, -0.4, Z_FLOOR), (x, -0.4, Z_FLOOR + 1.0), 0.025, 8)

# --- The roof slab ---------------------------------------------------------------------------------------------
SLAB = [(-0.3, -OVER), (LONG + OVER, -OVER), (LONG + OVER, SIDE + 0.19), (CUT[0] + 0.32, CUT[1] + 0.32), (-0.3, DEPTH + OVER), (-0.3, -OVER)]
SLAB_CW = [(-0.3, -OVER), (LONG + OVER, -OVER), (LONG + OVER, SIDE + 0.19), (CUT[0] + 0.19, CUT[1] + OVER), (-0.3, DEPTH + OVER)]
s = strip('fascia', SLAB_CW + [SLAB_CW[0]], Z_SLAB0, Z_TOP, out_, 6.4)
bm = bm_of('soffit')
f = bm.faces.new([bm.verts.new((x, y, Z_SLAB0)) for x, y in SLAB_CW]); f.normal_update()
if f.normal.z > 0: f.normal_flip()
bm.loops.layers.uv.verify()
# its top: a parapet 0.3 m wide round a lower roof
bm = bm_of('roof')
f = bm.faces.new([bm.verts.new((x, y, Z_TOP - 0.35)) for x, y in SLAB_CW]); f.normal_update()
if f.normal.z < 0: f.normal_flip()
bm.loops.layers.uv.verify()
inner = [(0.0, -OVER + 0.3), (LONG + OVER - 0.3, -OVER + 0.3), (LONG + OVER - 0.3, SIDE + 0.07), (CUT[0] + 0.07, CUT[1] + OVER - 0.3), (0.0, DEPTH + OVER - 0.3)]
for (a, b), (c, d) in zip(list(zip(SLAB_CW, SLAB_CW[1:] + SLAB_CW[:1])), list(zip(inner, inner[1:] + inner[:1]))):
    face('fascia', [(a[0], a[1], Z_TOP), (b[0], b[1], Z_TOP), (d[0], d[1], Z_TOP), (c[0], c[1], Z_TOP)], want=(0, 0, 1), tile=6.4)
strip('fascia', inner + [inner[0]], Z_TOP - 0.35, Z_TOP, lambda x, y, tx, ty: (-ty, tx), 6.4)

# --- The sign on the slab (its place in the picture) ------------------------------------------------------------
SX0, SX1, SZ0, SZ1 = 15.38, LONG + OVER - 0.05, 3.68, 4.44
box('sign', SX0, SX1, -OVER - 0.05, -OVER, SZ0, SZ1)
bmS = bm_of('sign'); layS = bmS.loops.layers.uv.verify()
for f in bmS.faces:
    f.normal_update()
    for l in f.loops:
        c = l.vert.co
        l[layS].uv = ((c.x - SX0) / (SX1 - SX0), (c.z - SZ0) / (SZ1 - SZ0)) if f.normal.y < -0.5 else (0.995, 0.5)

# --- Lamps -------------------------------------------------------------------------------------------------------------
for (x, y, nx, ny) in ((10.65, -0.02, 0, -1), (LONG + 0.02, SIDE - 0.4, 1, 0)):
    n = Vector((nx, ny, 0)).normalized()
    c = Vector((x, y, 3.18)) if nx == 0 else Vector((x, y, 2.55))
    t = Vector((-n.y, n.x, 0))
    pts = lambda d, w, z0, z1: [c + n * d + t * -w + UP * (z0 - c.z), c + n * d + t * w + UP * (z0 - c.z), c + n * d + t * w + UP * (z1 - c.z), c + n * d + t * -w + UP * (z1 - c.z)]
    q = pts(0.12, 0.12, c.z - 0.1, c.z + 0.1)
    face('lamp', q, want=n)
    for k in range(4):
        a, b = pts(0.0, 0.12, c.z - 0.1, c.z + 0.1), q
        face('lampbox', [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]], want=(a[k] + a[(k + 1) % 4]) / 2 - c - n * 0.06)

# --- The flag on its pole (the picture's: at x 14, 2.5 m behind the slab's front) --------------------------------
PX, PY = 11.8, 2.5
top_ = K.back(550, 186, (0, 1, 0), PY)
PZ1 = float(top_[2])
bar('pole', (PX, PY, Z_TOP - 0.35), (PX, PY, PZ1), 0.045, 10)
cyl = bm_of('pole')
FW, FH = 2.1, 1.4
bmF = bm_of('flag'); layF = bmF.loops.layers.uv.verify()
NX, NY = 12, 6
grid = [[None] * (NY + 1) for _ in range(NX + 1)]
for i in range(NX + 1):
    for j in range(NY + 1):
        u, v = i / NX, j / NY
        sway = 0.25 * u * math.sin(u * 5.5 + v * 1.2)
        grid[i][j] = bmF.verts.new((PX - 0.06 - u * FW, PY + sway, PZ1 - 0.1 - FH + v * FH - 0.35 * u * u))
for i in range(NX):
    for j in range(NY):
        f = bmF.faces.new([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]])
        for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[layF].uv = (a / NX, b / NY)
bar('pole', (PX, PY, PZ1), (PX, PY, PZ1 + 0.08), 0.07, 8)

# --- Export ------------------------------------------------------------------------------------------------------------
objs = []
for key, bm in meshes.items():
    me = bpy.data.meshes.new('com_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    o = bpy.data.objects.new('com_' + key, me); coll.objects.link(o); objs.append(o)
for o in coll.objects: o.select_set(o in objs)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('written', out, sum(len(o.data.polygons) for o in objs), 'faces')

# --- The render: the picture's camera, an overcast sky, the street ------------------------------------------------------
if RENDER:
    def plane(key, pts, z, tile, m):
        if key not in MATS: MATS[key] = m
        face(key, [(x, y, z) for x, y in pts], want=(0, 0, 1), tile=tile)
    side = load(os.path.abspath('assets/textures/sidewalk/paving_grey.jpg'))
    road = load(os.path.abspath('assets/textures/road/asphalt.jpg'))
    MATS['walk'] = mat('com_walk', (0.30, 0.29, 0.27), 0.9, tex=load(os.path.join(TEX, 'walk.jpg')))
    MATS['road'] = mat('com_road', (0.20, 0.20, 0.20), 0.9, tex=road)
    MATS['curb_r'] = mat('com_curb_r', (0.30, 0.08, 0.08), 0.8)
    MATS['curb_w'] = mat('com_curb_w', (0.45, 0.45, 0.44), 0.8)
    meshes.clear()
    WALK = 5.5
    # (the curb as the picture shows it: the sidewalk widening to the right)
    A_, B_ = np.array([8.7, -5.9]), np.array([53.5, -20.6])
    T_ = (B_ - A_) / np.linalg.norm(B_ - A_)
    P0, P1 = A_ - T_ * 40, B_ + T_ * 30
    face('walk', [(*P0, 0), (*P1, 0), (P1[0], 40, 0), (P0[0], 40, 0)], want=(0, 0, 1), tile=3.0)
    N_ = np.array([T_[1], -T_[0]])
    face('road', [(*P0, -0.16), (*(P0 + N_ * 40), -0.16), (*(P1 + N_ * 40), -0.16), (*P1, -0.16)], want=(0, 0, 1), tile=12.0)
    L_ = np.linalg.norm(P1 - P0)
    for k in range(int(L_)):
        a, b = P0 + T_ * k, P0 + T_ * (k + 1)
        key = 'curb_r' if k % 2 else 'curb_w'
        face(key, [(*a, -0.16), (*b, -0.16), (*b, 0.0), (*a, 0.0)], want=(*N_, 0))
        face(key, [(*a, 0.0), (*b, 0.0), (*(b - N_ * 0.2), 0.0), (*(a - N_ * 0.2), 0.0)], want=(0, 0, 1))
    for key, bm in meshes.items():
        me = bpy.data.meshes.new('st_' + key); bm.to_mesh(me); bm.free(); me.materials.append(MATS[key])
        coll.objects.link(bpy.data.objects.new('st_' + key, me))
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam)
    cam.data.lens = K.LENS_MM; cam.data.sensor_width = 36.0; cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.clip_end = 500
    bx, by, bz = K.blender_camera_axes()
    M = Matrix((Vector(bx), Vector(by), Vector(bz))).transposed().to_4x4()
    M.translation = Vector(K.CAM)
    cam.matrix_world = M
    sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 0.9; sun.data.angle = math.radians(35)
    sun.rotation_euler = Vector((-0.3, 0.6, -1.0)).to_track_quat('-Z', 'Y').to_euler()
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    bgn = world.node_tree.nodes['Background']; bgn.inputs['Color'].default_value = (0.36, 0.37, 0.39, 1); bgn.inputs['Strength'].default_value = 2.6
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 96; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(os.environ.get('EXPO', '0.55'))
    sc.render.film_transparent = True                     # (an overcast sky put behind after: see the end of this file)
    sc.render.filepath = os.path.abspath(RENDER)
    bpy.ops.render.render(write_still=True)
    print('rendered', RENDER)

# (an overcast sky behind the render, outside Blender: python3 -c "import tools.build_commissariat" is not
# needed; see tools/commissariat_sky.py)
