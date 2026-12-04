"""Prepares the Préfecture d'arrondissements de Casablanca-Anfa (boulevard
Moulay Youssef, against the north side of the Melliber hotel) from its
generated model (Hi3D): the model as delivered (mesh, materials, textures),
less its side wall that stands against the hotel (+x in the model, behind
the hotel's taller north wall). Nothing else is changed. The game places it
(landmark PREFECTURE_ANFA in src/main.js) in the hotel's frame, its front on
the boulevard in line with the hotel's.

    python3 tools/prepare_prefecture_anfa.py <Hi3D model>.glb assets/prefecture_anfa.glb
"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_edit import Glb

SIDE_X = 0.37      # the side wall's faces stand beyond this x (the body ends at 0.393)

src, out = sys.argv[1:3]
g = Glb(src)
masks, total, removed = {}, 0, 0
for mi, pi, tris in g.triangles():
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    c = tris.mean(1)
    against = (n[:, 0] > 0.7) & (c[:, 0] > SIDE_X)
    masks[(mi, pi)] = ~against
    total += len(tris); removed += int(against.sum())
g.keep_triangles(masks)
g.save(out)
print(f'{removed} / {total} triangles removed ({100 * removed / total:.1f} %) ->', out)
