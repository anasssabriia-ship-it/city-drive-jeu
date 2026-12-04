"""#4 (2026-11-24, « supprime les routes qui sont à l'intérieur ») : dans le rectangle #4, les rues résidentielles et de
service, chemins piétons et places piétonnes OSM des tuiles (avec leurs coins, trottoirs et marquage) sont rendus
dégénérés ; le boulevard (roads_primary), ses trottoirs (à moins de 2,5 m) et son marquage sont gardés.
Sauvegarde .avant_20261124.    python tools/grand_chantier/routes_4.py"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from sonde import zone; from glb_outils import GLB, degenerer
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text())
Z = zone('4', 0); shapely.prepare(Z)
for t in man['tuiles']:
    b = t['bornes']
    if not Z.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
    o = t['origine']; prim = []
    for node, pr, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        if 'roads_primary' in node or 'roads_secondary' in node or 'roads_trunk' in node:
            P = np.asarray(P, float) + o; prim += [Polygon(P[tr][:, [0, 2]]) for tr in np.asarray(ids).reshape(-1, 3)]
    PR = shapely.union_all([g for g in prim if g.area > 1e-4]) if prim else Polygon()
    G = PR.buffer(2.5); M = PR.buffer(0.3); shapely.prepare(G); shapely.prepare(M)
    def ch(node, P, I):
        c = P[I].mean(1) + (o[0], o[1], o[2]); n = node.lower(); dedans = shapely.contains_xy(Z, c[:, 0], c[:, 2])
        if any(k in n for k in ('roads_residential', 'roads_service', 'paths_footway', 'areas_pedestrian', 'roads_living', 'roads_unclassified')):
            return dedans & ~shapely.contains_xy(M, c[:, 0], c[:, 2]) if 'corners' in n else dedans
        if 'sidewalk' in n or 'marking' in n: return dedans & ~shapely.contains_xy(G, c[:, 0], c[:, 2])
        return None
    print(t['fichier'], degenerer(EX / t['fichier'], ch), 'triangles retirés')
