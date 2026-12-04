"""Bounds/triangles d'un GLB (Blender, Z haut).  blender -b -t 4 --python stats.py -- a.glb [b.glb ...]"""
import bpy,sys,os
from mathutils import Vector
for f in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=f)
    lo=Vector((1e9,)*3);hi=-lo;tri=0
    for o in bpy.context.scene.objects:
        if o.type!='MESH':continue
        for v in o.data.vertices:
            w=o.matrix_world@v.co;lo=Vector(map(min,lo,w));hi=Vector(map(max,hi,w))
        tri+=sum(len(p.vertices)-2 for p in o.data.polygons)
    print('STATS',os.path.basename(f),os.path.getsize(f),tri,'min',[round(v,2) for v in lo],'max',[round(v,2) for v in hi],len(bpy.data.images))
