import unittest,json,sys,struct,hashlib
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'render-backups/corniche_corners_20261109';BASE=OUT/'before_assets';sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'tools/corniche_corners'))
from glb_reader import read_meshes,_accessor
from frame import north_frame

def glb(file):
 raw=file.read_bytes();n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n]),raw[28+n:28+n+struct.unpack_from('<I',raw,20+n)[0]]
def outline(parts):
 tris=np.concatenate([p[i]for _,p,i in parts]);pts,inv=np.unique(np.round(tris[:,:,[0,2]].reshape(-1,2),4),axis=0,return_inverse=True);edges=Counter(tuple(sorted((int(t[k]),int(t[(k+1)%3]))))for t in inv.reshape(-1,3)for k in range(3));adj=defaultdict(list)
 for (a,b),n in edges.items():
  if n==1:adj[a].append(b);adj[b].append(a)
 return pts,adj
class CornerCorrections(unittest.TestCase):
 def test_inside_offset_no_longer_runs_backwards_and_street_edge_is_fixed(self):
  plan=json.loads((ROOT/'tools/corniche_ain_diab_plan.json').read_text());old,new,length,info=north_frame(plan);self.assertEqual(info['folded_segments_before'],7);self.assertEqual(info['folded_segments_after'],0)
  for u in np.arange(0,length,.5):
   np.testing.assert_allclose(new(u,0),old(u,0),atol=1e-9)
   if u<info['u_start']or u>info['u_end']:np.testing.assert_allclose(new(u,15.5),old(u,15.5),atol=1e-9)
  for u in [info['u_start'],info['u_end']]:np.testing.assert_allclose(new(u,15.5),old(u,15.5),atol=1e-9)
 def test_sidewalk_nose_has_a_real_round_arc_and_its_solid_footprint_is_preserved(self):
  file='assets/corniche_elargie/route_2.glb';before=read_meshes(BASE/file);after=read_meshes(ROOT/file);oldfloor=[p for p in before['sidewalks_2']if p[0]=='ce_trottoir'];newfloor=[p for p in after['sidewalks_2']if p[0]=='ce_trottoir'];pts,adj=outline(oldfloor);i=int(np.linalg.norm(pts-[-4102.264,988.093],axis=1).argmin());c=pts[i];v=pts[adj[i]]-c;length=np.linalg.norm(v,axis=1);v/=length[:,None];angle=np.arccos(v[0]@v[1]);self.assertLess(np.degrees(angle),25)
  newpts,newadj=outline(newfloor);near=newpts[np.linalg.norm(newpts-c,axis=1)<3];self.assertGreater(np.linalg.norm(near-c,axis=1).min(),1.4)
  curved=0
  for k,n in newadj.items():
   if len(n)!=2 or np.linalg.norm(newpts[k]-c)>2.05:continue
   a,b=newpts[n]-newpts[k];ang=np.degrees(np.arccos(np.clip(a@b/(np.linalg.norm(a)*np.linalg.norm(b)),-1,1)));self.assertGreater(ang,145);curved+=1
  self.assertGreaterEqual(curved,11)
  region=box(c[0]-3,c[1]-3,c[0]+3,c[1]+3)
  def footprint(meshes):
   polygons=[]
   for name,parts in meshes.items():
    if name not in ['sidewalks_2','roads_secondary_2']:continue
    for _,p,idx in parts:
     for t in p[idx]:
      normal=np.cross(t[1]-t[0],t[2]-t[0])
      if normal[1]>.9*np.linalg.norm(normal)and normal[1]>1e-9:
       poly=Polygon(t[:,[0,2]])
       if poly.intersects(region):polygons.append(poly.intersection(region))
   return unary_union(polygons)
  self.assertLess(footprint(before).symmetric_difference(footprint(after)).area,.015)
 def test_last_south_railing_cell_does_not_jump_across_the_promenade(self):
  f='assets/corniche_ain_diab_sud.glb'
  def longest(path):
   values=[]
   for name,parts in read_meshes(path).items():
    if name!='cad_rambarde_muret':continue
    for _,p,idx in parts:
     t=p[idx][:,:,[0,2]]
     for k in range(3):values.extend(np.linalg.norm(t[:,k]-t[:,(k+1)%3],axis=1))
   return max(values)
  self.assertGreater(longest(BASE/f),25);self.assertLess(longest(ROOT/f),6)
 def test_authored_materials_images_and_rigid_furniture_remain_intact(self):
  for f in ['assets/corniche_ain_diab.glb','assets/corniche_ain_diab_sud.glb','assets/corniche_elargie/route_2.glb']:
   before,old=glb(BASE/f);after,new=glb(ROOT/f);self.assertEqual(before['materials'],after['materials']);self.assertEqual(before['nodes'],after['nodes']);self.assertEqual(len(before['meshes']),len(after['meshes']))
   for image in before.get('images',[]):
    view=before['bufferViews'][image['bufferView']];nv=after['bufferViews'][image['bufferView']];self.assertEqual(old[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']],new[nv.get('byteOffset',0):nv.get('byteOffset',0)+nv['byteLength']])
   for mesh,m in zip(before['meshes'],after['meshes']):
    if mesh.get('name')not in ['cad_bancs','cad_lampes_poteaux','cad_lampes_tetes','cad_lampadaires','cad_poubelles','cad_boules_inox']:continue
    for a,b in zip(mesh['primitives'],m['primitives']):
     for name,ai in a['attributes'].items():np.testing.assert_array_equal(_accessor(before,old,ai),_accessor(after,new,b['attributes'][name]))
 def test_geometry_is_finite_and_no_zero_area_faces_remain(self):
  for file in ['assets/corniche_ain_diab.glb','assets/corniche_ain_diab_sud.glb','assets/corniche_elargie/route_2.glb']:
   for name,parts in read_meshes(ROOT/file).items():
    for _,p,idx in parts:
     self.assertTrue(np.isfinite(p).all(),name);t=p[idx];area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2;self.assertGreater(area.min(),1e-10,(file,name))
 def test_installed_compressed_and_distant_variants_are_current(self):
  sources=json.loads((ROOT/'assets/ktx2_sources.json').read_text());lods=json.loads((ROOT/'assets/building_lods/index.json').read_text())
  for file in ['assets/corniche_ain_diab.glb','assets/corniche_ain_diab_sud.glb','assets/corniche_elargie/route_2.glb']:
   self.assertEqual(sources[file],hashlib.sha1((ROOT/file).read_bytes()).hexdigest());j,b=glb(ROOT/file);kj,kb=glb(ROOT/file.replace('.glb','.k.glb'))
   for m,n in zip(j['meshes'],kj['meshes']):
    for p,q in zip(m['primitives'],n['primitives']):
     for name,ai in p['attributes'].items():np.testing.assert_array_equal(_accessor(j,b,ai),_accessor(kj,kb,q['attributes'][name]))
     np.testing.assert_array_equal(_accessor(j,b,p['indices']),_accessor(kj,kb,q['indices']))
   if file in lods:self.assertEqual(lods[file]['sourceSha256'],hashlib.sha256((ROOT/file).read_bytes()).hexdigest())
if __name__=='__main__':unittest.main()
