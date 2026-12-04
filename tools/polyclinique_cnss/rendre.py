"""RÃ©importe le GLB et photographie les seuls immeubles, avec un Ã©clairage d'extÃ©rieur."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parents[2]
out=root/'resultats_codex/polyclinique_cnss';out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'resultats_codex/polyclinique_cnss/polyclinique_cnss_ziraoui.glb'))
sc=bpy.context.scene
objects=[o for o in sc.objects if o.type=='MESH']
assert len(objects)==1
sc.render.engine='CYCLES';sc.cycles.samples=36;sc.cycles.use_denoising=False
sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=2
sc.cycles.use_auto_tile=True;sc.cycles.tile_size=256
sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='Standard';sc.view_settings.exposure=.10
world=bpy.data.worlds.new('Studio extÃ©rieur');sc.world=world;world.use_nodes=True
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
cam=bpy.data.objects.new('CamÃ©ra',bpy.data.cameras.new('CamÃ©ra'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.clip_end=450
def aim(position,target):
    cam.location=position;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
def shoot(name):
    if '--' in sys.argv and name not in sys.argv[sys.argv.index('--')+1:]:return
    sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
sc.render.resolution_x,sc.render.resolution_y=1440,810
sc.cycles.samples=16
sc.cycles.use_denoising=True
for name,pos,target,scale in [
    ('facades',(23,-70,11),(23,0,9),55),
    ('ensemble',(64,-72,40),(23,3,9),59),
    ('accueil',(32,-47,7),(23,-3,7),33)
]:
    cam.data.type='ORTHO'
    cam.data.ortho_scale=scale
    aim(pos,target)
    shoot(name)
