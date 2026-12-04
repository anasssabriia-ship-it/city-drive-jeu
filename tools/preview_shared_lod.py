"""Reconstitute a geometry-only LOD with original materials for offline preview.
Usage: python3 tools/preview_shared_lod.py original.glb lod.glb /tmp/preview.glb
"""
import json, struct, sys
from pathlib import Path

def read(p):
 b=Path(p).read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
a,ab=read(sys.argv[1]);j,b=read(sys.argv[2]);b=bytearray(b)
indices=[m['extras']['lodSourceMaterialIndex'] for m in j['materials']]
for m in j['meshes']:
 for p in m['primitives']:
  if 'material'in p:p['material']=indices[p['material']]
j['materials']=a.get('materials',[])
for key in ['textures','samplers','extensionsUsed','extensionsRequired']:
 if key in a:j[key]=a[key]
j['images']=[]
for image in a.get('images',[]):
 im=dict(image)
 if 'bufferView'in im:
  v=a['bufferViews'][im['bufferView']];b.extend(b'\0'*(-len(b)%4));offset=len(b)
  b.extend(ab[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])
  im['bufferView']=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':v['byteLength']})
 j['images'].append(im)
j['buffers']=[{'byteLength':len(b)}];b.extend(b'\0'*(-len(b)%4))
s=json.dumps(j).encode();s+=b' '*(-len(s)%4)
Path(sys.argv[3]).write_bytes(struct.pack('<III',0x46546c67,2,28+len(s)+len(b))+struct.pack('<II',len(s),0x4e4f534a)+s+struct.pack('<II',len(b),0x004e4942)+b)
