"""Renders face and oblique views of the exported hotel model."""
from pathlib import Path
import bpy, math
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
out=root/'resultats_codex/hotel_barcelo_casablanca'
src=out/'hotel_barcelo_casablanca.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src))
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE'
sc.render.resolution_x=1000;sc.render.resolution_y=1400;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.film_transparent=False
sc.view_settings.view_transform='AgX'
world=bpy.data.worlds.new('Ciel bleu');world.use_nodes=True;sc.world=world
world.node_tree.nodes['Background'].inputs[0].default_value=(.24,.47,.86,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.55
bpy.ops.object.light_add(type='AREA',location=(-12,-22,42));key=bpy.context.object;key.data.energy=5200;key.data.shape='DISK';key.data.size=18;key.rotation_euler=(Vector((8,0,30))-key.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='AREA',location=(22,-8,24));fill=bpy.context.object;fill.data.energy=2700;fill.data.size=14;fill.rotation_euler=(Vector((8,0,28))-fill.location).to_track_quat('-Z','Y').to_euler()
cam_data=bpy.data.cameras.new('Caméra');cam=bpy.data.objects.new('Caméra',cam_data);sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=55;cam.data.clip_end=500
# Three views, isolated against sky. No surrounding street assets are added.
for name,position,target in [('face',(9,-115,34),(9,0,33)),('trois_quarts',(61,-92,48),(9,0,33)),('entrée',(10,-34,9),(10,0,5))]:
 cam.location=position;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 if name=='entrée':sc.render.resolution_x=1200;sc.render.resolution_y=720;cam.data.lens=48
 else:sc.render.resolution_x=1000;sc.render.resolution_y=1400;cam.data.lens=55
 sc.render.filepath=str(out/('vue_'+name+'.png'));bpy.ops.render.render(write_still=True)

