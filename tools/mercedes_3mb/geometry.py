"""Blender: simplify material groups, keeping original node transforms separately."""
import bpy,sys,os,tempfile,json,math
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
sys.path.insert(0,str(ROOT/'tools'))
from glb_reader import _accessor
from mathutils.bvhtree import BVHTree

scale=float(os.environ.get('CAR_SCALE','.35'));selected=os.environ.get('CAR_SELECTED','').split(',')
for name in NAMES:
    if selected!=['']and name not in selected:continue
    j,b=read(DOWNLOADS/(name+'.glb'));assert not j.get('skins')and not j.get('animations')
    for node in j['nodes']:
        if 'mesh'in node:node['name']=f"srcmesh_{node['mesh']:04d}"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp)/'source.glb';write(p,j,b);bpy.ops.import_scene.gltf(filepath=str(p))
    result={};report=[]
    for mi,m in enumerate(j['meshes']):
        assert len(m['primitives'])==1
        prim=m['primitives'][0];mat=j['materials'][prim['material']]['name'];o=bpy.data.objects[f'srcmesh_{mi:04d}'];mesh=o.data
        # Blender imports glTF geometry with Y-up -> Z-up coordinates. Grafting
        # data back into the original hierarchy requires the inverse conversion.
        positions=np.empty(len(mesh.vertices)*3,dtype='f4');mesh.vertices.foreach_get('co',positions)
        source_positions=_accessor(j,b,prim['attributes']['POSITION'])
        imported=positions.reshape(-1,3)[:,[0,2,1]]*np.array([1,1,-1],dtype='f4')
        tolerance=max(float(np.ptp(source_positions,axis=0).max())*1e-5,1e-5)
        assert np.allclose(imported.min(0),source_positions.min(0),atol=tolerance)and np.allclose(imported.max(0),source_positions.max(0),atol=tolerance),(name,mi,'coordinate conversion')
        mesh.calc_loop_triangles();before=len(mesh.loop_triangles);r=ratio(name,m.get('name',''),mat,scale)
        # No round trip for unchanged exterior geometry: pack.py uses source arrays.
        if r>=.999 or before<100:
            report.append({'mesh':mi,'material':mat,'before':before,'after':before,'ratio':1.});continue
        bpy.context.view_layer.objects.active=o
        mod=o.modifiers.new('Selective reduction','DECIMATE');mod.ratio=max(r,8/before);mod.use_collapse_triangulate=True
        bpy.ops.object.modifier_apply(modifier=mod.name);mesh=o.data
        inner=('Cabin'in mat or'Engine'in mat or'Dashboard'in mat or'SM_Engine_'in m.get('name','')or mat in ['Interiors','Badges_Interior'])
        if not inner:
            # Interpolating imported split normals during collapse produced
            # false dents in reflective paint. Rebuild smooth geometric normals,
            # retaining true sharp corners at 50 degrees.
            mesh.normals_split_custom_set([(0.,0.,0.)]*len(mesh.loops))
            for polygon in mesh.polygons:polygon.use_smooth=True
            mesh.set_sharp_from_angle(angle=math.radians(50))
        mesh.calc_loop_triangles()
        if not mesh.loop_triangles:
            report.append({'mesh':mi,'material':mat,'before':before,'after':before,'ratio':1.});continue
        loops=np.array([t.loops[:]for t in mesh.loop_triangles],dtype='i4').ravel()
        vi=np.empty(len(mesh.loops),dtype='i4');mesh.loops.foreach_get('vertex_index',vi)
        pos=np.empty(len(mesh.vertices)*3,dtype='f4');mesh.vertices.foreach_get('co',pos)
        normal=np.empty(len(mesh.corner_normals)*3,dtype='f4');mesh.corner_normals.foreach_get('vector',normal)
        arrays={'POSITION':pos.reshape(-1,3)[vi[loops]][:,[0,2,1]]*np.array([1,1,-1],dtype='f4'),'NORMAL':normal.reshape(-1,3)[loops][:,[0,2,1]]*np.array([1,1,-1],dtype='f4')}
        for ui,layer in enumerate(mesh.uv_layers):
            uv=np.empty(len(mesh.loops)*2,dtype='f4');layer.data.foreach_get('uv',uv)
            values=uv.reshape(-1,2)[loops].copy();values[:,1]=1-values[:,1]
            arrays[f'TEXCOORD_{ui}']=values
        if name==NAMES[0]and '1236020001'in mat:
            # Transfer the authored paint normal/UV fields from the closest source
            # triangle. This avoids false dents and wavy decals after collapse.
            source_indices=_accessor(j,b,prim['indices']).reshape(-1,3).astype(int)
            source_normals=_accessor(j,b,prim['attributes']['NORMAL'])
            source_uv={k:_accessor(j,b,v)for k,v in prim['attributes'].items()if k.startswith('TEXCOORD_')}
            tree=BVHTree.FromPolygons(source_positions.tolist(),source_indices.tolist(),all_triangles=True)
            unique,inv=np.unique(arrays['POSITION'],axis=0,return_inverse=True);fields=[]
            for point in unique:
                hit=tree.find_nearest(point);tri=source_indices[hit[2]];v=source_positions[tri].astype(float)
                e=v[1]-v[0];f=v[2]-v[0];q=np.array(hit[0])-v[0]
                gram=np.array([[e@e,e@f],[e@f,f@f]])
                if abs(np.linalg.det(gram))<1e-14:fields.append(None);continue
                u,w=np.linalg.solve(gram,[q@e,q@f]);weights=np.array([1-u-w,u,w])
                normal=weights@source_normals[tri];normal/=max(np.linalg.norm(normal),1e-12)
                fields.append((normal,{k:weights@values[tri]for k,values in source_uv.items()}))
            for ci,field in enumerate(inv):
                values=fields[field]
                if values is None:continue
                normal,uvs=values
                if normal@arrays['NORMAL'][ci]<.75:continue
                arrays['NORMAL'][ci]=normal
                for k,value in uvs.items():
                    if k in arrays and abs(arrays[k][ci]-value).max()<.03:arrays[k][ci]=value
        keys=sorted(arrays);joined=np.concatenate([arrays[k]for k in keys],axis=1)
        _,first,inv=np.unique(joined,axis=0,return_index=True,return_inverse=True)
        for k,v in arrays.items():result[f'{mi}_{k}']=v[first]
        result[f'{mi}_indices']=inv.astype('u4').reshape(-1,3)
        report.append({'mesh':mi,'material':mat,'before':before,'after':len(loops)//3,'ratio':r})
    np.savez_compressed(OUT/(name+'-geometry.npz'),**result)
    (OUT/(name+'-geometry.json')).write_text(json.dumps({'scale':scale,'parts':report},indent=2))
    print('GEOMETRY_DONE',name,sum(x['before']for x in report),sum(x['after']for x in report),flush=True)
