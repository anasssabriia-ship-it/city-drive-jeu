import json, math, shutil, sys
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, MultiPoint, shape, mapping
from shapely.ops import unary_union

ROOT=Path(r'C:\dev\game')
sys.path.insert(0,str(ROOT/'tools/zone24'))
from glb_monde import triangles
NEW_SRC=Path(r'C:\Users\anass\Pictures\agentic_0003_pack_glb_model (4).glb')
OLD_SRC=ROOT/'resultats_codex/agentic_0002_pack_usdz_model/agentic_0002_pack_usdz_model_textured.glb'
NEW1='assets/bourgogne3/agentic_0003.glb'
NEW2='assets/bourgogne4/agentic_0003.glb'
OLD3='assets/bourgogne2/agentic_0002_textured.glb'
for rel,src in [(NEW1,NEW_SRC),(NEW2,NEW_SRC),(OLD3,OLD_SRC)]: shutil.copy2(src,ROOT/rel)

# Convert point lists into right-angle aligned basis vectors, retaining the drawn two legs.
def unit(v):
 v=np.asarray(v,float); return v/np.linalg.norm(v)
def intersect(a,b,c,d):
 u=np.asarray(b,float)-a; v=np.asarray(d,float)-c
 t,s=np.linalg.solve(np.column_stack([u,-v]),np.asarray(c,float)-a)
 return np.asarray(a,float)+t*u

def geo_info(path):
 t=triangles(str(path)).reshape(-1,3)
 lo=t.min(0); hi=t.max(0)
 return t,lo,hi
new_tri,nlo,nhi=geo_info(ROOT/NEW1)
old_tri,olo,ohi=geo_info(ROOT/OLD3)

# corner, axis ray 1, axis ray 2, target side lengths, target building height.
# #1 elbow is point 2; #2 is the intersection of the two long traced sides (the short segment is its chamfer);
# #3 elbow is point 2.
P1=[[-508.9114728533337,484.9467249617952],[-510.84198057329166,468.4301589132659],[-497.97192910690524,466.9286529088542]]
P2=[[-512.7724882932497,408.584419594569],[-508.4824711377875,424.67198392755205],[-503.3344505512329,426.60249164751],[-490.6788999426196,424.2429822120058]]
P3=[[-485.27782059046234,664.9674591439996],[-483.4331182570946,647.7502373659008],[-458.52963675663045,643.7533823102708]]
q2=intersect(P2[0],P2[1],P2[2],P2[3])

def build_record(path,local_tri,lo,hi,corner,ray1,ray2,height,zone,url):
 ray1=np.asarray(ray1,float); ray2=np.asarray(ray2,float); c=np.asarray(corner,float)
 L1=float(np.linalg.norm(ray1)); L2=float(np.linalg.norm(ray2)); sy=height/max(1e-8,hi[1]-lo[1])
 bottom=local_tri[local_tri[:,1] <= lo[1]+0.28][:,[0,2]]
 if len(bottom)<3: bottom=local_tri[:,[0,2]]
 hull=MultiPoint(bottom).convex_hull; verts=np.asarray(hull.exterior.coords)[:-1]
 target_angle=math.degrees(math.acos(float(np.clip(np.dot(unit(ray1),unit(ray2)),-1,1))))
 choices=[]
 for i,v in enumerate(verts):
  edges=[verts[i-1]-v,verts[(i+1)%len(verts)]-v]
  local_angle=math.degrees(math.acos(float(np.clip(np.dot(unit(edges[0]),unit(edges[1])),-1,1))))
  for order in ((0,1),(1,0)):
   B=np.column_stack((unit(ray1) if order[0]==0 else unit(ray2),unit(ray1) if order[1]==0 else unit(ray2)))
   E=np.column_stack((unit(edges[0]),unit(edges[1])))
   D=B@np.linalg.inv(E)
   if np.linalg.det(D)>1e-7:
    choices.append((abs(local_angle-target_angle),i,order,v,D,local_angle,B))
 _,vertex_i,order,anchor,D,local_angle,B=min(choices,key=lambda c:c[0])
 # Fit the whole footprint between the two annotation legs while keeping that
 # real polygon corner on the elbow and both adjacent edges on their traced angles.
 Binv=np.linalg.inv(B)
 uv=Binv@(D@(verts-anchor).T)
 spans=np.maximum(uv.max(axis=1),1e-6)
 target_lengths=np.array([L1,L2]) if order==(0,1) else np.array([L2,L1])
 S=B@np.diag(target_lengths/spans)@Binv@D
 Q=S
 txz=c-Q@anchor; ty=0.2-sy*lo[1]
 M=[Q[0,0],0,Q[1,0],0, 0,sy,0,0, Q[0,1],0,Q[1,1],0, txz[0],ty,txz[1],1]
 # model-local coordinates to map X,Y,Z, column-major transform.
 T=np.array(M).reshape(4,4).T
 # transform actual bottom samples to create a precise footprint for map removal.
 xy=np.column_stack((bottom[:,0],np.full(len(bottom),lo[1]),bottom[:,1],np.ones(len(bottom)))) @ T.T
 foot=Polygon(xy[:,[0,2]]).convex_hull
 corners=np.array([[x,y,z,1] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]) @ T.T
 bounds=[corners[:,:3].min(0).round(3).tolist(),corners[:,:3].max(0).round(3).tolist()]
 record={'url':url,'matrice':[round(float(v),8) for v in M],'bornes':bounds,'zone':zone}
 return record,foot,{'corner':c.tolist(),'side1_m':round(L1,3),'side2_m':round(L2,3),'height_m':height,'local_corner_index':vertex_i,'local_corner_angle_deg':round(local_angle,2),'target_corner_angle_deg':round(target_angle,2),'footprint_transform_xz':Q.round(6).tolist()}

configs=[
 ('assets/bourgogne3/reperes.json','assets/bourgogne3/emprises.json','assets/bourgogne3/codex_rangee_12.glb',NEW1,'bourgogne3',P1[1],P1[0],P1[2],29.0,new_tri,nlo,nhi),
 ('assets/bourgogne4/reperes.json','assets/bourgogne4/emprises.json','assets/bourgogne4/beige_court_c1.glb',NEW2,'bourgogne4',q2,P2[0],P2[3],29.9,new_tri,nlo,nhi),
 ('assets/bourgogne2/reperes.json','assets/bourgogne2/emprises.json','assets/zerktouni/barre_creme.glb',OLD3,'bourgogne2',P3[1],P3[0],P3[2],29.0,old_tri,olo,ohi),
]
report=[]
for rf,ef,oldurl,newurl,zone,corner,p0,p1,h,tr,lo,hi in configs:
 rpath=ROOT/rf; d=json.loads(rpath.read_text(encoding='utf-8'))
 matches=[i for i,x in enumerate(d['reperes']) if x['url'] in (oldurl,newurl)]
 idx=matches[0]
 d['reperes'].pop(idx)
 rec,foot,meta=build_record(ROOT/newurl,tr,lo,hi,corner,np.array(p0)-np.array(corner),np.array(p1)-np.array(corner),h,zone,newurl)
 d['reperes'].insert(idx,rec); rpath.write_text(json.dumps(d,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
 ep=ROOT/ef; ed=json.loads(ep.read_text(encoding='utf-8')); existing=shape(ed); merged=unary_union([existing,foot.buffer(0.35)]); ep.write_text(json.dumps(mapping(merged),separators=(',',':'))+'\n',encoding='utf-8')
 # Extend the zone cut to the new footprint so the underlying map building is removed,
 # then let the new model's height govern cuts of lower source buildings.
 zone_json=ROOT/('comparaisons/'+zone+'_20261127/'+zone+'.json' if zone!='bourgogne2' else 'comparaisons/bourgogne2_20261126/bourgogne2.json')
 if zone_json.exists():
  zd=json.loads(zone_json.read_text(encoding='utf-8'))
  if 'vider' in zd: zd['vider']=mapping(unary_union([shape(zd['vider']),foot.buffer(0.5)]))
  cuts=zd.setdefault('couper',[])
  cuts=[c for c in cuts if Polygon(c['poly']).intersection(foot).area < 0.85*min(Polygon(c['poly']).area,foot.area)]
  cuts.append({'poly':[list(map(float,p_)) for p_ in foot.buffer(-0.3).exterior.coords],'haut':round(float(h),2)})
  zd['couper']=cuts
  zone_json.write_text(json.dumps(zd,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 meta.update({'zone':zone,'replaced_url':oldurl,'new_url':newurl,'record_index':idx,'record':rec,'footprint_area_m2':round(foot.area,2)})
 report.append(meta)
(ROOT/'reports/placements_annotations_buildings.json').write_text(json.dumps({'format':'casa-annotations-v2','map':'v_d1a5b2c21142fb','placements':report},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
