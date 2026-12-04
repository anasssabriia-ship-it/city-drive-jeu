"""#10 (2026-11-24, « voilà le jardin, il faut juste ajouter quelques arbres, comme les arbres de Megarama ») : palmiers des
Canaries du bosquet du rond-point de Megarama (SM_ClotureJardin_PalmierCanaries, échelle 0,95..1,25), une vingtaine,
sur les pelouses du jardin (végétation des tuiles dans le tracé #10, à 2 m des allées), écartés de 7 m -> palmiers_10.json
(lu par instances_gc.py : sorte tree_grand_chantier_canaries).    python tools/grand_chantier/jardin_10.py"""
from pathlib import Path
import json, sys, math
import numpy as np, shapely
from shapely.geometry import Polygon, Point
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from sonde import zone; from glb_outils import GLB
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text())
Z = zone('10', 0); veg = []; autre = []; H = []
for t in man['tuiles']:
    b = t['bornes']
    if not Z.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        P = np.asarray(P, float) + t['origine']; I = np.asarray(ids).reshape(-1, 3); I = I[I[:, 0] != I[:, 1]]
        tr = [Polygon(P[x][:, [0, 2]]) for x in I]; tr = [g for g in tr if g.is_valid and g.area > 1e-4 and g.intersects(Z)]
        if 'vegetation' in node: veg += tr; H.append(P)
        elif not node.startswith('Terrain'): autre += tr
V = shapely.union_all(veg).intersection(Z).difference(shapely.union_all(autre).buffer(2.0) if autre else Polygon()).buffer(-1.5)
H = np.vstack(H); rng = np.random.default_rng(1024); pts = []
x0, y0, x1, y1 = V.bounds; essais = 0
while len(pts) < 22 and essais < 20000:
    essais += 1; p = (rng.uniform(x0, x1), rng.uniform(y0, y1))
    if not V.contains(Point(p)) or any(math.dist(p, q) < 7 for q in pts): continue
    pts.append(p)
out = []
for x, y in pts:
    j = np.argmin(np.hypot(H[:, 0] - x, H[:, 2] - y))
    out.append(dict(x=round(x, 2), y=round(y, 2), z=round(float(H[j, 1]), 2), ech=round(float(rng.uniform(.95, 1.25)), 2), cap=round(float(rng.uniform(0, 360)), 1)))
json.dump(out, open(ICI / 'palmiers_10.json', 'w'))
print(len(out), 'palmiers dans le jardin #10 (pelouses %.0f m2)' % V.area)
