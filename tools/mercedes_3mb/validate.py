"""Blender BVH surface checks plus direct binary/format/hierarchy validation."""
import sys,io,json,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
sys.path.insert(0,str(ROOT/'tools'))
from glb_reader import _accessor,_matrix

def attrs(j,b,p):
    result={}
    for k,ai in p['attributes'].items():
        a=j['accessors'][ai];v=_accessor(j,b,ai).astype(float)
        if a.get('normalized'):
            d={5120:127,5121:255,5122:32767,5123:65535}[a['componentType']];v=np.maximum(v/d,-1)
        result[k]=v
    return result

def indices(j,b,p):return _accessor(j,b,p['indices']).reshape(-1,3).astype(int)

def node_matrices(j):
    result={}
    def visit(ni,parent):
        n=j['nodes'][ni];w=parent@_matrix(n)
        if'mesh'in n:result[n['mesh']]=w
        for child in n.get('children',[]):visit(child,w)
    for ni in j['scenes'][j.get('scene',0)]['nodes']:visit(ni,np.eye(4))
    return result

def world(p,m):return p@m[:3,:3].T+m[:3,3]

reports=[]
for name in NAMES:
    src=DOWNLOADS/(name+'.glb');dst=OUT/(name+'-candidate.glb');a,ab=read(src);b,bb=read(dst)
    assert dst.stat().st_size<=3_000_000,(name,dst.stat().st_size)
    assert a['materials']==b['materials']and a['textures']==b['textures']and a.get('samplers')==b.get('samplers')
    assert set(b.get('extensionsRequired',[]))<=set(a.get('extensionsRequired',[]))|{'KHR_mesh_quantization'}
    assert len(a['meshes'])==len(b['meshes'])and len(a['nodes'])<=len(b['nodes'])
    for i,old in enumerate(a['nodes']):
        new=b['nodes'][i]
        for key,value in old.items():
            if key not in ['mesh','children']:assert new[key]==value,(name,i,key)
        expected=len(old.get('children',[]))+(1 if'mesh'in old else 0)
        assert len(new.get('children',[]))==expected
        if'mesh'in old:assert b['nodes'][new['children'][-1]]['mesh']==old['mesh']
    for v in b['bufferViews']:assert v.get('byteOffset',0)%4==0 and v.get('byteOffset',0)+v['byteLength']<=len(bb)
    old_m=node_matrices(a);new_m=node_matrices(b);whole=[]
    for mi,m in enumerate(a['meshes']):
        p=m['primitives'][0];whole.append(world(attrs(a,ab,p)['POSITION'],old_m[mi]))
    whole=np.concatenate(whole);reference_scale=5/np.ptp(whole,axis=0).max()
    geometry=json.loads((OUT/(name+'-geometry.json')).read_text());part_report=[];exterior_distances=[]
    for mi,(om,nm)in enumerate(zip(a['meshes'],b['meshes'])):
        op=om['primitives'][0];np_=nm['primitives'][0];oa=attrs(a,ab,op);na=attrs(b,bb,np_);oi=indices(a,ab,op);ni=indices(b,bb,np_)
        assert all(np.isfinite(v).all()for v in na.values());assert ni.min()>=0 and ni.max()<len(na['POSITION'])
        assert abs(np.linalg.norm(na['NORMAL'],axis=1)-1).max()<.002
        for _,info in texture_info(a['materials'][op['material']]):
            ui=int(info.get('extensions',{}).get('KHR_texture_transform',{}).get('texCoord',info.get('texCoord',0)))
            assert f'TEXCOORD_{ui}'in na
        oldpos=world(oa['POSITION'],old_m[mi])*reference_scale;newpos=world(na['POSITION'],new_m[mi])*reference_scale
        mat=a['materials'][op['material']]['name'];inner=('Cabin'in mat or'Engine'in mat or'Dashboard'in mat or'SM_Engine_'in om.get('name','')or mat in ['Interiors','Badges_Interior'])
        unchanged=geometry['parts'][mi]['ratio']==1.
        if unchanged:
            assert oi.shape==ni.shape
            error=np.linalg.norm(oldpos[oi]-newpos[ni],axis=2).max()
            assert error<.001,(name,mi,'unchanged exterior position error',error)
            # Verify the UV direction and every triangle's winding/corner order.
            for key in na:
                if key.startswith('TEXCOORD_'):assert abs(oa[key][oi]-na[key][ni]).max()<2e-5,(name,mi,key)
        if not inner:
            source_bvh=BVHTree.FromPolygons(oldpos.tolist(),oi.tolist(),all_triangles=True)
            output_bvh=BVHTree.FromPolygons(newpos.tolist(),ni.tolist(),all_triangles=True)
            distances=[]
            for points,tree in [(newpos,source_bvh),(oldpos,output_bvh)]:
                samples=points[np.linspace(0,len(points)-1,min(750,len(points))).astype(int)]
                for point in samples:
                    hit=tree.find_nearest(point)
                    if hit is not None and hit[0]is not None:distances.append(hit[3])
            assert distances,(name,mi)
            exterior_distances.extend(distances)
            part_report.append({'mesh':mi,'material':mat,'exterior_surface_p95_reference_m':float(np.percentile(distances,95)),'exterior_surface_max_reference_m':float(max(distances))})
    report={'name':name,'bytes':dst.stat().st_size,'original_bytes':src.stat().st_size,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'optimized_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'geometry_triangles_before':sum(x['before']for x in geometry['parts']),'geometry_triangles_after':sum(x['after']for x in geometry['parts']),'exterior_surface_p95_reference_m':float(np.percentile(exterior_distances,95)),'exterior_surface_max_reference_m':float(max(exterior_distances)),'reference':'Both cars normalized to 5 m length for the surface metric; not their original file units. Bidirectional vertex-to-triangle BVH sampling, max 750 vertices each direction per part.','parts':part_report,'validated':True}
    reports.append(report);print('VALIDATED',name,report['bytes'],'exterior p95',report['exterior_surface_p95_reference_m'],'max',report['exterior_surface_max_reference_m'],flush=True)
(OUT/'validation.json').write_text(json.dumps(reports,indent=2))
