import json
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/calypso_v3'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(OUT/'calypso_affine_3d_v3.glb'))
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.view_settings.view_transform='Standard';scene.render.image_settings.file_format='PNG';scene.render.resolution_percentage=100
meshes=[o for o in scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box];lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
scene.world=bpy.data.worlds.new('Fond blanc');scene.world.use_nodes=True;nt=scene.world.node_tree;bg=nt.nodes['Background'];bg.inputs['Color'].default_value=(1,1,1,1);bg.inputs['Strength'].default_value=.48
white=nt.nodes.new('ShaderNodeBackground');white.inputs['Color'].default_value=(1,1,1,1);white.inputs['Strength'].default_value=1
lp=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(white.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs['Surface'])
for pos,power in [((-1,-1,2),3),((1,1,1.2),1.5)]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*span);light=bpy.context.object;light.data.energy=span*span*power;light.data.size=span;light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='SUN');bpy.context.object.data.energy=1.5;bpy.context.object.rotation_euler=Vector((-.5,.7,-1)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
c=json.loads((OUT/'camera.json').read_text());cam.location=c['loc'];cam.rotation_euler=Matrix(c['rot']).to_euler();cam.data.type='PERSP';cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36;cam.data.lens=36*c['f']/c['width'];cam.data.shift_y=(c['principal_y']-c['height']/2)/c['width']
scene.render.resolution_x=2048;scene.render.resolution_y=1143;scene.render.filepath=str(OUT/'vue_reference.png');bpy.ops.render.render(write_still=True)
cam.data.type='ORTHO';cam.data.shift_y=0;cam.location=center+Vector((1,-1.7,.65)).normalized()*span*3;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
rot=cam.rotation_euler.to_matrix().transposed();pro=[rot@(v-center) for v in pts];width=max(v.x for v in pro)-min(v.x for v in pro);height=max(v.y for v in pro)-min(v.y for v in pro);cam.data.ortho_scale=max(width,height*1.6)*1.12
scene.render.resolution_x=1600;scene.render.resolution_y=1000;scene.render.filepath=str(OUT/'vue_trois_quarts.png');bpy.ops.render.render(write_still=True)
clay=bpy.data.materials.new('Contrôle géométrie');clay.diffuse_color=(.5,.5,.5,1);clay.use_nodes=True;clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.5,.5,.5,1);scene.view_layers[0].material_override=clay
scene.render.filepath=str(OUT/'geometrie.png');bpy.ops.render.render(write_still=True)
