"""#12 #15 (suite 2, 2026-11-24) : malgré le terrain abaissé, la chaussée de la tuile garde par endroits un aspect de pavé
(damier) et des vides ; on recouvre tout l'intérieur des tracés (hors trottoirs et terre-pleins neufs) d'un asphalte propre
(M_102865n) posé 6 mm au-dessus de la chaussée (le marquage, 1 cm au-dessus, reste visible). Remplace chaussee_A2 / A3
(leurs acteurs sont retirés à l'import : CASA_SUPPRIMER). -> chaussee_A4.json (chaussee_glb.py A4, hauteur +0,006).
    python tools/grand_chantier/asphalte_12_15.py"""
from pathlib import Path
import json, sys, os
import numpy as np, shapely
from shapely.geometry import Polygon, mapping
from scipy.spatial import cKDTree
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from sonde import zone; from glb_outils import GLB
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text()); trous = []
for k in ('12', '15'):
    Z = zone(k, 0); trott = []; RP = []
    for t in man['tuiles']:
        b = t['bornes']
        if not Z.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
        for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
            n = node.lower(); P = np.asarray(P, float) + t['origine']; I = np.asarray(ids).reshape(-1, 3); I = I[I[:, 0] != I[:, 1]]
            if 'roads_' in n and not any(x in n for x in ('footway', 'path', 'steps', 'track', 'pedestrian')): RP.append(P[np.unique(I)])
            elif 'sidewalk' in n: trott += [Polygon(P[tr][:, [0, 2]]) for tr in I]
    S = shapely.union_all([g for g in trott if g.area > 1e-4]).buffer(0.1)
    for f in ICI.glob('terre_plein_*.json'): S = S.union(Polygon(json.loads(f.read_text())['poly']).buffer(0.05))
    zone_a = Z.difference(S); RP = np.vstack(RP); kd = cKDTree(RP[:, [0, 2]])
    for g in getattr(zone_a, 'geoms', [zone_a]):
        if g.geom_type != 'Polygon' or g.area < 0.5: continue
        pts = np.array(g.exterior.coords); c = np.array(g.representative_point().coords[0]); _, j = kd.query(c, 8)
        tuile = next(Path(t['fichier']).stem for t in man['tuiles'] if t['bornes'][0] <= c[0] < t['bornes'][1] and t['bornes'][2] <= c[1] < t['bornes'][3])
        trous.append(dict(tuile=tuile, poly=pts.round(3).tolist(), y=float(RP[j, 1].max()), trous=[np.array(h.coords).round(3).tolist() for h in g.interiors]))
json.dump(dict(trous=trous, zone=mapping(shapely.union_all([Polygon(t_['poly'], t_['trous']).buffer(0) for t_ in trous]))), open(ICI / 'chaussee_A4.json', 'w'))
print('asphalte', len(trous), '%.0f m2' % sum(Polygon(t_['poly'], t_['trous']).area for t_ in trous))
# --- maillage : grille de 1,5 m découpée par la zone, hauteur exacte de la chaussée (barycentrique) + 6 mm
sys.path.insert(0, r'C:\dev\game\tools\presque_gratuit'); from glbw import ecrire, vers_le_haut
from shapely import STRtree
tris = []
for t in man['tuiles']:
    if Path(t['fichier']).stem not in {x['tuile'] for x in trous}: continue
    f = EX / t['fichier']; f = f.with_name(f.name + '.bak-20261123b') if f.with_name(f.name + '.bak-20261123b').exists() else f
    for node, prim, P, ids in GLB(f).geometry((0, 0, 0)):
        n = node.lower()
        if 'roads_' in n and not any(x in n for x in ('footway', 'path', 'steps', 'track', 'pedestrian')):
            P = np.asarray(P, float) + t['origine']; tris += [P[tr] for tr in np.asarray(ids).reshape(-1, 3)]
polys = [Polygon(q[:, [0, 2]]) for q in tris]; arbre = STRtree(polys); RPa = np.vstack(tris); kd2 = cKDTree(RPa[:, [0, 2]])
def haut(x, y):
    for i in arbre.query(shapely.Point(x, y)):
        q = tris[i]; A = np.c_[q[:, [0, 2]], np.ones(3)]
        try: w = np.linalg.solve(A.T, [x, y, 1])
        except Exception: continue
        if (w >= -1e-4).all(): return float(w @ q[:, 1])
    d, j = kd2.query((x, y), 4); w = 1 / (d + 0.05); return float((RPa[j, 1] * w).sum() / w.sum())
Pm = []; Im = []
for x_ in trous:
    g = Polygon(x_['poly'], x_['trous']).buffer(0); x0, y0, x1, y1 = g.bounds
    for xx in np.arange(x0, x1, 1.5):
        for yy in np.arange(y0, y1, 1.5):
            c = shapely.box(xx, yy, xx + 1.5, yy + 1.5).intersection(g)
            for cc in getattr(c, 'geoms', [c]):
                if cc.geom_type != 'Polygon' or cc.area < 1e-3: continue
                for tr in shapely.constrained_delaunay_triangles(cc).geoms:
                    q = np.array(tr.exterior.coords)[:3]; k0 = len(Pm); Pm += [(x, haut(x, y) + 0.006, y) for x, y in q]; Im.append((k0, k0 + 1, k0 + 2))
Pm = np.array(Pm); Im = vers_le_haut(Pm, np.array(Im))
ecrire(Path('C:/dev/game/assets/grand_chantier/chaussee_A4.glb'), [('M_102865n', Pm, Im, Pm[:, [0, 2]] / 4, None)], 'grand_chantier_chaussee_A4')
print(len(Im), 'triangles -> assets/grand_chantier/chaussee_A4.glb')
