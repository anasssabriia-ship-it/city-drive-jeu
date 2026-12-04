"""Lecture d'un GLB avec les transformations complètes des nœuds (hiérarchie, translation / rotation / échelle / matrix) :
triangles en coordonnées du fichier (repère glTF : y haut, +z = avant des modules). (2026-11-26 : le lecteur des
resultats_codex n'applique ni rotation ni échelle -> mesures fausses sur les modules issus de modèles d'IA.)
    from glb_monde import triangles ; T = triangles(chemin)  -> tableau (n, 3, 3)"""
import json, struct
import numpy as np
def _q(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def _m(nd):
    if 'matrix' in nd: return np.array(nd['matrix'], float).reshape(4, 4).T
    M = np.eye(4); M[:3, :3] = _q(nd.get('rotation', [0, 0, 0, 1])) @ np.diag(nd.get('scale', [1, 1, 1])); M[:3, 3] = nd.get('translation', [0, 0, 0]); return M
def triangles(f, par_noeud=False):
    d = open(f, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; dt = {5121: '<u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]
        st = v.get('byteStride', 0); sz = np.dtype(dt).itemsize * k
        if st and st != sz:
            return np.array([np.frombuffer(d[o + i * st:o + i * st + sz], dt) for i in range(a['count'])])
        return np.frombuffer(d[o:o + a['count'] * sz], dt).reshape(a['count'], k)
    out = []
    def visite(i, M):
        nd = J['nodes'][i]; M = M @ _m(nd)
        if 'mesh' in nd:
            for pr in J['meshes'][nd['mesh']]['primitives']:
                P = acc(pr['attributes']['POSITION']).astype(float); P = P @ M[:3, :3].T + M[:3, 3]
                I = acc(pr['indices']).ravel() if 'indices' in pr else np.arange(len(P))
                out.append((nd.get('name', ''), P[I.reshape(-1, 3)]))
        for c in nd.get('children', []): visite(c, M)
    for r in J['scenes'][J.get('scene', 0)]['nodes']: visite(r, np.eye(4))
    return out if par_noeud else (np.concatenate([t for _, t in out]) if out else np.zeros((0, 3, 3)))
