"""Render the photo-facing camera view from each textured GLB."""
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'assets/image_models_20261026/batiments_v3'
PRESETS={'opra':((.87,-.44,.22),(.008,.99,.06,.92),(1774,887)),
         'bab_atlas':((.90,-.38,.23),(.07,.95,.02,.99),(1200,1200)),
         'eurolux':((.72,-.60,.35),(.05,.96,.06,.88),(1200,896))}
for key,(direction,box,resolution) in PRESETS.items():
 folder=BASE/key;path=folder/f'{key}_3d_v3_textured.glb'
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(path))
 obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];cam_to=Vector(direction).normalized();rot=(-cam_to).to_track_quat('-Z','Y');right=rot@Vector((1,0,0));up=rot@Vector((0,1,0))
 points=[]
 for ob in obs:
  if not any(m and 'photo projection' in m.name.lower() for m in ob.data.materials):continue
  ids={i for i,m in enumerate(ob.data.materials) if m and 'photo projection' in m.name.lower()}
  for poly in ob.data.polygons:
   if poly.material_index in ids:points.extend(ob.matrix_world@ob.data.vertices[i].co for i in poly.vertices)
 if not points:raise RuntimeError('No projected faces: '+key)
 center=sum(points,Vector())/len(points);xs=[(p-center).dot(right) for p in points];ys=[(p-center).dot(up) for p in points]
 w=max(xs)-min(xs);h=max(ys)-min(ys);center+=right*(max(xs)+min(xs))/2+up*(max(ys)+min(ys))/2
 x0,x1,y0,y1=box;aspect=resolution[0]/resolution[1]
 scale=max(w/(x1-x0),h/(y1-y0)*aspect)*1.04
 dist=max(max(p[i] for p in points)-min(p[i] for p in points) for i in range(3))*3
 bpy.ops.object.camera_add(location=center+cam_to*dist);cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=scale;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.scene.camera=cam
 scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=24
 scene.render.resolution_x,scene.render.resolution_y=resolution;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.view_settings.exposure=.15
 scene.world=bpy.data.worlds.new('V3 photo inspection white');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(1,1,1,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.8
 span=max(w,h)
 for pos,power,size in [((1,-1,2),10,1.5),((-1,1,1),5,1.4)]:
  bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*span);light=bpy.context.object;light.data.energy=span*span*power;light.data.shape='DISK';light.data.size=span*size;light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
 scene.render.filepath=str(folder/'photo_projection_view.png');bpy.ops.render.render(write_still=True)
 print('PROJECTED_PREVIEW',key,flush=True)
