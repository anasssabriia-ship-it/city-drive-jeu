"""Fixed-camera inspection of the reimported GLB; volumes before materials."""
from pathlib import Path
import sys,json,math
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3];KEY='kosakura';OUT=ROOT/'assets/models_touche_claude'/KEY
volumes='--volumes' in sys.argv
file=OUT/(KEY+('_volumes.glb' if volumes else '_v3.glb'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(file))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
points=[o.matrix_world@v.co for o in objects for v in o.data.vertices]
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED';scene.render.threads=4
scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX';scene.view_settings.exposure=.15
world=bpy.data.worlds.new('Studio clair');world.use_nodes=True;scene.world=world
nt=world.node_tree;bg=nt.nodes['Background'];bg.inputs['Color'].default_value=(.8,.86,.95,1);bg.inputs['Strength'].default_value=.55
camera_bg=nt.nodes.new('ShaderNodeBackground');camera_bg.inputs['Color'].default_value=(1,1,1,1);camera_bg.inputs['Strength'].default_value=1
lightpath=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader')
nt.links.new(lightpath.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(camera_bg.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs[0])
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=2.4;sun.data.angle=.09
sun.rotation_euler=Vector((.65,.75,-1)).to_track_quat('-Z','Y').to_euler()
ground=bpy.data.materials.new('Sol studio');ground.use_nodes=True;ground.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.8,.8,.78,1);ground.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9
bpy.ops.mesh.primitive_plane_add(size=500,location=(0,5,-.16));bpy.context.object.data.materials.append(ground)
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.clip_end=2000
clay=bpy.data.materials.new('Volume gris neutre');clay.use_nodes=True;clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.38,.38,.36,1)
if volumes:scene.view_layers[0].material_override=clay
views=[('reference',(-1.8,-1.8,.10),(0,4.5,4.3),(1700,1000),70,'PERSP'),
       ('hauteur',(-1,-1.6,1.2),(0,5,3.8),(1600,1050),85,'ORTHO'),
       ('face',(0,-1,.01),(0,0,4.3),(1800,760),100,'ORTHO'),
       ('gauche',(-1,0,.02),(-12,5.85,4.25),(1300,900),80,'ORTHO'),
       ('droite',(1,0,.02),(12,6,4.7),(1300,900),80,'ORTHO'),
       ('arriere',(0,1,.015),(-.7,11.7,4.3),(1700,800),100,'ORTHO'),
       ('enseigne',(-.2,-1,.06),(-.7,-.1,3.9),(1700,600),35,'ORTHO'),
       ('entree',(-.45,-1,.1),(-9.3,0,1.8),(1200,1000),25,'ORTHO'),
       ('bardage',(1,-.3,.12),(12,4,4.9),(1200,1000),25,'ORTHO')]
if volumes:views=views[:1]
for name,direction,target,res,distance,kind in views:
 cam.data.type=kind;target=Vector(target);cam.location=target+Vector(direction).normalized()*distance
 cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36
 scene.render.resolution_x,scene.render.resolution_y=res;aspect=res[0]/res[1]
 inv=cam.rotation_euler.to_matrix().transposed()
 if kind=='PERSP':
  pp=[inv@(p-cam.location) for p in points]
  extent=max(max(abs(p.x/-p.z),abs(p.y/-p.z)*aspect) for p in pp)
  cam.data.lens=36/(extent*2*1.04)
 else:
  pp=[inv@(p-target) for p in points]
  if name=='enseigne':cam.data.ortho_scale=14.6
  elif name in ['entree','bardage']:cam.data.ortho_scale=6.0
  else:cam.data.ortho_scale=max(max(abs(p.x),abs(p.y)*aspect) for p in pp)*2*1.08
 scene.render.filepath=str(OUT/('volumes.png' if volumes else ('reference_render.png' if name=='reference' else name+'.png')))
 bpy.ops.render.render(write_still=True)
 print('RENDERED',name,'clay' if volumes else 'final',flush=True)
