"""Verify and render the actual delivered Anfa Place GLB, including details."""
from pathlib import Path
import bpy,json,struct,hashlib,math,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261028/buildings_3d_v2/anfa_place';p=OUT/'anfa_place_3d_v2.glb';raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);info=json.loads((OUT/'model_info.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update();s=bpy.context.scene;meshes=[o for o in s.objects if o.type=='MESH'];checks={}
def tree(name):
 o=next(o for o in meshes if o.name==name);return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[list(f.vertices) for f in o.data.polygons])
wall=tree('Murs')
for c in info['ray_checks']:checks[c['name']]=(wall.ray_cast(Vector(c['origin']),Vector(c['direction']),c['length'])[0] is not None)==c['hit']
deck=tree('Toiture');checks['ouverture_verriere']=deck.ray_cast(Vector((52,36,18)),Vector((0,0,-1)),6)[0] is None;checks['dalle_toiture_solide']=deck.ray_cast(Vector((36,36,18)),Vector((0,0,-1)),6)[0] is not None
checks.update(textures_embarquees=all('bufferView' in im for im in g.get('images',[])),sans_extension_obligatoire=not g.get('extensionsRequired'),chevrons_geometriques=any(o.name=='Chevrons_X' and len(o.data.polygons)>10000 for o in meshes),palmiers_geometriques=any(o.name.startswith('Feuillage_Palmiers') for o in meshes),totem_present=any(o.name=='Totem' for o in meshes),lettres_en_relief=any(o.name=='Enseignes' for o in meshes))
(OUT/'validation.json').write_text(json.dumps(dict(checks=checks,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),images=len(g.get('images',[]))),indent=2)+'\n');assert all(checks.values()),checks
pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box];lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.use_denoising=True;s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100;s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Fond blanc');s.world.use_nodes=True;nt=s.world.node_tree;bg=nt.nodes['Background'];bg.inputs['Strength'].default_value=.6;bg.inputs['Color'].default_value=(1,1,1,1);wb=nt.nodes.new('ShaderNodeBackground');wb.inputs['Color'].default_value=(1,1,1,1);wb.inputs['Strength'].default_value=1;lp=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(wb.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs['Surface'])
for pos,power in [((-1,-1,1.8),2.5),((1,1,1),1.3)]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*span);o=bpy.context.object;o.data.energy=span*span*power;o.data.size=span;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='SUN');o=bpy.context.object;o.data.energy=1.8;o.data.angle=.10;o.rotation_euler=Vector((.45,.7,-1)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=2000;cam.data.sensor_fit='HORIZONTAL'
clay=bpy.data.materials.new('Volumes neutres');clay.use_nodes=True;clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.4,.4,.4,1)
views=[('facade',(.45,-1.8,.10),(2800,600),None,None),('entree',(1,-.35,.30),(2000,1300),(144,47,6),74),('hauteur',(1,-1.3,1.65),(2200,1700),None,None),('arriere',(.9,1.5,.55),(2200,1400),None,None),('detail_parement',(.9,-1.5,.35),(1600,1200),(136,0,6),37),('geometrie',(.7,-1.8,.6),(1800,1200),None,None)]
for name,direction,res,focus,width in views:
 if '--only' in sys.argv and name!=sys.argv[sys.argv.index('--only')+1]:continue
 vc=Vector(focus) if focus else center;cam.location=vc+Vector(direction).normalized()*span*3;cam.rotation_euler=(vc-cam.location).to_track_quat('-Z','Y').to_euler();s.render.resolution_x,s.render.resolution_y=res
 if width:cam.data.ortho_scale=width
 else:
  rot=cam.rotation_euler.to_matrix().transposed();pro=[rot@(v-vc) for v in pts];xmin,xmax=min(v.x for v in pro),max(v.x for v in pro);ymin,ymax=min(v.y for v in pro),max(v.y for v in pro);cam.location+=rot.transposed()@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0));cam.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*res[0]/res[1])*1.075
 s.view_layers[0].material_override=clay if name=='geometrie' else None;s.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True);print('RENDERED',name,flush=True)
print('VALIDATED',checks)
