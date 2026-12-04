"""Adds a third, very light level of detail to a plant of src/vegetation.js:
the meshes under its root node lod1, collapse-decimated together to <tris>
triangles, under a new root node lod2 (drawn far away, see tiles.js).
The rest of the file (lod0, lod1, foot) is kept as it is.

    blender -b --python tools/add_plant_lod2.py -- <plant.glb> <out.glb> <tris>
"""
import bpy, sys, os

args = sys.argv[sys.argv.index('--') + 1:]
src, out, tris = args[0], args[1], int(args[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
coll = bpy.context.scene.collection
lod1 = bpy.data.objects['lod1']
assert 'lod2' not in bpy.data.objects, 'already has a lod2'
parts = [o for o in lod1.children if o.type == 'MESH']
total = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
root = bpy.data.objects.new('lod2', None); coll.objects.link(root)
root.matrix_world = lod1.matrix_world.copy()
for o in parts:
    ob = o.copy(); ob.data = o.data.copy(); ob.name = o.name.replace('lod1', 'lod2'); coll.objects.link(ob)
    ob.parent = root; ob.matrix_parent_inverse = o.matrix_parent_inverse.copy(); ob.matrix_basis = o.matrix_basis.copy()
    d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = min(1.0, tris / max(1, total))
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=d.name)
for x in coll.all_objects: x.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')   # (images kept in their own format: leaves' alpha)
print('LOD2 written', out, [(o.name, len(o.data.polygons)) for o in root.children], os.path.getsize(out) // 1000, 'kB', flush=True)
