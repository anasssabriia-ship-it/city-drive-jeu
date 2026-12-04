"""Deux vues du modèle GLB réimporté : rue et trois-quarts."""
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parents[2]
out=root/'comparaisons/facade_aefe';out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'assets/facade_aefe/facade_aefe.glb'))
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=14;sc.cycles.use_denoising=True
sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='Standard'
world=bpy.data.worlds.new('Ciel');sc.world=world;world.use_nodes=True
nt=world.node_tree;bg=nt.nodes.get('Background')
direction=nt.nodes.new('ShaderNodeTexCoord')
split=nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(direction.outputs['Generated'],split.inputs[0])
ramp=nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color=(.50,.72,1.0,1)
ramp.color_ramp.elements[1].position=.55;ramp.color_ramp.elements[1].color=(.09,.34,.95,1)
height=nt.nodes.new('ShaderNodeMath');height.operation='ABSOLUTE'
nt.links.new(split.outputs['Z'],height.inputs[0]);nt.links.new(height.outputs[0],ramp.inputs[0])
path=nt.nodes.new('ShaderNodeLightPath')
mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(.82,.85,.89,1)
nt.links.new(path.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(ramp.outputs[0],mix.inputs[2])
nt.links.new(mix.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.71
bpy.ops.object.light_add(type='SUN')
sun=bpy.context.object;sun.rotation_euler=Vector((.56,.60,-.98)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=3.15;sun.data.angle=.045;sun.data.color=(1,.94,.79)
cam=bpy.data.objects.new('Caméra',bpy.data.cameras.new('Caméra'))
sc.collection.objects.link(cam);sc.camera=cam;cam.data.clip_end=350
def aim(position,target):
    cam.location=position
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
def shoot(name):
    sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
sc.render.resolution_x,sc.render.resolution_y=1600,800
cam.data.lens=1350*36/1774
aim((0,-21,2.4),(0,0,2.4))
origin=Vector((0,0,2.4))
cy=world_to_camera_view(sc,cam,origin).y;cam.data.shift_y=.1
delta=world_to_camera_view(sc,cam,origin).y-cy
cam.data.shift_y=.1*(1-598/887-cy)/delta
shoot('depuis_la_rue')
sc.render.resolution_x,sc.render.resolution_y=1280,790
cam.data.type='ORTHO';cam.data.ortho_scale=52;cam.data.shift_y=0
aim((31,-52,21),(1,7,5.5))
shoot('trois_quarts')

