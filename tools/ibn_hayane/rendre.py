"""Rendus de contrôle du GLB réimporté, avec les verticales de la référence."""
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parents[2]
folder=root/'comparaisons/ibn_hayane'
folder.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'assets/ibn_hayane/mosquee_ibn_hayane.glb'))
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=12
sc.cycles.use_denoising=True
sc.render.image_settings.file_format='PNG'
sc.render.film_transparent=True
sc.view_settings.view_transform='Standard'
world=bpy.data.worlds.new('Lumière du ciel')
sc.world=world
world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.90,.92,1,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.48
bpy.ops.object.light_add(type='SUN')
sun=bpy.context.object
sun.rotation_euler=Vector((-.86,.60,-.81)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=3.0
sc.view_settings.exposure=.23
sun.data.angle=.13
sun.data.color=(1,.94,.81)
cam=bpy.data.objects.new('Caméra',bpy.data.cameras.new('Caméra'))
sc.collection.objects.link(cam);sc.camera=cam;cam.data.clip_end=350
def aim(position,target):
    cam.location=position
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
def shoot(name):
    sc.render.filepath=str(folder/(name+'.png'))
    bpy.ops.render.render(write_still=True)
sc.render.resolution_percentage=100
sc.render.resolution_x,sc.render.resolution_y=1122,1402
aim((36.4,-42.56,1.85),(0,0,1.85))
cam.data.lens=2140*36/1402
origin=Vector((0,0,1.85))
def projected():return world_to_camera_view(sc,cam,origin)
center=projected()
cam.data.shift_x=.1
dx=projected().x-center.x
cam.data.shift_x=0
cam.data.shift_y=.1
dy=projected().y-center.y
cam.data.shift_x=.1*(780/1122-center.x)/dx
cam.data.shift_y=.1*(1-1285/1402-center.y)/dy
shoot('ensemble')
cam.data.shift_x=cam.data.shift_y=0
sc.render.resolution_x,sc.render.resolution_y=1100,660
cam.data.lens=43
aim((12.9,-4.45,3.8),(0,4.6,3.45))
shoot('pharmacie')
cam.data.lens=46
sc.render.resolution_x,sc.render.resolution_y=940,900
cam.data.type='ORTHO'
cam.data.ortho_scale=52
aim((-55,52,31),(-14,6,16.3))
shoot('arriere')

