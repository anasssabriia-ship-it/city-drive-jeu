import json, struct, numpy as np, cv2
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
S = 33.687; Z0 = -0.3144
b = open(r'C:\dev\game\assets\godot\angle_cafe_light.glb.avant_terrasse', 'rb').read()
L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+L]); binb = b[28+L:]
def acc(i, n):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0)
    dt = np.float32 if a['componentType'] == 5126 else np.uint32
    return np.frombuffer(binb[o:o+a['count']*n*4], dtype=dt).reshape(-1, n)
pos = acc(4, 3); idx = acc(7, 1).reshape(-1, 3)
m = np.c_[pos[:, 0]*S, -pos[:, 2]*S, (pos[:, 1]-Z0)*S]
nv = len(pos); e = np.r_[idx[:, [0, 1]], idx[:, [1, 2]]]
nc, comp = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)), directed=False)
mn = np.full((nc, 3), 1e9); mx = np.full((nc, 3), -1e9); np.minimum.at(mn, comp, m); np.maximum.at(mx, comp, m)
cen = (mn+mx)/2; ext = mx-mn
ret = set(np.load(r'C:\dev\game\tools\terrasse_aria\iles_retirees.npy').tolist())
nf = np.bincount(comp[idx[:, 0]], minlength=nc)
for i in range(nc):
    if i in ret or nf[i] < 6: continue
    if cen[i, 1] < 2.2 and abs(cen[i, 0]) < 15 and cen[i, 1] > -16 and mx[i, 2] > 0.1 and mn[i, 2] < 4.5 and max(ext[i, 0], ext[i, 1]) < 4:
        print(i, nf[i], 'c=(%.2f,%.2f) ext=%.2fx%.2f h=%.2f..%.2f' % (cen[i, 0], cen[i, 1], ext[i, 0], ext[i, 1], mn[i, 2], mx[i, 2]))
np.save(r'C:\dev\game\tools\terrasse_aria\comp_glb.npy', comp)
