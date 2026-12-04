"""The two street basketball courts of El Hank (Basket Atlantic Hank, north of
the pretreatment station, by the road to the padel club; the blue area of
tools/reality/sources/elhank_station_map.png), after the « Street
Basketball Court » model by Arsen Ismailov (Sketchfab, CC BY 4.0,
~/Téléchargements/street_basketball_court.glb): two of it side by side,
their chain-link fences worn and torn as they are (holes, panels hanging
loose, a bent post or two), lightened (posts, hoops and nets simplified;
fence alpha as a cut-out).

    blender -b --python tools/build_elhank_courts.py -- <court.glb> assets/elhank_courts.glb

Writes <out>.glb (meters, origin on the ground at game (ORIGIN_X, ORIGIN_Z),
Blender x = game x, Blender y = -game z) and <out>.json (the buildings it
replaces, the roads closed).
"""
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, Matrix

src, out = sys.argv[sys.argv.index('--') + 1:][:2]
# Where: by the road north of the station, in a row from the road toward the
# sea: the full court, then a small one (half a court, one hoop) at its end,
# a wide walk left between them and the sea. ORIGIN: the full court's middle
ORIGIN_X, ORIGIN_Z = -1618.41, -415.76   # against the station's north fence, the Atlantique Club just north (tools/plan_atlantique.py)
ROAD = Vector((-0.455, 0.89, 0)).normalized()     # along the road, northward (Blender: y = -z)
ACROSS = Vector((ROAD.y, -ROAD.x, 0))             # toward the sea
GAP = 1.2                                          # m between the two courts' fences
CELL = 0.5                                         # m: fence cells along the panel (holes are made of them)
CELL_H = 0.4                                       # m: and up it
RNG = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
# everything in world space, alone
for o in list(bpy.context.scene.objects):
    if o.type == 'MESH':
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
for o in [o for o in bpy.context.scene.objects if o.type != 'MESH']:
    bpy.data.objects.remove(o)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in meshes:
    o.data.transform(o.matrix_world)
    o.matrix_world = Matrix.Identity(4)

# --- Lighten ---------------------------------------------------------------------------------
RATIO = {'Light_iron': 0.07, 'M_Hoop': 0.2, 'rope.002': 0.1, 'rope.003': 0.15}
for o in meshes:
    m = o.data.materials[0].name
    if m in RATIO:
        d = o.modifiers.new('d', 'DECIMATE'); d.ratio = RATIO[m]
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=d.name)

# --- Wear the chain-link: holes, flaps hanging loose ----------------------------------------
def tear(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    # cut into cells CELL wide and CELL_H tall (planes along the panel and up it)
    pts = [v.co.copy() for v in bm.verts]
    lo_z, hi_z = min(p.z for p in pts), max(p.z for p in pts)
    for axis, n in ((Vector((1, 0, 0)), 'x'), (Vector((0, 1, 0)), 'y')):
        vals = [getattr(p, n) for p in pts]
        a, b = min(vals), max(vals)
        k = int((b - a) / CELL)
        for i in range(1, k):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=axis * (a + (b - a) * i / k), plane_no=axis)
    k = max(1, int((hi_z - lo_z) / CELL_H))
    for i in range(1, k):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, 0, lo_z + (hi_z - lo_z) * i / k)), plane_no=Vector((0, 0, 1)))
    bm.faces.ensure_lookup_table()
    faces = list(bm.faces)
    cells = {f: f.calc_center_median() for f in faces}
    dead, flap = set(), set()
    xs = [c for c in cells.values()]
    lo = min(c.z for c in xs); hi = max(c.z for c in xs)
    span = max((max(c.x for c in xs) - min(c.x for c in xs)), (max(c.y for c in xs) - min(c.y for c in xs)))
    n_holes = max(2, int(span / 3))
    for _ in range(n_holes):
        c0 = RNG.choice(faces)
        if c0 in dead: continue
        p = cells[c0]
        rx, rz = RNG.uniform(0.4, 1.6), RNG.uniform(0.3, 1.1)
        if RNG.random() < 0.45: p = Vector((p.x, p.y, lo + RNG.uniform(0, 0.4)))     # torn at the foot
        for f, c in cells.items():
            h = math.hypot(c.x - p.x, c.y - p.y)
            k = (h / rx) ** 2 + ((c.z - p.z) / rz) ** 2 + RNG.uniform(-0.35, 0.35)       # ragged edge
            if k < 1: dead.add(f)
            elif k < 1.6 and c.z < p.z and RNG.random() < 0.5: flap.add(f)
    # flaps: the cells under a hole hang outward, curling
    for f in flap - dead:
        for v in f.verts:
            if v.is_valid:
                v.co += Vector((0, 0, -0.05))
    bmesh.ops.delete(bm, geom=list(dead), context='FACES')
    # ragged tears: the holes' edges pulled about in the panel's plane, and
    # the mesh at their lower edge curling outward a little
    bm.verts.ensure_lookup_table()
    ax = [v.co.x for v in bm.verts]; ay = [v.co.y for v in bm.verts]
    outer = {v for v in bm.verts if abs(v.co.z - lo_z) < 0.02 or abs(v.co.z - hi_z) < 0.02
             or min(abs(v.co.x - min(ax)), abs(v.co.x - max(ax))) < 0.02 and max(ax) - min(ax) > 0.1
             or min(abs(v.co.y - min(ay)), abs(v.co.y - max(ay))) < 0.02 and max(ay) - min(ay) > 0.1}
    for v in [v for v in bm.verts if v.is_boundary and v not in outer]:
        e = v.link_edges[0]
        t = (e.other_vert(v).co - v.co); t.z = 0
        if t.length > 1e-6: t.normalize()
        n = Vector((-t.y, t.x, 0))
        v.co += t * RNG.uniform(-0.12, 0.12) + Vector((0, 0, RNG.uniform(-0.1, 0.1))) + n * RNG.uniform(-0.05, 0.1)
    # a sag here and there: the mesh bulges between its posts
    for v in bm.verts:
        s = math.sin(v.co.x * 0.9 + v.co.y * 0.7) * math.sin((v.co.z - lo) / max(0.1, hi - lo) * math.pi)
        v.co.z -= 0.04 * max(0.0, s)
    bm.to_mesh(o.data); bm.free()
    return len(dead)


# the chain-link's pattern is on its second UV map (the first is all zeros,
# which the model's color texture uses: opaque in the game): keep only it
for o in meshes:
    uvs = o.data.uv_layers
    if o.data.materials[0].name == 'M_Fence' and len(uvs) > 1:
        uvs.remove(uvs[0])

torn = 0
for o in meshes:
    if o.data.materials[0].name == 'M_Fence': torn += tear(o)

# chain-link and nets as cut-outs (alpha 0/1): no sorting, no "glass sheet"
for m in bpy.data.materials:
    if m.name not in ('M_Fence', 'rope.002', 'rope.003', 'BCourt_Markngs'): continue
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    if b.inputs['Alpha'].links:
        src_s = b.inputs['Alpha'].links[0].from_socket
        r = nt.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
        nt.links.new(src_s, r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Alpha'])
    m.use_backface_culling = False

# --- Two courts side by side, placed ------------------------------------------------------------
xs = [v.co.x for o in meshes for v in o.data.vertices]; ys = [v.co.y for o in meshes for v in o.data.vertices]
w = max(xs) - min(xs)                                 # the court's width (its long axis is y)
cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
L = max(ys) - min(ys)                                 # the court's length
sets = [meshes, []]
for o in meshes:                                      # the small court: copies with their own data
    c = o.copy(); c.data = o.data.copy()
    bpy.context.scene.collection.objects.link(c)
    sets[1].append(c)
# the small court: the half on its gate's side, its back fence moved to the cut
front_y = sum(v.co.y for o in meshes if o.name.startswith('Fence_Front_') for v in o.data.vertices) / max(1, sum(len(o.data.vertices) for o in meshes if o.name.startswith('Fence_Front_')))
keep = 1 if front_y > cy else -1
for o in sets[1]:
    bm = bmesh.new(); bm.from_mesh(o.data)
    if o.name.startswith('Fence_Back'):
        far = max(ys) if keep < 0 else min(ys)
        bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((0, cy - far, 0)))
    else:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, cy, 0)),
                               plane_no=Vector((0, -keep, 0)), clear_outer=True)
    bm.to_mesh(o.data); bm.free()
small_c = cy + keep * L / 4                           # the small court's middle (model frame)
R = Matrix(((ROAD.x, ACROSS.x, 0, 0), (ROAD.y, ACROSS.y, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))   # court x along the road, y across it
flip = Matrix.Diagonal((1, keep, 1, 1))               # the small court's cut end (its moved back fence) against the full one, its gate toward the sea
for objs, centre, along, F in ((sets[0], cy, 0.0, Matrix.Identity(4)), (sets[1], small_c, L / 2 + GAP + L / 4, flip)):
    T = Matrix.Translation(ACROSS * along) @ R @ F @ Matrix.Translation((-cx, -centre, 0))
    for o in objs: o.data.transform(T)

coll = bpy.context.scene.collection
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
base = os.path.splitext(out)[0]
foot = []
for along, half in ((0.0, L / 2), (L / 2 + GAP + L / 4, L / 4)):
    c = ACROSS * along
    hx, hy = w / 2 + 0.5, half + 0.5
    pts = [c + ROAD * a_ + ACROSS * b_ for a_, b_ in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
    foot.append([[round(p.x + ORIGIN_X, 2), round(-p.y + ORIGIN_Z, 2)] for p in pts])
json.dump({'_doc': 'tools/build_elhank_courts.py: what the courts replace', 'replace': foot}, open(base + '.json', 'w'), indent=1)
# the chain-link's cut-out threshold lowered (its fine wires vanished at a
# distance, their mipmapped alpha under 0.5): rewrite the glb's JSON
import struct
data = open(out, 'rb').read()
n = struct.unpack('<I', data[12:16])[0]
gj = json.loads(data[20:20 + n])
for m in gj['materials']:
    if m.get('name') == 'M_Fence': m['alphaCutoff'] = 0.12
js = json.dumps(gj, separators=(',', ':')).encode()
js += b' ' * (-len(js) % 4)
rest = data[20 + n:]
total = 12 + 8 + len(js) + len(rest)
open(out, 'wb').write(data[:8] + struct.pack('<I', total) + struct.pack('<I', len(js)) + b'JSON' + js + rest)
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces, 'holes cells', torn, 'court width', round(w, 2))
