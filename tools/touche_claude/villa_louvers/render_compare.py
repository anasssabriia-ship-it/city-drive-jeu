"""Re-import a GLB and render it with a fixed camera (shared by Avant/Après).
usage: blender -b -t 4 --python render_compare.py -- in.glb out_prefix"""
import sys,json,math
import bpy
from mathutils import Vector
glb,prefix=sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=glb);bpy.context.view_layer.update()
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
pts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
lo=[min(p[i] for p in pts) for i in range(3)];hi=[max(p[i] for p in pts) for i in range(3)]
dg=bpy.context.evaluated_depsgraph_get();tris=sum(sum(len(p.vertices)-2 for p in o.evaluated_get(dg).data.polygons) for o in meshes)
json.dump(dict(bounds_min=lo,bounds_max=hi,triangles=tris,objects=len(meshes)),open(prefix+'_stats.json','w'),indent=1)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=40;s.cycles.use_denoising=True;s.cycles.device='CPU'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('w');s.world.use_nodes=True;bg=s.world.node_tree.nodes['Background'];bg.inputs['Color'].default_value=(.62,.68,.78,1);bg.inputs['Strength'].default_value=.6
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=4.2;sun.data.angle=.05;sun.rotation_euler=(math.radians(50),0,math.radians(-35))
# fixed camera, Blender coords (glTF importer gives Z up). Same for every GLB.
C=Vector((8,4.5,4.8))
views={'ref':((-.55,-1.0,.17),30,(1600,1000)),'tq':((1.0,-1.0,.55),35,(1400,1000))}
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam
for name,(d,dist,res) in views.items():
    cam.location=C+Vector(d).normalized()*dist;cam.rotation_euler=(C-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=40
    s.render.resolution_x,s.render.resolution_y=res;s.render.filepath=prefix+'_'+name+'.png';bpy.ops.render.render(write_still=True)
