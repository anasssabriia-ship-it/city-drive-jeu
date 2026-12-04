"""Marquages lissés (2026-11-16, l'utilisateur : « les lignes de routes fluides, pas d'angles, que des courbes ») : les
marquages retracés par Codex le 10 novembre (render-backups/road_markings_20261110/candidate, axes lissés depuis
roads.json, pointillés réguliers, rives sur les vraies emprises) sont extraits des 269 tuiles candidates et regroupés par
carré de 2 km en GLB (coordonnées du monde, matériau M_r8jhh8 des marquages). Les anciens marquages de ces tuiles sont
masqués dans Unreal (tools/unreal/marquages_lisses.py). Écrit assets/marquages_lisses/m_<i>_<j>.glb et tuiles.json.
    python tools/marquages_lisses/extraire.py"""
import json, struct, os, glob
import numpy as np
SRC = r'C:\dev\game\render-backups\road_markings_20261110\candidate'; OUT = r'C:\dev\game\assets\marquages_lisses'
cases = {}; tuiles = []
for f in sorted(glob.glob(os.path.join(SRC, 'tile_*.glb'))):
    d = open(f, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
    def acc(i, dt, k):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(d[o:o + a['count'] * k * np.dtype(dt).itemsize], dt).reshape(-1, k) if k > 1 else np.frombuffer(d[o:o + a['count'] * np.dtype(dt).itemsize], dt)
    eu = False
    for nd in J['nodes']:
        if 'mesh' not in nd or not nd.get('name', '').startswith('markings'): continue
        for p in J['meshes'][nd['mesh']]['primitives']:
            P = acc(p['attributes']['POSITION'], '<f4', 3).astype(np.float32)
            ia = J['accessors'][p['indices']]; I = acc(p['indices'], '<u2' if ia['componentType'] == 5123 else '<u4', 1).astype(np.uint32).reshape(-1, 3)
            I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
            if not len(I): continue
            c = P[I].mean(1); key = (np.floor(c[:, 0] / 2000).astype(int), np.floor(c[:, 2] / 2000).astype(int))
            for k in set(zip(*key)):
                m = (key[0] == k[0]) & (key[1] == k[1]); sub = I[m]; u, inv = np.unique(sub, return_inverse=True)
                L = cases.setdefault(k, []); L.append((P[u], inv.reshape(-1, 3).astype(np.uint32))); eu = True
    if eu: tuiles.append(os.path.basename(f)[:-4])
def ecrire(path, morceaux):
    V = []; I = []; o = 0
    for P, T in morceaux: V.append(P); I.append(T + o); o += len(P)
    V = np.concatenate(V).astype(np.float32); I = np.concatenate(I).astype(np.uint32)
    N = np.tile(np.array([0, 1, 0], np.float32), (len(V), 1))
    bv = V.tobytes() + N.tobytes() + I.tobytes(); bv += b'\0' * (-len(bv) % 4)
    J = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'marquages_lisses', 'mesh': 0}],
         'materials': [{'name': 'M_r8jhh8', 'pbrMetallicRoughness': {'baseColorFactor': [.87, .87, .82, 1], 'metallicFactor': 0, 'roughnessFactor': .7}}],
         'meshes': [{'name': 'marquages_lisses', 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1}, 'indices': 2, 'material': 0}]}],
         'buffers': [{'byteLength': len(bv)}],
         'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': V.nbytes, 'target': 34962}, {'buffer': 0, 'byteOffset': V.nbytes, 'byteLength': N.nbytes, 'target': 34962},
                         {'buffer': 0, 'byteOffset': V.nbytes + N.nbytes, 'byteLength': I.nbytes, 'target': 34963}],
         'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(V), 'type': 'VEC3', 'min': V.min(0).tolist(), 'max': V.max(0).tolist()},
                       {'bufferView': 1, 'componentType': 5126, 'count': len(N), 'type': 'VEC3'},
                       {'bufferView': 2, 'componentType': 5125, 'count': I.size, 'type': 'SCALAR'}]}
    js = json.dumps(J).encode(); js += b' ' * (-len(js) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bv)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bv), 0x004E4942) + bv
    open(path, 'wb').write(out)
os.makedirs(OUT, exist_ok=True)
for (i, j), L in sorted(cases.items()):
    ecrire(os.path.join(OUT, 'm_%d_%d.glb' % (i, j)), L)
json.dump({'tuiles': tuiles, 'glb': ['assets/marquages_lisses/m_%d_%d.glb' % k for k in sorted(cases)]}, open(os.path.join(OUT, 'tuiles.json'), 'w'))
print(len(tuiles), 'tuiles,', len(cases), 'GLB', sum(os.path.getsize(os.path.join(OUT, 'm_%d_%d.glb' % k)) for k in cases) // 1024, 'ko')
