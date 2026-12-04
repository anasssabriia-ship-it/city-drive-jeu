"""Check the V3 Pershing GLB is complete and Godot-friendly."""
import json,struct
from pathlib import Path
root=Path(__file__).resolve().parents[2]
folder=root/'assets/image_models_20261026/pershing_v3/pershing';path=folder/'pershing_3d_v3.glb'
b=path.read_bytes();magic,version,total=struct.unpack_from('<III',b);off=12;doc=None
while off<len(b):
 n,t=struct.unpack_from('<II',b,off);off+=8;chunk=b[off:off+n];off+=n
 if t==0x4E4F534A:doc=json.loads(chunk.decode('utf8').rstrip(' \0'))
triangles=0
for mesh in doc.get('meshes',[]):
 for primitive in mesh.get('primitives',[]):
  acc=doc['accessors'][primitive['indices']] if 'indices' in primitive else doc['accessors'][primitive['attributes']['POSITION']]
  triangles+=acc['count']//3
checks={'under_10mb':len(b)<10_000_000,'geometry_present':triangles>1000,
        'textures_embedded':len(doc.get('images',[]))>=4,'no_optional_extensions':not doc.get('extensionsUsed')}
report={'bytes':len(b),'triangles':triangles,'embedded_images':len(doc.get('images',[])),
        'extensions':doc.get('extensionsUsed',[]),'checks':checks}
(folder/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
if not all(checks.values()):raise SystemExit(f'Pershing V3 validation failed: {checks}')
print('PERSHING_V3_VALID',report)
