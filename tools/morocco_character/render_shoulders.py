"""Paired renders of the exported assets under identical studio lighting."""
import bpy,sys
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'tools/morocco_character/shoulders/preview'
OUT.mkdir(exist_ok=True)
for label,file in [('before','before.glb'),('after','candidate.glb')]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(OUT.parent/file))
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    for track in rig.animation_data.nla_tracks:track.mute=True
    action=next(a for a in bpy.data.actions if a.name=='Run')
    rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
    scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True
    scene.world=bpy.data.worlds.new('Studio');scene.world.color=(.55,.55,.55)
    scene.view_settings.view_transform='AgX'
    for location,energy,size in [((2,-3,4),300,4),((-2,1,3),180,3)]:
        bpy.ops.object.light_add(type='AREA',location=location)
        light=bpy.context.object;light.data.energy=energy;light.data.size=size
        light.rotation_euler=(Vector((0,0,.9))-light.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.008))
    mat=bpy.data.materials.new('Studio grey');mat.diffuse_color=(.22,.22,.22,1)
    bpy.context.object.data.materials.append(mat)
    bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';scene.camera=cam
    scene.render.resolution_percentage=100
    for frame in range(12):
        t=frame/12*.644*30;scene.frame_set(int(t),subframe=t%1)
        for view,where,target,scale,resolution in [('back',(0,5,.95),(0,0,.9),2.10,(360,480))]+([('front',(0,-5,1.3),(0,0,1.3),1.1,(512,512))] if frame%3==0 else []):
            cam.location=where;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
            scene.render.resolution_x,scene.render.resolution_y=resolution
            scene.render.filepath=str(OUT/f'{label}_{frame:02d}_{view}.png')
            bpy.ops.render.render(write_still=True)
