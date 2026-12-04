"""Writes a light stand-in for colliding next to heavy scanned models:
<name>.collision.glb, about TARGET triangles, no materials, same
coordinates. The game collides with it instead of the model (city.js,
loadLandmark): millions of scanned triangles in the world collider exhaust
the memory while the city loads. Skipped when <name>.collision.md5 matches
the model (the Godot sync copies the models again each time).

    blender -b --python tools/make_collisions.py -- <model.glb> ...
"""
import bpy, bmesh, sys, os, hashlib

TARGET = 20000

for src in sys.argv[sys.argv.index('--') + 1:]:
    base = os.path.splitext(src)[0]
    md5 = hashlib.md5(open(src, 'rb').read()).hexdigest()
    if os.path.exists(base + '.collision.glb') and os.path.exists(base + '.collision.md5') \
            and open(base + '.collision.md5').read().strip() == md5:
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in meshes:
        if o.data.users > 1:            # instanced parts: modifiers refuse shared meshes
            o.data = o.data.copy()
    count = lambda: sum(len(o.data.polygons) for o in meshes)
    total = count()

    def decimate():
        now = count()
        for o in meshes:
            m = o.modifiers.new('decimate', 'DECIMATE')
            m.ratio = TARGET / now
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=m.name)

    for o in meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)      # the import splits at UV seams
        bm.to_mesh(o.data)
        bm.free()
        o.data.materials.clear()
    if total > TARGET:
        decimate()
    # some scans stop well above the target (folded, overlapping surfaces):
    # rebuilt from voxels (1/200 of the model) then reduced again
    if count() > 1.5 * TARGET:
        for o in meshes:
            r = o.modifiers.new('remesh', 'REMESH')
            r.mode = 'VOXEL'
            r.voxel_size = max(o.dimensions) / 200
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=r.name)
        decimate()
    bpy.ops.export_scene.gltf(filepath=base + '.collision.glb', export_format='GLB', export_materials='NONE',
                              export_normals=False, export_texcoords=False, export_yup=True)
    open(base + '.collision.md5', 'w').write(md5)
    print('collision', os.path.basename(base), total, '->', sum(len(o.data.polygons) for o in meshes))
