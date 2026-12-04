"""#12 #15 (suite, 2026-11-24) : le terrain des tuiles (Terrain*) passait au-dessus de la chaussée en pente (damier visible
sur la route). Sommets du terrain dans les tracés (+2 m) et sous la chaussée (tuiles + chaussee_A*.json, +1 m) : -0,35 m.
    python tools/grand_chantier/terrain_sous_route.py 12 15"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from sonde import zone; from glb_outils import GLB, abaisser
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text())
Z = shapely.union_all([zone(k, 2) for k in sys.argv[1:]])
fills = [Polygon(t['poly'], t['trous']).buffer(0) for f in ICI.glob('chaussee_A*.json') for t in json.loads(f.read_text())['trous']]
for t in man['tuiles']:
    b = t['bornes']
    if not Z.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
    o = t['origine']; routes = []
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower()
        if 'roads_' in n and not any(x in n for x in ('footway', 'path', 'steps', 'track', 'pedestrian')):
            P = np.asarray(P, float) + o; routes += [Polygon(P[tr][:, [0, 2]]) for tr in np.asarray(ids).reshape(-1, 3)]
    R = shapely.union_all([g for g in routes if g.area > 1e-4] + fills).buffer(1.0).intersection(Z); shapely.prepare(R)
    def ch(node, raw):
        if not node.startswith('Terrain'): return None
        return np.where(shapely.contains_xy(R, raw[:, 0], raw[:, 2]), -0.35, 0.0).astype('<f4')
    print(t['fichier'], abaisser(EX / t['fichier'], ch), 'sommets abaissés')
