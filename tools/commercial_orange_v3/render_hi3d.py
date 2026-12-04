"""Render the reduced Hi3D GLB from the reference-facing three-quarter angle."""
from pathlib import Path
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
folder=root/'assets/image_models_20261026/commercial_orange_hi3d_v3/commercial_orange'
path=folder/'commercial_orange_3d_v3.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(path))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=Vector([min(p[i] for p in points) for i in range(3)]);hi=Vector([max(p[i] for p in points) for i in range(3)])
center=(lo+hi)/2;span=max(hi-lo)
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=32
scene.render.resolution_x=1440;scene.render.resolution_y=960;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.view_settings.exposure=.7
scene.world=bpy.data.worlds.new('Bright white inspection');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(1,1,1,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.8
bpy.ops.object.camera_add(location=center+Vector((-span*2.2,-span*3.0,span*.95)))
cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=span*1.55
cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam
for pos,power,size in [((-1.6,-2.0,2.4),6.0,1.6),((1.5,.8,1.2),3.0,1.5)]:
    bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*span)
    light=bpy.context.object;light.data.energy=span*span*power;light.data.shape='DISK';light.data.size=span*size
    light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
scene.render.filepath=str(folder/'inspection_final.png')
bpy.ops.render.render(write_still=True)
print('FINAL_RENDER',path.stat().st_size,flush=True)
