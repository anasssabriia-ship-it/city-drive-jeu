"""Restes de trottoir sur la chaussée (2026-11-23, remarque de l'utilisateur : « il y a toujours des restes de trottoir au
milieu de la route ») : dans chaque tuile, les maillages « sidewalks » sont découpés en morceaux connexes (sommets
soudés au cm) ; un morceau est un RESTE s'il tombe à 80 % ou plus sur une chaussée (roads_* hors chemins, bords exclus)
et s'il est petit (< 30 m2) ou fin (largeur moyenne 2 x aire / périmètre < 1,1 m). Les terre-pleins centraux (longs et
larges) sont gardés. Sortie : restes.json (par tuile : nœud, indices des triangles, centres) pour neutraliser.py.
    python tools/trottoirs/restes.py"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from glb import GLB
ICI = Path(__file__).parent; EX = Path('C:/dev/game/export_unreal')
man = json.loads((EX / 'manifeste.json').read_text())
res = {}; n_tot = 0; aire_tot = 0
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
for t in man['tuiles']:
    o = t['origine']; routes = []; trott = []
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower(); P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        if 'roads_' in n and not any(k in n for k in ('footway', 'pedestrian', 'path', 'steps', 'track', 'corners')):
            routes += [Polygon(np.c_[P[tr][:, 0] + o[0], P[tr][:, 2] + o[2]]) for tr in I]
        elif 'sidewalk' in n: trott.append((node, prim, P, I))
    if not routes or not trott: continue
    zone = shapely.union_all([g for g in routes if g.area > 1e-3]).buffer(-0.6); shapely.prepare(zone)
    for node, prim, P, I in trott:
        W = np.c_[P[:, 0] + o[0], P[:, 2] + o[2]]
        c = W[I].mean(1); dedans = shapely.contains_xy(zone, c[:, 0], c[:, 1])
        if not dedans.any(): continue
        lab = composantes(P, I)
        for g in np.unique(lab[dedans]):
            m = lab == g; frac = dedans[m].mean()
            if frac < 0.8: continue
            poly = shapely.union_all([Polygon(W[tr]) for tr in I[m] if Polygon(W[tr]).area > 1e-4]).buffer(0)
            if poly.is_empty: continue
            aire = poly.area; larg = 2 * aire / max(poly.length, 1e-6)
            if not (aire < 30 or larg < 1.1): continue
            k = Path(t['fichier']).stem
            res.setdefault(k, []).append(dict(noeud=node, indices=prim['indices'], triangles=np.nonzero(m)[0].tolist(),
                                              centre=[round(poly.centroid.x, 1), round(poly.centroid.y, 1)], aire=round(aire, 1), largeur=round(larg, 2)))
            n_tot += 1; aire_tot += aire
    if Path(t['fichier']).stem in res: print(Path(t['fichier']).stem, len(res[Path(t['fichier']).stem]), 'restes', flush=True)
json.dump(res, open(ICI / 'restes.json', 'w'), indent=1)
print('TOTAL restes', n_tot, 'dans', len(res), 'tuiles, %.0f m2' % aire_tot)
