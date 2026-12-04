"""#12 #15 (suite, 2026-11-24) : après le retrait du pavé, le sol nu restait visible entre les deux chaussées (trous de la
chaussée des tuiles dans le tracé). Tout ce qui, dans le tracé, n'est ni chaussée ni trottoir (ni
terre-plein neuf) devient chaussée -> trous à combler en plus de chaussee_A2 -> chaussee_A3.json (même format, chaussee_glb.py A3).
    python tools/grand_chantier/fermer_routes.py A3 12 15"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon, mapping
from scipy.spatial import cKDTree
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from sonde import zone; from glb_outils import GLB
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text())
lot = sys.argv[1]; trous = []
for k in sys.argv[2:]:
    Z = zone(k, 0); routes = []; RP = []; trott = []
    for t in man['tuiles']:
        b = t['bornes']
        if not Z.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
        o = t['origine']
        for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
            n = node.lower()
            P = np.asarray(P, float) + o; I = np.asarray(ids).reshape(-1, 3); I = I[I[:, 0] != I[:, 1]]
            if 'roads_' in n and not any(x in n for x in ('footway', 'path', 'steps', 'track', 'pedestrian')):
                RP.append(P); routes += [Polygon(P[tr][:, [0, 2]]) for tr in I]
            elif 'sidewalk' in n: trott += [Polygon(P[tr][:, [0, 2]]) for tr in I]
    deja = [Polygon(t_['poly'], t_['trous']).buffer(0) for f in ('chaussee_A2.json',) for t_ in json.loads((ICI / f).read_text())['trous']]
    R = shapely.union_all([g for g in routes if g.area > 1e-4] + deja).buffer(0.05)
    S = shapely.union_all([g for g in trott if g.area > 1e-4]).buffer(0.1) if trott else Polygon()
    for f in ICI.glob('terre_plein_*.json'): S = S.union(Polygon(json.loads(f.read_text())['poly']).buffer(0))
    trou = Z.intersection(R.buffer(5, quad_segs=4).buffer(-5, quad_segs=4).union(R.buffer(0.8))).difference(R).difference(S); RP = np.vstack(RP); kd = cKDTree(RP[:, [0, 2]])   # (tout ce qui n'est ni chaussée ni trottoir dans le tracé)
    for g in getattr(trou, 'geoms', [trou]):
        if g.geom_type != 'Polygon' or g.area < 0.5: continue
        g = g.buffer(0.15).intersection(Z.buffer(0.5))
        for g2 in getattr(g, 'geoms', [g]):
            if g2.geom_type != 'Polygon' or g2.area < 0.5: continue
            pts = np.array(g2.exterior.coords); _, j = kd.query(pts)
            trous.append(dict(tuile=next(Path(t['fichier']).stem for t in man['tuiles'] if t['bornes'][0] <= g2.centroid.x < t['bornes'][1] and t['bornes'][2] <= g2.centroid.y < t['bornes'][3]), poly=pts.round(3).tolist(), y=float(np.median(RP[j, 1])), trous=[np.array(h.coords).round(3).tolist() for h in g2.interiors]))
json.dump(dict(trous=trous, zone=mapping(shapely.union_all([Polygon(t_['poly'], t_['trous']).buffer(0) for t_ in trous]))), open(ICI / ('chaussee_%s.json' % lot), 'w'))
print('trous', len(trous), '%.0f m2' % sum(Polygon(t_['poly'], t_['trous']).area for t_ in trous))
