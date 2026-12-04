import bpy,math
from pathlib import Path
from mathutils import Vector
out=Path(__file__).resolve().parents[2]/'resultats_codex/hotel_barcelo_casablanca'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(out/'hotel_barcelo_casablanca.glb'))
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True
s.world=bpy.data.worlds.new('Ciel');s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs[0].default_value=(.63,.78,1,1)
s.world.node_tree.nodes['Background'].inputs[1].default_value= .55
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=Vector((.4,.85,-.8)).to_track_quat('-Z','Y').to_euler();sun.data.energy=2.05
s.view_settings.view_transform='Standard'
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.clip_end=400
for name,pos,target,lens,w,h in [('vue_face',(0,-76,5),(0,1,28),61,960,1340),('vue_trois_quarts',(-43,-77,28),(0,4,29),50,960,1248),('vue_entrée',(0,-33,6),(0,0,6.6),35,1280,720)]:
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
 s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100
 # Fit the whole tower vertically in portrait framing.
 if name=='vue_face':cam.data.lens=45
 s.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
