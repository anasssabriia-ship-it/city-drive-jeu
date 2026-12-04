"""Reimport the exported asset, verify apertures, then render inspection views."""
from pathlib import Path
import sys,json,struct,math,hashlib
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'assets/models_touche_claude'
BACKUP=ROOT/'render-backups/trois_batiments_refinement_20261111/before'
COMPARE=ROOT/'comparaisons/trois_batiments_refinement_20261111'

def render(key,quick=False,before=False):
 asset=BACKUP/key if before else OUT/(key+'_refine')
 path=asset/(key+('_claude.glb' if before else '_refine.glb'));info=json.loads((asset/'model_info.json').read_text())
 out=COMPARE/key/'avant' if before else OUT/(key+'_refine')
 out.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(path))
 objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];points=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
 low=Vector(tuple(min(v[i] for v in points) for i in range(3)));high=Vector(tuple(max(v[i] for v in points) for i in range(3)));center=(low+high)/2;size=high-low
 def bvh(group=None):
  vertices=[];faces=[]
  for ob in objects:
   if group:
    if not ob.name.startswith(group):continue
   elif not ob.name.startswith(('Murs','Mur_','Pignons','Facade_arriere','Poteaux','Dalles','Poutres','Lame','Fond_hall','Socle','Parpaings_pignon','Fondations','Bloc_gauche_facade','Bloc_gauche_pignon','Pignon_droit','Mur_beton','Refine_Lame')):continue
   n=len(vertices);vertices.extend(ob.matrix_world@v.co for v in ob.data.vertices);faces.extend(tuple(n+i for i in p.vertices) for p in ob.data.polygons)
  return BVHTree.FromPolygons(vertices,faces)
 solid=bvh();checks={}
 for probe in info['ray_checks']:
  tree=bvh(probe['only_group']) if probe.get('only_group') else solid
  hit=tree.ray_cast(Vector(probe['origin']),Vector(probe['direction']),probe['max_distance'])[0]
  expected=probe['expect'].startswith('hit');checks[probe['name']]={'passed':(hit is not None)==expected,'hit':list(hit) if hit is not None else None,'expected':probe['expect']}
 raw=path.read_bytes();length=struct.unpack_from('<I',raw,12)[0];gltf=json.loads(raw[20:20+length])
 checks['textures_embarquees']={'passed':all('bufferView' in im for im in gltf.get('images',[]))}
 checks['textures_2048_max']={'passed':all(max(im.size)<=2048 for im in bpy.data.images if im.type=='IMAGE')}
 checks['sans_extension_obligatoire']={'passed':not gltf.get('extensionsRequired')}
 checks['bounds_conserves']={'passed':all(abs(low[i]-info['bounds_blender'][0][i])<.002 and abs(high[i]-info['bounds_blender'][1][i])<.002 for i in range(3))}
 checks['geometrie_finie']={'passed':all(all(math.isfinite(x) for x in v.co) for ob in objects for v in ob.data.vertices)}
 source_meta=json.loads((BACKUP/'sources.json').read_text())[key]
 checks['source_claude_intacte']={'passed':hashlib.sha256((ROOT/source_meta['source']).read_bytes()).hexdigest()==source_meta['sha256']}
 original_raw=(BACKUP/key/(key+'_claude.glb')).read_bytes();original_gltf=json.loads(original_raw[20:20+struct.unpack_from('<I',original_raw,12)[0]])
 current_mats={m['name']:m for m in gltf.get('materials',[])}
 lost=[m['name'] for m in original_gltf.get('materials',[]) if m['name'] in current_mats and 'baseColorTexture' in m.get('pbrMetallicRoughness',{}) and 'baseColorTexture' not in current_mats[m['name']].get('pbrMetallicRoughness',{})]
 checks['textures_source_conservees']={'passed':not lost,'textures_perdues':lost}
 if key=='immeuble_courbe_contemporain':
  panels=[m for m in gltf['materials'] if 'perfore' in m['name'].lower()]
  checks['perforations_alpha_mask']={'passed':bool(panels) and all(m.get('alphaMode')=='MASK' and m.get('alphaCutoff')==.5 for m in panels)}
 report={'checks':checks,'passed':all(item['passed'] for item in checks.values()),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'embedded_images':len(gltf.get('images',[])),'bounds_after_reimport':[list(low),list(high)]}
 (out/'validation.json').write_text(json.dumps(report,indent=2));print('VALIDATION',key,report['passed'],flush=True)
 if not report['passed']:print(json.dumps(checks,indent=2),flush=True);raise RuntimeError('Architectural validation failed')
 # Fit both variants to the same union bounds, independent of foliage changes.
 original_info=json.loads((BACKUP/key/'model_info.json').read_text());refined_info=json.loads((OUT/(key+'_refine')/'model_info.json').read_text())
 fit_low=Vector(tuple(min(original_info['bounds_blender'][0][i],refined_info['bounds_blender'][0][i]) for i in range(3)))
 fit_high=Vector(tuple(max(original_info['bounds_blender'][1][i],refined_info['bounds_blender'][1][i]) for i in range(3)))
 points=[Vector((x,y,z)) for x in [fit_low.x,fit_high.x] for y in [fit_low.y,fit_high.y] for z in [fit_low.z,fit_high.z]]
 center=(fit_low+fit_high)/2;size=fit_high-fit_low
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=20;scene.cycles.use_denoising=True;scene.cycles.device='CPU';scene.render.threads_mode='FIXED';scene.render.threads=4
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
 scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True;nodes=scene.world.node_tree.nodes;links=scene.world.node_tree.links
 ambient=nodes.get('Background');ambient.inputs['Color'].default_value=(.70,.79,1,1);ambient.inputs['Strength'].default_value=.55
 camera_bg=nodes.new('ShaderNodeBackground');camera_bg.inputs['Color'].default_value=(1,1,1,1);camera_bg.inputs['Strength'].default_value=1
 lp=nodes.new('ShaderNodeLightPath');mix=nodes.new('ShaderNodeMixShader');links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);links.new(ambient.outputs[0],mix.inputs[1]);links.new(camera_bg.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],nodes.get('World Output').inputs[0])
 bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=2.8;sun.data.angle=math.radians(14);sun.rotation_euler=Vector((.55,.6,-1)).to_track_quat('-Z','Y').to_euler()
 bpy.ops.mesh.primitive_plane_add(size=max(size)*12,location=(center.x,center.y,-.022));ground=bpy.context.object;mat=bpy.data.materials.new('Sol studio');mat.diffuse_color=(.77,.77,.75,1);ground.data.materials.append(mat)
 bpy.ops.object.camera_add();camera=bpy.context.object;scene.camera=camera;camera.data.lens=52;camera.data.clip_end=1500
 views=['perspective','detail'] if quick else ['perspective','face','droite','gauche','arriere','aerien','detail']
 manifest=[]
 for view in views:
  scene.render.resolution_x=1440 if view in ['perspective','aerien'] else 1100;scene.render.resolution_y=1080 if view in ['perspective','aerien'] else 1000
  aspect=scene.render.resolution_x/scene.render.resolution_y;target=center.copy();span=max(size)
  camera.data.type='PERSP';camera.data.lens=52
  if view=='perspective':
   camera.location=target+Vector((-.98,-1.90,.38))*span*.76
  elif view=='aerien':camera.location=target+Vector((.90,-1.2,1.45))*span*.85
  elif view in ['face','arriere','droite','gauche']:
   camera.data.type='ORTHO';axis=0 if view in ['droite','gauche'] else 1;sign=1 if view in ['arriere','droite'] else -1
   camera.location=target.copy();camera.location[axis]+=sign*span*3
   camera.data.ortho_scale=max(size[1 if axis==0 else 0],size.z*aspect)*1.13
  else:
   if key=='hotel_balcons_reference':target=Vector((0,-.8,3.15));camera.location=target+Vector((-12,-20,7));camera.data.lens=48
   elif key=='go_deep_chantier':target=Vector((20.8,2,5.7));camera.location=target+Vector((15,-20,7));camera.data.lens=50
   else:target=Vector((9.4,-.4,9.0));camera.location=target+Vector((11,-17,5));camera.data.lens=60
  camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
  if view in ['perspective','aerien']:
   for iteration in range(30):
    projected=[world_to_camera_view(scene,camera,p) for p in points]
    if all(.045<q.x<.955 and .045<q.y<.955 for q in projected):break
    camera.location=target+(camera.location-target)*1.055;camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
  name='detail_entree' if view=='detail' and key=='hotel_balcons_reference' else 'detail_structure' if view=='detail' and key=='go_deep_chantier' else 'detail_garde_corps' if view=='detail' else view
  scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
  manifest.append({'view':view,'file':name+'.png','camera':list(camera.location),'target':list(target),'type':camera.data.type,'lens':camera.data.lens,'orthographic_scale':camera.data.ortho_scale})
  print('RENDERED',key,name,flush=True)
 (out/'render_manifest.json').write_text(json.dumps(manifest,indent=2))

if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:];render(args[0],quick='--quick' in args,before='--before' in args)
