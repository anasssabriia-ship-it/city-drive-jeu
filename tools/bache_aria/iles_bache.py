# Îlots candidats de l'auvent (bâche) du café Aria : boîtes en m (repère du relevé terrasse) -> iles_auvent.json
import json, struct, numpy as np
S = 33.687; Z0 = -0.3144
b = open(r'C:\dev\game\assets\godot\angle_cafe_light.glb', 'rb').read(); L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+L]); binb = b[28+L:]
def acc(i, n, dt):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0)
    return np.frombuffer(binb[o:o+a['count']*n*4], dtype=dt).reshape(-1, n)
pr = j['meshes'][1]['primitives'][0]
pos = acc(pr['attributes']['POSITION'], 3, np.float32); idx = acc(pr['indices'], 1, np.uint32).reshape(-1, 3)
comp = np.load(r'C:\dev\game\tools\terrasse_aria\comp_glb.npy')
m = np.c_[pos[:, 0]*S, -pos[:, 2]*S, (pos[:, 1]-Z0)*S]
nc = comp.max()+1; mn = np.full((nc, 3), 1e9); mx = np.full((nc, 3), -1e9); np.minimum.at(mn, comp, m); np.maximum.at(mx, comp, m)
used = np.zeros(nc, bool); used[comp[idx[:, 0]]] = True
c = (mn+mx)/2
sel = [int(i) for i in range(nc) if used[i] and mx[i, 2] > 3.3 and mx[i, 2] < 7.0 and c[i, 1] < 1.0 and abs(c[i, 0]) < 15.5]
json.dump({str(i): [mn[i].round(3).tolist(), mx[i].round(3).tolist()] for i in sel}, open('iles_auvent.json', 'w'))
print(len(sel))
