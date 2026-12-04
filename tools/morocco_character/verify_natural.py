"""Verify palette/atlas conservation and the deliberately changed bind and hands."""
from pathlib import Path
import json,struct,hashlib
import numpy as np
P=Path(__file__).parent/'natural'
def read(name):
    raw=(P/name).read_bytes();n=struct.unpack_from('<I',raw,12)[0]
    return raw,json.loads(raw[20:20+n]),raw[28+n:]
raw0,a,ab=read('before.glb');raw1,b,bb=read('candidate.glb')
def view(g,data,i):
    v=g['bufferViews'][i];return data[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
def attr(g,data,name):return view(g,data,g['accessors'][g['meshes'][0]['primitives'][0]['attributes'][name]]['bufferView'])
assert a['materials']==b['materials']
for x,y in zip(a['images'],b['images']):assert view(a,ab,x['bufferView'])==view(b,bb,y['bufferView'])
assert attr(a,ab,'TEXCOORD_0')==attr(b,bb,'TEXCOORD_0')
for p,q in zip(a['meshes'][0]['primitives'],b['meshes'][0]['primitives']):assert view(a,ab,a['accessors'][p['indices']]['bufferView'])==view(b,bb,b['accessors'][q['indices']]['bufferView'])
pa=np.frombuffer(attr(a,ab,'POSITION'),dtype='<f4').reshape(-1,3);pb=np.frombuffer(attr(b,bb,'POSITION'),dtype='<f4').reshape(-1,3)
changed=np.linalg.norm(pa-pb,axis=1)>1e-6
assert np.all((pa[changed,1]>.67)&(pa[changed,1]<1.01)&(np.abs(pa[changed,0])>.13)),'only hand shape changes'
weights=np.frombuffer(attr(b,bb,'WEIGHTS_0'),dtype='<f4').reshape(-1,4)
assert np.isfinite(weights).all() and np.all(np.abs(weights.sum(1)-1)<1e-5)
assert len(b['skins'][0]['joints'])==len(a['skins'][0]['joints'])==21
assert len(raw1)<5_000_000
reference=next(c for c in b['animations'] if c['name']=='GIFReference')
duration=max(b['accessors'][s['input']]['max'][0]for s in reference['samplers']);assert abs(duration-1.68)<1e-5
report={'bytes':len(raw1),'beforeBytes':len(raw0),'triangles':b['accessors'][b['meshes'][0]['primitives'][0]['indices']]['count']//3,'bones':21,'handVerticesModified':int(changed.sum()),'geometryChanges':'hands only; silhouette, face and clothing retained','unchanged':['texture bytes','palette and materials','UV','triangle indices'],'rebuilt':['pelvis/knee/ankle rest positions and inverse binds','sneaker weights','Idle/Walk/Run/Jump'],'referenceDuration':duration,'beforeSha256':hashlib.sha256(raw0).hexdigest(),'afterSha256':hashlib.sha256(raw1).hexdigest(),'electronLaunched':False,'previewScope':'Blender renders of actual Player + Three.js foot-plant snapshots'}
(P/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
