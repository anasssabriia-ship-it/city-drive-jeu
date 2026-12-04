"""The villa quarter's models, for src/detailedBuildings.js (instanced, four
levels of detail by distance): one glb per villa, its parts as root nodes
sharing its texture:
  <name>_full, <name>_L, <name>_R (the plot cut in two at the court between
  its houses; only _full for a villa without one) and the same mirrored
  (<...>M), each with children lod0..lod3 (collapse-decimated).
In meters, on the ground (y = 0), the front (street side, the garden wall's
face) at z = 0, the plot toward -z, centered across (x).

    blender -b --python tools/build_villa_models.py -- <out dir> <name>=<glb>:<unit m>:<front>:<cut|-> [...]

<front>: the garden wall's front in the model (Blender y; 'min' = the lowest
y), <cut>: Blender x of the cut between the houses ('-': none). Writes
<out dir>/<name>.glb and <out dir>/models.json (each part's size and
collision box, for tools/build_villa_zone.py).
"""
import bpy, bmesh, sys, os, json
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:]
out, specs = args[0], args[1:]
os.makedirs(out, exist_ok=True)
LOD = [0.33, 0.12, 0.04, 0.012]      # share of the light model's triangles kept at each level
TEX = 1024                          # px: the villas are seen behind walls and trees

models = {}
if os.path.exists(os.path.join(out, 'models.json')):
    models = json.load(open(os.path.join(out, 'models.json')))
for spec in specs:
    name, rest = spec.split('=', 1)
    path, unit, front, cut = rest.rsplit(':', 3)
    unit = float(unit)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    src = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
    mw = src.matrix_world.copy(); src.parent = None; src.data.transform(mw); src.matrix_world = Matrix.Identity(4)
    for x in [x for x in bpy.context.scene.objects if x.type != 'MESH']: bpy.data.objects.remove(x)
    for img in bpy.data.images:
        if img.size[0] > TEX: img.scale(TEX, TEX * img.size[1] // img.size[0])
    vs = src.data.vertices
    ground = min(v.co.z for v in vs)
    fy = min(v.co.y for v in vs) if front == 'min' else float(front)
    parts = {'full': None}
    if cut != '-':
        parts['L'] = lambda c, k=float(cut): c.x < k
        parts['R'] = lambda c, k=float(cut): c.x >= k
    coll = bpy.context.scene.collection
    made = []
    for part, keep in parts.items():
        me = src.data.copy()
        bm = bmesh.new(); bm.from_mesh(me)
        if keep: bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context='FACES')
        # welded first: the glTF import split the vertices along every UV seam,
        # which the decimation then pulls apart (slits through the hedges)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        xs = [v.co.x for v in bm.verts]
        xc = (min(xs) + max(xs)) / 2
        # meters, the front at y = 0 (Blender; glTF z = 0), the ground at 0, centered across
        bmesh.ops.transform(bm, matrix=Matrix.Scale(unit, 4) @ Matrix.Translation((-xc, -fy, -ground)), verts=bm.verts)
        bm.to_mesh(me); bm.free()
        co = [v.co for v in me.vertices]
        size = [max(c.x for c in co) - min(c.x for c in co), max(c.z for c in co), max(c.y for c in co)]
        for mirror in (False, True):
            root = bpy.data.objects.new(f'{name}_{part}{"M" if mirror else ""}', None); coll.objects.link(root)
            made.append(root)
            base = me.copy()
            if mirror:
                bm = bmesh.new(); bm.from_mesh(base)
                bmesh.ops.transform(bm, matrix=Matrix.Scale(-1, 4, (1, 0, 0)), verts=bm.verts)
                bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
                bm.to_mesh(base); bm.free()
            for k, share in enumerate(LOD):
                ob = bpy.data.objects.new(f'lod{k}', base.copy()); coll.objects.link(ob)
                d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = share
                bpy.context.view_layer.objects.active = ob
                bpy.ops.object.modifier_apply(modifier=d.name)
                ob.parent = root
                made.append(ob)
            # collision: the plot behind its garden wall (not the hedge leaning over the sidewalk)
            models[root.name] = {'file': f'{name}.glb', 'root': root.name, 'frontYaw': 0.0,
                                 'size': [round(s, 2) for s in size],
                                 'colliders': [[0.0, size[1] / 2, -size[2] / 2, round(size[0] * 0.97, 2), round(size[1], 2), round(size[2] * 0.97, 2)]]}
        bpy.data.meshes.remove(me)
    for x in coll.objects: x.select_set(x in made)
    p = os.path.join(out, f'{name}.glb')
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=86)
    print('MODELS', name, [(k, v['size']) for k, v in models.items() if k.startswith(name + '_') and not k.endswith('M')],
          'lod0 tris', sum(len(x.data.polygons) for x in made if x.type == 'MESH' and x.name.startswith('lod0')), os.path.getsize(p) // 1000, 'kB', flush=True)
json.dump(models, open(os.path.join(out, 'models.json'), 'w'), indent=1)
