"""Rubans de chaussée (roads_trunk / primary / secondary) des tuiles autour de la promenade, en coordonnées carte
(x, z du jeu) -> routes_boulevard.json (polygones) ; coupe du boulevard à quelques x.
    python tools/promenade_hassan2/routes_boulevard.py"""
import sys, json
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from glb import GLB
ICI = Path(__file__).resolve().parent; EX = Path(r'C:\dev\game\export_unreal')
man = json.loads((EX / 'manifeste.json').read_text())
tris = []
for t in man['tuiles']:
    b = t['bornes']
    if b[1] < -1600 or b[0] > 100 or b[3] < -500 or b[2] > 200: continue
    g = GLB(EX / t['fichier']); o = t['origine']
    for node, prim, P, ids in g.geometry((0, 0, 0)):
        if not any(k in node for k in ('roads_trunk', 'roads_primary', 'roads_secondary')): continue
        P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        for a, b_, c in I:
            q = [(P[k][0] + o[0], P[k][2] + o[2]) for k in (a, b_, c)]
            if abs(Polygon(q).area) > 1e-4: tris.append(Polygon(q))
R = shapely.union_all(tris).buffer(0.05).buffer(-0.05)
json.dump(shapely.geometry.mapping(R), open(ICI / 'routes_boulevard.json', 'w'))
prom = json.loads(Path(r'C:\dev\game\tools\promenade.json').read_text())
E = np.array(prom['paving_road_edge'])
for x in (-1300, -1000, -700, -470, -300, -150):
    ze = np.interp(x, E[:, 0], E[:, 1])
    cut = R.intersection(LineString([(x, ze - 1), (x, ze + 80)]))
    segs = [g for g in getattr(cut, 'geoms', [cut]) if not g.is_empty]
    print('x %d bord promenade z %.1f :' % (x, ze), ['%.1f..%.1f (%.1f m)' % (min(s.coords[0][1], s.coords[-1][1]), max(s.coords[0][1], s.coords[-1][1]), s.length) for s in segs])
