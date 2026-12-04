"""Tracés 6 et 7 (2026-12-04, « 7 et 6 supprimes ces bouts de trottoir ») : deux croissants de terre-plein gazonné au milieu
de la chaussée (SM_sys_median_corps, tools/unreal/terre_plein_arrondi.py ; sommets bruts = monde, nœud translaté de -ORIGINE). Triangles dont
le centre est dans le tracé (+ 1 m) dégénérés ; sauvegarde .avant_zerktouni_roudani. Réimport : tools/unreal/terre_plein_import.py.
    python tools/zerktouni_roudani/croissants.py"""
import json, struct, shutil
from pathlib import Path
import numpy as np, shapely
J = Path('C:/dev/game'); F = J / 'export_unreal_systemes/reperes_traites/SM_sys_median_corps.glb'
O = np.array([12.71368, 0.0, 703.67908])
A = {a['num']: a for a in json.load(open(J / 'tools/zerktouni_roudani/annotations.json'))['annotations']}
Z = shapely.union_all([shapely.Polygon(A[k]['points']).buffer(1.0) for k in (6, 7)])
sv = F.with_name(F.name + '.avant_zerktouni_roudani')
if not sv.exists(): shutil.copy2(F, sv)
d = bytearray(sv.read_bytes()); n = struct.unpack('<I', d[12:16])[0]; G = json.loads(d[20:20 + n]); B0 = 20 + n + 8
def vue(i):
    a = G['accessors'][i]; v = G['bufferViews'][a['bufferView']]; return B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0), a
tot = 0
for me in G['meshes']:
    for pr in me['primitives']:
        po, pa = vue(pr['attributes']['POSITION']); P = np.frombuffer(bytes(d[po:po + pa['count'] * 12]), '<f4').reshape(-1, 3)
        if 'indices' not in pr:                                             # (sommets par 3 : ramenés sur le 1er)
            st = G['bufferViews'][pa['bufferView']].get('byteStride', 12)
            if st != 12: continue
            Q = P.copy(); T = Q[:len(Q) // 3 * 3].reshape(-1, 3, 3); c = T.mean(1); k = shapely.contains_xy(Z, c[:, 0], c[:, 2])
            T[k] = T[k][:, :1, :]; Q[:len(T) * 3] = T.reshape(-1, 3); d[po:po + pa['count'] * 12] = Q.astype('<f4').tobytes(); tot += int(k.sum())
            continue
        io, ia = vue(pr['indices']); dt = {5121: '<u1', 5123: '<u2', 5125: '<u4'}[ia['componentType']]; sz = np.dtype(dt).itemsize
        I = np.frombuffer(bytes(d[io:io + ia['count'] * sz]), dt).reshape(-1, 3).copy()
        c = P[I].mean(1); k = shapely.contains_xy(Z, c[:, 0], c[:, 2])
        I[k] = I[k][:, :1]; tot += int(k.sum())
        d[io:io + ia['count'] * sz] = I.astype(dt).tobytes()
F.write_bytes(d); print('triangles retirés', tot)
