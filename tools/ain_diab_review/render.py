"""Blender before/after geometry review; independent of the running game."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
before='--before' in sys.argv
assets=(ROOT/'render-backups/ain_diab_review_20261108/assets' if before else ROOT/'assets')
bpy.ops.wm.read_factory_settings(use_empty=True)
for kind in ('route','mur'):
    for k in range(4):
        bpy.ops.import_scene.gltf(filepath=str(assets/f'corniche_elargie/{kind}_{k}.glb'))
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=16
scene.world=bpy.data.worlds.new('Review world');scene.world.color=(.55,.55,.55)
scene.view_settings.view_transform='Standard'
scene.render.resolution_x=1100;scene.render.resolution_y=850;scene.render.resolution_percentage=100
bpy.ops.object.light_add(type='SUN',location=(0,0,100));bpy.context.object.data.energy=2
bpy.context.object.rotation_euler=(.3,-.4,-.2)
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';scene.camera=cam
plan=json.loads((ROOT/'tools/corniche_elargie/route_plan.json').read_text())
wall=json.loads((ROOT/'tools/corniche_elargie/mur_plan_net.json').read_text())['lines'][5][53]
for name,point,scale,offset in [
 ('megarama',(-3288,951),85,(0,-35,80)),
 ('carrefour',plan['p'][1048],90,(0,0,100)),
 ('val_anfa',plan['p'][1389],100,(10,-35,85)),
 ('angle_mur',wall,12,(5,-9,8)),
]:
    target=Vector((point[0],-point[1],0))
    cam.location=target+Vector(offset);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=scale
    scene.render.filepath=str(OUT/f'{"before" if before else "after"}-{name}.png')
    bpy.ops.render.render(write_still=True)
