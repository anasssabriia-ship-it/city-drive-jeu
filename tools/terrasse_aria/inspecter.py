import bpy, sys, mathutils
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\godot\angle_cafe_light.glb')
for o in bpy.data.objects:
    print('OBJ', o.name, o.type, o.parent.name if o.parent else None, tuple(round(v,3) for v in o.location), tuple(round(v,3) for v in o.rotation_euler), tuple(round(v,3) for v in o.scale))
    if o.type=='MESH':
        me=o.data
        bb=[o.matrix_world@mathutils.Vector(c) for c in o.bound_box]
        print('  verts',len(me.vertices),'polys',len(me.polygons),'mats',[m.name if m else None for m in me.materials])
        print('  bb', [round(min(v[i] for v in bb),3) for i in range(3)], [round(max(v[i] for v in bb),3) for i in range(3)])
        from collections import Counter
        c=Counter(p.material_index for p in me.polygons); print('  per mat', dict(c))
for im in bpy.data.images: print('IMG', im.name, im.size[:])
