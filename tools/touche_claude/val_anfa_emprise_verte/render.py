import bpy,math,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'assets/models_touche_claude/val_anfa_emprise_verte'
from mathutils import Vector,Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/videtics/Documents/videtics/gitlab/game/assets/models_touche_claude/val_anfa_emprise_verte/hotel_val_anfa_emprise_verte.glb')
d=json.load(open(str(ROOT/'tools/touche_claude/val_anfa_emprise_verte/mesures_capture.json')));M=Matrix([d['matrix'][i::4] for i in range(4)]);C=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)));T=C@M@C.inverted()
for o in list(bpy.context.scene.objects):
 if o.parent is None:o.matrix_world=T@o.matrix_world
bpy.ops.object.camera_add(location=(-3910,-1360,160));cam=bpy.context.object;cam.rotation_euler=(Vector((-4140,-1300,0))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=36/(2*math.tan(math.radians(55)/2)*(1165/655));cam.data.clip_end=5000;bpy.context.scene.camera=cam
bpy.ops.object.light_add(type='SUN',rotation=(.5,-.5,-.4));bpy.context.object.data.energy=3.2
bpy.context.object.rotation_euler=(T.to_3x3()@Vector((.55,.8,-.9))).to_track_quat('-Z','Y').to_euler()
sc=bpy.context.scene;sc.world=bpy.data.worlds.new('world');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[1].default_value=.8;sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=True;sc.render.resolution_x=1165;sc.render.resolution_y=655;sc.render.resolution_percentage=100;sc.render.film_transparent=True;sc.render.filepath=str(OUT/'projection_corrigee.png')
sc.render.resolution_x=4660;sc.render.resolution_y=2620;sc.render.use_border=True;sc.render.use_crop_to_border=True;sc.render.border_min_x=235/1165;sc.render.border_max_x=485/1165;sc.render.border_min_y=1-435/655;sc.render.border_max_y=1-220/655;sc.view_settings.view_transform='Standard';bpy.ops.render.render(write_still=True)
