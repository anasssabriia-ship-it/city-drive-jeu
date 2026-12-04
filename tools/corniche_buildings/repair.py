"""Conservative GLB repairs: zero-area faces, identical triangles, missing tiled UVs.

No positional smoothing or colour changes. Opposite faces, different attributes and
different materials are intentionally retained. Runs from immutable backups.
"""
from pathlib import Path
from collections import Counter
from copy import deepcopy
import json, struct, sys, shutil
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'render-backups/corniche_buildings_20261109'
sys.path.insert(0,str(ROOT/'tools'))
from glb_reader import _accessor

def read(path):
    raw=Path(path).read_bytes(); n=struct.unpack_from('<I',raw,12)[0]
    return json.loads(raw[20:20+n]),raw[28+n:]

def write(path,j,chunks):
    binary=bytearray()
    for v,chunk in zip(j['bufferViews'],chunks):
        binary.extend(b'\0'*(-len(binary)%4));v['byteOffset']=len(binary)
        v['byteLength']=len(chunk);binary.extend(chunk)
    binary.extend(b'\0'*(-len(binary)%4));j['buffers'][0]['byteLength']=len(binary)
    data=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();data+=b' '*(-len(data)%4)
    path=Path(path);tmp=path.with_suffix('.repair-tmp')
    tmp.write_bytes(struct.pack('<III',0x46546c67,2,28+len(data)+len(binary))+struct.pack('<II',len(data),0x4e4f534a)+data+struct.pack('<II',len(binary),0x004e4942)+binary)
    tmp.replace(path)

def backup(url):
    p=OUT/'before_assets'/url;p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():shutil.copy2(ROOT/url,p)
    return p

def triangles(j,b,p):
    return (_accessor(j,b,p['indices']).ravel()if'indices'in p else np.arange(j['accessors'][p['attributes']['POSITION']]['count'])).reshape(-1,3).astype('i8')

def keep_faces(a,idx):
    t=a['POSITION'].astype('f8')[idx]
    area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2
    valid=area>1e-10;zero=int((~valid).sum())
    # Every vertex attribute participates, including UVs and normals. Keep winding.
    records=np.concatenate([a[k].astype('f8')for k in sorted(a)],axis=1)
    _,vertex_ids=np.unique(records,axis=0,return_inverse=True)
    ids=vertex_ids[idx[valid]];start=np.argmin(ids,axis=1)
    ids=np.take_along_axis(ids,(np.arange(3)[None,:]+start[:,None])%3,axis=1)
    _,first=np.unique(ids,axis=0,return_index=True)
    clean=idx[valid][np.sort(first)]
    return clean,zero,int(valid.sum()-len(clean))

def project_uv(a,idx,density):
    """Split only projection seams. Other attributes remain numerically identical."""
    p=a['POSITION'].astype('f8');t=p[idx]
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);axes=np.argmax(abs(n),axis=1)
    keys=np.stack((idx.ravel(),np.repeat(axes,3)),axis=1)
    pairs,inverse=np.unique(keys,axis=0,return_inverse=True)
    attrs={k:v[pairs[:,0]].copy()for k,v in a.items()}
    q=p[pairs[:,0]];uv=np.empty((len(q),2),dtype='f4')
    # Game coordinates: Y up. Use one continuous projection on horizontal paving.
    for axis,coords in [(0,(2,1)),(1,(0,2)),(2,(0,1))]:
        mask=pairs[:,1]==axis;uv[mask]=q[mask][:,coords]*density
    attrs['TEXCOORD_0']=uv
    return attrs,inverse.reshape(-1,3)

def geometry_equal(ja,ba,jb,bb):
    if ja.get('nodes')!=jb.get('nodes')or len(ja['meshes'])!=len(jb['meshes']):return False
    for ma,mb in zip(ja['meshes'],jb['meshes']):
        if len(ma['primitives'])!=len(mb['primitives']):return False
        for pa,pb in zip(ma['primitives'],mb['primitives']):
            if pa.get('material')!=pb.get('material')or pa['attributes'].keys()!=pb['attributes'].keys():return False
            if not np.array_equal(triangles(ja,ba,pa),triangles(jb,bb,pb)):return False
            for k in pa['attributes']:
                if not np.array_equal(_accessor(ja,ba,pa['attributes'][k]),_accessor(jb,bb,pb['attributes'][k])):return False
    return True

def repair(source,destination):
    j,b=read(source);original=deepcopy(j);assert not j.get('skins')and not j.get('animations')
    chunks=[b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]for v in j['bufferViews']]
    refs=Counter(a.get('bufferView')for a in j['accessors'])
    accessor_refs=Counter(i for mesh in j['meshes']for p in mesh['primitives']for i in list(p['attributes'].values())+([p['indices']]if'indices'in p else[]))
    def put(i,array,kind,target):
        array=np.ascontiguousarray(array)
        types={np.dtype('f4'):5126,np.dtype('u2'):5123,np.dtype('u4'):5125}
        if i is not None and accessor_refs[i]>1:i=None
        v=j['accessors'][i].get('bufferView')if i is not None else None
        if v is None or refs[v]!=1:
            v=len(chunks);chunks.append(b'');j['bufferViews'].append({});refs[v]=1
        chunks[v]=array.tobytes();j['bufferViews'][v]={'buffer':0,'byteLength':array.nbytes,'target':target}
        acc={'bufferView':v,'componentType':types[array.dtype],'count':len(array),'type':kind}
        if kind!='SCALAR':acc.update(min=array.min(0).tolist(),max=array.max(0).tolist())
        if i is None:i=len(j['accessors']);j['accessors'].append(acc)
        else:j['accessors'][i]=acc
        return i
    parts=[]
    for mi,mesh in enumerate(j['meshes']):
        for pi,p in enumerate(mesh['primitives']):
            assert p.get('mode',4)==4 and not p.get('targets')
            oldp=original['meshes'][mi]['primitives'][pi]
            a={k:_accessor(original,b,v).copy()for k,v in oldp['attributes'].items()}
            idx=triangles(original,b,oldp);clean,zero,duplicate=keep_faces(a,idx)
            mat=j.get('materials',[{}])[p.get('material',0)]
            textured=bool(mat.get('pbrMetallicRoughness',{}).get('baseColorTexture'))
            constant=bool('TEXCOORD_0'in a and np.ptp(a['TEXCOORD_0'],axis=0).max()<1e-6)
            missing=bool(textured and ('TEXCOORD_0'not in a or constant))
            if not(zero or duplicate or missing):continue
            assert len(clean)>0,(source,mesh.get('name'),'entirely empty primitive')
            if missing:
                # The same building tools use one repeat per 3 m for these tiled
                # stone/plaster/metal/paving materials (existing density ~1/3).
                a,clean=project_uv(a,clean,1/3)
                for k,values in a.items():
                    assert values.dtype==np.dtype('f4'),(source,k,values.dtype)
                    p['attributes'][k]=put(p['attributes'].get(k),values,{2:'VEC2',3:'VEC3',4:'VEC4'}[values.shape[1]],34962)
            kind='u2'if clean.max()<65536 else'u4'
            p['indices']=put(p.get('indices'),clean.ravel().astype(kind).reshape(-1,1),'SCALAR',34963)
            parts.append({'mesh':mesh.get('name'),'material':mat.get('name'),'zero_area_removed':zero,'identical_faces_removed':duplicate,'uv_added':missing,'uv_reason':('constant'if constant else'missing')if missing else None,'triangles_before':len(idx),'triangles_after':len(clean)})
    if parts:write(destination,j,chunks)
    return parts

def main():
    audit=json.loads((OUT/'audit-before.json').read_text());report=[]
    for row in audit:
        if not(row['zero_area']or row['duplicate_triangles']or row['missing_uv']):continue
        url=row['file'];source=backup(url);parts=repair(source,ROOT/url)
        if not parts:continue
        k=url[:-4]+'.k.glb';compressed=(ROOT/k).exists()
        if compressed:
            oldk=backup(k);ja,ba=read(source);jk,bk=read(oldk)
            assert geometry_equal(ja,ba,jk,bk),('Stale compressed baseline; regenerate instead',url)
            assert repair(oldk,ROOT/k)==parts
            assert geometry_equal(*read(ROOT/url),*read(ROOT/k))
        result={'file':url,'bytes_before':source.stat().st_size,'bytes_after':(ROOT/url).stat().st_size,'compressed_geometry_updated':compressed,'parts':parts}
        report.append(result);print(url,parts,flush=True)
        (OUT/'repair-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':main()
