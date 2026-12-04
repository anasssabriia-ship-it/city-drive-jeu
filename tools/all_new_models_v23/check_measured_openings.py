"""Independent ray checks for every newly measured opening, not just a sample."""
from pathlib import Path
import json,sys,argparse
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/all_new_models_v23';jobs=json.loads((Path(__file__).parent/'jobs.json').read_text())
ap=argparse.ArgumentParser();ap.add_argument('--key');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
for j in jobs:
 if args.key and j['key']!=args.key:continue
 if j.get('mode')=='local_revision':continue
 key=j['key'];folder=OUT/key;ann=json.loads((folder/'facade_annotations.json').read_text());probes=[]
 if key=='hotel_bellevue':
  for name,c in ann.items():
   for a,b in c['intervals']:
    upper='haut' in name
    if c['plane']=='front':probes.append(([7.6+9.95*(a+b)/2,-1,8.3 if upper else 5.1],[0,1,0],2))
    else:probes.append(([19,.5+16.6*(a+b)/2,8.3 if upper else 5.1],[-1,0,0],2))
 elif key=='la_croisette':
  scale=ann['metres_per_pixel']
  for group in ('ground','upper'):
   for a,y,b,d in ann[group]:probes.append(([((a+b)/2-30)*scale,-1,(414-(y+d)/2)*scale],[0,1,0],3))
 elif key=='restaurant_gusto':
  for a,b in ann['world_ranges']:probes.append(([(a+b)/2,-1,6],[0,1,0],2))
 elif key=='ilot_commercial_lachbal':
  for a,b in ann['world_ranges']:probes.append(([(a+b)/2,1,10],[0,1,0],2.5))
 elif key=='anfa_place':
  for a,b in ann['world_ranges']:
   for z in (3,8):probes.append(([(a+b)/2,-2,z],[0,1,0],3))
 elif key=='hotel_val_anfa':
  sx,sz=ann['scale_x'],ann['scale_z']
  for t,d in ann['rows']:
   for a,b in ann['wing_ranges']+[ann['centre_range']]:probes.append(([((a+b)/2-195)*sx,-1,(355-(t+d)/2)*sz],[0,1,0],2))
 elif key=='michwate_fes':
  sx=ann['front_width_m']/ann['front_width_px']
  for a,t,b,d in ann['ground']:probes.append(([((a+b)/2-ann['front_origin_x'])*sx,-1,2],[0,1,0],2))
  for n,w in enumerate(ann['upper']):
   l,t,r,d=w['plane'];a,y,b,bb=w['rect'];lo,hi=w['world_x'];z0,z1=w['world_z'];x=lo+(hi-lo)*((a+b)/2-l)/(r-l);z=z0+(z1-z0)*(d-(y+bb)/2)/(d-t);probes.append(([x,(3 if n==0 else 1.7)-.8,z],[0,1,0],1.5))
 elif key=='residence_toits_rouges':
  for a,t,b,d in ann['windows']:probes.append(([((a+b)/2-ann['front_origin_x'])*ann['metres_per_pixel'],-1,2],[0,1,0],2))
 elif key=='complexe_terrasses':
  for level,cfg in ann['levels'].items():
   fy,z=(6,(8.7+11.25)/2) if level=='2' else (9.5,(12.2+14.25)/2)
   for a,b in cfg['world_ranges']:probes.append(([(a+b)/2,fy-1,z],[0,1,0],2))
 if not probes:raise ValueError('Missing measured ray cases for '+key)
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(folder/j['glb']));bpy.context.view_layer.update();wall=next(o for o in bpy.context.scene.objects if o.type=='MESH' and o.name=='Murs');tree=BVHTree.FromPolygons([wall.matrix_world@v.co for v in wall.data.vertices],[list(p.vertices) for p in wall.data.polygons]);bad=[n for n,(p,d,length) in enumerate(probes) if tree.ray_cast(Vector(p),Vector(d),length)[0] is not None];assert not bad,(key,bad)
 v=json.loads((folder/'validation.json').read_text());v['checks']['toutes_baies_mesurees_percees']=True;v['measured_opening_ray_count']=len(probes);(folder/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print('MEASURED_OPENINGS_OK',key,len(probes),flush=True)
