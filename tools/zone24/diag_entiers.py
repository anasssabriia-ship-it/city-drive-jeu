"""Diagnostic (2026-11-27) : immeubles coupés à moitié par l'ancienne règle de retirer.py (décision par morceau d'un nœud)
comparée à la nouvelle (batiments_entiers.py : décision par bâtiment, tous nœuds). Sur les ORIGINAUX (.avant_zone24)."""
import json, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import shape, Polygon, MultiPoint
sys.path.insert(0, 'C:/dev/game/tools/zone24'); import batiments_entiers as be
J = Path('C:/dev/game'); EX = J / 'export_unreal'; man = json.loads((EX / 'manifeste.json').read_text())
_zs = [json.load(open(J / z['json'])) for z in json.load(open(J / 'tools/zone24/zones.json')) if (J / z['json']).exists()]
Z = shapely.union_all([shape(_z['vider']) if 'vider' in _z else Polygon(_z['pts']) for _z in _zs]); shapely.prepare(Z)
def ancien(P, I):
    c = P[I].mean(1); m = shapely.contains_xy(Z, c[:, 0], c[:, 2]); lab = be.composantes(P, I); r = np.zeros(len(I), bool)
    for L in np.unique(lab[m]):
        s = lab == L
        if m[s].all(): r |= s; continue
        h = MultiPoint(P[np.unique(I[s])][:, [0, 2]]).convex_hull
        if h.area < 1e-6 or h.intersection(Z).area / h.area >= 0.4: r |= s
    return r
fichiers = [(EX / t['fichier'], t['origine'], lambda n: n.startswith('map_5osm_buildings')) for t in man['tuiles']
            if shapely.box(t['bornes'][0], t['bornes'][2], t['bornes'][1], t['bornes'][3]).intersects(Z)]
fichiers += [(J / f, (0, 0, 0), lambda n: True) for f in ('assets/centre_buildings_parts/centre_buildings_3.glb', 'assets/centre_buildings_parts/centre_buildings_0.glb',
          'assets/zerktouni_buildings_parts/zerktouni_buildings_0.glb', 'assets/cafes_parts/cafes_0.glb',
          'assets/zerktouni_buildings_parts/zerktouni_buildings_1.glb', 'assets/centre_buildings_parts/centre_buildings_4.glb', 'assets/cafes_parts/cafes_1.glb')]
for f, o, filtre in fichiers:
    src = f.with_name(f.name + '.avant_zone24'); src = src if src.exists() else f
    o3 = (o[0], 0, o[1]) if len(o) == 2 else o
    neuf = be.masques(src, Z, filtre, o3)
    nv = sum(int(m.sum()) for m in neuf.values()); na = 0; diff = 0
    for k, (node, prim, P, ids) in enumerate(be.GLB(src).geometry((0, 0, 0))):
        if not filtre(node): continue
        P = np.asarray(P, float) + np.asarray(o3, float); I = np.asarray(ids).reshape(-1, 3)
        if not len(I): continue
        a = ancien(P, I); na += int(a.sum())
        b = neuf.get(k, np.zeros(len(I), bool)); diff += int((a != b).sum())
    print('%-60s ancien %7d  nouveau %7d  différents %6d' % (str(f.relative_to(J)), na, nv, diff))
