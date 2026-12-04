"""V2.3 aperture tests and V3 actual-vertex/roof checks on the exported GLB."""
from pathlib import Path
import json,hashlib,struct,math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'assets/models_touche_claude/halle_dents_de_scie'
info=json.loads((OUT/'model_info.json').read_text());spec=json.loads((OUT/'silhouette.json').read_text())['dimensions_estimated_metres'];facade=json.loads((OUT/'facade_annotations.json').read_text())
file=OUT/info['glb'];raw=file.read_bytes();n=struct.unpack_from('<I',raw,12)[0];gltf=json.loads(raw[20:20+n])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(file))
objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
def bvh(names):
 vertices=[];faces=[]
 for name in names:
  ob=objects[name];offset=len(vertices);vertices.extend(ob.matrix_world@v.co for v in ob.data.vertices)
  faces.extend([[offset+v for v in p.vertices] for p in ob.data.polygons])
 return BVHTree.FromPolygons(vertices,faces)
walls=bvh(['Murs','Encadrement_avant','Angles_avant','Pilastres'])
checks={}
for check in info['ray_checks']:
 hit=walls.ray_cast(Vector(check['origin']),Vector(check['direction']),check['length'])[0]
 checks[check['name']]=(hit is not None)==check['hit']
door=bvh(['Portes']);q=facade['door'];mid=(q['y0']+q['y1'])/2
for i,(a,c) in enumerate([(q['y0'],mid),(mid,q['y1'])],1):
 yc=(a+c)/2
 checks[f'fente_porte_{i}_percee']=door.ray_cast(Vector((9.2,yc,2.2)),Vector((-1,0,0)),1.5)[0] is None
 checks[f'vantail_porte_{i}_present']=door.ray_cast(Vector((9.2,yc,.8)),Vector((-1,0,0)),1.5)[0] is not None
roof=bvh(['Toiture_dents_de_scie'])
for i in range(9):
 y=spec['front_depth']+(i+.5)*spec['bay_pitch']
 hit=roof.ray_cast(Vector((0,y,spec['roof_peak']+1)),Vector((0,0,-1)),4)[0]
 checks[f'crete_{i+1:02}_mesuree']=hit is not None and abs(hit.z-spec['roof_peak'])<.04
 y=spec['front_depth']+(i+.1)*spec['bay_pitch'];expected=spec['roof_valley']+.2*(spec['roof_peak']-spec['roof_valley'])
 hit=roof.ray_cast(Vector((0,y,spec['roof_peak']+1)),Vector((0,0,-1)),4)[0]
 checks[f'versant_{i+1:02}_mesure']=hit is not None and abs(hit.z-expected)<.04
points=[o.matrix_world@v.co for o in objects.values() for v in o.data.vertices]
lo=[min(p[k] for p in points) for k in range(3)];hi=[max(p[k] for p in points) for k in range(3)]
expected=info['bounds_blender']
checks['bornes_sommets_reimportes']=all(abs(a-b)<.001 for a,b in zip(lo+hi,expected['min']+expected['max']))
checks['origine_au_sol']=abs(lo[2])<.02
checks['sept_vitres_relevees']=info['window_count']==7 and len(facade['windows'])==7
checks['images_embarquees']=all('bufferView' in im for im in gltf.get('images',[]))
checks['sans_extension_obligatoire']=not gltf.get('extensionsRequired')
checks['moins_de_40_mo']=len(raw)<40_000_000
checks['textures_max_2048']=all(max(im.size)<=2048 for im in bpy.data.images if im.type=='IMAGE' and im.size[0]>0)
checks['geometrie_finie']=all(math.isfinite(v) for p in points for v in p)
report={'checks':checks,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'triangles':sum(len(p.vertices)-2 for o in objects.values() for p in o.data.polygons),
 'actual_bounds_blender':{'min':lo,'max':hi},'embedded_images':len(gltf.get('images',[])),'limitations':'Dimensions and hidden elevations estimated; no previous model to compare footprints against.'}
(OUT/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
failed=[k for k,v in checks.items() if not v]
assert not failed,failed
print('VALIDATED',len(checks),'checks;',report['triangles'],'triangles;',len(raw),'bytes',flush=True)
