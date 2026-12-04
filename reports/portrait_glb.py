import json,struct,io
import numpy as np, cv2
from PIL import Image
from pathlib import Path
out=Path('resultats_codex/personnage_reference_match_20261203')
b=(out/'morocco_reference_refined.glb').read_bytes()
length=struct.unpack_from('<I',b,12)[0]
j=json.loads(b[20:20+length]); buf=bytearray(b[28+length:])
def read(i):
 a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]
 return np.frombuffer(buf,dtype={5123:'<u2',5125:'<u4',5126:'<f4',5121:'u1'}[a['componentType']],offset=v.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*{'VEC3':3,'VEC4':4,'VEC2':2,'SCALAR':1}[a['type']]).reshape(a['count'],-1).copy()
pos,norm,uv,joints,weights,idx=[read(i) for i in range(6)]
idx=idx.reshape(-1,3)
def thumb():
 mat=j['materials'][0]; tid=mat['pbrMetallicRoughness']['baseColorTexture']['index'];v=j['bufferViews'][j['images'][j['textures'][tid]['source']]['bufferView']]; tex=np.array(Image.open(io.BytesIO(buf[v['byteOffset']:v['byteOffset']+v['byteLength']])).convert('RGB'))
 f=idx[pos[idx,1].mean(1)>1.49]; col=tex[(uv[f,1].mean(1)*1023).astype(int),(uv[f,0].mean(1)*1023).astype(int)]
 for axis in (0,2):
  pts=np.stack([220+pos[:,axis]*1400,40+(1.80-pos[:,1])*1400],1).astype(int); img=np.full((495,440,3),100,np.uint8); order=np.argsort(pos[f,2-axis].mean(1))
  for k in order:cv2.fillConvexPoly(img,pts[f[k]],col[k].tolist())
  Image.fromarray(img).save(out/f'rest{axis}.png')
if __name__=='__main__':thumb()
