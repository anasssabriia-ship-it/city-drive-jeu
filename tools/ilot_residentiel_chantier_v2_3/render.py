"""Verify and render the actual delivered Anfa Place GLB, including details."""
from pathlib import Path
import bpy,json,struct,hashlib,math,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261028/buildings_3d_v2/ilot_residentiel_chantier_v2_3';p=OUT/'ilot_residentiel_chantier_v2_3_3d_v2.glb';raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);info=json.loads((OUT/'model_info.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update();s=bpy.context.scene;meshes=[o for o in s.objects if o.type=='MESH'];checks={}
def tree(name):
 o=next(o for o in meshes if o.name==name);return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[list(f.vertices) for f in o.data.polygons])
wall=tree('Murs')
for c in info['ray_checks']:checks[c['name']]=(wall.ray_cast(Vector(c['origin']),Vector(c['direction']),c['length'])[0] is not None)==c['hit']
structure=[];polys=[]
for ob in meshes:
 if ob.name not in {'Dalles_chantier','Poutres_chantier','Poteaux_chantier','Briques_chantier'}:continue
 off=len(structure);structure.extend([ob.matrix_world@v.co for v in ob.data.vertices]);polys.extend([tuple(off+j for j in f.vertices) for f in ob.data.polygons])
construction=BVHTree.FromPolygons(structure,polys)
checks['chantier_ouvert']=construction.ray_cast(Vector((50,-2,20)),Vector((0,1,0)),7)[0] is None
checks['poteau_beton_present']=construction.ray_cast(Vector((47.3,-2,20)),Vector((0,1,0)),4)[0] is not None
checks['dalle_chantier_presente']=construction.ray_cast(Vector((50,4,32)),Vector((0,0,-1)),5)[0] is not None
checks['panneaux_gradins']=any(o.name=='Panneaux_gradins' for o in meshes);checks['patine_locale']=any(o.name=='Patine_locale' for o in meshes)
checks['silhouette_roof_relevee']=wall.ray_cast(Vector(((450-50)*57.6/1910,-2,(1100-200)*57.6/1910)),Vector((0,1,0)),3)[0] is None
platform=next(o for o in meshes if o.name=='Plateforme_chantier');pp=[platform.matrix_world@Vector(q) for q in platform.bound_box]
checks['plateforme_hauteur_relevee']=abs((max(q.z for q in pp)+min(q.z for q in pp))/2-(1100-490)*57.6/1910)<.05
slabs=next(o for o in meshes if o.name=='Dalles_chantier');levels=sorted(set(round((slabs.matrix_world@v.co).z,2) for v in slabs.data.vertices));gaps=[b-a for a,b in zip(levels,levels[1:]) if b-a>1];checks['etages_chantier_non_uniformes']=max(gaps)-min(gaps)>.6
checks.update(textures_embarquees=all('bufferView' in im for im in g.get('images',[])),sans_extension_obligatoire=not g.get('extensionsRequired'),mats_treillis=any(o.name=='Mats_levage' for o in meshes),plateforme_treillis=any(o.name=='Treillis_plateforme' for o in meshes),volets_geometriques=any(o.name=='Volets' for o in meshes),balcons_presents=any(o.name=='Balcons' for o in meshes),linge_geometrique=any(o.name=='Linge' for o in meshes))
(OUT/'validation.json').write_text(json.dumps(dict(checks=checks,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),images=len(g.get('images',[]))),indent=2)+'\n');assert all(checks.values()),checks
pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box];lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.use_denoising=True;s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100;s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Fond blanc');s.world.use_nodes=True;nt=s.world.node_tree;bg=nt.nodes['Background'];bg.inputs['Strength'].default_value=.6;bg.inputs['Color'].default_value=(1,1,1,1);wb=nt.nodes.new('ShaderNodeBackground');wb.inputs['Color'].default_value=(1,1,1,1);wb.inputs['Strength'].default_value=1;lp=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(wb.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs['Surface'])
for pos,power in [((-1,-1,1.8),2.5),((1,1,1),1.3)]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*span);o=bpy.context.object;o.data.energy=span*span*power;o.data.size=span;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='SUN');o=bpy.context.object;o.data.energy=1.8;o.data.angle=.10;o.rotation_euler=Vector((.45,.7,-1)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=2000;cam.data.sensor_fit='HORIZONTAL'
clay=bpy.data.materials.new('Volumes neutres');clay.use_nodes=True;clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.4,.4,.4,1)
views=[('aligne',(0,-1,0),(2048,1143),((1024-50)*57.6/1910,0,(1100-571.5)*57.6/1910),2048*57.6/1910),('facade',(.12,-1.8,.12),(2200,1450),None,None),('perspective',(.85,-1.8,.48),(2000,1450),None,None),('hauteur',(1,-1.3,1.5),(1800,1500),None,None),('arriere',(.7,1.8,.5),(1800,1300),None,None),('detail_chantier',(.5,-1.8,.22),(1600,1800),(50,1,16),25),('geometrie',(.7,-1.8,.45),(1800,1300),None,None)]
for name,direction,res,focus,width in views:
 if name in {'hauteur','arriere'}:continue
 if '--only' in sys.argv and name!=sys.argv[sys.argv.index('--only')+1]:continue
 vc=Vector(focus) if focus else center;cam.location=vc+Vector(direction).normalized()*span*3;cam.rotation_euler=(vc-cam.location).to_track_quat('-Z','Y').to_euler();s.render.resolution_x,s.render.resolution_y=res
 if width:cam.data.ortho_scale=width
 else:
  rot=cam.rotation_euler.to_matrix().transposed();pro=[rot@(v-vc) for v in pts];xmin,xmax=min(v.x for v in pro),max(v.x for v in pro);ymin,ymax=min(v.y for v in pro),max(v.y for v in pro);cam.location+=rot.transposed()@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0));cam.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*res[0]/res[1])*1.075
 s.view_layers[0].material_override=clay if name=='geometrie' else None;s.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True);print('RENDERED',name,flush=True)
print('VALIDATED',checks)
