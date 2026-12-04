"""Batch Blender job: geometry-only distant buildings with shared source materials.
blender -b -t 2 --python tools/build_building_lods.py -- candidates.json report.json
"""
import bpy, json, struct, sys, hashlib, tempfile, traceback
from pathlib import Path

def read_glb(path):
    b = Path(path).read_bytes(); n = struct.unpack_from('<I', b, 12)[0]
    return json.loads(b[20:20+n]), b[28+n:]

def write_glb(path, j, binary):
    data = json.dumps(j, separators=(',', ':')).encode(); data += b' ' * (-len(data) % 4)
    binary += b'\0' * (-len(binary) % 4)
    Path(path).write_bytes(struct.pack('<III', 0x46546c67, 2, 28+len(data)+len(binary)) + struct.pack('<II',len(data),0x4e4f534a)+data+struct.pack('<II',len(binary),0x004e4942)+binary)

def triangles(j):
    a=j['accessors']
    return sum(sum(a[p['indices']]['count']//3 if 'indices' in p else a[p['attributes']['POSITION']]['count']//3 for p in j['meshes'][n['mesh']]['primitives']) for n in j['nodes'] if 'mesh' in n)

candidates, report_path = sys.argv[sys.argv.index('--')+1:]
report=[]
for entry in json.loads(Path(candidates).read_text()):
    row=dict(entry)
    try:
        target=Path(entry['output'])
        if target.exists(): raise ValueError('Destination exists; refusing overwrite')
        original,binary=read_glb(entry['url']); before=triangles(original)
        row['sourceSha256']=hashlib.sha256(Path(entry['url']).read_bytes()).hexdigest()
        for i,m in enumerate(original.get('materials',[])): m['name']=f'lod_material_{i:04d}'
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'source.glb'; exported=Path(tmp)/'export.glb'
            write_glb(source,original,binary)
            bpy.ops.import_scene.gltf(filepath=str(source))
            converted={}
            for obj in list(bpy.context.scene.objects):
                if obj.type!='MESH': continue
                key=obj.data.as_pointer()
                if key in converted:
                    obj.data=converted[key]; continue
                # Preserve small architectural components and mesh instances.
                if len(obj.data.polygons)<128: converted[key]=obj.data; continue
                obj.data=obj.data.copy()
                bpy.context.view_layer.objects.active=obj
                modifier=obj.modifiers.new('Distant geometry','DECIMATE')
                modifier.ratio=.25; modifier.use_collapse_triangulate=True
                bpy.ops.object.modifier_apply(modifier=modifier.name)
                converted[key]=obj.data
            bpy.ops.export_scene.gltf(filepath=str(exported),export_format='GLB',export_image_format='AUTO',export_animations=False)
            j,b=read_glb(exported)
        for material in j.get('materials',[]):
            index=int(material['name'].removeprefix('lod_material_'))
            material.clear(); material.update(name=f'lod_material_{index:04d}',extras={'lodSourceMaterialIndex':index})
        # Remove image storage entirely. Only geometry accessors reference views now.
        image_views={im['bufferView'] for im in j.get('images',[]) if 'bufferView' in im}
        views=[]; chunks=bytearray(); remap={}
        for i,v in enumerate(j.get('bufferViews',[])):
            if i in image_views: continue
            chunks.extend(b'\0'*(-len(chunks)%4)); old=v.get('byteOffset',0)
            remap[i]=len(views); v=dict(v,byteOffset=len(chunks),buffer=0)
            chunks.extend(b[old:old+v['byteLength']]); views.append(v)
        for a in j.get('accessors',[]):
            if 'bufferView' in a:a['bufferView']=remap[a['bufferView']]
            for sub in a.get('sparse',{}).values():
                if isinstance(sub,dict) and 'bufferView'in sub:sub['bufferView']=remap[sub['bufferView']]
        for k in ['images','textures','samplers','extensionsUsed','extensionsRequired']: j.pop(k,None)
        j['bufferViews']=views; j['buffers']=[{'byteLength':len(chunks)}]
        after=triangles(j)
        if not 0<after<before*.95: raise ValueError(f'Insufficient reduction {before} -> {after}')
        target.parent.mkdir(parents=True,exist_ok=True);write_glb(target,j,bytes(chunks))
        row.update(status='ok',before=before,after=after,bytes=target.stat().st_size,materials=len(j.get('materials',[])))
    except Exception as error:
        row.update(status='error',error=str(error));traceback.print_exc()
    report.append(row);Path(report_path).write_text(json.dumps(report,indent=2))
    print('LOD_PROGRESS',len(report),row['url'],row.get('status'),row.get('after',row.get('error')),flush=True)
