"""Render inspection previews from the Godot-compatible V3 GLBs."""
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'assets/image_models_20261026/batiments_v3'
for key in ('opra','bab_atlas','eurolux'):
    folder=BASE/key
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(folder/f'{key}_3d_v3.glb'))
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
    lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)])
    center=(lo+hi)/2;span=max(hi-lo)
    scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=16
    scene.render.resolution_x=1280;scene.render.resolution_y=960;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.view_settings.exposure=.25
    scene.world=bpy.data.worlds.new('V3 white preview');scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes['Background'];bg.inputs['Color'].default_value=(1,1,1,1);bg.inputs['Strength'].default_value=.65
    bpy.ops.object.camera_add(location=center+Vector((span*2.4,-span*3.2,span*1.2)))
    cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=span*1.45;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam
    for location,power,size in [((1.5,-2.2,2.6),10,1.7),((-2,1,1.4),5,1.5)]:
        bpy.ops.object.light_add(type='AREA',location=center+Vector(location)*span)
        light=bpy.context.object;light.data.energy=span*span*power;light.data.shape='DISK';light.data.size=span*size
        light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(folder/'inspection.png');bpy.ops.render.render(write_still=True)
    print('PREVIEW',key,flush=True)
