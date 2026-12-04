"""Actual GLB geometry and furniture review; no Electron runtime is simulated."""
from pathlib import Path
import sys,json,struct,math
from collections import defaultdict,Counter
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'tools/corniche_elargie'))
from glb_reader import read_meshes
from geometry import road_boundaries
OUT=ROOT/'render-backups/corniche_review_20261109';OUT.mkdir(exist_ok=True)
SURFACES=['assets/corniche_ain_diab.glb','assets/corniche_ain_diab_sud.glb']
TARGETS={'cad_bancs','cad_lampes_poteaux','cad_lampes_tetes','cad_rambarde_montants','cad_rambarde_tubes','cad_boules_inox','cad_lampadaires','cad_poubelles'}
def document(file):
 raw=Path(file).read_bytes();return json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
class Ground:
 def __init__(self):self.grid=defaultdict(list);self.parts=[]
 def add(self,positions,indices):
  tris=positions[indices];norm=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);length=np.linalg.norm(norm,axis=1);tris=tris[(norm[:,1]>length*.7)&(length>1e-9)]
  for tri in tris:
   i=len(self.parts);self.parts.append(tri);lo=np.floor(tri[:,[0,2]].min(0)/10).astype(int);hi=np.floor(tri[:,[0,2]].max(0)/10).astype(int)
   for x in range(lo[0],hi[0]+1):
    for z in range(lo[1],hi[1]+1):self.grid[x,z].append(i)
  self.tris=np.asarray(self.parts)
 def height(self,x,z):
  ids=self.grid.get((math.floor(x/10),math.floor(z/10)),[])
  if not ids:return None
  t=self.tris[ids];a=t[:,0];v0=t[:,1]-a;v1=t[:,2]-a;q=np.array([x,z])-a[:,[0,2]];det=v0[:,0]*v1[:,2]-v1[:,0]*v0[:,2];valid=np.abs(det)>1e-10
  u=np.divide(q[:,0]*v1[:,2]-v1[:,0]*q[:,1],det,out=np.zeros(len(t)),where=valid);v=np.divide(v0[:,0]*q[:,1]-q[:,0]*v0[:,2],det,out=np.zeros(len(t)),where=valid)
  hit=valid&(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)
  if not hit.any():return None
  return float(np.max((a[:,1]+u*v0[:,1]+v*v1[:,1])[hit]))
def main():
 road=Ground();furniture=[];models=[]
 for k in range(4):
  for name,parts in read_meshes(ROOT/f'assets/corniche_elargie/route_{k}.glb').items():
   if name.startswith('roads_'):
    for _,pos,idx in parts:road.add(pos,idx)
 plan=json.loads((ROOT/'tools/corniche_elargie/route_plan.json').read_text());sea,land,side,_=road_boundaries(plan);holes=[];samples=0;heights=[]
 for i in range(plan['start']+2,plan['end']-2,2):
  for across in [.04,.125,.375,.625,.875,.96]:
   point=sea[i]*(1-across)+land[i]*across;y=road.height(*point);samples+=1
   if y is None:holes.append({'station_m':plan['u'][i],'across':across,'point':point.tolist()})
   else:heights.append(y)
 for file in SURFACES:
  j=document(ROOT/file);meshes=read_meshes(ROOT/file);ground=Ground()
  for name,parts in meshes.items():
   if name in ['cad_promenade','cad_ocre','cad_gazon','cad_bordure_haie']:
    for _,pos,idx in parts:ground.add(pos,idx)
  for mesh in j['meshes']:
   if mesh.get('name')not in TARGETS:continue
   for p in mesh['primitives']:
    mat=j['materials'][p['material']];furniture.append({'file':file,'mesh':mesh['name'],'material':mat['name'],'vertices':j['accessors'][p['attributes']['POSITION']]['count'],'uv_missing':'TEXCOORD_0'not in p['attributes'],'textured':'baseColorTexture'in mat.get('pbrMetallicRoughness',{}),'roughness':mat.get('pbrMetallicRoughness',{}).get('roughnessFactor',1)})
  # Feet of the benches: test their low vertices against actual paving/lawns.
  supports=[]
  for name in ['cad_bancs','cad_lampes_poteaux','cad_poubelles']:
   _,pos,idx=meshes[name][0];base=float(pos[:,1].min());points=np.unique(np.round(pos[pos[:,1]<base+.005][:,[0,2]],3),axis=0);unsupported=[];error=[]
   for x,z in points:
    y=ground.height(x,z)
    if y is None:unsupported.append([float(x),float(z)])
    else:error.append(base-y)
   supports.append({'mesh':name,'base_samples':len(points),'outside_paving':len(unsupported),'outside_points':unsupported[:12],'max_ground_gap_m':max(error,default=0),'min_ground_gap_m':min(error,default=0)})
  models.append({'file':file,'supports':supports})
 result={'scope':__doc__,'route_length_m':plan['u'][plan['end']]-plan['u'][plan['start']],'road_samples':samples,'road_holes':holes,'road_heights_m':[min(heights),max(heights)],'furniture':furniture,'models':models,'electron':'launch failed: sandbox_host_linux shutdown Operation not permitted; no full-game visual or FPS claim'}
 label=sys.argv[1]if len(sys.argv)>1 else 'audit';(OUT/f'{label}.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'samples':samples,'holes':len(holes),'missing_uv':sum(p['uv_missing']for p in furniture),'supports':models},indent=2))
if __name__=='__main__':main()
