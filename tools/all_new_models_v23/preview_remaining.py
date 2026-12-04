"""Quick source previews for measuring the Hi3D facades; read-only imports."""
from pathlib import Path
import bpy,json,sys
from mathutils import Vector
R=Path(__file__).resolve().parents[2];m=json.load(open(R/'assets/all_new_models_v23/inventaire.json'))
for it in m['items']:
 if it['key'] not in ['bab_atlas','commercial_orange']:continue
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(R/it['primary']));bpy.context.view_layer.update()
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box];lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=True;s.render.resolution_x=1200;s.render.resolution_y=800;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.view_settings.view_transform='Standard';s.world=bpy.data.worlds.new('World');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(1,1,1,1);s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.7
 bpy.ops.object.light_add(type='SUN');bpy.context.object.data.energy=1.8;bpy.context.object.rotation_euler=(.5,-.4,-.5)
 bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=span*1.18;cam.data.clip_end=3000
 direction=(4,-1.8,.55) if it['key']!='commercial_orange' else (-1,4,.8)
 cam.location=center+Vector(direction)*span;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update();rot=cam.rotation_euler.to_matrix().transposed();pr=[rot@(v-center) for v in pts];cam.data.ortho_scale=max(max(v.x for v in pr)-min(v.x for v in pr),(max(v.y for v in pr)-min(v.y for v in pr))*1.5)*1.1;s.render.filepath='/tmp/v23_source_'+it['key']+'.png';bpy.ops.render.render(write_still=True)
 from mathutils.bvhtree import BVHTree
 # Save the exact quick-preview camera for subsequent reference landmark measurement.
 Path('/tmp/v23_camera_'+it['key']+'.json').write_text(json.dumps(dict(loc=list(cam.location),rot=[list(x) for x in cam.rotation_euler.to_matrix()],ortho=cam.data.ortho_scale,width=1200,height=800)))
