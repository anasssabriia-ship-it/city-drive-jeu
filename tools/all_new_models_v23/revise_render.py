"""Re-import the V2 GLB, validate openings and render the delivered geometry."""
from pathlib import Path
import json,struct,hashlib,math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2]
import sys,argparse
ap=argparse.ArgumentParser();ap.add_argument('--key',required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
OUT=ROOT/'assets/all_new_models_v23'/args.key;specific=json.load(open(OUT/'facade_annotations.json'));info=json.load(open(OUT/'model_info.json'));p=OUT/info['glb'];raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update();meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
used={sl.material.name for ob in meshes for sl in ob.material_slots if sl.material}
expected=[x['name'] for x in specific['patches']+specific.get('hi_panels',[])]
checks=dict(textures_embarquees=all('bufferView' in im for im in g.get('images',[])),sans_extension_obligatoire=not g.get('extensionsRequired'),tous_extraits_affectes=all('V23 '+name in used for name in expected),modifications_effectives=hashlib.sha256(raw).hexdigest()!=specific['source_sha256'],coordonnees_finies=all(math.isfinite(v) for ob in meshes for vert in ob.data.vertices for v in vert.co),reimport_3D_reussi=bool(meshes))
if args.key=='dome_contemporain_v2':checks['consoles_corrigees']=all(-1<(ob.matrix_world@v.co).z<22 for ob in meshes for v in ob.data.vertices)
if args.key in ('opra','bab_atlas'):checks['origine_au_sol']=abs(min((ob.matrix_world@v.co).z for ob in meshes for v in ob.data.vertices))<.01
# A ray must intersect each added glass/board itself after GLB export/reimport.
for rec in info['patches']:
 if 'corners' not in rec:continue
 obj=bpy.data.objects.get('V23 '+rec['name']);assert obj,rec['name'];bv=BVHTree.FromPolygons([obj.matrix_world@v.co for v in obj.data.vertices],[list(f.vertices) for f in obj.data.polygons]);normal=Vector(rec['normal']);center=sum((Vector(v) for v in rec['corners']),Vector())/4;center.z+=info['ground_translation'];checks['surface_'+rec['name']]=bv.ray_cast(center+normal*.5,-normal,1)[0] is not None
(OUT/'validation.json').write_text(json.dumps(dict(checks=checks,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),images=len(g.get('images',[])),patches_verified=len(expected),method=info['method']),indent=2)+'\n');assert all(checks.values()),checks
pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box];lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.render.image_settings.file_format='PNG';s.render.resolution_percentage=100;s.view_settings.view_transform='Standard';s.view_settings.exposure=0
s.world=bpy.data.worlds.new('Fond blanc');s.world.use_nodes=True;nt=s.world.node_tree;bg=nt.nodes['Background'];bg.inputs['Strength'].default_value=.55;bg.inputs['Color'].default_value=(1,1,1,1)
wb=nt.nodes.new('ShaderNodeBackground');wb.inputs['Color'].default_value=(1,1,1,1);wb.inputs['Strength'].default_value=1;lp=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(wb.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs['Surface'])
for pos,power in [((-1,-1,1.8),3),((1,1,1),1.5)]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*span);o=bpy.context.object;o.data.energy=span*span*power;o.data.size=span;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='SUN');o=bpy.context.object;o.data.energy=1.6;o.data.angle=.12;o.rotation_euler=Vector((.4,.7,-1)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.sensor_fit='HORIZONTAL';cam.data.clip_end=1000
clay=bpy.data.materials.new('Controle des volumes');clay.use_nodes=True;clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.4,.4,.4,1)
for name,direction,res in [('facade',specific['direction'],(1400,1000)),('avant',(1,0,.2) if specific.get('hi_panels') else (0,-1,.25),(1200,850)),('hauteur',(1,-1.3,1.8),(1200,1000)),('arriere',(1,1.7,.65),(1200,850)),('geometrie',(1,-1.8,.65),(1200,850))]:
 hide_plants=name=='batiment'
 for ob in meshes:
  ob.hide_render=hide_plants and (ob.name.startswith(('Troncs_','Rachis_','Feuillage_')) or ob.name in {'Palmiers_eventail','Bananiers','Agaves','Haies','Couvre_sol','Arbustes','Sous_bois'})
 viewpts=[ob.matrix_world@Vector(v) for ob in meshes if not ob.hide_render for v in ob.bound_box]
 vlo=Vector([min(v[i] for v in viewpts) for i in range(3)]);vhi=Vector([max(v[i] for v in viewpts) for i in range(3)]);vc=(vlo+vhi)/2
 cam.location=vc+Vector(direction).normalized()*span*3;cam.rotation_euler=(vc-cam.location).to_track_quat('-Z','Y').to_euler();s.render.resolution_x,s.render.resolution_y=res
 rot=cam.rotation_euler.to_matrix().transposed();pro=[rot@(v-vc) for v in viewpts];xmin,xmax=min(v.x for v in pro),max(v.x for v in pro);ymin,ymax=min(v.y for v in pro),max(v.y for v in pro)
 cam.location+=rot.transposed()@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0));cam.data.ortho_scale=max(xmax-xmin,(ymax-ymin)*res[0]/res[1])*1.10
 bpy.context.view_layer.update();s.view_layers[0].material_override=clay if name=='geometrie' else None;s.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
print('VALIDATED',checks)
