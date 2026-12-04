# lecture minimale d'un .glb (maillages, accessoires) pour les outils du personnage
import json, struct, numpy as np
def lire(chemin):
    b = open(chemin, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    off = 20 + n; ln = struct.unpack('<I', b[off:off + 4])[0]; B = b[off + 8:off + 8 + ln]
    def acc(i):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
        comp = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a['componentType']]
        nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(B, comp, count=a['count'] * nc, offset=o).reshape(a['count'], nc).copy()
    out = {}
    for m in j['meshes']:
        p = m['primitives'][0]
        out[m['name']] = dict(P=acc(p['attributes']['POSITION']), N=acc(p['attributes']['NORMAL']), UV=acc(p['attributes']['TEXCOORD_0']), I=acc(p['indices']).ravel().astype(np.int64))
    return out

def rasteriser(P, N, UV, I, W, H):
    """texel -> position 3D, normale, triangle (−1 = vide)"""
    pos = np.zeros((H, W, 3), np.float32); nor = np.zeros((H, W, 3), np.float32); tri = -np.ones((H, W), np.int32)
    T = I.reshape(-1, 3); uv = UV * [W, H] - 0.5
    for k, t in enumerate(T):
        a, b, c = uv[t]
        x0 = int(np.floor(min(a[0], b[0], c[0]))); x1 = int(np.ceil(max(a[0], b[0], c[0])))
        y0 = int(np.floor(min(a[1], b[1], c[1]))); y1 = int(np.ceil(max(a[1], b[1], c[1])))
        x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, W - 1); y1 = min(y1, H - 1)
        if x1 < x0 or y1 < y0: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12: continue
        l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / d
        l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / d
        l3 = 1 - l1 - l2
        m = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        if not m.any(): continue
        L = np.stack([l1[m], l2[m], l3[m]], 1)
        pos[ys[m], xs[m]] = L @ P[t]; nor[ys[m], xs[m]] = L @ N[t]; tri[ys[m], xs[m]] = k
    return pos, nor, tri
