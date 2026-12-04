"""Îlots retirés, bouche-trous v2 (2026-11-24, l'utilisateur : fins traits clairs au contour des anciens îlots) : retirer.py
découpait l'asphalte des îlots EN RETRAIT de 2 cm de la chaussée (R.buffer(0.02)) -> jour de ~2 cm où le terrain clair
transparaissait (3,9 m2 autour des îlots de la capture i0). Ici l'asphalte recouvre la chaussée voisine de 12 cm
(différence avec R.buffer(-0.12)), à 4 mm au-dessus. Mêmes fichiers assets/ilots_ville/asphalte_<bloc>.glb ; tuiles inchangées.
    python tools/ilots_ville/asphalte_v2.py"""
from pathlib import Path
import json, sys, collections
import numpy as np, shapely
from shapely.geometry import shape, Polygon
from scipy.spatial import cKDTree
ICI = Path(__file__).parent; sys.path.insert(0, 'C:/dev/game/tools/grand_chantier'); from glb_outils import GLB
sys.path.insert(0, r'C:\dev\game\tools\presque_gratuit'); from glbw import ecrire, vers_le_haut
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text())
OUT = Path('C:/dev/game/assets/ilots_ville')
I = json.loads((ICI / 'ilots.json').read_text())
garder = shapely.union_all([Polygon(v['poly']).buffer(2) for v in json.loads(Path('C:/dev/game/tools/grand_chantier/ilots_1_2.json').read_text()).values()])
ab = [o for o in I if o['classe'] == 'absurde' and not (o['circ'] >= 0.75 and o['aire'] >= 8) and not shape(o['poly']).intersects(garder)]
par_tuile = collections.defaultdict(list)
for o in ab: par_tuile[o['tuile']].append(shape(o['poly']))
tuiles = {Path(t['fichier']).stem: t for t in man['tuiles']}
blocs = collections.defaultdict(lambda: ([], [])); urls = set()
for k, polys in sorted(par_tuile.items()):
    t = tuiles[k]; o = np.array(t['origine'], float); f = EX / t['fichier']
    E = shapely.union_all(polys).buffer(0.3)
    routes = []; RP = []
    for node, prim, P, ids in GLB(f).geometry((0, 0, 0)):
        n = node.lower()
        if 'roads_' in n and not any(x in n for x in ('footway', 'path', 'steps', 'track', 'pedestrian')):
            P = np.asarray(P, float) + o; Ix = np.asarray(ids).reshape(-1, 3); Ix = Ix[Ix[:, 0] != Ix[:, 1]]
            RP.append(P[np.unique(Ix)]); routes += [Polygon(P[x][:, [0, 2]]) for x in Ix]
    if not RP: continue
    R = shapely.union_all([g for g in routes if g.is_valid and g.area > 1e-4]); RP = np.vstack(RP); kd = cKDTree(RP[:, [0, 2]])
    trou = E.buffer(0.15).difference(R.buffer(-0.12))
    b = (int(o[0] // 2000), int(o[2] // 2000)); Pm, Im = blocs[b]
    for g in getattr(trou, 'geoms', [trou]):
        if g.geom_type != 'Polygon' or g.area < 0.05: continue
        for tr in shapely.constrained_delaunay_triangles(g).geoms:
            if not tr.representative_point().within(g.buffer(0.01)): continue
            q = np.array(tr.exterior.coords)[:3]; d, j = kd.query(q, 4); w = 1 / (d + 0.05); y = (RP[j, 1] * w).sum(1) / w.sum(1) + 0.004
            k0 = len(Pm); Pm.extend(np.c_[q[:, 0], y, q[:, 1]].tolist()); Im.append((k0, k0 + 1, k0 + 2))
for (bx, bz), (Pm, Im) in blocs.items():
    if not Im: continue
    P = np.array(Pm); Ix = vers_le_haut(P, np.array(Im)); nom = 'asphalte_%d_%d' % (bx, bz)
    ecrire(OUT / (nom + '.glb'), [('M_102865n', P, Ix, P[:, [0, 2]] / 4, None)], 'ilots_ville_' + nom); urls.add('assets/ilots_ville/%s.glb' % nom)
(ICI / 'urls_4.txt').write_text(','.join(sorted(urls)))
print('ASPHALTE v2 : %d fichiers' % len(urls))
