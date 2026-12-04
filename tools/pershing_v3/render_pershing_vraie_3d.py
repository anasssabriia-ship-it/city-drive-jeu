"""Render Pershing V3 from its calibrated source view and a three-quarter view."""
import json
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'assets/image_models_20261026/pershing_vraie_3d'
folder=BASE/'pershing_vraie_3d';glb=folder/'pershing_vraie_3d_3d_v3.glb'
camref=json.loads((ROOT/'assets/image_models_20261026/pershing_v3/pershing/camera_reference.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(glb))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)])
center=(lo+hi)/2;span=max(hi-lo);scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.view_settings.exposure=0
scene.world=bpy.data.worlds.new('Pershing V3 inspection');scene.world.use_nodes=True
nt=scene.world.node_tree;ambient=nt.nodes['Background'];ambient.inputs['Color'].default_value=(.9,.9,.9,1);ambient.inputs['Strength'].default_value=.32
background=nt.nodes.new('ShaderNodeBackground');background.inputs['Color'].default_value=(1,1,1,1);background.inputs['Strength'].default_value=30
lightpath=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader');out=nt.nodes['World Output']
nt.links.new(lightpath.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(ambient.outputs[0],mix.inputs[1]);nt.links.new(background.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs['Surface'])
for offset,power,size in [((-1,-1,1.6),3.5,.8),((1,-.5,.8),2.2,.7)]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(offset)*span)
 l=bpy.context.object;l.data.energy=span*span*power;l.data.shape='DISK';l.data.size=span*size;l.rotation_euler=(center-l.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=2.2;sun.data.angle=.08;sun.rotation_euler=Vector((-.6,.8,-1)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
# Calibrated photo-matching view.
cam.location=camref['loc'];cam.rotation_euler=Matrix(camref['rot']).to_euler();cam.data.type='PERSP';cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36
cam.data.lens=36*camref['f']/camref['width'];cam.data.shift_y=(camref['principal_y']-camref['height']/2)/camref['width']
scene.render.resolution_x=camref['width'];scene.render.resolution_y=camref['height'];scene.render.resolution_percentage=100
scene.render.filepath=str(folder/'photo_reference_v3.png');bpy.ops.render.render(write_still=True)
# Three-quarter inspector view, with no studio ground in the exported GLB.
cam.data.type='ORTHO';cam.data.shift_y=0;target=center+Vector((0,0,span*.03));cam.location=target+Vector((-1,-1.5,.65)).normalized()*span*2.8
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=span*.90
scene.render.resolution_x=1440;scene.render.resolution_y=1000;scene.render.filepath=str(folder/'inspection_three_quarter.png');bpy.ops.render.render(write_still=True)
print('RENDERED',glb.stat().st_size,'bytes',flush=True)

# Detailed oblique view makes the recessed window and the door jamb visible.
pixel=(340,635)
loc=Vector(camref['loc']);rot=Matrix(camref['rot'])
ray=rot@Vector(((pixel[0]-camref['width']/2)/camref['f'],(camref['principal_y']-pixel[1])/camref['f'],-1))
target=loc+ray*((0-loc.y)/ray.y)
cam.data.type='ORTHO';cam.location=target+Vector((-11,-13,2.5));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=11
scene.render.resolution_x=1100;scene.render.resolution_y=900;scene.render.filepath=str(folder/'detail_fenetres_3d.png');bpy.ops.render.render(write_still=True)
