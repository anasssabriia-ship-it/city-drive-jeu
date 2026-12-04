"""Morceaux connexes des trottoirs d'une tuile et part de chaussée autour (couronne de 1,5 m)."""
import numpy as np, shapely
from shapely.geometry import Polygon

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

def morceaux(geo, o):
    """geo = liste (node, prim, P, ids) d'une tuile ; o = origine. -> [(poly, frac_chaussee, aire)] des dessus de trottoir."""
    routes = []; trott = []
    for node, prim, P, ids in geo:
        n = node.lower(); P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        if not len(I): continue
        if 'roads_' in n and not any(k in n for k in ('footway', 'pedestrian', 'path', 'steps', 'track')):
            routes += [Polygon(np.c_[P[tr][:, 0] + o[0], P[tr][:, 2] + o[2]]) for tr in I]
        elif 'sidewalk' in n: trott.append((P, I))
    R = shapely.union_all([g for g in routes if g.area > 1e-4]) if routes else Polygon(); shapely.prepare(R)
    out = []
    for P, I in trott:
        W = np.c_[P[:, 0] + o[0], P[:, 2] + o[2]]; lab = composantes(P, I)
        for g in np.unique(lab):
            tris = [Polygon(W[tr]) for tr in I[lab == g]]
            tris = [x for x in tris if x.area > 1e-4]
            if not tris: continue
            poly = shapely.union_all(tris).buffer(0.02)
            if poly.area < 1: continue
            cour = poly.buffer(1.5).difference(poly)
            out.append((poly, cour.intersection(R).area / max(cour.area, 1e-6), poly.area))
    return out
