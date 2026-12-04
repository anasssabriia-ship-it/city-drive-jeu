# Mesures de l'auvent du scan (îlots 49 = dessus de la toile, 67 = dessous) : contour, hauteurs, pente par façade.
import json, struct, numpy as np, cv2
S = 33.687; Z0 = -0.3144
b = open(r'C:\dev\game\assets\godot\angle_cafe_light.glb.avant_terrasse', 'rb').read(); L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+L]); binb = b[28+L:]
def acc(i, n, dt):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0)
    return np.frombuffer(binb[o:o+a['count']*n*4], dtype=dt).reshape(-1, n)
pos = acc(4, 3, np.float32); idx = acc(7, 1, np.uint32).reshape(-1, 3); uv = acc(6, 2, np.float32)
comp = np.load(r'C:\dev\game\tools\terrasse_aria\comp_glb.npy')
m = np.c_[pos[:, 0]*S, -pos[:, 2]*S, (pos[:, 1]-Z0)*S]
for ile in (49, 67, 410, 1342):
    p = m[comp == ile]
    hull = cv2.convexHull(p[:, :2].astype(np.float32)).reshape(-1, 2)
    hull = cv2.approxPolyDP(hull.reshape(-1, 1, 2), 0.15, True).reshape(-1, 2)
    print('ILE', ile, len(p), 'h %.2f..%.2f' % (p[:, 2].min(), p[:, 2].max()))
    print('  contour', [tuple(np.round(q, 2)) for q in hull])
np.savez(r'C:\dev\game\tools\bache_aria\auvent_pts.npz', p49=m[comp == 49], p67=m[comp == 67])
