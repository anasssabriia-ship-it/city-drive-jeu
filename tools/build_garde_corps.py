"""The seafront railing of the user's picture tools/reality/sources/models6/
garde_corps.jpeg (textures: tools/prep_garde_corps_tex.py), as pieces to lay
along a sea front, at real size:
  - segment: 10 m of the white concrete parapet beam (its coping jutting out
    over the walk side), four tapered posts (truncated pyramids, 2.5 m apart),
    two blue steel rails through them; its two ends match the next segment's;
  - end: the beam's last 2.6 m, its end block, a last post, the rails jutting
    out past it (their rusty cut ends);
  - cabinet: the rusty electrical cabinet on its concrete plinth, the lamp
    pole rising behind it;
  - manhole (round cover), cover (square inspection cover), drain (a 2 m
    curb slot drain grating).
Model axes (Blender): x along the beam, y across it (+y: the sea side; the
walk is at -y, the beam's walk-side face at y = 0), z up; the walk's level
z = 0. Each piece is a node of its name at the origin.

    blender -b --python tools/build_garde_corps.py -- <out.glb> [--render shot.png]

--render: a 40 m run built from the pieces, the props placed as in the
picture, the walk and curb drawn, seen from the picture's viewpoint (Cycles).
"""
import sys, os, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
TEX = os.path.abspath('assets/models6/garde_corps')
UP = Vector((0, 0, 1))

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection
XF = Matrix.Identity(4)          # where the pieces built go
X = lambda p: XF @ Vector(p)


def load(path):
    img = bpy.data.images.load(path); img.pack()
    return img


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if metal == 0: b.inputs['Specular IOR Level'].default_value = 0.2
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = tex
        if tuple(color) != (1, 1, 1):
            # (a tint baked into the image: the glTF export keeps no colour node)
            w, h = tex.size
            px = np.array(tex.pixels[:], np.float32).reshape(h, w, 4)
            px[:, :, :3] *= np.array(color, np.float32)
            t2 = bpy.data.images.new(tex.name + '_' + name, w, h); t2.pixels.foreach_set(px.ravel()); t2.pack()
            t.image = t2
            b.inputs['Base Color'].default_value = (1, 1, 1, 1)
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


MATS = {
    'concrete': mat('gc_concrete', (0.86, 0.84, 0.80), tex=load(os.path.join(TEX, 'concrete.jpg')), rough=0.92),
    'post': mat('gc_post', (1.0, 1.0, 1.0), tex=load(os.path.join(TEX, 'post.jpg')), rough=0.92),
    'rail_plain': mat('gc_rail_plain', tex=load(os.path.join(TEX, 'rail_plain.jpg')), rough=0.45, metal=0.3),
    'rail': mat('gc_rail', tex=load(os.path.join(TEX, 'rail.jpg')), rough=0.45, metal=0.3),
    'railcap': mat('gc_railcap', (0.08, 0.10, 0.16), 0.5, 0.4),
    'cabinet': mat('gc_cabinet', tex=load(os.path.join(TEX, 'cabinet.jpg')), rough=0.7, metal=0.2),
    'plinth': mat('gc_plinth', tex=load(os.path.join(TEX, 'plinth.jpg')), rough=0.9),
    'pole': mat('gc_pole', (0.42, 0.42, 0.40), 0.6, 0.5),
    'manhole': mat('gc_manhole', tex=load(os.path.join(TEX, 'manhole.jpg')), rough=0.6, metal=0.4),
    'cover': mat('gc_cover', tex=load(os.path.join(TEX, 'cover.jpg')), rough=0.6, metal=0.4),
    'iron': mat('gc_iron', (0.20, 0.13, 0.08), 0.6, 0.5),
    'slot': mat('gc_slot', (0.02, 0.02, 0.02), 0.9),
}
meshes = {}       # (node, material) -> bmesh
NODE = 'segment'


def bm_of(key):
    k = (NODE, key)
    if k not in meshes: meshes[k] = bmesh.new()
    return meshes[k]


def face(key, pts, uvs=None, tile=1.0, want=None):
    """A face (model points, placed by XF); uvs given, or world-planar ones."""
    bm = bm_of(key)
    vs = [bm.verts.new(X(p)) for p in pts]
    f = bm.faces.new(vs); f.normal_update()
    if want is not None:
        w = XF.to_3x3() @ Vector(want)
        if f.normal.dot(w) < 0: f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    if uvs is None:
        n = XF.to_3x3().inverted() @ f.normal
        inv = XF.inverted()
        for l in f.loops:
            c = inv @ l.vert.co
            if abs(n.z) > 0.7: uv = (c.x, c.y)
            elif abs(n.x) > abs(n.y): uv = (c.y * (1 if n.x > 0 else -1), c.z)
            else: uv = (c.x * (-1 if n.y > 0 else 1), c.z)
            l[lay].uv = (uv[0] / tile, uv[1] / tile)
    else:
        at = dict(zip(vs, uvs))
        for l in f.loops: l[lay].uv = at[l.vert]


def box(key, x0, x1, y0, y1, z0, z1, tile=1.0, uvfun=None):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        q = [Vector(v[i]) for i in f]
        face(key, q, tile=tile, want=sum(q, Vector()) / 4 - c)


def frustum(key, cx, cy, z0, z1, b, t, tile=1.0, uv_face=False):
    """A truncated square pyramid on (cx, cy): base side b at z0, top side t at z1."""
    lo = [Vector((cx + sx * b / 2, cy + sy * b / 2, z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    hi = [Vector((cx + sx * t / 2, cy + sy * t / 2, z1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    c = Vector((cx, cy, (z0 + z1) / 2))
    for i in range(4):
        j = (i + 1) % 4
        q = [lo[i], lo[j], hi[j], hi[i]]
        # (each side the picture's post face, whole: its top narrower)
        uv = [(0.5 - b / 2 / b * 1.0, 0), (0.5 + 0.5, 0), (0.5 + t / b * 0.5, 1), (0.5 - t / b * 0.5, 1)] if uv_face else None
        uv = [(0, 0), (1, 0), (0.5 + t / b * 0.5, 1), (0.5 - t / b * 0.5, 1)] if uv_face else None
        face(key, q, uvs=uv, tile=tile, want=sum(q, Vector()) / 4 - c)
    face(key, hi, tile=tile, want=UP)


def tube(key, a, b, r, seg=12, u0=0.0, ulen=1.5, caps=True):
    """A round bar from a to b (model points), its texture along it (u: meters / ulen from u0)."""
    a, b = Vector(a), Vector(b)
    ax = (b - a); L = ax.length; ax.normalize()
    side = ax.cross(UP); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(ax).normalized()
    ring = lambda c, k: c + (side * math.cos(2 * math.pi * k / seg) + up * math.sin(2 * math.pi * k / seg)) * r
    for k in range(seg):
        q = [ring(a, k), ring(a, k + 1), ring(b, k + 1), ring(b, k)]
        face(key, q, uvs=[(u0, k / seg), (u0, (k + 1) / seg), (u0 + L / ulen, (k + 1) / seg), (u0 + L / ulen, k / seg)],
             want=(q[0] + q[1]) / 2 - a)
    if caps:
        for c, s in ((a, -1), (b, 1)):
            face('railcap', [ring(c, k) for k in range(seg)], want=ax * s)


# --- Sizes (measured on the picture: the posts ~0.62 m) ------------------------------------------
BW = 0.50            # beam body, across
CW, CT, OVER = 0.66, 0.12, 0.11     # coping: width, thickness, its overhang on the walk side
TOP = 0.55           # the coping's top over the walk
FOOT = -0.25         # the beam's foot (in the ground)
PB, PT, PH = 0.60, 0.34, 0.75       # post base, top, height
SPACE = 2.0
RAILS = (0.25, 0.50)  # rail heights over the coping: through the posts at 1/3 and 2/3
RR = 0.040
PY = CW / 2 - OVER   # the posts' line, across (centered on the coping)


def beam(x0, x1, end=False):
    """The beam from x0 to x1: its body, its coping (overhanging the walk side)."""
    box('concrete', x0, x1, 0.0, BW, FOOT, TOP - CT, tile=2.0)
    box('concrete', x0, x1 + (0.0 if not end else 0.0), -OVER, CW - OVER, TOP - CT, TOP, tile=2.0)


def rails(x0, x1, u_end=None):
    for h in RAILS:
        z = TOP + h
        if u_end is None:
            tube('rail_plain', (x0, PY, z), (x1, PY, z), RR, u0=0.0, ulen=1.2, caps=False)
        else:
            # (the jutting end: the picture's rail, its rusty end at the rail's end)
            xm = x1 - 1.4
            tube('rail_plain', (x0, PY, z), (xm, PY, z), RR, u0=0.0, ulen=1.2, caps=False)
            tube('rail', (xm, PY, z), (x1, PY, z), RR, u0=0.0, ulen=1.4, caps=True)


def posts(xs):
    for x in xs: frustum('post', x, PY, TOP, TOP + PH, PB, PT, uv_face=True)


# --- segment: 10 m ---------------------------------------------------------------------------------
NODE = 'segment'
beam(0.0, 10.0)
posts([1.0 + SPACE * k for k in range(5)])
rails(0.0, 10.0)

# --- end: the last 2.6 m, its end block -------------------------------------------------------------
NODE = 'end'
EL = 2.6
beam(0.0, EL - 0.18)
# the end block: a little wider and lower than the beam, its coping stepping out
box('concrete', EL - 0.18, EL, -0.04, BW + 0.04, -0.75, TOP - CT, tile=2.0)
box('concrete', EL - 0.18, EL + 0.04, -OVER - 0.03, CW - OVER + 0.03, TOP - CT, TOP, tile=2.0)
posts([1.0])
rails(0.0, 2.25, u_end=True)

# --- cabinet: the electrical cabinet, its plinth, the lamp pole --------------------------------------
NODE = 'cabinet'
CBW, CBD, CBH = 0.60, 0.50, 1.30
box('plinth', -0.42, 0.42, -0.36, 0.36, 0.0, 0.34, tile=0.72)
pb = bm_of('plinth'); lay = pb.loops.layers.uv.verify()
for f in pb.faces:                                               # (the plinth's picture on each side)
    n = f.normal
    for l in f.loops:
        c = l.vert.co
        l[lay].uv = ((c.x + 0.36) / 0.72 if abs(n.y) > 0.5 else (c.y + 0.30) / 0.60, c.z / 0.34 if abs(n.z) < 0.5 else 0.5)
box('cabinet', -CBW / 2, CBW / 2, -CBD / 2, CBD / 2, 0.34, 0.34 + CBH)
cb = bm_of('cabinet'); lay = cb.loops.layers.uv.verify()
for f in cb.faces:
    n = f.normal
    for l in f.loops:
        c = l.vert.co
        u = (c.x + CBW / 2) / CBW if abs(n.y) > 0.5 else (c.y + CBD / 2) / CBD
        l[lay].uv = (u, (c.z - 0.34) / CBH * 0.98 + 0.01) if abs(n.z) < 0.5 else (0.5, 0.97)
box('cabinet', -CBW / 2 - 0.03, CBW / 2 + 0.03, -CBD / 2 - 0.03, CBD / 2 + 0.03, 0.34 + CBH, 0.34 + CBH + 0.04)
tube('pole', (0.0, 0.06, 0.34 + CBH + 0.04), (0.0, 0.06, 7.0), 0.085, seg=12, ulen=2.0)

# --- manhole, cover, drain ----------------------------------------------------------------------------------
NODE = 'manhole'
R0, n = 0.40, 32
ring_ = [Vector((R0 * math.cos(2 * math.pi * k / n), R0 * math.sin(2 * math.pi * k / n), 0.012)) for k in range(n)]
face('manhole', ring_, uvs=[(0.5 + 0.49 * math.cos(2 * math.pi * k / n), 0.5 + 0.49 * math.sin(2 * math.pi * k / n)) for k in range(n)], want=UP)
NODE = 'cover'
face('cover', [Vector((-0.45, -0.34, 0.012)), Vector((0.45, -0.34, 0.012)), Vector((0.45, 0.34, 0.012)), Vector((-0.45, 0.34, 0.012))],
     uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=UP)
NODE = 'drain'
# a 2 m cast grating, its slots across (0.06 x 0.20 every 0.09 m), over a dark channel
face('slot', [Vector((0, -0.14, -0.02)), Vector((2, -0.14, -0.02)), Vector((2, 0.14, -0.02)), Vector((0, 0.14, -0.02))], want=UP)
x = 0.0
edge = []
while x < 2.0 - 1e-6:
    face('iron', [Vector((x, -0.14, 0.0)), Vector((x + 0.035, -0.14, 0.0)), Vector((x + 0.035, 0.14, 0.0)), Vector((x, 0.14, 0.0))], tile=0.3, want=UP)
    x += 0.09
for y0, y1 in ((-0.14, -0.10), (0.10, 0.14)):
    face('iron', [Vector((0, y0, 0.001)), Vector((2, y0, 0.001)), Vector((2, y1, 0.001)), Vector((0, y1, 0.001))], tile=0.3, want=UP)


# --- Objects: a node per piece, its meshes under it ------------------------------------------------------
def make_objects(prefix=''):
    nodes = {}
    for (node, key), bm in list(meshes.items()):
        if node not in nodes:
            e = bpy.data.objects.new(prefix + node, None); coll.objects.link(e); nodes[node] = e
        me = bpy.data.meshes.new(f'gc_{node}_{key}'); bm.to_mesh(me); bm.free()
        me.materials.append(MATS[key])
        o = bpy.data.objects.new(f'gc_{node}_{key}', me); coll.objects.link(o); o.parent = nodes[node]
    meshes.clear()
    return nodes


nodes = make_objects()
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
nf = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print('written', out, nf, 'faces,', os.path.getsize(out) // 1000, 'kB')

# --- The render: a 40 m run, as in the picture ---------------------------------------------------------------
if RENDER:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    MATS['asphalt'] = mat('gc_asphalt', (0.80, 0.80, 0.80), tex=load(os.path.join(TEX, 'asphalt.jpg')), rough=0.95)
    MATS['curb'] = mat('gc_curb', (0.62, 0.61, 0.58), tex=load(os.path.join(TEX, 'concrete.jpg')), rough=0.9)
    # the run along -x from the end block (x = 0 at the beam's end): 4 segments then the end
    RUN0 = -(4 * 10.0 + EL)
    for k in range(4):
        XF = Matrix.Translation((RUN0 + 10.0 * k, 0, 0))
        NODE = 'segment'
        beam(0.0, 10.0); posts([1.0 + SPACE * j for j in range(5)]); rails(0.0, 10.0)
    XF = Matrix.Translation((RUN0 + 40.0, 0, 0)); NODE = 'end'
    beam(0.0, EL - 0.18)
    box('concrete', EL - 0.18, EL, -0.04, BW + 0.04, -0.75, TOP - CT, tile=2.0)
    box('concrete', EL - 0.18, EL + 0.04, -OVER - 0.03, CW - OVER + 0.03, TOP - CT, TOP, tile=2.0)
    posts([1.0]); rails(0.0, 2.25, u_end=True)
    XF = Matrix.Identity(4); NODE = 'street'
    WALK = 3.2
    face('asphalt', [Vector((RUN0 - 5, -WALK, 0)), Vector((-0.3, -WALK, 0)), Vector((-0.3, -0.0, 0)), Vector((RUN0 - 5, -0.0, 0))],
         uvs=None, tile=1.0, want=UP)
    ab = bm_of('asphalt'); lay_ = ab.loops.layers.uv.verify()
    for f_ in ab.faces:
        for l_ in f_.loops: l_[lay_].uv = (l_.vert.co.x / 9.0, (l_.vert.co.y + WALK) / WALK)
    box('asphalt', RUN0 - 5, -0.3, -WALK, 0.0, -0.14, -0.003, tile=3.0)          # (the walk slab's cut edge by the end block)
    box('curb', RUN0 - 5, -0.3, -WALK - 0.18, -WALK, -0.12, 0.0, tile=1.0)
    MATS['road'] = mat('gc_road', (0.55, 0.55, 0.55), tex=load(os.path.join(TEX, 'asphalt.jpg')), rough=0.95)
    face('road', [Vector((RUN0 - 5, -WALK - 7, -0.12)), Vector((-0.3, -WALK - 7, -0.12)), Vector((-0.3, -WALK - 0.18, -0.12)), Vector((RUN0 - 5, -WALK - 0.18, -0.12))], tile=6.0, want=UP)
    nodes = make_objects('r_')
    placed = []
    # the props: the cabinet ~11 m from the end, 0.9 m off the beam; the covers; the drain along the curb
    for name, (x, y, z), rot in (('cabinet', (-11.5, -1.25, 0), 0.0), ('manhole', (-3.8, -2.0, 0), 0.0), ('cover', (-8.6, -3.9, 0), 0.25),
                                 ('cover', (-13.6, -2.6, 0), 0.0)):
        pass
    # rebuild the props at their places (same makers, placed by XF)
    for name, (x, y), rot in (('cabinet', (-11.0, -0.9), 0.0), ('manhole', (-3.6, -1.7), 0.0), ('cover', (-6.6, -2.75), 0.0), ('cover', (-12.4, -2.0), 0.0)):
        XF = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, 'Z'); NODE = name
        if name == 'cabinet':
            box('plinth', -0.42, 0.42, -0.36, 0.36, 0.0, 0.34, tile=0.72)
            box('cabinet', -CBW / 2, CBW / 2, -CBD / 2, CBD / 2, 0.34, 0.34 + CBH)
            box('cabinet', -CBW / 2 - 0.03, CBW / 2 + 0.03, -CBD / 2 - 0.03, CBD / 2 + 0.03, 0.34 + CBH, 0.34 + CBH + 0.04)
            tube('pole', (0.0, 0.06, 0.34 + CBH + 0.04), (0.0, 0.06, 7.0), 0.085, seg=12, ulen=2.0)
        elif name == 'manhole':
            face('manhole', ring_, uvs=[(0.5 + 0.49 * math.cos(2 * math.pi * k / n), 0.5 + 0.49 * math.sin(2 * math.pi * k / n)) for k in range(n)], want=UP)
        else:
            face('cover', [Vector((-0.45, -0.34, 0.012)), Vector((0.45, -0.34, 0.012)), Vector((0.45, 0.34, 0.012)), Vector((-0.45, 0.34, 0.012))],
                 uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=UP)
    for k in range(int((-RUN0 + 5) / 2)):
        XF = Matrix.Translation((RUN0 - 5 + 2.0 * k, -WALK - 0.18 - 0.16, -0.11)); NODE = 'drain'
        face('slot', [Vector((0, -0.14, -0.02)), Vector((2, -0.14, -0.02)), Vector((2, 0.14, -0.02)), Vector((0, 0.14, -0.02))], want=UP)
        xx = 0.0
        while xx < 2.0 - 1e-6:
            face('iron', [Vector((xx, -0.14, 0.0)), Vector((xx + 0.035, -0.14, 0.0)), Vector((xx + 0.035, 0.14, 0.0)), Vector((xx, 0.14, 0.0))], tile=0.3, want=UP)
            xx += 0.09
    XF = Matrix.Identity(4)
    make_objects('r2_')
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam)
    CAM = [float(v) for v in os.environ.get('GC_CAM', '2.6,-5.2,3.0').split(',')]
    TGT = [float(v) for v in os.environ.get('GC_TGT', '-9,0.2,0.2').split(',')]
    cam.data.lens = float(os.environ.get('GC_LENS', '22'))
    cam.location = CAM
    cam.rotation_euler = (Vector(TGT) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 4.5; sun.data.angle = 0.01
    sun.rotation_euler = Vector((-0.45, 0.30, -1.0)).to_track_quat('-Z', 'Y').to_euler()   # (from the right)   # (from behind the camera, left: shadows toward the sea, right)
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (1, 1, 1, 1); bg.inputs['Strength'].default_value = 0.9
    sc.view_settings.look = 'None'
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 96; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 893
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = os.path.abspath(RENDER)
    bpy.ops.render.render(write_still=True)
    print('rendered', RENDER)
