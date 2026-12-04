"""Independent per-patch ray checks after reimport of native glazing revisions."""
from pathlib import Path
import sys,json,argparse
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[2];O=R/'assets/all_new_models_v23';ap=argparse.ArgumentParser();ap.add_argument('--key');a=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
jobs=json.load(open(Path(__file__).parent/'jobs.json'))
for j in jobs:
 if j.get('mode')!='local_revision' or (a.key and a.key!=j['key']):continue
 d=O/j['key']
 if (d/'_IN_PROGRESS').exists() or not (d/'validation.json').exists():continue
 s=json.load(open(d/'facade_annotations.json'));v=json.load(open(d/'validation.json'));info=json.load(open(d/'model_info.json'))
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(d/j['glb']));bpy.context.view_layer.update();wall=bpy.data.objects.get('Murs') or bpy.data.objects.get('R_Murs');probes=[];bad=[]
 if wall:
  tree=BVHTree.FromPolygons([wall.matrix_world@vert.co for vert in wall.data.vertices],[list(f.vertices) for f in wall.data.polygons])
  for p in s['patches']:
   if p['fixed'] is None:continue
   u=p['axis'];f=1-u;lo,hi,z0,z1=p['bounds'];center=Vector((0,0,(z0+z1)/2));center[u]=(lo+hi)/2;center[f]=p['fixed'];normal=Vector((0,0,0));normal[f]=1 if f==0 else -1
   # Along exactly the native opening's wall plane; the glazing itself is
   # excluded from the wall BVH and must remain recessed in its real hole.
   hit=tree.ray_cast(center+normal*1,-normal,1.15)[0]
   probes.append(p['name'])
   if hit is not None:bad.append(dict(patch=p['name'],point=list(hit)))
  if bad:print('RAY_CONCERNS',j['key'],bad,flush=True)
  v['checks']['ouvertures_natives_conservees']=not bad;v['native_opening_rays']=len(probes);v['native_opening_failures']=bad
 else:
  # Hi3D bodies lack separated wall groups; no claim of a through-wall ray
  # check is made. Their new glass/board surfaces were ray-tested in render.
  v['checks']['surfaces_hi3d_controlees']=all(v['checks'].get('surface_'+p['name']) for p in s.get('hi_panels',[]))
 (d/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print(j['key'],len(probes),'rays',len(bad),'failures',flush=True)
