"""Geometric corner controls using the actual installed GLBs, outside Electron."""
import bpy,math,os,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/corniche_corners_20261109';MODE=os.environ.get('CORNER_MODE','before');D=OUT/MODE;D.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in ['assets/corniche_ain_diab.glb','assets/corniche_ain_diab_sud.glb']+[f'assets/corniche_elargie/{k}_{i}.glb'for k in ['route','mur']for i in range(4)]:bpy.ops.import_scene.gltf(filepath=str(ROOT/f))
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=True;s.world=bpy.data.worlds.new('Control');s.world.color=(.65,.65,.65);s.view_settings.view_transform='AgX'
bpy.ops.object.light_add(type='SUN');bpy.context.object.data.energy=2;bpy.context.object.rotation_euler=(.3,-.4,-.2)
bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';s.camera=camera;s.render.resolution_x=1000;s.render.resolution_y=800;s.render.resolution_percentage=100
for name,x,z,scale in [('promenade',-4055,929,48),('trottoir',-4102.264,988.093,28),('muret_sud',-4212.6,1213.69,48),('mur_angle',-3845.8,963.5,12)]:
 target=Vector((x,-z,0));camera.location=target+Vector((3,-12,45));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale;s.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)
