"""Detect acute actual outline corners; long/thin triangulation alone is not a defect."""
import sys,json
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/corniche_corners_20261109';sys.path.insert(0,str(ROOT/'tools'));from glb_reader import read_meshes
plan=json.loads((ROOT/'tools/corniche_elargie/route_plan.json').read_text());axis=np.asarray(plan['p']);results=[]
for file in [f'assets/corniche_elargie/route_{k}.glb'for k in range(4)]+['assets/corniche_ain_diab.glb','assets/corniche_ain_diab_sud.glb']:
 for name,parts in read_meshes(ROOT/file).items():
  if not any(s in name for s in ['sidewalk','promenade','rambarde_muret','bordure_haie']):continue
  for material,pos,idx in parts:
   tris=pos[idx];normal=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);length=np.linalg.norm(normal,axis=1);tris=tris[(normal[:,1]>.85*length)&(length>1e-6)]
   if not len(tris):continue
   points,inv=np.unique(np.round(tris[:,:,[0,2]].reshape(-1,2),3),axis=0,return_inverse=True);tri=inv.reshape(-1,3);edges=Counter(tuple(sorted((int(t[i]),int(t[(i+1)%3]))))for t in tri for i in range(3));adj=defaultdict(list)
   for (a,b),count in edges.items():
    if count==1:adj[a].append(b);adj[b].append(a)
   hits=[]
   for i,neighbors in adj.items():
    if len(neighbors)!=2:continue
    a,b=points[neighbors]-points[i];la,lb=np.linalg.norm(a),np.linalg.norm(b)
    if min(la,lb)<.05:continue
    angle=float(np.degrees(np.arccos(np.clip(np.dot(a,b)/(la*lb),-1,1))))
    if angle<85:hits.append({'xy':points[i].tolist(),'angle':angle,'lengths':[float(la),float(lb)],'station':int(np.linalg.norm(axis-points[i],axis=1).argmin())})
   results.append({'file':file,'mesh':name,'material':material,'outline_vertices':len(adj),'sharp_corners':sorted(hits,key=lambda r:r['angle'])})
(OUT/('outline-'+(sys.argv[1]if len(sys.argv)>1 else 'before')+'.json')).write_text(json.dumps(results,indent=2)+'\n')
for row in results:
 if row['sharp_corners']:print(row['file'],row['mesh'],row['material'],len(row['sharp_corners']),json.dumps(row['sharp_corners'][:8]))
