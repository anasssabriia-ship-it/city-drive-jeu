"""Re-import the V2 GLB, validate openings and render the delivered geometry."""
from pathlib import Path
import json,struct,hashlib,math,os
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/west_la_complex';p=OUT/'west_la_complex_3d_v2.glb';raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);info=json.loads((OUT/'model_info.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update()
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];wall=next(o for o in meshes if o.name=='R_Murs');bvh=BVHTree.FromPolygons([wall.matrix_world@v.co for v in wall.data.vertices],[list(f.vertices) for f in wall.data.polygons]);checks={}
for c in info['ray_checks']:
 hit=bvh.ray_cast(Vector(c['origin']),Vector(c['direction']),c['length'])[0];checks[c['name']]=(hit is not None)==c['hit']
checks.update(textures_embarquees=all('bufferView' in im for im in g.get('images',[])),moins_de_10_mo=len(raw)<10_000_000,sans_extension_obligatoire=not g.get('extensionsRequired'),lames_showroom_en_geometrie=any(o.name=='S_Brise_soleil' and len(o.data.polygons)>1000 for o in meshes),enseignes_restaurant_en_geometrie=any(o.name=='R_Enseignes' for o in meshes),etoile_toit_en_geometrie=any(o.name=='S_Etoile_toit' for o in meshes))
(OUT/'validation.json').write_text(json.dumps(dict(checks=checks,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),images=len(g.get('images',[]))),indent=2)+'\n');assert all(checks.values()),checks
pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box];lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True;s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100;s.view_settings.view_transform='Standard';s.view_settings.exposure=0
s.world=bpy.data.worlds.new('Fond blanc');s.world.use_nodes=True;nt=s.world.node_tree;bg=nt.nodes['Background'];bg.inputs['Strength'].default_value=.55;bg.inputs['Color'].default_value=(1,1,1,1)
wb=nt.nodes.new('ShaderNodeBackground');wb.inputs['Color'].default_value=(1,1,1,1);wb.inputs['Strength'].default_value=1;lp=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(wb.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs['Surface'])
for pos,power in [((-1,-1,1.8),3),((1,1,1),1.5)]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*span);o=bpy.context.object;o.data.energy=span*span*power;o.data.size=span;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='SUN');o=bpy.context.object;o.data.energy=1.6;o.data.angle=.12;o.rotation_euler=Vector((.4,.7,-1)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.sensor_fit='HORIZONTAL';cam.data.clip_end=1000
clay=bpy.data.materials.new('Controle des volumes');clay.use_nodes=True;clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.4,.4,.4,1)
for name,direction,res in [('facade',(.25,-1.8,.22),(1800,1100)),('avant',(0,-1,.12),(1400,1000)),('hauteur',(.8,-1.3,1.35),(1600,1200)),('arriere',(1,1.7,.65),(1400,1000)),('geometrie',(.25,-1.8,.22),(1400,1000))]:
 if os.environ.get('WEST_LA_VIEW') and name!=os.environ['WEST_LA_VIEW']:continue
 cam.location=center+Vector(direction).normalized()*span*3;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();s.render.resolution_x,s.render.resolution_y=res
 rot=cam.rotation_euler.to_matrix().transposed();pro=[rot@(v-center) for v in pts];xmin,xmax=min(v.x for v in pro),max(v.x for v in pro);ymin,ymax=min(v.y for v in pro),max(v.y for v in pro)
 cam.location+=rot.transposed()@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0));cam.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*res[0]/res[1])*1.10
 bpy.context.view_layer.update();s.view_layers[0].material_override=clay if name=='geometrie' else None;s.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
print('VALIDATED',checks)
