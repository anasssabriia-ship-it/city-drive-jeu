"""Local corner corrections on the current textured assets, preserving materials and placements."""
from pathlib import Path
import sys,json,struct,shutil
from collections import defaultdict
import numpy as np
from scipy.spatial import cKDTree
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/corniche_corners_20261109';B=OUT/'before_assets';sys.path.insert(0,str(ROOT/'tools'));from glb_reader import _accessor
from frame import north_frame
FILES=['assets/corniche_ain_diab.glb','assets/corniche_ain_diab_sud.glb','assets/corniche_elargie/route_2.glb']
def backup(f):
 p=B/f;p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():shutil.copy2(ROOT/f,p)
 return p
def read(p):
 raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n]),bytearray(raw[28+n:28+n+struct.unpack_from('<I',raw,20+n)[0]])
def save(p,j,b):
 j['buffers'][0]['byteLength']=len(b);s=json.dumps(j,separators=(',',':')).encode();s+=b' '*(-len(s)%4);b=bytes(b)+b'\0'*(-len(b)%4);p.write_bytes(struct.pack('<III',0x46546c67,2,28+len(s)+len(b))+struct.pack('<II',len(s),0x4e4f534a)+s+struct.pack('<II',len(b),0x004e4942)+b)
def put(j,b,i,array):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];assert not v.get('byteStride');dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']];array=np.asarray(array,dtype=dtype);start=v.get('byteOffset',0)+a.get('byteOffset',0);raw=array.tobytes();assert len(raw)==a['count']*array.shape[-1]*array.dtype.itemsize;b[start:start+len(raw)]=raw
 if 'min'in a:a['min']=array.min(0).astype(float).tolist();a['max']=array.max(0).astype(float).tolist()
def components(p,index):
 _,inv=np.unique(p,axis=0,return_inverse=True);parent=np.arange(inv.max()+1)
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for tri in inv[index]:
  a=find(tri[0]);parent[find(tri[1])]=a;parent[find(tri[2])]=a
 groups=defaultdict(list)
 for i,k in enumerate(inv):groups[find(k)].append(i)
 return list(groups.values())
def rot(p,normal,c0,c1,t0,t1,stretch=1):
 n0=np.array([-t0[1],t0[0]]);n1=np.array([-t1[1],t1[0]]);delta=p[:,[0,2]]-c0;p[:,[0,2]]=c1+np.outer(delta@t0*stretch,t1)+np.outer(delta@n0,n1);normal[:,[0,2]]=np.outer(normal[:,[0,2]]@t0,t1)+np.outer(normal[:,[0,2]]@n0,n1)
old,new,L,frame_report=north_frame(json.loads((ROOT/'tools/corniche_ain_diab_plan.json').read_text()))
def tangent(fn,u):
 d=fn(u+.5,15.23)-fn(u-.5,15.23);return d/np.linalg.norm(d)
# Known sampling parameters, including the path and transverse bands. Match
# vertices exactly; do not infer a parameter from the folded overlapping area.
us=set(np.arange(0,L,.5).tolist()+[L]);band_us=[]
for u0 in np.arange(0,L,178):
 for uc in [38.5,73,107,141,175]:
  if u0+uc+1.3<L-1:band_us.extend([u0+uc-.65,u0+uc+.65]);us.update(band_us)
keys=[];deltas=[]
for u in sorted(us):
 path= .66*15.5+1.7*np.sin(2*np.pi*u/17)+.8*np.sin(2*np.pi*u/41+1)
 for v in [0,15.5,15.53,15.,14.94,15.54,14.65,path-1,path+1,.3,15.1]:
  target=v
  if abs(abs(v-path)-1)<1e-7:
   # The decorative wave cannot oscillate through this tight turn without
   # crossing itself. Ease to a constant lateral position through the bend.
   k=min(np.clip((u-586)/10,0,1),np.clip((629-u)/10,0,1));k=k*k*(3-2*k);target=v+(.66*15.5-path)*k
  keys.append(old(u,v));deltas.append(new(u,target)-old(u,v))
keys=np.array(keys);deltas=np.array(deltas);tree=cKDTree(keys)
posts=np.arange(.6,L,2.4);post_centers=np.array([old(u,15.23)for u in posts]);post_tree=cKDTree(post_centers);mid=(post_centers[:-1]+post_centers[1:])/2;tube_tree=cKDTree(mid)
report={'north_frame':frame_report,'changed':[]}
for f in FILES[:2]:
 j,b=read(backup(f));changed=[]
 for mesh in j['meshes']:
  name=mesh.get('name','')
  for prim in mesh['primitives']:
   attrs=prim['attributes'];p=_accessor(j,b,attrs['POSITION']).astype(float);initial=p.copy();normal=_accessor(j,b,attrs['NORMAL']).astype(float);indices=_accessor(j,b,prim['indices']).reshape(-1,3).copy();original_indices=indices.copy();uv=_accessor(j,b,attrs['TEXCOORD_0']).astype(float)if 'TEXCOORD_0'in attrs else None
   if f.endswith('corniche_ain_diab.glb'):
    if name in ['cad_promenade','cad_mur_mer','cad_rambarde_muret','cad_caniveau','cad_ocre']:
     distance,ii=tree.query(p[:,[0,2]]);mask=distance<.0007
     p[np.ix_(mask,[0,2])]+=deltas[ii[mask]]
     moved=np.linalg.norm(p-initial,axis=1)>1e-7;active=np.any(moved[indices],axis=1)
     cross=np.cross(p[indices[:,1]]-p[indices[:,0]],p[indices[:,2]]-p[indices[:,0]]);horizontal=active&(np.abs(cross[:,1])>np.linalg.norm(cross,axis=1)*.9);flip=horizontal&(cross[:,1]<0);indices[flip]=indices[flip][:,[0,2,1]]
     active_vertices=np.unique(indices[active]);acc=np.zeros_like(p);cross=np.cross(p[indices[:,1]]-p[indices[:,0]],p[indices[:,2]]-p[indices[:,0]])
     for k in range(3):np.add.at(acc,indices[:,k],cross)
     lengths=np.linalg.norm(acc,axis=1);valid=active_vertices[lengths[active_vertices]>1e-10];normal[valid]=acc[valid]/lengths[valid,None]
     material=j['materials'][prim['material']]['name'];scale=4 if name=='cad_promenade'and material=='cad_beton'else 3.2 if name=='cad_ocre'else 1 if name=='cad_caniveau'else None
     if scale and uv is not None:uv[moved]+=(p[moved][:,[0,2]]-initial[moved][:,[0,2]])/scale
    elif name in ['cad_rambarde_montants','cad_rambarde_tubes']:
     for ids in components(p,indices):
      ids=np.array(ids);center=np.unique(p[ids][:,[0,2]],axis=0).mean(0)
      if name=='cad_rambarde_montants':
       distance,k=post_tree.query(center);u=posts[k]
       if distance>.03 or not frame_report['u_start']<=u<=frame_report['u_end']:continue
       a=p[ids].copy();n=normal[ids].copy();rot(a,n,old(u,15.23),new(u,15.23),tangent(old,u),tangent(new,u));p[ids]=a;normal[ids]=n
      else:
       distance,k=tube_tree.query(center);u,v=posts[k:k+2]
       if distance>.03 or v<frame_report['u_start']or u>frame_report['u_end']:continue
       pa,pb=old(u,15.23),old(v,15.23);qa,qb=new(u,15.23),new(v,15.23);a=p[ids].copy();n=normal[ids].copy();rot(a,n,(pa+pb)/2,(qa+qb)/2,(pb-pa)/np.linalg.norm(pb-pa),(qb-qa)/np.linalg.norm(qb-qa),np.linalg.norm(qb-qa)/np.linalg.norm(pb-pa));p[ids]=a;normal[ids]=n
     moved=np.linalg.norm(p-initial,axis=1)>1e-7
     if uv is not None:
      size=.6 if name=='cad_rambarde_montants'else .35;axis=np.abs(normal).argmax(1)
      for ax,cols in [(0,[2,1]),(1,[0,2]),(2,[0,1])]:m=moved&(axis==ax);uv[m]=p[m][:,cols]/size
   else:
    # The final beach-wall cell extended to u=362 although the authored end
    # was 361.5. W(362) had already collapsed from 42.2 to 15.5, a 27m spur.
    if name in ['cad_rambarde_muret','cad_mur_mer']:
     cfg=json.loads((ROOT/'tools/corniche_ain_diab_sud_cfg.json').read_text());plan=json.loads((ROOT/cfg['plan']).read_text());B0=np.array(plan['sea_back']);C0=np.array(plan['curb']);S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(B0,axis=0),axis=1))];T=np.gradient(B0,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];N=np.c_[-T[:,1],T[:,0]];N*=np.sign(np.einsum('ij,ij->i',B0-C0,N))[:,None]
     def point(u,v):
      base=np.array([np.interp(u,S,B0[:,0]),np.interp(u,S,B0[:,1])]);n=np.array([np.interp(u,S,N[:,0]),np.interp(u,S,N[:,1])]);return base+n/np.linalg.norm(n)*v
     t=(362-cfg['beach_end'])/15;t=t*t*(3-2*t);width=15.5+(12-15.5)*t
     for off in [0,.03,-.5,-.56,.04]:
      a=point(362,width+off);q=point(cfg['beach_end'],cfg['prom_override'][-1][1]+off);m=np.linalg.norm(p[:,[0,2]]-a,axis=1)<.0007;p[np.ix_(m,[0,2])]+=q-a
     moved=np.linalg.norm(p-initial,axis=1)>1e-7;active=np.any(moved[indices],axis=1);cross=np.cross(p[indices[:,1]]-p[indices[:,0]],p[indices[:,2]]-p[indices[:,0]]);flip=active&(cross[:,1]<0)&(np.abs(cross[:,1])>np.linalg.norm(cross,axis=1)*.9);indices[flip]=indices[flip][:,[0,2,1]];acc=np.zeros_like(p)
     for k in range(3):np.add.at(acc,indices[:,k],np.cross(p[indices[:,1]]-p[indices[:,0]],p[indices[:,2]]-p[indices[:,0]]))
     ids=np.unique(indices[active]);length=np.linalg.norm(acc,axis=1);ids=ids[length[ids]>1e-10];normal[ids]=acc[ids]/length[ids,None]
   moved=np.linalg.norm(p-initial,axis=1)>1e-7
   if moved.any():
    put(j,b,attrs['POSITION'],p);put(j,b,attrs['NORMAL'],normal)
    if uv is not None:put(j,b,attrs['TEXCOORD_0'],uv)
    if np.any(indices!=original_indices):put(j,b,prim['indices'],indices.reshape(-1,1))
    changed.append({'mesh':name,'vertices':int(moved.sum()),'max_shift_m':float(np.linalg.norm(p-initial,axis=1).max())})
 cleaned=0
 for mesh in j['meshes']:
  for prim in mesh['primitives']:
   p=_accessor(j,b,prim['attributes']['POSITION']).astype(float);ii=_accessor(j,b,prim['indices']).reshape(-1,3).copy();t=p[ii];area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2;keep=area>1e-10
   if not keep.all():
    cleaned+=int((~keep).sum());j['accessors'][prim['indices']]['count']=int(keep.sum()*3);put(j,b,prim['indices'],ii[keep].reshape(-1,1))
 save(ROOT/f,j,b);report['changed'].append({'file':f,'meshes':changed,'zero_area_triangles_removed':cleaned})
(OUT/'frame-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
