"""Trottoirs au milieu de la route dans les zones jaunes (2026-11-23) : pour chaque tuile qui touche une zone jaune
(annotations 19, 41, 42, 43), morceaux connexes des maillages « sidewalk » dont le centre tombe dans la zone ;
on garde ceux qui ne touchent PAS le trottoir de bord (morceau isolé dans la chaussée : îlot, terre-plein, reste) —
critère : le morceau est entouré de chaussée (sa couronne de 1,5 m est à 70 % ou plus sur roads_*).
Sortie terre_pleins.json (même format que tools/trottoirs/restes.json) + aperçu.
    python tools/retouches_20261123/terre_pleins.py [--liste]"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts'); from glb import GLB
sys.path.insert(0, r'C:\dev\game\tools\trottoirs'); sys.argv_ = sys.argv
ICI = Path(__file__).parent; EX = Path('C:/dev/game/export_unreal')
sys.path.insert(0, str(ICI)); from annotations import A
ZONES = {k: Polygon(A[k][1]).buffer(0) for k in (19, 41, 42, 43)}
TOUT = shapely.union_all(list(ZONES.values()))
man = json.loads((EX / 'manifeste.json').read_text())
exec(open(r'C:\dev\game\tools\trottoirs\restes.py', encoding='utf-8').read().split('def composantes')[1].join(['def composantes', '']).split('for t in man')[0]) if False else None
def composantes(P, I):
    cle = {}; rep = np.array([cle.setdefault((round(p[0], 2), round(p[1], 2), round(p[2], 2)), k) for k, p in enumerate(P)])
    par = list(range(len(P)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for a, b, c in rep[I]:
        ra, rb, rc = f(a), f(b), f(c)
        if rb != ra: par[rb] = ra
        if rc != f(ra): par[rc] = f(ra)
    return np.array([f(rep[t[0]]) for t in I])
res = {}; vus = []
for t in man['tuiles']:
    b = t['bornes']; x0, x1, y0, y1 = b[0], b[1], b[2], b[3]
    if not TOUT.intersects(shapely.box(x0, y0, x1, y1)): continue
    o = t['origine']; routes = []; trott = []
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower(); P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        if 'roads_' in n and not any(k in n for k in ('footway', 'pedestrian', 'path', 'steps', 'track')):
            routes += [Polygon(np.c_[P[tr][:, 0] + o[0], P[tr][:, 2] + o[2]]) for tr in I]
        elif 'sidewalk' in n: trott.append((node, prim, P, I))
    if not trott: continue
    R = shapely.union_all([g for g in routes if g.area > 1e-4]) if routes else shapely.Polygon(); shapely.prepare(R)
    for node, prim, P, I in trott:
        W = np.c_[P[:, 0] + o[0], P[:, 2] + o[2]]; c = W[I].mean(1)
        dz = shapely.contains_xy(TOUT, c[:, 0], c[:, 1])
        if not dz.any(): continue
        lab = composantes(P, I)
        for g in np.unique(lab[dz]):
            m = lab == g
            poly = shapely.union_all([Polygon(W[tr]) for tr in I[m] if Polygon(W[tr]).area > 1e-4]).buffer(0.02)
            if poly.is_empty: continue
            cour = poly.buffer(1.5).difference(poly)
            frac = cour.intersection(R).area / max(cour.area, 1e-6)
            zk = [k for k, z in ZONES.items() if z.intersects(poly.centroid.buffer(0.5))]
            vus.append((Path(t['fichier']).stem, node, round(poly.area, 1), round(frac, 2), zk, poly))
            if frac >= 0.7 and zk and poly.area < 3000:
                res.setdefault(Path(t['fichier']).stem, []).append(dict(noeud=node, indices=prim['indices'], triangles=np.nonzero(m)[0].tolist(),
                    centre=[round(poly.centroid.x, 1), round(poly.centroid.y, 1)], aire=round(poly.area, 1), zone=zk))
for v in vus: print(*v[:5])
json.dump(res, open(ICI / 'terre_pleins.json', 'w'), indent=1)
print('retenus', sum(len(v) for v in res.values()), {k: [r['aire'] for r in v] for k, v in res.items()})
import pickle; pickle.dump([(v[0], v[2], v[3], v[4], v[5].wkt) for v in vus], open(ICI / 'terre_pleins_vus.pkl', 'wb'))
