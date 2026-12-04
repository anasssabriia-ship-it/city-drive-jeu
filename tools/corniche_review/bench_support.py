"""Inspect the bench which extends beyond its supporting promenade; suggest a minimal translation."""
import sys,json
from pathlib import Path
import numpy as np
from audit import ROOT,OUT,Ground,document
sys.path.insert(0,str(ROOT/'tools'));from glb_reader import read_meshes
file='assets/corniche_ain_diab_sud.glb';baseline=OUT/'before'/file;meshes=read_meshes(baseline if baseline.exists()else ROOT/file);ground=Ground()
for name in ['cad_promenade','cad_ocre','cad_gazon','cad_bordure_haie']:
 for _,p,idx in meshes[name]:ground.add(p,idx)
_,pos,idx=meshes['cad_bancs'][0];points,inv=np.unique(pos,axis=0,return_inverse=True);parents=np.arange(len(points))
def find(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
for tri in inv[idx]:
 a=find(tri[0]);parents[find(tri[1])]=a;parents[find(tri[2])]=a
groups={}
for i in range(len(points)):groups.setdefault(find(i),[]).append(i)
seats=[points[ids].mean(0)for ids in groups.values()if points[ids,1].min()>.57 and points[ids,1].max()>.69]
base=pos[:,1].min();low=np.unique(pos[pos[:,1]<base+.005],axis=0);unsupported=[v for v in low if ground.height(v[0],v[2])is None];result={'file':file,'unsupported_corners':len(unsupported),'repairs':[]}
if unsupported:
 center=min(seats,key=lambda c:np.linalg.norm(c[[0,2]]-np.mean(unsupported,axis=0)[[0,2]]));mask=np.linalg.norm(pos[:,[0,2]]-center[[0,2]],axis=1)<.97;feet=np.unique(pos[mask&(pos[:,1]<base+.005)],axis=0);best=None
 for dx in np.arange(-1.2,1.21,.1):
  for dz in np.arange(-1.2,1.21,.1):
   if np.hypot(dx,dz)<.01:continue
   heights=[ground.height(p[0]+dx,p[2]+dz)for p in feet]
   if all(h is not None and -.03<base-h<.015 for h in heights):
    if best is None or dx*dx+dz*dz<best[0]:best=(dx*dx+dz*dz,dx,dz)
 if best:result['repairs'].append({'center_world':center.tolist(),'translation_world':[float(best[1]),0,float(best[2])],'vertices':int(mask.sum()),'source_unsupported_corners':len(unsupported),'support_foot_corners_after':len(feet)})
(OUT/'bench-support.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
