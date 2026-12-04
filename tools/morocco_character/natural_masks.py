"""Sample existing atlas colours to separate skin, denim and sneakers; no image edits."""
from pathlib import Path
import json,struct,io
import numpy as np
from PIL import Image
P=Path(__file__).parent/'natural';b=(P/'before.glb').read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);bb=b[28+n:]
p=g['meshes'][0]['primitives'][0];a=g['accessors'][p['attributes']['TEXCOORD_0']];v=g['bufferViews'][a['bufferView']]
uv=np.frombuffer(bb,dtype='<f4',offset=v.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*2).reshape(-1,2)
im=g['images'][g['textures'][g['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']];v=g['bufferViews'][im['bufferView']]
rgb=np.array(Image.open(io.BytesIO(bb[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB'))
c=rgb[np.clip((uv[:,1]*rgb.shape[0]).astype(int),0,rgb.shape[0]-1),np.clip((uv[:,0]*rgb.shape[1]).astype(int),0,rgb.shape[1]-1)]
(P/'colors.json').write_text(json.dumps(c.tolist(),separators=(',',':')))
