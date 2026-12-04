# Rendu Eevee d'un GLB : blender -b -t 4 --python render.py -- in.glb out.png dx dy dz [res]
import bpy,sys,math
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]
glb,out=a[0],a[1];d=Vector((float(a[2]),float(a[3]),float(a[4])));res=int(a[5]) if len(a)>5 else 900
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE'
sc.render.resolution_x=res;sc.render.resolution_y=int(res*0.62)
sc.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.92,0.93,0.95,1);w.node_tree.nodes['Background'].inputs[1].default_value=0.9
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN'));sc.collection.objects.link(sun)
sun.data.energy=3.2;sun.rotation_euler=(math.radians(50),0,math.radians(-70))
tgt=Vector((float(a[6]) if len(a)>6 else 0,float(a[7]) if len(a)>7 else 0,7));d.normalize();dist=float(a[8]) if len(a)>8 else 175
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(cam);sc.camera=cam
cam.data.lens=float(a[9]) if len(a)>9 else 50;cam.location=tgt+d*dist
cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=out
bpy.ops.render.render(write_still=True)
