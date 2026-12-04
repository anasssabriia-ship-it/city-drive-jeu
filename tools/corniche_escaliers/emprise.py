"""Emprise au sol (enveloppe convexe des sommets à moins de 1,5 m) d'un repère du manifeste, en coordonnées du jeu.
    blender -b --python tools/corniche_escaliers/emprise.py -- <url du glb> <sortie.json>"""
import bpy, json, sys
import numpy as np
from mathutils import Matrix
a = sys.argv[sys.argv.index('--') + 1:]; url, sortie = a[0], a[1]
ROOT = 'C:/dev/game/'
m = json.load(open(ROOT + 'export_unreal/manifeste.json', encoding='utf8'))
r = next(x for x in m['reperes'] + m.get('reperesTraites', []) if x.get('url') == url)
M = np.array(r['matrice'], float).reshape(4, 4).T          # colonne -> matrice jeu (x, y haut, z)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=ROOT + url)
P = []
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    W = o.matrix_world
    for v in o.data.vertices:
        p = W @ v.co; P.append((p.x, p.z, -p.y))                 # Blender -> glTF (x, y haut, z)
P = np.array(P); P = (M @ np.c_[P, np.ones(len(P))].T).T[:, :3]
bas = P[P[:, 1] < P[:, 1].min() + 1.5][:, [0, 2]]
import math
def hull(pts):
    pts = sorted(set(map(tuple, np.round(pts, 2))))
    def c(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and c(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and c(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]
h = hull(bas)
json.dump({'url': url, 'sol': float(P[:, 1].min()), 'enveloppe': h, 'n_bas': len(bas)}, open(sortie, 'w'))
print('EMPRISE', len(h), 'sommets', 'sol %.2f' % P[:, 1].min())
