"""Copie de tools/corniche_corners/sidewalk.py (Codex, 2026-11-09 : nez de trottoir arrondi à (-4102,26 ; 988,09))
réappliquée sur route_2.glb reconstruit par tools/corniche_elargie/build_route.py (traits du McDo écartés) :
lit render-backups/mcdo_aindiab_v3_20261109/route_2_reconstruit.glb, écrit assets/corniche_elargie/route_2.glb."""
"""Round the actual 24-degree sidewalk nose; keep its footprint supported by low asphalt."""
from pathlib import Path
import sys,json,struct,shutil
from collections import Counter,defaultdict
import numpy as np
from shapely.geometry import Polygon,LineString
from shapely.ops import triangulate,unary_union
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/mcdo_aindiab_v3_20261109';B=OUT/'nez_source';sys.path.insert(0,str(ROOT/'tools'));from glb_reader import _accessor
f='assets/corniche_elargie/route_2.glb';backup=OUT/'route_2_reconstruit.glb';backup.parent.mkdir(parents=True,exist_ok=True)
if not backup.exists():shutil.copy2(ROOT/f,backup)
raw=backup.read_bytes();n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);blob=bytes(raw[28+n:28+n+struct.unpack_from('<I',raw,20+n)[0]])
def append(array,kind):
 global blob
 array=np.ascontiguousarray(array,dtype='<u4'if kind=='SCALAR'else '<f4');blob+=b'\0'*(-len(blob)%4);vi=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':array.nbytes,'target':34963 if kind=='SCALAR'else 34962});blob+=array.tobytes();ai=len(j['accessors']);a={'bufferView':vi,'componentType':5125 if kind=='SCALAR'else 5126,'count':len(array),'type':kind}
 if kind!='SCALAR':a.update(min=array.min(0).astype(float).tolist(),max=array.max(0).astype(float).tolist())
 j['accessors'].append(a);return ai
side=next(m for m in j['meshes']if m['name']=='sidewalks_2');floor=next(p for p in side['primitives']if j['materials'][p['material']]['name']=='ce_trottoir');pos=_accessor(j,blob,floor['attributes']['POSITION']);idx=_accessor(j,blob,floor['indices']).reshape(-1,3);points,inv=np.unique(pos[:,[0,2]],axis=0,return_inverse=True);edges=Counter(tuple(sorted((int(t[i]),int(t[(i+1)%3]))))for t in inv[idx]for i in range(3));neighbors=defaultdict(list)
for (a,b),count in edges.items():
 if count==1:neighbors[a].append(b);neighbors[b].append(a)
i=int(np.linalg.norm(points-[-4102.264,988.093],axis=1).argmin());assert len(neighbors[i])==2;c=points[i].astype(float);a,b=points[neighbors[i]].astype(float)-c;la,lb=np.linalg.norm(a),np.linalg.norm(b);a/=la;b/=lb;angle=np.arccos(np.clip(a@b,-1,1));assert np.degrees(angle)<25
setback=min(2.0,.85*min(la,lb));radius=setback*np.tan(angle/2);center=c+(a+b)/np.linalg.norm(a+b)*radius/np.sin(angle/2);q1=c+a*setback;q2=c+b*setback;theta=np.arctan2(*(q1-center)[::-1]);end=np.arctan2(*(q2-center)[::-1]);delta=(end-theta+np.pi)%(2*np.pi)-np.pi;curve=np.array([center+radius*np.array([np.cos(t),np.sin(t)])for t in np.linspace(theta,theta+delta,13)]);wedge=Polygon(np.vstack([c,curve]));assert wedge.is_valid and wedge.area>.01
area=unary_union([Polygon(t[:,[0,2]])for t in pos[idx]]);assert abs(area.intersection(wedge).area-wedge.area)<1e-5
lo,hi=np.asarray(wedge.bounds)[[0,1]],np.asarray(wedge.bounds)[[2,3]];changes=[];source_counts={}
def polygon_triangles(poly):
 for part in getattr(poly,'geoms',[poly]):
  if part.geom_type!='Polygon' or part.area<1e-9:continue
  pieces=[t for t in triangulate(part)if part.buffer(1e-9).covers(t)and t.area>1e-9];assert abs(sum(t.area for t in pieces)-part.area)<1e-6
  for t in pieces:yield np.asarray(t.exterior.coords)[:3]
def clip_scalar(vertices,origin,direction,limit,above):
 out=[]
 for v,w in zip(vertices,vertices[1:]+vertices[:1]):
  av=((v[:3][[0,2]]-origin)@direction);aw=((w[:3][[0,2]]-origin)@direction);inside=av>=limit-1e-10 if above else av<=limit+1e-10;next_inside=aw>=limit-1e-10 if above else aw<=limit+1e-10
  if inside:out.append(v)
  if inside!=next_inside:out.append(v+(w-v)*((limit-av)/(aw-av)))
 return out
for primitive in side['primitives']:
 attrs=primitive['attributes'];names=list(attrs);arrays={key:_accessor(j,blob,ai).astype(float)for key,ai in attrs.items()};oldp=arrays['POSITION'];ids=_accessor(j,blob,primitive['indices']).reshape(-1,3);source_counts[j['materials'][primitive['material']]['name']]=len(ids);sizes=[arrays[k].shape[1]for k in names];assert names[0]=='POSITION';offset=np.cumsum([0]+sizes);full=np.concatenate([arrays[k]for k in names],axis=1);extra=[];newids=[];clipped=0
 def emit(vertices):
  if len(vertices)<3:return
  for k in range(1,len(vertices)-1):
   tri=np.array([vertices[0],vertices[k],vertices[k+1]]);cross=np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3])
   if np.linalg.norm(cross)<2e-8:continue
   start=len(full)+len(extra);extra.extend(tri);newids.append([start,start+1,start+2])
 for triids in ids:
  tri=full[triids];xz=tri[:,:3][:,[0,2]]
  if np.any(xz.max(0)<lo-1e-6)or np.any(xz.min(0)>hi+1e-6):newids.append(triids);continue
  det=np.cross(xz[1]-xz[0],xz[2]-xz[0])
  if abs(det)>1e-8:
   source=Polygon(xz)
   if source.intersection(wedge).area<1e-10:newids.append(triids);continue
   clipped+=1;remaining=source.difference(wedge)
   for t in polygon_triangles(remaining):
    bary=np.linalg.solve(np.c_[xz[1]-xz[0],xz[2]-xz[0]],(t-xz[0]).T).T;vertices=tri[0]+bary[:,0,None]*(tri[1]-tri[0])+bary[:,1,None]*(tri[2]-tri[0]);
    if np.sign(np.cross(vertices[1,:3]-vertices[0,:3],vertices[2,:3]-vertices[0,:3])[1])!=np.sign(np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3])[1]):vertices=vertices[[0,2,1]]
    emit(list(vertices))
  else:
   pairs=[(np.linalg.norm(xz[v]-xz[u]),u,v)for u in range(3)for v in range(u+1,3)];length,u,v=max(pairs)
   if length<1e-8:newids.append(triids);continue
   origin=xz[u];direction=(xz[v]-origin)/length;line=LineString([origin,xz[v]])
   if line.intersection(wedge).length<1e-8:newids.append(triids);continue
   clipped+=1;remaining=line.difference(wedge)
   for segment in getattr(remaining,'geoms',[remaining]):
    if segment.geom_type!='LineString'or segment.length<1e-8:continue
    ts=(np.asarray(segment.coords)-origin)@direction;poly=clip_scalar(list(tri),origin,direction,float(ts.min()),True);poly=clip_scalar(poly,origin,direction,float(ts.max()),False)if poly else [];emit(poly)
 if extra:full=np.vstack([full,np.array(extra)])
 for k,key in enumerate(names):
  values=full[:,offset[k]:offset[k+1]]
  if key=='NORMAL':values=values/np.maximum(np.linalg.norm(values,axis=1)[:,None],1e-12)
  primitive['attributes'][key]=append(values,{2:'VEC2',3:'VEC3',4:'VEC4'}[sizes[k]])
 primitive['indices']=append(np.asarray(newids,dtype='<u4').reshape(-1),'SCALAR');changes.append({'material':j['materials'][primitive['material']]['name'],'clipped_triangles':clipped,'triangles_before':len(ids),'triangles_after':len(newids)})
# The rounded vertical curb uses the existing curb material, below the low
# asphalt infill too, so neither a gap nor a razor-thin floating point remains.
curb=next(p for p in side['primitives']if j['materials'][p['material']]['name']=='ce_bordure');cp=[];cn=[];cu=[];u=0
for a,b in zip(curve[:-1],curve[1:]):
 length=np.linalg.norm(b-a);normal=wedge.representative_point();toward=np.array([normal.x,normal.y])-(a+b)/2;out=np.array([b[1]-a[1],a[0]-b[0]])/length;out*=1 if out@toward>=0 else -1;p=np.array([[a[0],-.02,a[1]],[b[0],-.02,b[1]],[b[0],.2,b[1]],[a[0],.2,a[1]]]);tex=np.array([[u,0],[u+length,0],[u+length,.22],[u,.22]]);order=[0,1,2,0,2,3]
 if np.cross(p[1]-p[0],p[2]-p[0])@np.array([out[0],0,out[1]])<0:order=[0,2,1,0,3,2]
 cp.extend(p[order]);cn.extend([[out[0],0,out[1]]]*6);cu.extend(tex[order]);u+=length
# Add a primitive sharing the original curb material; merge it into that
# primitive's buffers below so the number of material draws stays unchanged.
def extend(prim,vertices,normals,uv):
 arrays={name:_accessor(j,blob,i)for name,i in prim['attributes'].items()};count=len(arrays['POSITION']);indices=_accessor(j,blob,prim['indices']).reshape(-1);values={'POSITION':vertices,'NORMAL':normals,'TEXCOORD_0':uv}
 for name,old in arrays.items():prim['attributes'][name]=append(np.vstack([old,np.asarray(values[name])]),{2:'VEC2',3:'VEC3',4:'VEC4'}[old.shape[1]])
 prim['indices']=append(np.r_[indices,np.arange(count,count+len(vertices))],'SCALAR')
extend(curb,cp,cn,cu)
roads=next(m for m in j['meshes']if m['name']=='roads_secondary_2');road=roads['primitives'][0];rp=[]
for t in polygon_triangles(wedge):
 p=np.c_[t[:,0],np.full(3,.046),t[:,1]]
 if np.cross(p[1]-p[0],p[2]-p[0])[1]<0:p=p[[0,2,1]]
 rp.extend(p)
rp=np.asarray(rp);extend(road,rp,np.tile([0,1,0],(len(rp),1)),rp[:,[0,2]]/6)
j['buffers'][0]['byteLength']=len(blob);doc=json.dumps(j,separators=(',',':')).encode();doc+=b' '*(-len(doc)%4);blob=bytes(blob)+b'\0'*(-len(blob)%4);(ROOT/f).write_bytes(struct.pack('<III',0x46546c67,2,28+len(doc)+len(blob))+struct.pack('<II',len(doc),0x4e4f534a)+doc+struct.pack('<II',len(blob),0x004e4942)+blob)
report={'file':f,'corner':c.tolist(),'angle_before_deg':float(np.degrees(angle)),'setback_m':float(setback),'radius_m':float(radius),'arc_segments':12,'low_asphalt_infill_m2':float(wedge.area),'primitive_count_unchanged':True,'changes':changes};(OUT/'sidewalk-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
