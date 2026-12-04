"""Reimport and validate measured facades, actual wood gaps and solid walls."""
from pathlib import Path
import json,struct,hashlib,math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'assets/models_touche_claude/kosakura'
info=json.loads((OUT/'model_info.json').read_text());spec=json.loads((OUT/'silhouette.json').read_text());F=json.loads((OUT/'facade_annotations.json').read_text())['openings']
raw=(OUT/info['glb']).read_bytes();n=struct.unpack_from('<I',raw,12)[0];gltf=json.loads(raw[20:20+n])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(OUT/info['glb']))
objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
def bvh(names):
 points=[];faces=[]
 for name in names:
  ob=objects[name];start=len(points);points.extend(ob.matrix_world@v.co for v in ob.data.vertices);faces.extend([[start+k for k in p.vertices] for p in ob.data.polygons])
 return BVHTree.FromPolygons(points,faces)
walls=bvh(['Murs','Soubassements']);checks={}
for v in F:
 out=-1 if v['fixed']==0 else 1
 hit=walls.ray_cast(Vector(((v['a']+v['b'])/2,v['fixed']+out*1.2,(v['z0']+v['z1'])/2)),Vector((0,-out,0)),1.8)[0]
 checks[v['id']+'_percee']=hit is None
for c in info['ray_checks']:
 hit=walls.ray_cast(Vector(c['origin']),Vector(c['direction']),c['length'])[0]
 checks[c['name']]=(hit is not None)==c['hit']
checks['mur_arriere_plein']=walls.ray_cast(Vector((-10,12.9,4)),Vector((0,-1,0)),1.8)[0] is not None
wood=bvh(['Bardage_lames']);pitch=(11.7-1.2)/(int((11.7-1.2)/.065))
y=1.2+pitch*17
checks['lame_bois_solide']=wood.ray_cast(Vector((13.2,y,5)),Vector((-1,0,0)),2)[0] is not None
checks['interstice_bois_reel']=wood.ray_cast(Vector((13.2,y+pitch/2,5)),Vector((-1,0,0)),2)[0] is None
foundation=bvh(['Noyau_bois'])
checks['socle_volume_bois_present']=foundation.ray_cast(Vector((13.2,5,.3)),Vector((-1,0,0)),1.5)[0] is not None
checks['retour_haut_bois_habille']=wood.ray_cast(Vector((7.8,1.2+pitch*40,8.9)),Vector((1,0,0)),1.2)[0] is not None
checks['six_baies_etage']=len([v for v in F if v['kind']=='upper'])==6
checks['quatre_baies_basses']=len([v for v in F if v['kind']=='display'])==4
checks['deux_acces_frontaux']=len([v for v in F if v['kind'] in ['main_door','side_door']])==2
checks['quatre_fenetres_arriere_grillees']=len([v for v in F if v['kind']=='barred'])==4 and 'Grilles_arriere' in objects
checks['lettres_en_geometrie']='Lettres_relief' in objects and len(objects['Lettres_relief'].data.polygons)>500
checks['logos_en_geometrie']='Logos_relief' in objects and len(objects['Logos_relief'].data.polygons)>500
checks['profondeur_lettres_16cm']=info['letter_depth']>=.15
points=[o.matrix_world@v.co for o in objects.values() for v in o.data.vertices]
lo=[min(p[k] for p in points) for k in range(3)];hi=[max(p[k] for p in points) for k in range(3)]
expected=info['bounds_blender'];checks['bornes_sommets_reimportes']=all(abs(a-b)<.001 for a,b in zip(lo+hi,expected['min']+expected['max']))
checks['sol_trottoir_14cm']=abs(lo[2]+.14)<.015
checks['images_embarquees']=all('bufferView'in im for im in gltf.get('images',[]))
checks['textures_max_2048']=all(max(im.size)<=2048 for im in bpy.data.images if im.type=='IMAGE' and im.size[0]>0)
checks['sans_extension_obligatoire']=not gltf.get('extensionsRequired')
checks['moins_de_40mo']=len(raw)<40_000_000
checks['geometrie_finie']=all(math.isfinite(v) for p in points for v in p)
report={'checks':checks,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'triangles':sum(len(p.vertices)-2 for o in objects.values() for p in o.data.polygons),
 'actual_bounds_blender':{'min':lo,'max':hi},'embedded_images':len(gltf.get('images',[])),
 'dimensions_note':'24 m complete frontage is approximate. Main white volume 8.5 m; wood screen estimated at 9.3 m. Depth estimated.'}
(OUT/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
failed=[k for k,v in checks.items() if not v];assert not failed,failed
print('VALIDATED',len(checks),'checks;',report['triangles'],'triangles;',len(raw),'bytes',flush=True)
