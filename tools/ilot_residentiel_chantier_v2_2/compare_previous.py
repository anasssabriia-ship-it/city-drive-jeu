from pathlib import Path
import bpy,sys,math
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261028/buildings_3d_v2/ilot_residentiel_chantier_v2_2'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/godot/ilot_residentiel_chantier_v2_1.glb'));bpy.context.view_layer.update();s=bpy.context.scene;meshes=[o for o in s.objects if o.type=='MESH'];sys.argv=['--only','aligne']
pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box];lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.use_denoising=True;s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100;s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Fond blanc');s.world.use_nodes=True;nt=s.world.node_tree;bg=nt.nodes['Background'];bg.inputs['Strength'].default_value=.6;bg.inputs['Color'].default_value=(1,1,1,1);wb=nt.nodes.new('ShaderNodeBackground');wb.inputs['Color'].default_value=(1,1,1,1);wb.inputs['Strength'].default_value=1;lp=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(wb.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs['Surface'])
for pos,power in [((-1,-1,1.8),2.5),((1,1,1),1.3)]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*span);o=bpy.context.object;o.data.energy=span*span*power;o.data.size=span;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='SUN');o=bpy.context.object;o.data.energy=1.8;o.data.angle=.10;o.rotation_euler=Vector((.45,.7,-1)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=2000;cam.data.sensor_fit='HORIZONTAL'
clay=bpy.data.materials.new('Volumes neutres');clay.use_nodes=True;clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.4,.4,.4,1)
views=[('aligne',(0,-1,0),(2048,1143),((1024-50)*57.6/1910,0,(1100-571.5)*57.6/1910),2048*57.6/1910),('facade',(.12,-1.8,.12),(2200,1450),None,None),('perspective',(.85,-1.8,.48),(2000,1450),None,None),('hauteur',(1,-1.3,1.5),(1800,1500),None,None),('arriere',(.7,1.8,.5),(1800,1300),None,None),('detail_chantier',(.5,-1.8,.22),(1600,1800),(50,1,16),25),('geometrie',(.7,-1.8,.45),(1800,1300),None,None)]
for name,direction,res,focus,width in views:
 if name in {'hauteur','arriere'}:continue
 if '--only' in sys.argv and name!=sys.argv[sys.argv.index('--only')+1]:continue
 vc=Vector(focus) if focus else center;cam.location=vc+Vector(direction).normalized()*span*3;cam.rotation_euler=(vc-cam.location).to_track_quat('-Z','Y').to_euler();s.render.resolution_x,s.render.resolution_y=res
 if width:cam.data.ortho_scale=width
 else:
  rot=cam.rotation_euler.to_matrix().transposed();pro=[rot@(v-vc) for v in pts];xmin,xmax=min(v.x for v in pro),max(v.x for v in pro);ymin,ymax=min(v.y for v in pro),max(v.y for v in pro);cam.location+=rot.transposed()@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0));cam.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*res[0]/res[1])*1.075
 s.view_layers[0].material_override=clay if name=='geometrie' else None;s.render.filepath=str(OUT/'avant_aligne.png');bpy.ops.render.render(write_still=True);print('RENDERED',name,flush=True)

