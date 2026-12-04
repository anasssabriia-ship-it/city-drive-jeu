"""Verify that refining geometry/locomotion did not change the existing atlas."""
import json, struct, hashlib
from pathlib import Path
import numpy as np

WORK = Path(__file__).parent / 'refinement'
def read(path):
    b = path.read_bytes(); n = struct.unpack_from('<I',b,12)[0]
    return b, json.loads(b[20:20+n]), b[28+n:]
before, a, ab = read(WORK/'before.glb')
after, b, bb = read(WORK/'motion.glb')
def view(g,binary,i):
    v = g['bufferViews'][i]
    return binary[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
def attribute(g,binary,key):
    i = g['meshes'][0]['primitives'][0]['attributes'][key]
    v = g['accessors'][i]
    return view(g,binary,v['bufferView'])
for key in ['TEXCOORD_0','WEIGHTS_0','JOINTS_0']:
    assert attribute(a,ab,key) == attribute(b,bb,key), key
assert a['materials'] == b['materials']
for i,im in enumerate(a['images']):
    assert view(a,ab,im['bufferView']) == view(b,bb,b['images'][i]['bufferView']), 'texture'
for name in ['Idle','Jump','GIFReference']:
    assert next(c for c in a['animations'] if c['name']==name) == next(c for c in b['animations'] if c['name']==name), name
pa = a['meshes'][0]['primitives'][0]; pb = b['meshes'][0]['primitives'][0]
assert view(a,ab,a['accessors'][pa['indices']]['bufferView']) == view(b,bb,b['accessors'][pb['indices']]['bufferView'])
xyz0 = np.frombuffer(attribute(a,ab,'POSITION'),dtype='<f4').reshape(-1,3)
xyz1 = np.frombuffer(attribute(b,bb,'POSITION'),dtype='<f4').reshape(-1,3)
displacement = np.linalg.norm(xyz1-xyz0,axis=1)
assert displacement.max() > .005
assert len(after) < 5_000_000
report = {
 'bytes':len(after), 'beforeBytes':len(before),
 'triangles':a['accessors'][pa['indices']]['count']//3,
 'vertices':len(xyz0),'modifiedVertices':int((displacement>1e-6).sum()),
 'maxVertexDisplacementM':float(displacement.max()),
 'unchanged':['topology','UV','texture bytes','materials','skin weights','Idle','Jump','GIFReference'],
 'beforeSha256':hashlib.sha256(before).hexdigest(), 'afterSha256':hashlib.sha256(after).hexdigest(),
 'donors':{name:hashlib.sha256((Path('/home/videtics/Téléchargements')/name).read_bytes()).hexdigest() for name in ['mr_man_walking.glb','neymar_runing.glb']},
 'electronLaunched':False, 'renderScope':'Neutral Blender studio, actual exported GLB'
}
(WORK/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
