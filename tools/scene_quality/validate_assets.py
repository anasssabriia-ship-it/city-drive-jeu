from pathlib import Path
import json,struct,hashlib,io
from PIL import Image
import numpy as np
def load(path):
 raw=path.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);return g,raw[28+n:28+n+struct.unpack_from('<I',raw,20+n)[0]]
R=Path(__file__).resolve().parents[2];O=R/'render-backups/scene_quality_20261109'
index=set(json.loads((R/'assets/ktx2_index.json').read_text()));sources=json.loads((R/'assets/ktx2_sources.json').read_text());lods=json.loads((R/'assets/building_lods/index.json').read_text())
results=[]
for file in ['assets/godot/angle_cafe_light.glb','assets/godot/marocain_light.glb']:
 before,old=load(O/file);after,new=load(R/file);compressed,ktx=load(R/(file[:-4]+'.k.glb'))
 imageviews={im['bufferView']for im in before['images']}
 assert not imageviews.intersection(a.get('bufferView')for a in before['accessors'])
 for key in ['meshes','nodes','materials','accessors']:assert before[key]==after[key],key
 def chunk(g,b,i):v=g['bufferViews'][i];return b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
 for i in range(len(before['bufferViews'])):
  if i not in imageviews:assert chunk(before,old,i)==chunk(after,new,i)==chunk(compressed,ktx,i)
 assert file in index and sources[file]==hashlib.sha1((R/file).read_bytes()).hexdigest()
 assert lods[file]['sourceSha256']==hashlib.sha256((R/file).read_bytes()).hexdigest()
 # Pixels inside the image that has no padding (the sign) retain alpha too.
 if 'angle_cafe' in file:
  a=Image.open(io.BytesIO(chunk(before,old,before['images'][0]['bufferView']))).convert('RGBA');b=Image.open(io.BytesIO(chunk(after,new,after['images'][0]['bufferView']))).convert('RGBA');assert np.array_equal(a,b)
 results.append({'file':file,'geometry_uv_materials_nodes_unchanged':True,'compressed_geometry_identical':True,'registry_hashes_valid':True,'original_compressed_bytes':(O/(file[:-4]+'.k.glb')).stat().st_size,'delivered_compressed_bytes':(R/(file[:-4]+'.k.glb')).stat().st_size})
(O/'asset-validation.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
