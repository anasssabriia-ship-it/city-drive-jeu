"""Render a GLB with a fixed camera (same for Codex and Claude versions).
blender -b -t 4 --python render.py -- <glb> <out.png> <view: ref|tq> [stats.json]"""
import sys,json,math
import bpy
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];glb,out,view=a[0],a[1],a[2]
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=glb);bpy.context.view_layer.update()
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box];lo=[min(p[i] for p in pts) for i in range(3)];hi=[max(p[i] for p in pts) for i in range(3)]
if len(a)>3:
 dg=bpy.context.evaluated_depsgraph_get();tris=sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons)
 json.dump(dict(bounds_min=[round(v,3) for v in lo],bounds_max=[round(v,3) for v in hi],triangles=tris,objects=len(meshes)),open(a[3],'w'),indent=1)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=True;s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=4
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Fond');s.world.use_nodes=True;nt=s.world.node_tree;bg=nt.nodes['Background'];bg.inputs['Strength'].default_value=.9;bg.inputs['Color'].default_value=(.75,.82,.95,1)
wb=nt.nodes.new('ShaderNodeBackground');wb.inputs['Color'].default_value=(1,1,1,1);wb.inputs['Strength'].default_value=1.4;lp=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(wb.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs['Surface'])
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=4.2;sun.data.angle=.05;sun.rotation_euler=(-Vector((-.55,-.9,-1.05))).to_track_quat('Z','Y').to_euler()
center=Vector((17.5,9.5,6.5))
if view=='ref':d=Vector((-.36,-1,.2));res=(1400,720);lens=55;dist=78
else:d=Vector((1.1,-.9,.75));res=(1300,900);lens=50;dist=78
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.lens=lens;cam.data.clip_end=1000
cam.location=center+d.normalized()*dist;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.resolution_x,s.render.resolution_y=res;s.render.resolution_percentage=100;s.render.filepath=out;bpy.ops.render.render(write_still=True)
