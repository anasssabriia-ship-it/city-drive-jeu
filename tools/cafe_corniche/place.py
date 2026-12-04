"""Placement of the corniche coffee shop (the user, 2026-11-03: at the blue point, against the Restaurant le row and
the corniche's railing): along the pad's axis D (commissariat -> the blue point), its white block at the corniche
end (s = S_END), its terrace against the row's last building (s = S_END - L), its storefront toward the road at
l = L_FRONT. Writes assets/cafe_corniche/place.json (the glb's matrix), zone.json (the map's buildings, trees, props
under it gone), buissons.props.json (bushes in its planters).
    python3 tools/cafe_corniche/place.py
"""
import json, math
import numpy as np
D = np.array([-0.774, -0.632]); D /= np.linalg.norm(D)
LR = np.array([D[1] * -1, D[0]]) * -1                   # (0.632, -0.774): toward the sea
LR = np.array([0.63246, -0.77456])
S_END, L, L_FRONT, DEPTH = 2161.7, 27.8, -2822.0, 9.6     # (s 2161.7: the corniche railing's east end)
O = S_END * D + L_FRONT * LR
X = -D; Z = -LR                                         # model x -> -D, glTF z (the street) -> -LR
M = [X[0], 0, X[1], 0, 0, 1, 0, 0, Z[0], 0, Z[1], 0, round(float(O[0]), 3), 0.02, round(float(O[1]), 3), 1]
def world(x, y):                                        # model (Blender x, y: y toward the back) -> game (x, z)
    return O + X * x + (-Z) * y
foot = [world(-.5, -3.0), world(L + .3, -3.0), world(L + .3, DEPTH + .4), world(-.5, DEPTH + .4)]
R2 = lambda P: [[round(float(a), 2), round(float(b), 2)] for a, b in P]
json.dump({'url': 'assets/cafe_corniche/cafe.glb', 'matrix': M}, open('assets/cafe_corniche/place.json', 'w'))
json.dump({'_doc': 'tools/cafe_corniche/place.py: the coffee shop by the corniche (the map\'s buildings, trees and props under it gone)',
           'replace': [R2(foot)], 'noTrees': True, 'clearProps': [R2(foot)],
           # (the map's service road under the pad: no car parked on its buildings' roofs)
           'closedRoads': [R2([s_ * D + l_ * LR for s_, l_ in ((2066, -2830), (2163, -2830), (2163, -2804), (2066, -2804))])]},
          open('assets/cafe_corniche/zone.json', 'w'))
# bushes along the planters (build.py writes their model coordinates: planters.json)
planters = json.load(open('assets/cafe_corniche/planters.json'))
rng = np.random.default_rng(3)
props = []
for x0, x1, y0, y1, h in planters:
    for x in np.arange(x0 + .6, x1 - .4, 1.1):
        p = world(x, (y0 + y1) / 2)
        props.append(['bush_ixora_free', round(float(p[0]), 2), round(h + .02, 2), round(float(p[1]), 2), round(float(rng.uniform(0, 6.28)), 2)])
json.dump(props, open('assets/cafe_corniche/buissons.props.json', 'w'))
print('origin', O.round(2), 'bushes', len(props), 'footprint', R2(foot))
