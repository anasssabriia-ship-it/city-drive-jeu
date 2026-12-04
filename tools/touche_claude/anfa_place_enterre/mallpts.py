import bpy,json,numpy as np,sys
from mathutils import Matrix
S=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
pts=[]
for a in json.load(open(S+'malls.json')):
  before=set(bpy.data.objects)
  bpy.ops.import_scene.gltf(filepath='/home/videtics/Documents/videtics/gitlab/game/'+a['url'])
  m=a['matrix'];M=np.array(m).reshape(4,4).T  # column-major three.js
  # blender world (x,y,z) of glTF -> gltf (x, z, -y)
  for o in set(bpy.data.objects)-before:
    if o.type!='MESH':continue
    W=np.array(o.matrix_world)
    v=np.array([vv.co[:] for vv in o.data.vertices]);
    if not len(v):continue
    v=v@W[:3,:3].T+W[:3,3]
    g=np.c_[v[:,0],v[:,2],-v[:,1],np.ones(len(v))]@M.T
    g[:,1]-=12
    pts.append(g[:,:3])
P=np.concatenate(pts);np.save(S+'mallpts.npy',P);print('PTS',P.shape,P.min(0),P.max(0))
