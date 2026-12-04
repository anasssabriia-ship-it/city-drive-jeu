"""Re-import the V2 GLB, validate openings and render the delivered geometry."""
from pathlib import Path
import json,struct,hashlib,math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/mediatheque_hassan_ii';p=OUT/'mediatheque_hassan_ii_3d_v2.glb';raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);info=json.loads((OUT/'model_info.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update()
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];verts=[];faces=[]
for ob in [o for o in meshes if o.name in {'Murs','Ecoincons'}]:
 offset=len(verts);verts.extend(ob.matrix_world@v.co for v in ob.data.vertices);faces.extend([offset+i for i in f.vertices] for f in ob.data.polygons)
bvh=BVHTree.FromPolygons(verts,faces);checks={}
for c in info['ray_checks']+[dict(name='haut_arc_ouvert',origin=[10,-1,8.8],direction=[0,1,0],length=2,hit=False),dict(name='ecoincon_plein',origin=[11.95,-1,8.8],direction=[0,1,0],length=2,hit=True)]:
 hit=bvh.ray_cast(Vector(c['origin']),Vector(c['direction']),c['length'])[0];checks[c['name']]=(hit is not None)==c['hit']
checks.update(textures_embarquees=all('bufferView' in im for im in g.get('images',[])),sans_extension_obligatoire=not g.get('extensionsRequired'),arcades_en_geometrie=any(o.name=='Moulures_arcs' and len(o.data.polygons)>1000 for o in meshes),galeries_ouvertes=any(o.name=='Ecoincons' for o in meshes),jardins_presents=any(o.name=='Pelouses' for o in meshes),parvis_texture=any(o.name=='Parvis' for o in meshes))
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
for name,direction,res in [('facade',(-.8,-1.4,.65),(1800,1200)),('avant',(0,-1,.16),(1600,1000)),('hauteur',(.6,-1.1,1.55),(1700,1400)),('arriere',(1,1.7,.8),(1600,1100)),('geometrie',(-.8,-1.4,.65),(1600,1100)),('detail_tour',(-1,-1.8,.20),(1400,1200))]:
 cam.location=center+Vector(direction).normalized()*span*3;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();s.render.resolution_x,s.render.resolution_y=res
 rot=cam.rotation_euler.to_matrix().transposed();pro=[rot@(v-center) for v in pts];xmin,xmax=min(v.x for v in pro),max(v.x for v in pro);ymin,ymax=min(v.y for v in pro),max(v.y for v in pro)
 cam.location+=rot.transposed()@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0));cam.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*res[0]/res[1])*1.10
 if name=='detail_tour':
  target=Vector((10,7,13));cam.location=target+Vector(direction).normalized()*span*3;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=40
 bpy.context.view_layer.update();s.view_layers[0].material_override=clay if name=='geometrie' else None;s.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
print('VALIDATED',checks)
