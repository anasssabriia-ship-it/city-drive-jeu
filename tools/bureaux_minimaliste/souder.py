import sys, math, bpy, bmesh
a = sys.argv[sys.argv.index('--') + 1:]   # entree sortie [angle]
ang = float(a[2]) if len(a) > 2 else 30
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(o.data); bm.free()
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except Exception: pass
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(ang))
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_image_format='AUTO')
