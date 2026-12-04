"""Compare taille avant (Codex V23) / après (Claude) : dimensions, triangles, poids."""
import json, struct, os, sys
import numpy as np

def load(path):
    with open(path, 'rb') as f:
        data = f.read()
    n = struct.unpack_from('<I', data, 12)[0]
    g = json.loads(data[20:20 + n])
    off = 20 + n
    g['_bin'] = data[off + 8:off + 8 + struct.unpack_from('<I', data, off)[0]]
    return g

def positions(g, a):
    # min/max des accesseurs parfois faux dans ces GLB : on lit les vrais sommets
    bv = g['bufferViews'][a['bufferView']]
    st = bv.get('byteStride', 12) // 4
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(g['_bin'], np.float32, (a['count'] - 1) * st + 3, o)[np.arange(a['count'])[:, None] * st + np.arange(3)]

def node_matrix(n):
    if 'matrix' in n:
        return np.array(n['matrix'], float).reshape(4, 4).T
    t = np.array(n.get('translation', [0, 0, 0]), float)
    x, y, z, w = n.get('rotation', [0, 0, 0, 1])
    s = np.array(n.get('scale', [1, 1, 1]), float)
    r = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                  [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                  [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    m = np.eye(4); m[:3, :3] = r * s; m[:3, 3] = t
    return m

def stats(path):
    g = load(path)
    lo, hi, tris = np.full(3, np.inf), np.full(3, -np.inf), 0
    def walk(i, parent):
        nonlocal lo, hi, tris
        n = g['nodes'][i]
        m = parent @ node_matrix(n)
        if 'mesh' in n:
            for p in g['meshes'][n['mesh']]['primitives']:
                a = g['accessors'][p['attributes']['POSITION']]
                v = positions(g, a)
                w = (m @ np.c_[v, np.ones(len(v))].T).T[:, :3]
                lo, hi = np.minimum(lo, w.min(0)), np.maximum(hi, w.max(0))
                cnt = g['accessors'][p['indices']]['count'] if 'indices' in p else a['count']
                if p.get('mode', 4) == 4:
                    tris += cnt // 3
        for c in n.get('children', []):
            walk(c, m)
    scene = g['scenes'][g.get('scene', 0)]
    for i in scene['nodes']:
        walk(i, np.eye(4))
    return lo, hi, tris, os.path.getsize(path)

inv = json.load(open('assets/all_new_models_v23/inventaire.json'))['items']
rows = []
for it in sorted(inv, key=lambda i: i['key']):
    k = it['key']
    a, b = it['output'], f'assets/models_touche_claude/{k}/{k}_claude.glb'
    if not (os.path.exists(a) and os.path.exists(b)):
        print('manque', k, file=sys.stderr); continue
    sa, sb = stats(a), stats(b)
    da, db = sa[1] - sa[0], sb[1] - sb[0]  # glTF : X largeur, Y hauteur, Z profondeur
    rows.append(dict(key=k, avant=dict(L=da[0], H=da[1], P=da[2], tris=sa[2], mo=sa[3] / 1e6),
                     apres=dict(L=db[0], H=db[1], P=db[2], tris=sb[2], mo=sb[3] / 1e6),
                     min_avant=sa[0].round(2).tolist(), min_apres=sb[0].round(2).tolist()))
json.dump(rows, open('assets/models_touche_claude/tailles_avant_apres.json', 'w'), indent=1)
