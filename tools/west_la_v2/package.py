"""Validate and copy the complex and its two centred building exports."""
from pathlib import Path
import json,struct,hashlib,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/west_la_complex';DEST=ROOT/'assets/godot';DEST.mkdir(exist_ok=True)
files=[('west_la_complex_3d_v2.glb','west_la_complex_v2.glb',None),('west_la_restaurant_v2.glb','west_la_restaurant_v2.glb','R_'),('auto_nejma_showroom_v2.glb','auto_nejma_showroom_v2.glb','S_')];report={}
for name,target,prefix in files:
 p=OUT/name;raw=p.read_bytes();magic,version,total=struct.unpack_from('<4sII',raw);assert magic==b'glTF' and version==2 and total==len(raw);n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);assert len(raw)<10_000_000 and not g.get('extensionsRequired');assert g.get('images') and all('bufferView' in im for im in g['images'])
 if prefix:assert all(node.get('name','').startswith(prefix) for node in g['nodes'])
 tris=sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives'] if 'indices' in p)
 digest=hashlib.sha256(raw).hexdigest();shutil.copy2(p,DEST/target);assert hashlib.sha256((DEST/target).read_bytes()).hexdigest()==digest
 report[target]=dict(bytes=len(raw),triangles=tris,images=len(g['images']),sha256=digest,building_prefix=prefix)
(OUT/'delivery_validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
