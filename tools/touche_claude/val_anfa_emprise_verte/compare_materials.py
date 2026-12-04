"""Rendus comparables: même caméra, soleil, exposition et matériaux importés des GLB."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'assets/models_touche_claude/val_anfa_emprise_verte'
for label,path in [('avant',OUT/'avant_correction_textures/hotel_val_anfa_emprise_verte.glb'),('apres',OUT/'hotel_val_anfa_emprise_verte.glb')]:

 if '--apres-seulement' in sys.argv and label=='avant':continue
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(path));sc=bpy.context.scene
 sc.render.engine='CYCLES';sc.cycles.samples=32;sc.cycles.use_denoising=True;sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0
 sc.world=bpy.data.worlds.new('Studio identique');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.85,.9,1,1);sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.7
 bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=3.2;sun.data.angle=.1;sun.rotation_euler=Vector((.55,.8,-.9)).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.light_add(type='AREA',location=(95,120,95));fill=bpy.context.object;fill.data.energy=65000;fill.data.shape='DISK';fill.data.size=100;fill.rotation_euler=(Vector((0,35,7))-fill.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.mesh.primitive_plane_add(size=450,location=(0,20,-.3));ground=bpy.context.object;mat=bpy.data.materials.new('Fond mat');mat.diffuse_color=(.8,.8,.8,1);mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.8,.8,.8,1);mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1;ground.data.materials.append(mat)
 bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=154;cam.data.clip_end=1000;sc.render.resolution_x=1400;sc.render.resolution_y=1100;sc.render.resolution_percentage=100
 for view,pos,target in [('ensemble',(-115,-135,120),(0,37,7)),('extensions',(115,145,85),(0,40,8))]:
  cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(OUT/f'textures_{label}_{view}.png');bpy.ops.render.render(write_still=True)
