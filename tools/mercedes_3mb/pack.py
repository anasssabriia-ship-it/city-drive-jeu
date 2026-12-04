"""Pack conventional embedded images and fine 16-bit geometry, no Draco decoder.

KHR_mesh_quantization is supported directly by the project's GLTFLoader.
Each original mesh keeps its parent/pivot; a uniform decode child restores its units.
"""
from common import *
import sys,io,hashlib
import numpy as np
from PIL import Image
sys.path.insert(0,str(ROOT/'tools'))
from glb_reader import _accessor

def pack(name):
    j,old=read(DOWNLOADS/(name+'.glb'));ge=np.load(OUT/(name+'-geometry.npz'))
    materials=j['materials'];orig_accessors=j['accessors'];orig_views=j['bufferViews']
    original=json.loads(json.dumps(j));j['accessors']=[];j['bufferViews']=[];binary=bytearray()
    def view(payload,target=None,stride=None):
        binary.extend(b'\0'*(-len(binary)%4));v={'buffer':0,'byteOffset':len(binary),'byteLength':len(payload)}
        if target:v['target']=target
        if stride:v['byteStride']=stride
        j['bufferViews'].append(v);binary.extend(payload);return len(j['bufferViews'])-1
    def accessor(values,kind,component,normalized=False):
        a=np.ascontiguousarray(values);stride=None
        if a.shape[1]==3 and a.dtype.itemsize==2:
            padded=np.zeros((len(a),4),a.dtype);padded[:,:3]=a;payload=padded.tobytes();stride=8
        else:payload=a.tobytes()
        target=34963 if kind=='SCALAR'else 34962
        acc={'bufferView':view(payload,target,stride),'componentType':component,'count':len(a),'type':kind}
        if normalized:acc['normalized']=True
        if kind=='VEC3'and component==5122 and normalized:acc.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        j['accessors'].append(acc);return len(j['accessors'])-1
    decodes={};report=[]
    for mi,m in enumerate(j['meshes']):
        op=original['meshes'][mi]['primitives'][0];p=m['primitives'][0];mat=materials[p['material']]
        used_uv={int(t.get('extensions',{}).get('KHR_texture_transform',{}).get('texCoord',t.get('texCoord',0)))for _,t in texture_info(mat)}
        a={k:_accessor(original,old,i).copy()for k,i in op['attributes'].items()if k in ['POSITION','NORMAL']or(k.startswith('TEXCOORD_')and int(k.split('_')[-1])in used_uv)}
        idx=_accessor(original,old,op['indices']).ravel().reshape(-1,3).copy()
        if f'{mi}_indices'in ge:
            idx=ge[f'{mi}_indices'];a={k:ge[f'{mi}_{k}'].copy()for k in a}
        pos=a['POSITION'].astype('f8');center=(pos.min(0)+pos.max(0))/2;radius=max((pos.max(0)-pos.min(0)).max()/2,1e-8)
        q=np.rint((pos-center)/radius*32767).astype('i2');decoded=q.astype(float)/32767*radius+center
        decodes[mi]=(center.tolist(),radius)
        encoded={'POSITION':(q,'VEC3',5122,True)}
        normals=np.clip(np.rint(a['NORMAL']*32767),-32767,32767).astype('i2')
        encoded['NORMAL']=(normals,'VEC3',5122,True)
        for k,v in a.items():
            if not k.startswith('TEXCOORD_'):continue
            if v.min()>=0 and v.max()<=1:encoded[k]=(np.rint(v*65535).astype('u2'),'VEC2',5123,True)
            else:encoded[k]=(v.astype('f4'),'VEC2',5126,False)
        # Weld only vertices identical in every encoded attribute. This preserves
        # actual normal/UV seams and changes no decoded position or shading.
        keys=sorted(encoded);records=np.concatenate([encoded[k][0].astype('f8')for k in keys],axis=1)
        _,first,inverse=np.unique(records,axis=0,return_index=True,return_inverse=True)
        idx=inverse[idx];attrs={}
        for k,(values,kind,component,normalized)in encoded.items():attrs[k]=accessor(values[first],kind,component,normalized)
        p['attributes']=attrs;p['indices']=accessor(idx.ravel().reshape(-1,1).astype('u2'if idx.max()<65536 else'u4'),'SCALAR',5123 if idx.max()<65536 else 5125)
        report.append({'mesh':mi,'triangles':len(idx),'vertices':len(first),'max_local_position_error':float(np.linalg.norm(decoded-pos,axis=1).max())})
    original_node_count=len(j['nodes'])
    for ni in range(original_node_count):
        node=j['nodes'][ni]
        if'mesh'not in node:continue
        mi=node.pop('mesh');center,radius=decodes[mi]
        child={'mesh':mi,'translation':center,'scale':[radius]*3}
        node.setdefault('children',[]).append(len(j['nodes']));j['nodes'].append(child)
    color=set();linear=set()
    for mat in materials:
        for key,t in texture_info(mat):
            tex=j['textures'][t['index']];im=tex['source']
            (color if key in ['baseColorTexture','emissiveTexture','specularColorTexture']else linear).add(im)
    image_report=[];dedup={}
    for i,im in enumerate(j.get('images',[])):
        v=orig_views[im['bufferView']];raw=old[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
        image=Image.open(io.BytesIO(raw));alpha=('A'in image.getbands())or(image.mode=='P'and'transparency'in image.info)
        image=image.convert('RGBA'if alpha else'RGB');source_size=image.size
        interior=(i in {0,1,2,3,4,5,11,12,13,14,29,30,31,32,33})if name==NAMES[0]else(i in {4,5,6,19,20,21,22})
        # Exterior colour stays sharper than hidden cabin surfaces and ORM maps.
        maximum=64 if interior else 512
        if not interior and i in linear and i not in color:maximum=256
        if not interior and name==NAMES[0]and i==21:maximum=384  # tyre normal
        if not interior and name==NAMES[1]and i==31:maximum=384  # tyre normal
        if not interior and name==NAMES[1]and i==29:maximum=512  # tyre lettering
        if max(image.size)>maximum:
            scale=maximum/max(image.size);image=image.resize(tuple(max(1,round(v*scale))for v in image.size),Image.Resampling.LANCZOS)
        if alpha and image.getchannel('A').getextrema()==(255,255):image=image.convert('RGB');alpha=False
        png=io.BytesIO();image.save(png,format='PNG',optimize=True);payload=png.getvalue();mime='image/png'
        if i in linear and not alpha:
            palette=image.quantize(colors=256,dither=Image.Dither.NONE)
            error=abs(np.asarray(palette.convert('RGB')).astype(int)-np.asarray(image).astype(int))
            if error.max()<=3 and error.mean()<=.3:
                compact=io.BytesIO();palette.save(compact,format='PNG',optimize=True)
                if len(compact.getvalue())<len(payload):payload=compact.getvalue()
        # Keep efficient source palettes/PNG data when no resizing was needed.
        if source_size==image.size and raw[:8]==b'\x89PNG\r\n\x1a\n'and len(raw)<len(payload):payload=raw
        if i in color and i not in linear and not alpha:
            jpg=io.BytesIO();image.save(jpg,format='JPEG',quality=90,subsampling=0,optimize=True)
            if len(jpg.getvalue())<len(payload)*.9:payload=jpg.getvalue();mime='image/jpeg'
        digest=hashlib.sha256(payload).hexdigest()
        if digest not in dedup:dedup[digest]=view(payload)
        im.update(bufferView=dedup[digest],mimeType=mime);im.pop('uri',None)
        image_report.append({'image':i,'original_size':source_size,'output_size':image.size,'bytes_before':len(raw),'bytes_after':len(payload),'mime':mime,'interior':interior})
    for key in ['extensionsUsed','extensionsRequired']:j[key]=sorted(set(j.get(key,[]))|{'KHR_mesh_quantization'})
    target=OUT/(name+'-candidate.glb');write(target,j,bytes(binary))
    summary={'name':name,'bytes':target.stat().st_size,'triangles':sum(x['triangles']for x in report),'parts':report,'images':image_report}
    (OUT/(name+'-packed.json')).write_text(json.dumps(summary,indent=2));print(name,summary['bytes'],'triangles',summary['triangles'],flush=True)

if __name__=='__main__':
    for name in NAMES:pack(name)
