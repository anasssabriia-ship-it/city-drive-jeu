"""Polygones des jardins à refaire (2026-12-04) : îlots en herbe 4 et 5 (nœuds Terrain*), terre-plein 12 (trottoir entre les
deux chaussées le long du tracé 12) ; triangles à supprimer 6 et 7 (croissants d'herbe / bordure dans la chaussée).
Écrit tools/zerktouni_roudani/jardins.json.
    python tools/zerktouni_roudani/ilots_jardins.py"""
import json, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, mapping
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); from glb_monde import triangles
man = json.load(open(J / 'export_unreal/manifeste.json'))
A = {a['num']: a for a in json.load(open(J / 'tools/zerktouni_roudani/annotations.json'))['annotations']}
cache = {}
def tuile(x, y):
    for t in man['tuiles']:
        b = t['bornes']
        if b[0] <= x <= b[1] and b[2] <= y <= b[3]:
            if t['fichier'] not in cache:
                cache[t['fichier']] = (t, [(n, T + np.array(t['origine'], float)) for n, T in triangles(J / 'export_unreal' / t['fichier'], par_noeud=True)])
            return cache[t['fichier']]
def trou(seed, rayon=45):
    """vide (terrain visible) autour de seed : disque moins chaussées / trottoirs / chemins des tuiles ; composante de seed"""
    t, L = tuile(*seed); polys = []
    for n, W in L:
        if n.startswith('Terrain') or n.startswith('markings') or n.startswith('map_5osm_buildings'): continue
        c = W.mean(1)[:, [0, 2]]; k = np.hypot(c[:, 0] - seed[0], c[:, 1] - seed[1]) < rayon + 10
        if not k.any(): continue
        P = shapely.polygons(W[k][:, :, [0, 2]]); polys += list(shapely.buffer(P[shapely.area(P) > 1e-5], 0.04))
    libre = Point(seed).buffer(rayon).difference(shapely.union_all(polys))
    g = min(getattr(libre, 'geoms', [libre]), key=lambda g: g.distance(Point(seed)))
    return g.buffer(-0.03)
def composante(seed, prefixes, rayon=60):
    t, L = tuile(*seed); polys = []; H = []
    for n, W in L:
        if not any(n.startswith(p) for p in prefixes): continue
        c = W.mean(1)[:, [0, 2]]; k = np.hypot(c[:, 0] - seed[0], c[:, 1] - seed[1]) < rayon
        if not k.any(): continue
        P = shapely.polygons(W[k][:, :, [0, 2]]); m = shapely.area(P) > 1e-5; polys += list(shapely.buffer(P[m], 0.04)); H += list(W[k][m][:, :, 1].mean(1))
    U = shapely.union_all(polys).buffer(-0.04)
    g = min(getattr(U, 'geoms', [U]), key=lambda g: g.distance(Point(seed)))
    return g, float(np.median(H))
out = {}
g4 = trou((-566.0, 75.0)); g5 = trou((-611.0, 70.0))
out['jardin_4'] = dict(poly=mapping(g4.simplify(0.08)), haut=0.0); out['jardin_5'] = dict(poly=mapping(g5.simplify(0.08)), haut=0.0)
print('4 : %.0f m2 %s   5 : %.0f m2 %s' % (g4.area, [round(v) for v in g4.bounds], g5.area, [round(v) for v in g5.bounds]))
for k in (6, 7):
    P = Polygon(A[k]['points']); g = trou(tuple(np.array(P.representative_point().coords[0])), rayon=12).intersection(P.buffer(1.0))
    out['trou_%d' % k] = mapping(g); print('trou %d : %.1f m2' % (k, g.area))
# 12 : trottoir le long du tracé (îlot entre deux chaussées), au plus près du milieu du tracé
L12 = LineString(A[12]['points']); m = L12.interpolate(0.5, normalized=True)
t, L = tuile(m.x, m.y); polys = []
for n, W in L:
    if n != 'sidewalks': continue
    c = W.mean(1)[:, [0, 2]]; k = shapely.contains_xy(L12.buffer(7), c[:, 0], c[:, 1])
    if k.any(): P = shapely.polygons(W[k][:, :, [0, 2]]); polys += list(shapely.buffer(P[shapely.area(P) > 1e-5], 0.04))
U = shapely.union_all(polys).buffer(-0.04); g12 = max(getattr(U, 'geoms', [U]), key=lambda g: g.intersection(L12.buffer(2)).area)
out['jardin_12'] = dict(poly=mapping(g12.simplify(0.1)), haut=0.2); print('12 : %.0f m2, bornes %s' % (g12.area, [round(v) for v in g12.bounds]))
# 6 / 7 : polygones de suppression (tout sauf chaussée et marquages)
out['supprimer'] = {str(k): A[k]['points'] for k in (6, 7)}
for k in (6, 7):
    P = Polygon(A[k]['points']); t, L = tuile(*np.mean(A[k]['points'], 0))
    for n, W in L:
        c = W.mean(1)[:, [0, 2]]; s = shapely.contains_xy(P, c[:, 0], c[:, 1]).sum()
        if s: print('  %d %s : %s %d triangles' % (k, t['fichier'], n, s))
json.dump(out, open(J / 'tools/zerktouni_roudani/jardins.json', 'w'), indent=1)
