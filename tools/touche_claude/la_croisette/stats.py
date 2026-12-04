"""Bounds (repère glTF : +Y haut) et triangles d'un ou plusieurs GLB.
blender -b -t 4 --python stats.py -- a.glb [b.glb ...]"""
import sys, bpy
from mathutils import Vector
for glb in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
    dg = bpy.context.evaluated_depsgraph_get(); pts = []; tris = 0
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); tris += len(me.loop_triangles)
        pts += [o.matrix_world @ v.co for v in me.vertices]
    lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
    print('STATS', glb.split('/')[-1], 'tris', tris, 'blender_min', [round(x, 2) for x in lo], 'blender_max', [round(x, 2) for x in hi])
