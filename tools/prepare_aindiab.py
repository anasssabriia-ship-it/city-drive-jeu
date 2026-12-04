"""The user's Ain Diab villa model (~/Téléchargements/villa_aindiab.glb,
1.8 M triangles) split in two for the villa quarter:
  - its tall Washingtonia palm (the « LA » palm: a long thin trunk, a small
    head), alone, on the ground at its trunk's foot, as a plant of
    src/vegetation.js (root nodes lod0 near, lod1 far), collapse-decimated;
  - the villa without it, collapse-decimated, textures at most 2048 px.

    blender -b --python tools/prepare_aindiab.py -- <villa_aindiab.glb> <palm out.glb> <villa out.glb> [palm lod0] [palm lod1] [villa tris]
"""
import bpy, bmesh, sys, os
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:]
src, palm_out, villa_out = args[:3]
P0 = int(args[3]) if len(args) > 3 else 6000
P1 = int(args[4]) if len(args) > 4 else 1200
VT = int(args[5]) if len(args) > 5 else 120000
# the palm's column in the model (model units): its pieces lie wholly inside
PALM = dict(x=(0.22, 0.38), y=(0.26, 0.46), top=-0.12)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
o = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = Matrix.Identity(4)
for x in [x for x in bpy.context.scene.objects if x.type != 'MESH']: bpy.data.objects.remove(x)
for img in bpy.data.images:
    if img.size[0] > 2048: img.scale(2048, 2048 * img.size[1] // img.size[0])

bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
seen, palm = set(), set()
for f in bm.faces:
    if f in seen: continue
    p, st = [], [f]; seen.add(f)
    while st:
        g = st.pop(); p.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h not in seen: seen.add(h); st.append(h)
    vs = {v for g in p for v in g.verts}
    xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]
    if PALM['x'][0] < min(xs) and max(xs) < PALM['x'][1] and PALM['y'][0] < min(ys) and max(ys) < PALM['y'][1] and max(zs) > PALM['top']:
        palm.update(p)
index = {f: i for i, f in enumerate(bm.faces)}
palm_ids = {index[f] for f in palm}
bm.free()
print('AINDIAB palm faces', len(palm_ids), flush=True)


def part(name, keep_palm):
    ob = o.copy(); ob.data = o.data.copy(); ob.name = name
    bpy.context.scene.collection.objects.link(ob)
    b = bmesh.new(); b.from_mesh(ob.data); b.faces.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[f for i, f in enumerate(b.faces) if (i in palm_ids) != keep_palm], context='FACES')
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)      # (UV seams split by the glTF import: welded before decimating)
    b.to_mesh(ob.data); b.free()
    return ob


def decimated(ob, tris, name):
    c = ob.copy(); c.data = ob.data.copy(); c.name = name
    bpy.context.scene.collection.objects.link(c)
    d = c.modifiers.new('d', 'DECIMATE'); d.ratio = min(1.0, tris / max(1, len(c.data.polygons)))
    bpy.context.view_layer.objects.active = c
    bpy.ops.object.modifier_apply(modifier=d.name)
    return c


def export(objs, path):
    for x in bpy.context.scene.objects: x.select_set(x in objs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
    print('AINDIAB written', path, [len(x.data.polygons) for x in objs if x.type == 'MESH'], os.path.getsize(path) // 1000, 'kB', flush=True)


# the palm: its trunk's foot at the origin
p = part('palm', True)
foot = min(p.data.vertices, key=lambda v: v.co.z).co.copy()
low = [v.co for v in p.data.vertices if v.co.z < foot.z + 0.01]
ax = Vector((sum(c.x for c in low) / len(low), sum(c.y for c in low) / len(low), foot.z))
p.data.transform(Matrix.Translation(-ax))
made = []
for level, tris in (('lod0', P0), ('lod1', P1)):
    root = bpy.data.objects.new(level, None); bpy.context.scene.collection.objects.link(root)
    d = decimated(p, tris, f'{level}_palm'); d.parent = root
    made += [root, d]
foot = bpy.data.objects.new('foot', None); bpy.context.scene.collection.objects.link(foot); made.append(foot)   # the trunk's foot (src/vegetation.js)
export(made, palm_out)
for x in made: bpy.data.objects.remove(x)
bpy.data.objects.remove(p)
# the villa
v = part('villa_aindiab', False)
d = decimated(v, VT, 'villa_aindiab_light')
bpy.data.objects.remove(v)
export([d], villa_out)
