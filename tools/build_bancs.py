"""The picnic benches of the user's picture tools/reality/sources/models7/bancs.jpeg
(a McDonald's terrace), at real size:
  - bench: a 2.2 m seat of teak planks (laid across, light joints between
    them), its two ends bent down in a round curve into the end cladding
    (wood down to near the floor), the grey steel end legs inside them, the
    dark aprons under the seat's long sides;
  - table: the 4.9 m top of the same planks on its dark rim, on two grey
    steel pedestals (wider at the foot);
  - set: the table and its four benches (two each side), as in the picture.
Written: <out.glb> (the three pieces) and <out>_bench/_table/_set.glb.
Model axes (Blender): x along the seat, y across it, z up; the floor z = 0.
Each piece is a node of its name at the origin (its center on the floor).

    blender -b --python tools/build_bancs.py -- <out.glb> [--render shot.png]
"""
import sys, os, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
UP = Vector((0, 0, 1))

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection
XF = Matrix.Identity(4)
X = lambda p: XF @ Vector(p)


def wood_image(name, joint):
    """Teak planks' grain along v, 512 px a plank; joint: a light joint line at u = 0."""
    rng = np.random.default_rng(7)
    W = H = 512
    v = np.linspace(0, 1, H)[:, None]; u = np.linspace(0, 1, W)[None, :]
    # (long streaks along the plank: a few sine bands across u, wobbling along v)
    g = np.zeros((H, W))
    for k in range(14):
        f = rng.uniform(6, 40); ph = rng.uniform(0, 6.3); a = rng.uniform(0.2, 1.0)
        g += a * np.sin(2 * math.pi * f * (u + 0.012 * np.sin(2 * math.pi * rng.uniform(0.5, 2) * v + ph)) + ph)
    g = (g - g.min()) / (g.max() - g.min())
    base = np.array([0.74, 0.44, 0.22]); dark = np.array([0.56, 0.30, 0.13])
    img = base[None, None, :] * (1 - g[..., None] * 0.55) + dark[None, None, :] * g[..., None] * 0.55
    img *= (1 + 0.05 * rng.standard_normal((H, W, 1)))
    if joint:
        img[:, :7] = np.array([0.80, 0.78, 0.74])            # (the light joint between planks)
        img[:, 7:10] *= 0.75
    img = np.clip(img, 0, 1)
    lin = img                                             # (an sRGB image: the values as seen)
    im = bpy.data.images.new(name, W, H)
    px = np.ones((H, W, 4), np.float32); px[..., :3] = lin
    im.pixels.foreach_set(px.ravel()); im.pack()
    im.file_format = 'JPEG'
    return im


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


MATS = {
    'plank': mat('bc_plank', tex=wood_image('bc_plank', True), rough=0.55),
    'wood': mat('bc_wood', tex=wood_image('bc_wood', False), rough=0.55),
    'frame': mat('bc_frame', (0.045, 0.035, 0.030), 0.5, 0.3),
    'steel': mat('bc_steel', (0.40, 0.41, 0.42), 0.38, 0.75),
}
meshes = {}
NODE = 'bench'


def bm_of(key):
    k = (NODE, key)
    if k not in meshes: meshes[k] = bmesh.new()
    return meshes[k]


def face(key, pts, uvs=None, tile=1.0, want=None):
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
            elif abs(n.x) > abs(n.y): uv = (c.y, c.z)
            else: uv = (c.x, c.z)
            l[lay].uv = (uv[0] / tile, uv[1] / tile)
    else:
        at = dict(zip(vs, uvs))
        for l in f.loops: l[lay].uv = at[l.vert]


def prism(key, lo, hi, tile=1.0, top_key=None, top_uv=None):
    """A solid between two quads (lo: z low, hi: z high; 4 points each, same order)."""
    lo = [Vector(p) for p in lo]; hi = [Vector(p) for p in hi]
    c = sum(lo + hi, Vector()) / 8
    for i in range(4):
        j = (i + 1) % 4
        q = [lo[i], lo[j], hi[j], hi[i]]
        face(key, q, tile=tile, want=sum(q, Vector()) / 4 - c)
    face(key, lo, tile=tile, want=-UP)
    face(top_key or key, hi, uvs=top_uv(hi) if top_uv else None, tile=tile, want=UP)


def box(key, x0, x1, y0, y1, z0, z1, tile=1.0, top_key=None, top_uv=None):
    prism(key, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)],
          [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], tile, top_key, top_uv)


def planks_uv(pw, depth):
    """The plank texture on a top: a plank every pw along x, its grain across."""
    return lambda pts: [((p.x) / pw, (p.y + depth / 2) / depth) for p in pts]


def bent_end(x_in, side, z_top, depth, t, r, z_low):
    """A seat end bent down: the wood from x_in (side = +1: toward +x) round a curve of outer
    radius r, then down the end to z_low; t thick, depth across (y)."""
    path = []                                   # (outer point, inner point) in xz
    cx, cz = x_in, z_top - r                    # (the curve's center)
    N = 10
    for k in range(N + 1):
        a = math.pi / 2 * (1 - k / N)           # 90° (top) -> 0° (the end face)
        ca, sa = math.cos(a), math.sin(a)
        path.append(((cx + side * r * ca, cz + r * sa), (cx + side * (r - t) * ca, cz + (r - t) * sa)))
    path.append(((cx + side * r, z_low), (cx + side * (r - t), z_low)))
    # u: along the bend (meters / 0.5), v: across
    s = [0.0]
    for k in range(1, len(path)):
        (ax, az), (bx, bz) = path[k - 1][0], path[k][0]
        s.append(s[-1] + math.hypot(bx - ax, bz - az))
    y0, y1 = -depth / 2, depth / 2
    for k in range(len(path) - 1):
        (o0, i0), (o1, i1) = path[k], path[k + 1]
        u0, u1 = s[k] / 0.5, s[k + 1] / 0.5
        out_ = [(o0[0], y0, o0[1]), (o1[0], y0, o1[1]), (o1[0], y1, o1[1]), (o0[0], y1, o0[1])]
        inn = [(i0[0], y0, i0[1]), (i1[0], y0, i1[1]), (i1[0], y1, i1[1]), (i0[0], y1, i0[1])]
        mo = Vector((((o0[0] + o1[0]) / 2) - cx, 0, ((o0[1] + o1[1]) / 2) - cz))
        if k == len(path) - 2: mo = Vector((side, 0, 0))
        face('wood', out_, uvs=[(u0, 0), (u1, 0), (u1, 1), (u0, 1)], want=mo)
        face('wood', inn, uvs=[(u0, 0), (u1, 0), (u1, 1), (u0, 1)], want=-mo)
        for y, w in ((y0, -1), (y1, 1)):          # (the plank's edges, front and back)
            face('wood', [(o0[0], y, o0[1]), (o1[0], y, o1[1]), (i1[0], y, i1[1]), (i0[0], y, i0[1])],
                 uvs=[(u0, 0), (u1, 0), (u1, 0.06), (u0, 0.06)], want=(0, w, 0))
    o, i = path[-1]
    face('wood', [(o[0], y0, o[1]), (o[0], y1, o[1]), (i[0], y1, i[1]), (i[0], y0, i[1])], tile=0.3, want=-UP)


# --- Sizes (from the picture: the seat ~0.45 m high, the table ~0.75 m) -----------------------------
BL, BD, BH = 2.20, 0.40, 0.45        # bench: length, depth, seat height
T, R = 0.040, 0.085                  # the wood's thickness, the bend's outer radius
PW = 0.21                            # a plank's width
FOOT = 0.13                          # the bench legs' steel foot
TL, TD, TH = 4.90, 0.80, 0.76        # table


def bench():
    xs = BL / 2 - R                                       # the straight seat's half length
    box('plank', -xs, xs, -BD / 2, BD / 2, BH - T, BH, tile=0.5, top_key='plank', top_uv=planks_uv(PW, BD))
    for side in (-1, 1):
        bent_end(side * xs, side, BH, BD, T, R, FOOT)
        # the leg inside the end: a dark sheet tapering down, on its steel foot (the steel
        # sock under the wood too, out to the end's face)
        xo = side * (BL / 2 - T)                          # (the leg's outer face, against the wood)
        xi = side * (BL / 2 - T - 0.07)
        a, b = sorted((xi, xo))
        top = BH - T
        prism('frame', [(a, -0.13, FOOT), (b, -0.13, FOOT), (b, 0.13, FOOT), (a, 0.13, FOOT)],
              [(a, -BD / 2 + 0.01, top), (b, -BD / 2 + 0.01, top), (b, BD / 2 - 0.01, top), (a, BD / 2 - 0.01, top)], tile=0.5)
        c, d = sorted((xi, side * BL / 2))
        prism('steel', [(c, -0.125, 0.0), (d, -0.125, 0.0), (d, 0.125, 0.0), (c, 0.125, 0.0)],
              [(c, -0.13, FOOT), (d, -0.13, FOOT), (d, 0.13, FOOT), (c, 0.13, FOOT)], tile=0.3)
    # the dark aprons under the long sides, and a middle rail
    for y in (-BD / 2 + 0.005, BD / 2 - 0.03):
        box('frame', -BL / 2 + T + 0.05, BL / 2 - T - 0.05, y, y + 0.025, BH - T - 0.065, BH - T, tile=0.5)
    box('frame', -BL / 2 + T + 0.05, BL / 2 - T - 0.05, -0.03, 0.03, BH - T - 0.04, BH - T, tile=0.5)


def table():
    box('plank', -TL / 2, TL / 2, -TD / 2, TD / 2, TH - T, TH, tile=0.5, top_key='plank', top_uv=planks_uv(PW * 0.92, TD))
    box('frame', -TL / 2 + 0.01, TL / 2 - 0.01, -TD / 2 + 0.01, TD / 2 - 0.01, TH - T - 0.05, TH - T, tile=0.5)
    for x in (-1.25, 1.25):
        # the pedestal: a steel column wider at its foot, its dark head under the top
        prism('steel', [(x - 0.18, -0.08, 0.0), (x + 0.18, -0.08, 0.0), (x + 0.18, 0.08, 0.0), (x - 0.18, 0.08, 0.0)],
              [(x - 0.13, -0.07, TH - T - 0.08), (x + 0.13, -0.07, TH - T - 0.08), (x + 0.13, 0.07, TH - T - 0.08), (x - 0.13, 0.07, TH - T - 0.08)], tile=0.5)
        box('frame', x - 0.14, x + 0.14, -0.08, 0.08, TH - T - 0.08, TH - T - 0.05, tile=0.5)
        box('frame', x - 0.05, x + 0.05, -TD / 2 + 0.06, TD / 2 - 0.06, TH - T - 0.10, TH - T - 0.05, tile=0.5)
    # (the dark beam along under the top, between the pedestals)
    box('frame', -1.25, 1.25, -0.04, 0.04, TH - T - 0.12, TH - T - 0.05, tile=0.5)


SET_BENCHES = [(sx * 1.24, sy * 0.57) for sy in (-1, 1) for sx in (-1, 1)]


def picnic_set():
    global XF
    base = XF
    table()
    for x, y in SET_BENCHES:
        XF = base @ Matrix.Translation((x, y, 0)); bench()
    XF = base


NODE = 'bench'; bench()
NODE = 'table'; table()
NODE = 'set'; picnic_set()


def make_objects(prefix=''):
    nodes = {}
    for (node, key), bm in list(meshes.items()):
        if node not in nodes:
            e = bpy.data.objects.new(prefix + node, None); coll.objects.link(e); nodes[node] = e
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        me = bpy.data.meshes.new(f'bc_{node}_{key}'); bm.to_mesh(me); bm.free()
        me.materials.append(MATS[key])
        o = bpy.data.objects.new(f'bc_{node}_{key}', me); coll.objects.link(o); o.parent = nodes[node]
    meshes.clear()
    return nodes


nodes = make_objects()
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='JPEG')
for n, e in nodes.items():
    print(n, sum(len(c.data.polygons) for c in e.children), 'faces')
    # (each piece in a file of its own too, <out>_<piece>.glb: one to place by hand in Godot)
    bpy.ops.object.select_all(action='DESELECT')
    for o in [e, *e.children]: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out[:-4] + '_' + n + '.glb', export_format='GLB', use_selection=True, export_image_format='JPEG')
print('written', out, os.path.getsize(out) // 1000, 'kB')

# --- The render: two rows of sets on a checkered terrace, as in the picture -------------------------
if RENDER:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for row in range(3):
        for col in (-1, 1):
            XF = Matrix.Translation((col * 3.0, row * 2.4, 0)) @ Matrix.Rotation(0, 4, 'Z')
            NODE = f'set{row}{col}'; picnic_set()
    XF = Matrix.Identity(4)
    tiles = bpy.data.images.new('bc_tiles', 2, 2); tiles.pixels.foreach_set(
        [0.62, 0.62, 0.60, 1, 0.25, 0.25, 0.25, 1, 0.25, 0.25, 0.25, 1, 0.62, 0.62, 0.60, 1]); tiles.pack()
    MATS['floor'] = mat('bc_floor', tex=tiles, rough=0.8)
    MATS['floor'].node_tree.nodes['Image Texture'].interpolation = 'Closest'
    NODE = 'floor'
    face('floor', [(-12, -6, 0), (12, -6, 0), (12, 14, 0), (-12, 14, 0)],
         uvs=[(-12 / 0.6, -6 / 0.6), (12 / 0.6, -6 / 0.6), (12 / 0.6, 14 / 0.6), (-12 / 0.6, 14 / 0.6)], want=UP)
    make_objects('r_')
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam)
    cam.data.lens = 24
    cam.location = (-3.0, -2.9, 1.75)
    cam.rotation_euler = (Vector((-3.0, 3.0, 0.3)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 4.0; sun.data.angle = 0.02
    sun.rotation_euler = Vector((0.5, 0.6, -1.0)).to_track_quat('-Z', 'Y').to_euler()
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (1, 1, 1, 1); bg.inputs['Strength'].default_value = 0.8
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = 96; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1200
    sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = os.path.abspath(RENDER)
    bpy.ops.render.render(write_still=True)
    print('rendered', RENDER)
