"""Builds the football pitches seen on the aerial photo south of the Hassan II
Mosque, from the parts of the "football stade" model: each pitch gets its
measured size, with its own turf and markings (drawn to scale, not stretched),
a concrete curb, a fence (posts and a see-through net, higher behind the
goals, with a gate), the model's goals, floodlights and benches (lightened,
at real size). All pitches go in one file, in game coordinates (origin =
game origin), placed as a landmark in src/main.js.

Usage: [PITCHES_JSON=<pitches.json>] blender -b --python tools/build_pitches.py -- <football_stade.glb> <out.glb>
"""
import bpy, bmesh, sys, os, math, json, struct, tempfile
import numpy as np
from mathutils import Matrix, Vector

src, out = sys.argv[sys.argv.index('--') + 1:]
tmp = tempfile.mkdtemp()

# Pitches (game x, z of the center; angle of the long side from +x toward +z,
# degrees; turf length and width, m), measured on the aerial photo and fitted
# between the roads and buildings of the city tiles
PITCHES = [
    # Three pitches side by side along the street east of the boulevard
    {'name': 'big', 'center': (182.1, 116.6), 'angle': 79.2, 'size': (105.6, 66.4), 'goal': 7.32, 'fence': (4.0, 7.0), 'lamps': 3, 'lamp_h': 16.0},
    {'name': 'medium', 'center': (154.0, 41.6), 'angle': -11.6, 'size': (59.9, 41.4), 'goal': 5.0, 'fence': (4.0, 6.0), 'lamps': 2, 'lamp_h': 12.0},
    {'name': 'small', 'center': (131.1, 11.0), 'angle': -8.9, 'size': (37.6, 21.2), 'goal': 3.0, 'fence': (4.0, 5.0), 'lamps': 2, 'lamp_h': 9.0},
    # By the sports grounds south-west, along the avenue
    {'name': 'south', 'center': (-167.0, 612.0), 'angle': -6.5, 'size': (89.8, 45.7), 'goal': 5.0, 'fence': (4.0, 7.0), 'lamps': 3, 'lamp_h': 14.0},
]
# PITCHES_JSON=<file>: another list of pitches (same keys), e.g. tools/hank_pitches.json
if os.environ.get('PITCHES_JSON'):
    PITCHES = json.load(open(os.environ['PITCHES_JSON']))
TURF_Y = 0.06      # turf surface above the ground (m)
# the turf's grass: a photo tile (sRGB 0..1), its pixels per meter
_gp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'textures', 'pitch', 'grass_photo.png')
GRASS, GRASS_PPM = None, 5.0
if os.path.exists(_gp):
    _gi = bpy.data.images.load(_gp)
    GRASS = np.array(_gi.pixels[:], np.float32).reshape(_gi.size[1], _gi.size[0], _gi.channels)[::-1, :, :3]
    GRASS = GRASS ** (1 / 2.2) if _gi.colorspace_settings.name != 'sRGB' else GRASS
CURB = 1.0         # concrete curb around the turf (m)
POST_STEP = 2.5    # fence posts (m)
GATE = 2.2         # gate in the fence (m), on a long side near a corner
UNIT = 0.16        # m per model unit for the benches

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
scene = bpy.context.scene
# World matrices first: clearing a parent changes its children's
world = {o.name: o.matrix_world.copy() for o in scene.objects}
for o in scene.objects:
    if o.type == 'MESH':
        o.data.transform(world[o.name])
for o in scene.objects:
    o.parent = None
    o.matrix_world = Matrix.Identity(4)


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def bounds(o):
    co = np.array([v.co[:] for v in o.data.vertices])
    return co.min(0), co.max(0)


def part(select, target, name):
    """Joins the model's objects picked by select(name, min, max) into one,
    decimated to `target` triangles; kept out of the scene (a template)."""
    picked = []
    for o in list(scene.objects):
        if o.type != 'MESH' or not o.data.vertices: continue
        lo, hi = bounds(o)
        if select(o.name, lo, hi): picked.append(o)
    copies = []
    for o in picked:
        c = o.copy(); c.data = o.data.copy(); scene.collection.objects.link(c); copies.append(c)
    bpy.ops.object.select_all(action='DESELECT')
    for c in copies: c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    if len(copies) > 1: bpy.ops.object.join()
    t = bpy.context.view_layer.objects.active
    t.name = name
    if tris(t) > target:
        m = t.modifiers.new('d', 'DECIMATE'); m.ratio = target / tris(t)
        bpy.ops.object.modifier_apply(modifier=m.name)
    print(f'  {name}: {len(picked)} parts, {tris(t)} triangles')
    scene.collection.objects.unlink(t)
    return t


print('parts')
# Goal: net box and posts, mouth facing +x (model x -88..-84)
goal = part(lambda n, lo, hi: (n.startswith('Cube.020') or n.startswith('Cylinder')) and hi[0] < -80, 6000, 'goal')
# Floodlight: the first of the four masts
lamp = part(lambda n, lo, hi: n.startswith('lamp_tall_005_'), 4000, 'lamp')
# Team bench (seats and frame, without the end caps), facing +y
bench = part(lambda n, lo, hi: (n.startswith('Line') or n.startswith('Rectangle094')) and hi[0] < 0, 3000, 'bench')


def normalize(t, mouth_x=None):
    """Template base at the origin: center of its footprint (or of the goal
    mouth), lowest point at z = 0. Returns its size."""
    lo, hi = bounds(t)
    cx = (lo[0] + hi[0]) / 2 if mouth_x is None else mouth_x
    t.data.transform(Matrix.Translation(Vector((-cx, -(lo[1] + hi[1]) / 2, -lo[2]))))
    return hi - lo


goal_size = normalize(goal, mouth_x=None)
glo, ghi = bounds(goal)
goal.data.transform(Matrix.Translation(Vector((-ghi[0], 0, 0))))   # mouth (front) at x = 0, net toward -x
bench_size = normalize(bench)
# Floodlight: mast base at the origin; the head leans toward +y after this
co = np.array([v.co[:] for v in lamp.data.vertices])
low = co[co[:, 2] < co[:, 2].min() + 1.0]
base = low.mean(0)
head = co[co[:, 2] > co[:, 2].max() - 6].mean(0)
lamp.data.transform(Matrix.Translation(Vector((-base[0], -base[1], -co[:, 2].min()))))
lean = math.atan2(head[1] - base[1], head[0] - base[0])
lamp.data.transform(Matrix.Rotation(math.pi / 2 - lean, 4, 'Z'))
lamp_height = co[:, 2].max() - co[:, 2].min()

# --- Materials -------------------------------------------------------------------------


def image_material(name, pixels, w, h, alpha=False, rough=0.9):
    img = bpy.data.images.new(name, w, h, alpha=alpha)
    img.pixels.foreach_set(pixels.astype(np.float32).ravel())
    path = os.path.join(tmp, name + ('.png' if alpha else '.jpg'))
    img.filepath_raw = path
    img.file_format = 'PNG' if alpha else 'JPEG'
    img.save()
    img = bpy.data.images.load(path)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if alpha: nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    bsdf.inputs['Roughness'].default_value = rough
    return m


def color_material(name, rgb, rough=0.8, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


rng = np.random.default_rng(7)


def turf_pixels(L, W, inset):
    """Artificial turf with mowing stripes and the markings, to scale. Image
    rows go along the width (v), columns along the length (u)."""
    ppm = min(20.0, 2048 / L)
    w, h = int(round(L * ppm)), int(round(W * ppm))
    u = (np.arange(w) + 0.5) / ppm - L / 2
    v = (np.arange(h) + 0.5) / ppm - W / 2
    U, V = np.meshgrid(u, v)
    Lf, Wf = L - 2 * inset, W - 2 * inset
    s = min(1.0, Wf / 64, Lf / 100)
    stripes = max(6, int(round(Lf / 5.5)))
    band = np.floor((U + Lf / 2) / (Lf / stripes)).astype(int) % 2
    if GRASS is not None:
        # the user's football field's grass (« test_3d_football_field », its
        # photo texture, assets/textures/pitch/grass_photo.png: ~5 px/m), tiled,
        # with mowing stripes over it
        gh, gw = GRASS.shape[:2]
        gy = ((V + W / 2) * GRASS_PPM).astype(int) % gh
        gx = ((U + L / 2) * GRASS_PPM).astype(int) % gw
        rgb = GRASS[gy, gx] * np.where(band[..., None] == 1, 1.06, 0.94)
        rgb = rgb * (1 + rng.normal(0, 0.04, (h, w, 1)))
    else:
        dark, light = np.array([0.20, 0.42, 0.18]), np.array([0.25, 0.50, 0.21])
        rgb = np.where(band[..., None] == 1, light, dark)
        rgb = rgb * (1 + rng.normal(0, 0.06, (h, w, 1)))
    lw = max(0.12, 1.6 / ppm) / 2
    line = np.zeros((h, w), bool)
    au, av = np.abs(U), np.abs(V)
    hl, hw = Lf / 2, Wf / 2
    # Touch and goal lines, halfway line
    line |= (np.abs(au - hl) < lw) & (av <= hw + lw)
    line |= (np.abs(av - hw) < lw) & (au <= hl + lw)
    line |= (au < lw) & (av <= hw)
    # Center circle and spot
    r = np.hypot(U, V)
    line |= np.abs(r - 9.15 * s) < lw
    line |= r < 0.22
    # Penalty and goal areas, penalty spots and arcs
    pd, pw = 16.5 * s, min(40.32 * s, Wf - 4) / 2
    gd, gw = 5.5 * s, min(18.32 * s, Wf - 8) / 2
    for d, half in ((pd, pw), (gd, gw)):
        inner = hl - d
        line |= (np.abs(au - inner) < lw) & (av <= half + lw)
        line |= (np.abs(av - half) < lw) & (au >= inner - lw) & (au <= hl)
    spot = hl - 11 * s
    rs = np.hypot(au - spot, V)
    line |= rs < 0.2
    line |= (np.abs(rs - 9.15 * s) < lw) & (au < hl - pd)
    # Corner arcs
    rc = np.hypot(au - hl, av - hw)
    line |= (np.abs(rc - 1.0) < lw) & (au <= hl) & (av <= hw)
    rgb[line] = (0.92, 0.93, 0.90)
    rgba = np.concatenate([np.clip(rgb, 0, 1), np.ones((h, w, 1))], axis=2)
    return rgba, w, h


def net_pixels():
    """Welded wire net, 1 m tile: horizontal wires every 12.5 cm, vertical
    every 25 cm, on transparent."""
    n = 256
    a = np.zeros((n, n, 4))
    y = np.arange(n)
    hor = (y % 32) < 2
    ver = (y % 64) < 2
    a[hor, :, :] = (0.80, 0.82, 0.83, 1)
    a[:, ver, :] = (0.80, 0.82, 0.83, 1)
    return a, n, n


net_mat = image_material('pitch_net', *net_pixels(), alpha=True, rough=0.5)
steel = color_material('pitch_steel', (0.72, 0.74, 0.75), rough=0.4, metal=0.8)
concrete = color_material('pitch_curb', (0.60, 0.60, 0.58), rough=0.9)

# --- Building ------------------------------------------------------------------------------
made = []


def mesh_object(name, verts, faces, mat, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    if uvs is not None:
        layer = me.uv_layers.new()
        for poly in me.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices):
                layer.data[li].uv = uvs[vi]
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    made.append(o)
    return o


def box(name, cx, cy, z0, sx, sy, sz, rot, mat, frame):
    """Box centered at (cx, cy) in the pitch frame (u, v), from z0 up."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, (v.co.z + 0.5) * sz + z0))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    o.matrix_world = frame @ Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(rot, 4, 'Z')
    made.append(o)
    return o


def place(template, name, frame, u, v, rot, scale):
    o = bpy.data.objects.new(name, template.data)   # shared mesh until applied
    scene.collection.objects.link(o)
    o.matrix_world = frame @ Matrix.Translation((u, v, TURF_Y)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(scale, 4)
    made.append(o)
    return o


def fence_side(p, frame, a, b, height, gate=None):
    """Posts, rails and net from a to b (pitch frame), optionally leaving a
    gap (start, end along the side, m)."""
    a, b = Vector(a), Vector(b)
    length = (b - a).length
    d = (b - a) / length
    pieces = [(0.0, length)] if gate is None else [(0.0, gate[0]), (gate[1], length)]
    for s0, s1 in pieces:
        if s1 - s0 < 0.3: continue
        n = max(1, round((s1 - s0) / POST_STEP))
        for k in range(n + 1):
            q = a + d * (s0 + (s1 - s0) * k / n)
            box(f"{p['name']}_post", q.x, q.y, 0, 0.08, 0.08, height, 0, steel, frame)
        mid = a + d * (s0 + s1) / 2
        rot = math.atan2(d.y, d.x)
        for z in (0.08, height - 0.06):
            box(f"{p['name']}_rail", mid.x, mid.y, z, s1 - s0, 0.05, 0.06, rot, steel, frame)
        # Net: one quad, the wire texture repeated per meter
        p0, p1 = a + d * s0, a + d * s1
        verts = [(*(frame @ Vector((p0.x, p0.y, 0.1)))[:],), (*(frame @ Vector((p1.x, p1.y, 0.1)))[:],),
                 (*(frame @ Vector((p1.x, p1.y, height)))[:],), (*(frame @ Vector((p0.x, p0.y, height)))[:],)]
        mesh_object(f"{p['name']}_net", verts, [(0, 1, 2, 3)], net_mat,
                    uvs=[(0, 0), (s1 - s0, 0), (s1 - s0, height - 0.1), (0, height - 0.1)])


for p in PITCHES:
    L, W = p['size']
    gx, gz = p['center']
    # Pitch frame: u along the long side, v across; game (x, z) = Blender (x, -y)
    ang = math.radians(p['angle'])
    frame = Matrix.Translation((gx, -gz, 0)) @ Matrix.Rotation(-ang, 4, 'Z')
    inset = 2.5 if L > 80 else 1.5
    print('pitch', p['name'], L, W)
    # Turf
    rgba, w, h = turf_pixels(L, W, inset)
    turf = image_material(f"turf_{p['name']}", rgba, w, h)
    corners = [(-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2)]
    mesh_object(f"{p['name']}_turf", [tuple(frame @ Vector((x, y, TURF_Y))) for x, y in corners], [(0, 1, 2, 3)], turf,
                uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # Curb around it
    for sx, sy, cx, cy in ((L + 2 * CURB, CURB, 0, W / 2 + CURB / 2), (L + 2 * CURB, CURB, 0, -W / 2 - CURB / 2),
                           (CURB, W, L / 2 + CURB / 2, 0), (CURB, W, -L / 2 - CURB / 2, 0)):
        box(f"{p['name']}_curb", cx, cy, 0, sx, sy, 0.22, 0, concrete, frame)
    # Fence on the curb: higher behind the goals, gate near a corner of a long side
    hl, hh = p['fence']
    e = 0.5
    fence_side(p, frame, (-L / 2 - e, -W / 2 - e), (L / 2 + e, -W / 2 - e), hl, gate=(L - 6 - GATE, L - 6))
    fence_side(p, frame, (-L / 2 - e, W / 2 + e), (L / 2 + e, W / 2 + e), hl)
    fence_side(p, frame, (L / 2 + e, -W / 2 - e), (L / 2 + e, W / 2 + e), hh)
    fence_side(p, frame, (-L / 2 - e, -W / 2 - e), (-L / 2 - e, W / 2 + e), hh)
    # Goals on the goal lines, facing the center
    gs = p['goal'] / goal_size[1]
    for sign in (1, -1):
        u = sign * (L / 2 - inset)
        place(goal, f"{p['name']}_goal", frame, u, 0, 0 if sign < 0 else math.pi, gs)
    # Floodlights outside the long sides, heads toward the pitch
    ls = p['lamp_h'] / lamp_height
    n = p['lamps']
    for side in (1, -1):
        for k in range(n):
            u = -L / 2 + 4 + (L - 8) * (k / (n - 1) if n > 1 else 0.5)
            place(lamp, f"{p['name']}_lamp", frame, u, side * (W / 2 + CURB + 0.6), math.pi if side > 0 else 0, ls)
    # Team benches on a long side, by the halfway line, inside the fence
    for u in (-5.0, 5.0):
        place(bench, f"{p['name']}_bench", frame, u, -W / 2 + 1.2, 0, UNIT)

# Remove the source model, keep what was made; one object per material
for o in list(scene.objects):
    if o not in made: bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
for o in made: o.select_set(True)
bpy.context.view_layer.objects.active = made[0]
bpy.ops.object.make_single_user(object=True, obdata=True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
by_mat = {}
for o in made:
    by_mat.setdefault(o.data.materials[0].name if o.data.materials else '', []).append(o)
for name, objs in by_mat.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    bpy.context.view_layer.objects.active.name = 'pitch_' + name
total = sum(tris(o) for o in scene.objects if o.type == 'MESH')
print('triangles', total)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True)

# The net is cut out (alpha test) and seen from both sides
data = bytearray(open(out, 'rb').read())
n, = struct.unpack('<I', data[12:16])
j = json.loads(data[20:20 + n])
for m in j['materials']:
    if m['name'] == 'pitch_net':
        m['alphaMode'] = 'MASK'; m['alphaCutoff'] = 0.5; m['doubleSided'] = True
text = json.dumps(j, separators=(',', ':')).encode()
text += b' ' * ((4 - len(text) % 4) % 4)
rest = data[20 + n:]
glb = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(text) + len(rest)) + struct.pack('<II', len(text), 0x4E4F534A) + text + rest
open(out, 'wb').write(glb)
print('written', out, len(glb) // 1024, 'KB')
