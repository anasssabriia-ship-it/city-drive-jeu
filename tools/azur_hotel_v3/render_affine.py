"""Render the optimized Hi3D Pershing from four sides in Blender Cycles."""
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];out=ROOT/'assets/image_models_20261026/azur_hotel_v3'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(out/'azur_hotel_affine_v3.glb'))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box]
lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True
s.render.resolution_x=1400;s.render.resolution_y=950;s.render.resolution_percentage=100;s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Fond blanc');s.world.use_nodes=True
nt=s.world.node_tree;nt.nodes['Background'].inputs['Color'].default_value=(1,1,1,1);nt.nodes['Background'].inputs['Strength'].default_value=.7
for offset,power in [((-1,-2,2.5),5),((1,2,2),3)]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(offset)*span);l=bpy.context.object;l.data.energy=span*span*power;l.data.size=span*2;l.rotation_euler=(center-l.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=span*1.5
cam.location=center+Vector((4,-1.8,.55))*span;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=span*1.20
s.render.resolution_x=1800;s.render.resolution_y=1200;s.render.filepath=str(out/'vue_face_affinee.png');bpy.ops.render.render(write_still=True)

cam.location=center+Vector((2,-3,1.15))*span;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=span*1.45
s.render.filepath=str(out/'vue_trois_quarts_affinee.png');bpy.ops.render.render(write_still=True)
