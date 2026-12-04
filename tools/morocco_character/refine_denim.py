"""Read the unchanged diffuse atlas to distinguish blue cuffs from white shoes."""
import io, json, struct
from pathlib import Path
import numpy as np
from PIL import Image

WORK = Path(__file__).parent / 'refinement'
b = (WORK / 'before.glb').read_bytes()
n = struct.unpack_from('<I', b, 12)[0]
g, binary = json.loads(b[20:20+n]), b[28+n:]
primitive = g['meshes'][0]['primitives'][0]
a = g['accessors'][primitive['attributes']['TEXCOORD_0']]
v = g['bufferViews'][a['bufferView']]
uv = np.frombuffer(binary, dtype='<f4', offset=v.get('byteOffset',0)+a.get('byteOffset',0), count=a['count']*2).reshape(-1,2)
texture = g['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']
im = g['images'][g['textures'][texture]['source']]
v = g['bufferViews'][im['bufferView']]
pixels = np.array(Image.open(io.BytesIO(binary[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB'))
colors = pixels[np.clip((uv[:,1]*pixels.shape[0]).astype(int),0,pixels.shape[0]-1),np.clip((uv[:,0]*pixels.shape[1]).astype(int),0,pixels.shape[1]-1)].astype(float)
mask = (colors[:,2] > colors[:,0]*1.08) & (colors[:,2] > colors[:,1]*1.01)
(WORK/'denim-vertices.json').write_text(json.dumps(np.where(mask)[0].tolist()))
print('Denim samples:', int(mask.sum()))
