"""Check actual installed geometry, texture coverage and all selected LOD variants."""
import unittest,sys,json,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools/corniche_buildings'))
from repair import OUT,read,triangles,keep_faces,geometry_equal,project_uv,_accessor
BASE=OUT/'before_assets';REPORT=json.loads((OUT/'repair-report.json').read_text())

def data(j,b,p):return {k:_accessor(j,b,i)for k,i in p['attributes'].items()}
def image_bytes(j,b):
    return [b[j['bufferViews'][im['bufferView']].get('byteOffset',0):j['bufferViews'][im['bufferView']].get('byteOffset',0)+j['bufferViews'][im['bufferView']]['byteLength']]for im in j.get('images',[])]
def oriented_rows(values):
    # Compare full attributed oriented triangle coverage, independent of indexing.
    flat=values.reshape(len(values),3,-1)
    records=[]
    for t in flat:
        keys=[tuple(v)for v in t];i=min(range(3),key=lambda i:keys[i]);records.append(tuple(keys[i:]+keys[:i]))
    return set(records)

class BuildingCorrections(unittest.TestCase):
    def test_filter_preserves_opposite_faces_and_different_uvs(self):
        p=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,0],[1,0,0],[0,1,0]],dtype='f4')
        uv=np.array([[0,0],[1,0],[0,1],[.2,0],[1,0],[0,1]],dtype='f4')
        idx=np.array([[0,1,2],[1,2,0],[2,1,0],[3,4,5],[0,0,1]])
        clean,zero,dup=keep_faces({'POSITION':p,'TEXCOORD_0':uv},idx)
        self.assertEqual((zero,dup),(1,1));np.testing.assert_array_equal(clean,idx[[0,2,3]])

    def test_uv_projection_splits_seams_without_moving_vertices(self):
        a={'POSITION':np.array([[0,0,0],[1,0,0],[0,0,1],[0,1,0]],dtype='f4')}
        idx=np.array([[0,2,1],[0,1,3]]);attrs,new=project_uv(a,idx,1/3)
        np.testing.assert_array_equal(attrs['POSITION'][new],a['POSITION'][idx])
        self.assertGreater(len(attrs['POSITION']),len(a['POSITION']))
        uv=attrs['TEXCOORD_0'][new];self.assertTrue((abs(np.linalg.det(uv[:,1:]-uv[:,:1]))>0).all())

    def test_repaired_sources_are_finite_and_have_no_identical_or_empty_faces(self):
        for row in REPORT:
            j,b=read(ROOT/row['file'])
            for mesh in j['meshes']:
                for p in mesh['primitives']:
                    a=data(j,b,p);idx=triangles(j,b,p)
                    self.assertTrue(all(np.isfinite(v).all()for v in a.values()),row['file'])
                    self.assertLess(idx.max(),len(a['POSITION']))
                    _,zero,dup=keep_faces(a,idx);self.assertEqual((zero,dup),(0,0),(row['file'],mesh.get('name')))

    def test_all_surviving_geometry_normals_and_authored_uvs_are_preserved(self):
        for row in REPORT:
            old,ob=read(BASE/row['file']);new,nb=read(ROOT/row['file'])
            repairs={p['mesh']:p for p in row['parts']}
            self.assertEqual(old['nodes'],new['nodes']);self.assertEqual(len(old['meshes']),len(new['meshes']))
            for om,nm in zip(old['meshes'],new['meshes']):
                self.assertEqual(len(om['primitives']),len(nm['primitives']))
                for op,np_ in zip(om['primitives'],nm['primitives']):
                    oa=data(old,ob,op);na=data(new,nb,np_);idx=triangles(old,ob,op)
                    clean,_,_=keep_faces(oa,idx);ni=triangles(new,nb,np_)
                    keys=sorted(oa)
                    if repairs.get(om.get('name'),{}).get('uv_added'):keys=[k for k in keys if k!='TEXCOORD_0']
                    # In untouched primitives the actual buffers remain identical.
                    if om.get('name')not in repairs:
                        np.testing.assert_array_equal(ni,idx)
                        for k in keys:np.testing.assert_array_equal(oa[k],na[k])
                    else:
                        av=np.concatenate([oa[k][clean].astype('f8')for k in keys],axis=2)
                        bv=np.concatenate([na[k][ni].astype('f8')for k in keys],axis=2)
                        self.assertEqual(oriented_rows(av),oriented_rows(bv),(row['file'],om.get('name')))

    def test_material_colours_and_embedded_images_are_exactly_preserved(self):
        for row in REPORT:
            variants=[row['file']]+([row['file'][:-4]+'.k.glb']if row['compressed_geometry_updated']else[])
            for url in variants:
                old,ob=read(BASE/url);new,nb=read(ROOT/url)
                for key in ['materials','textures','samplers','images','extensionsUsed','extensionsRequired']:
                    self.assertEqual(old.get(key),new.get(key),(url,key))
                self.assertEqual(image_bytes(old,ob),image_bytes(new,nb),url)

    def test_missing_and_constant_tiled_uvs_have_real_surface_coverage(self):
        for row in REPORT:
            j,b=read(ROOT/row['file'])
            for mesh in j['meshes']:
                for p in mesh['primitives']:
                    mat=j['materials'][p.get('material',0)]
                    if not mat.get('pbrMetallicRoughness',{}).get('baseColorTexture'):continue
                    a=data(j,b,p);self.assertIn('TEXCOORD_0',a,(row['file'],mesh.get('name')))
                    self.assertGreater(np.ptp(a['TEXCOORD_0'],axis=0).max(),1e-6,(row['file'],mesh.get('name')))
                    if any(r['mesh']==mesh.get('name')and r['uv_added']for r in row['parts']):
                        uv=a['TEXCOORD_0'][triangles(j,b,p)].astype(float)
                        self.assertTrue((abs(np.linalg.det(uv[:,1:]-uv[:,:1]))>1e-12).all(),(row['file'],mesh.get('name')))

    def test_compressed_and_distant_models_are_current(self):
        sources=json.loads((ROOT/'assets/ktx2_sources.json').read_text());index=set(json.loads((ROOT/'assets/ktx2_index.json').read_text()));lods=json.loads((ROOT/'assets/building_lods/index.json').read_text())
        for row in REPORT:
            url=row['file'];j,b=read(ROOT/url)
            if url in index:
                self.assertTrue(row['compressed_geometry_updated'],url)
                self.assertEqual(sources[url],hashlib.sha1((ROOT/url).read_bytes()).hexdigest())
                self.assertTrue(geometry_equal(j,b,*read(ROOT/(url[:-4]+'.k.glb'))),url)
            if url in lods:
                lod=lods[url];self.assertEqual(lod['sourceSha256'],hashlib.sha256((ROOT/url).read_bytes()).hexdigest())
                lj,lb=read(ROOT/lod['url']);self.assertFalse(lj.get('images'));self.assertGreater(lod['after'],0);self.assertLess(lod['after'],lod['before'])
                self.assertEqual(sum(len(triangles(lj,lb,p))for n in lj['nodes']if'mesh'in n for p in lj['meshes'][n['mesh']]['primitives']),lod['after'])
                for m in lj['materials']:self.assertLess(m['extras']['lodSourceMaterialIndex'],len(j['materials']))

if __name__=='__main__':unittest.main()
