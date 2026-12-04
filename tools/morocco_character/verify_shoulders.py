"""Conservation checks for the shoulder pass against its exact input asset."""
import hashlib,json,struct
from pathlib import Path
import numpy as np

WORK=Path(__file__).parent/'shoulders'
def read(path):
    raw=path.read_bytes();n=struct.unpack_from('<I',raw,12)[0]
    return raw,json.loads(raw[20:20+n]),raw[28+n:]
before,a,ab=read(WORK/'before.glb');after,b,bb=read(WORK/'candidate.glb')
def view(g,buffer,index):
    v=g['bufferViews'][index]
    return buffer[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
def acc(g,buffer,index):return view(g,buffer,g['accessors'][index]['bufferView'])
assert a['nodes']==b['nodes'] and a['skins']==b['skins'] and a['materials']==b['materials']
for im,im2 in zip(a['images'],b['images']):assert view(a,ab,im['bufferView'])==view(b,bb,im2['bufferView'])
p=a['meshes'][0]['primitives'][0];q=b['meshes'][0]['primitives'][0]
for name in ['POSITION','NORMAL','TEXCOORD_0']:assert acc(a,ab,p['attributes'][name])==acc(b,bb,q['attributes'][name]),name
assert acc(a,ab,p['indices'])==acc(b,bb,q['indices'])
changed={'LeftShoulder','RightShoulder','LeftArm','RightArm','LeftForeArm','RightForeArm','LeftHand','RightHand'}
for anim in a['animations']:
    target=next(c for c in b['animations'] if c['name']==anim['name'])
    for c,d in zip(anim['channels'],target['channels']):
        assert c==d
        sa=anim['samplers'][c['sampler']];sb=target['samplers'][d['sampler']]
        assert acc(a,ab,sa['input'])==acc(b,bb,sb['input'])
        if anim['name']!='Run' or c['target']['path']!='rotation' or a['nodes'][c['target']['node']]['name'] not in changed:
            assert acc(a,ab,sa['output'])==acc(b,bb,sb['output']), (anim['name'],a['nodes'][c['target']['node']]['name'])
# Only the upper-torso weights may change.
xyz=np.frombuffer(acc(a,ab,p['attributes']['POSITION']),dtype='<f4').reshape(-1,3)
wa=np.frombuffer(acc(a,ab,p['attributes']['WEIGHTS_0']),dtype='<f4').reshape(-1,4)
wb=np.frombuffer(acc(b,bb,q['attributes']['WEIGHTS_0']),dtype='<f4').reshape(-1,4)
changed_weights=np.max(np.abs(wa-wb),axis=1)>1e-6
assert np.all((xyz[changed_weights,1]>=1.20)&(xyz[changed_weights,1]<=1.505)&(np.abs(xyz[changed_weights,0])<=.21))
assert np.all(np.abs(wb.sum(1)-1)<1e-5)
assert len(after)<5_000_000
report={'bytes':len(after),'beforeBytes':len(before),'changedSkinVertices':int(changed_weights.sum()),'changedRunBones':sorted(changed),
 'unchanged':['mesh positions','normals','UV','textures','materials','skeleton','Run legs and torso tracks','Walk tracks','Idle tracks','Jump tracks','GIFReference tracks'],
 'skinScope':'upper torso only, 4 influences, normalized',
 'beforeSha256':hashlib.sha256(before).hexdigest(),'afterSha256':hashlib.sha256(after).hexdigest(),
 'electronLaunched':False,'renderScope':'Paired Blender renders of the actual exported GLBs'}
(WORK/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
