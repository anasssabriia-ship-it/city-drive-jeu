"""Retire les trottoirs « sans sens » au milieu des routes dans toute la ville (2026-11-24 ; règle validée par
l'utilisateur : on garde les îlots de ronds-points (circularité >= 0,75, aire >= 8 m2) et les terre-pleins longs (>= 40 m,
1,2..12 m de large) ; le reste entouré de chaussée à 70 % est retiré ; îlots #1/#2 du grand chantier gardés) :
  - triangles « sidewalks » de la tuile dans l'îlot (+0,3 m) dégénérés (sauvegarde .avant_ilots_20261124) ;
  - asphalte sous l'emprise (moins la chaussée existante), à la hauteur de la chaussée voisine (M_102865n) ->
    assets/ilots_ville/asphalte_<bloc>.glb (blocs de 2 km) ;
  - emprises -> retires.json (instances_gc.py y retire le mobilier et les plantes, sauf les feux).
    python tools/ilots_ville/retirer.py"""
from pathlib import Path
import json, sys, shutil, collections
import numpy as np, shapely
from shapely.geometry import shape, Polygon, mapping
from scipy.spatial import cKDTree
ICI = Path(__file__).parent; sys.path.insert(0, 'C:/dev/game/tools/grand_chantier'); from glb_outils import GLB, degenerer
sys.path.insert(0, r'C:\dev\game\tools\presque_gratuit'); from glbw import ecrire, vers_le_haut
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text())
OUT = Path('C:/dev/game/assets/ilots_ville'); OUT.mkdir(exist_ok=True)
I = json.loads((ICI / 'ilots.json').read_text())
garder = shapely.union_all([Polygon(v['poly']).buffer(2) for v in json.loads(Path('C:/dev/game/tools/grand_chantier/ilots_1_2.json').read_text()).values()])
ab = [o for o in I if o['classe'] == 'absurde' and not (o['circ'] >= 0.75 and o['aire'] >= 8) and not shape(o['poly']).intersects(garder)]
par_tuile = collections.defaultdict(list)
for o in ab: par_tuile[o['tuile']].append(shape(o['poly']))
tuiles = {Path(t['fichier']).stem: t for t in man['tuiles']}
blocs = collections.defaultdict(lambda: ([], [])); emprises = []; total = 0
for k, polys in sorted(par_tuile.items()):
    t = tuiles[k]; o = np.array(t['origine'], float); f = EX / t['fichier']
    E = shapely.union_all(polys).buffer(0.3); shapely.prepare(E); emprises.append(E)
    def ch(node, P, I_, o=o):
        if 'sidewalk' not in node: return None
        c = P[I_].mean(1) + o; return shapely.contains_xy(E, c[:, 0], c[:, 2])
    total += degenerer(f, ch, sauvegarde='.avant_ilots_20261124')
    routes = []; RP = []
    for node, prim, P, ids in GLB(f).geometry((0, 0, 0)):
        n = node.lower()
        if 'roads_' in n and not any(x in n for x in ('footway', 'path', 'steps', 'track', 'pedestrian')):
            P = np.asarray(P, float) + o; Ix = np.asarray(ids).reshape(-1, 3); Ix = Ix[Ix[:, 0] != Ix[:, 1]]
            RP.append(P[np.unique(Ix)]); routes += [Polygon(P[x][:, [0, 2]]) for x in Ix]
    if not RP: continue
    R = shapely.union_all([g for g in routes if g.is_valid and g.area > 1e-4]).buffer(0.02); RP = np.vstack(RP); kd = cKDTree(RP[:, [0, 2]])
    trou = E.buffer(0.1).difference(R)
    b = (int(o[0] // 2000), int(o[2] // 2000)); Pm, Im = blocs[b]
    for g in getattr(trou, 'geoms', [trou]):
        if g.geom_type != 'Polygon' or g.area < 0.05: continue
        for tr in shapely.constrained_delaunay_triangles(g).geoms:
            if not tr.representative_point().within(g.buffer(0.01)): continue
            q = np.array(tr.exterior.coords)[:3]; d, j = kd.query(q, 4); w = 1 / (d + 0.05); y = (RP[j, 1] * w).sum(1) / w.sum(1) + 0.004
            k0 = len(Pm); Pm.extend(np.c_[q[:, 0], y, q[:, 1]].tolist()); Im.append((k0, k0 + 1, k0 + 2))
noms = []
for (bx, bz), (Pm, Im) in blocs.items():
    if not Im: continue
    P = np.array(Pm); Ix = vers_le_haut(P, np.array(Im)); nom = 'asphalte_%d_%d' % (bx, bz)
    ecrire(OUT / (nom + '.glb'), [('M_102865n', P, Ix, P[:, [0, 2]] / 4, None)], 'ilots_ville_' + nom); noms.append(nom)
json.dump(dict(emprise=mapping(shapely.union_all(emprises)), tuiles=sorted(par_tuile), asphaltes=noms), open(ICI / 'retires.json', 'w'))
print('%d îlots retirés dans %d tuiles (%d triangles), %d maillages d asphalte' % (len(ab), len(par_tuile), total, len(noms)))
