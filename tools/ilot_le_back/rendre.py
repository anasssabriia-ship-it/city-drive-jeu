"""Réimporte le GLB et photographie les seuls immeubles, avec un éclairage d'extérieur."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parents[2]
out=root/'comparaisons/ilot_le_back';out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'assets/ilot_le_back/ilot_le_back.glb'))
sc=bpy.context.scene
objects=[o for o in sc.objects if o.type=='MESH']
assert len(objects)==5
sc.render.engine='CYCLES';sc.cycles.samples=36;sc.cycles.use_denoising=False
sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=2
sc.cycles.use_auto_tile=True;sc.cycles.tile_size=256
sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='Standard';sc.view_settings.exposure=.10
world=bpy.data.worlds.new('Studio extérieur');sc.world=world;world.use_nodes=True
nt=world.node_tree;bg=nt.nodes.get('Background')
direction=nt.nodes.new('ShaderNodeTexCoord');mapping=nt.nodes.new('ShaderNodeMapping')
nt.links.new(direction.outputs['Generated'],mapping.inputs[0]);mapping.inputs['Rotation'].default_value[2]=math.radians(65)
hdri=nt.nodes.new('ShaderNodeTexEnvironment')
source=next(Path(bpy.app.binary_path).parent.glob('*/datafiles/studiolights/world/city.exr'))
hdri.image=bpy.data.images.load(str(source));nt.links.new(mapping.outputs[0],hdri.inputs[0])
path=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixRGB')
reflect=nt.nodes.new('ShaderNodeMixRGB');reflect.inputs[1].default_value=(.57,.63,.74,1)
nt.links.new(path.outputs['Is Glossy Ray'],reflect.inputs[0]);nt.links.new(hdri.outputs[0],reflect.inputs[2])
nt.links.new(path.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(reflect.outputs[0],mix.inputs[1]);mix.inputs[2].default_value=(.67,.76,.89,1)
nt.links.new(mix.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.88
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object
sun.rotation_euler=Vector((.44,.63,-.9)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=2.7;sun.data.color=(1,.92,.78);sun.data.angle=.07
cam=bpy.data.objects.new('Caméra',bpy.data.cameras.new('Caméra'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.clip_end=450
def aim(position,target):
    cam.location=position;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
def shoot(name):
    if '--' in sys.argv and name not in sys.argv[sys.argv.index('--')+1:]:return
    sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
sc.render.resolution_x,sc.render.resolution_y=1200,802
cam.data.lens=31
aim((-24,-34,1.8),(9,6,12.5))
shoot('facades')
points=[ob.matrix_world@Vector(p) for ob in objects for p in ob.bound_box]
sc.render.resolution_x,sc.render.resolution_y=1200,704
cam.data.type='ORTHO';cam.data.ortho_scale=100;cam.data.shift_y=0
aim((-62,-78,52),(12,22,8))
local=[cam.matrix_world.inverted()@p for p in points]
lo=Vector([min(p[i] for p in local) for i in range(3)]);hi=Vector([max(p[i] for p in local) for i in range(3)])
cam.location+=cam.rotation_euler.to_matrix()@Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,0))
cam.data.ortho_scale=1.08*max(hi.x-lo.x,(hi.y-lo.y)*1400/820)
shoot('ensemble')

