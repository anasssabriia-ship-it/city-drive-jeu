"""Prepares detailed building models for instancing in the city.

Usage (Blender 3.x or newer, headless):
  blender -b --python tools/prepare_buildings.py -- <out_dir> <model.glb>... [--lods=60000,20000,6000,700] [--drop-small=1.5]

For each model: all parts are joined and baked, put with the base centered
at the origin, and exported as <out_dir>/<name>.glb with four meshes sharing
one material: "lod0" (close up) to "lod3" (far away), see LODS. The textures keep the
model's details: base color at up to 4096 px, the other maps at 2048 px.
--drop-small=d: from lod1 on, loose parts smaller than d (bounding box
diagonal, model units) are removed before decimating (air conditioners,
pipes, antennas: what keeps decimation from going down).
Writes <out_dir>/buildings.json with each model's size (meters of the
source, x/z footprint and y height in glTF axes).
"""
import bpy, bmesh, sys, os, json, math, tempfile
import numpy as np
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:]
# --lods=a,b,c,d: triangle budgets (models that don't decimate well can keep
# everything close up, then get impostors with tools/impostor_lods.py)
opts = [a for a in args if a.startswith('--lods=')]
small = [float(a.split('=')[1]) for a in args if a.startswith('--drop-small=')]
DROP_SMALL = small[0] if small else 0.0
args = [a for a in args if not a.startswith('--')]
out_dir, sources = args[0], args[1:]
os.makedirs(out_dir, exist_ok=True)
LODS = [60000, 20000, 6000, 700]  # triangles of lod0 (close up) ... lod3 (far)
if opts:
    LODS = [int(v) for v in opts[0].split('=')[1].split(',')]
BASE_TEXTURE = 4096
OTHER_TEXTURE = 2048
tmp = tempfile.mkdtemp()


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def decimate(o, target):
    if tris(o) <= target: return
    m = o.modifiers.new('decimate', 'DECIMATE')
    m.ratio = target / tris(o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=m.name)


def drop_small_parts(o, size):
    """Deletes the loose parts whose bounding box diagonal is under size."""
    me = o.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    parent = np.arange(len(co))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for p in me.polygons:
        vs = p.vertices
        r = find(vs[0])
        for v in vs[1:]:
            parent[find(v)] = r
    roots = np.array([find(i) for i in range(len(co))])
    lo = {}; hi = {}
    for r in np.unique(roots):
        sel = co[roots == r]
        lo[r], hi[r] = sel.min(0), sel.max(0)
    tiny = {r for r in lo if np.linalg.norm(hi[r] - lo[r]) < size}
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    gone = [f for f in bm.faces if roots[f.verts[0].index] in tiny]
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    bm.to_mesh(me); bm.free()
    print(f'  dropped {len(tiny)} small parts ({len(gone)} faces)')


def shrink_images(material):
    """Resizes textures (saved to files and reloaded: Blender 3.0's exporter
    fails on images resized in memory)."""
    for n in material.node_tree.nodes:
        if n.type != 'TEX_IMAGE' or not n.image: continue
        im = n.image
        is_base = any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links)
        limit = BASE_TEXTURE if is_base else OTHER_TEXTURE
        w, h = im.size
        path = os.path.join(tmp, f'{material.name}_{n.name}.jpg'.replace('/', '_'))
        if max(w, h) > limit:
            im.scale(int(w * limit / max(w, h)), int(h * limit / max(w, h)))
        im.filepath_raw = path
        im.file_format = 'JPEG'
        im.save()
        n.image = bpy.data.images.load(path)
        if not is_base:
            try: n.image.colorspace_settings.name = 'Non-Color'
            except TypeError: n.image.colorspace_settings.name = 'Linear'  # (fallback color management)
        print('  texture', 'base' if is_base else 'map', (w, h), '->', tuple(n.image.size))


manifest = {}
for src in sources:
    name = os.path.splitext(os.path.basename(src))[0].replace('__stylized_tier_i', '').replace('__tier_i', '').replace(' ', '')
    print('model', name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    for o in meshes:
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.remove_doubles(threshold=1e-6)
    bpy.ops.object.mode_set(mode='OBJECT')
    print('  triangles', tris(o))

    # Base centered at the origin (Blender z up)
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    lo, hi = co.min(0), co.max(0)
    o.data.transform(Matrix.Translation(Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))))
    size = hi - lo

    for m in o.data.materials: shrink_images(m)
    lods = [o]
    for _ in LODS[1:]:
        c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
        lods.append(c)
    if DROP_SMALL:
        drop_small_parts(lods[1], DROP_SMALL)
        for k in range(2, len(lods)):
            lods[k].data = lods[1].data.copy()
    for i, (lod, target) in enumerate(zip(lods, LODS)):
        decimate(lod, target)
        lod.name = f'lod{i}'
    print('  ' + ', '.join(f'lod{i} {tris(l)}' for i, l in enumerate(lods)))

    out = os.path.join(out_dir, name + '.glb')
    bpy.ops.object.select_all(action='DESELECT')
    for lod in lods: lod.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True,
                              export_image_format='JPEG', export_yup=True)
    # glTF axes: x = Blender x, y = Blender z (height), z = -Blender y
    manifest[name] = {'file': name + '.glb', 'size': [round(float(size[0]), 4), round(float(size[2]), 4), round(float(size[1]), 4)]}
    print('  exported', os.path.getsize(out) // 1048576, 'MB')

json.dump(manifest, open(os.path.join(out_dir, 'buildings.json'), 'w'), indent=1)
print('done', len(manifest))
