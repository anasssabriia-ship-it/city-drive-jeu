"""Tour de captures en jeu (comparaisons/zerktouni_roudani_20261204/tour.csv ; nom;cam x;cam y;cam z;cible x;y;z en cm,
y = z du jeu) : vue haute, jardinières du Bd Zerktouni (3 vues depuis la chaussée), îlots 4/5, jardin 12, une vue de rue par
tracé d'immeubles (au milieu de la rue, devant la façade).
    python tools/zerktouni_roudani/tour.py"""
import json
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import shape, Point
J = Path('C:/dev/game'); CMP = J / 'comparaisons/zerktouni_roudani_20261204'
E = json.load(open(CMP / 'emprises_posees.json')); tp = json.load(open(J / 'tools/zerktouni_roudani/terre_pleins.json'))
OCC = shapely.union_all([shapely.Polygon(c) for c in E['corps']])
L = ['haut;-40000;90000;95000;-39999;90000;0', 'oblique;-40000;160000;30000;-40000;80000;0']
P = sorted([shape(p) for p in tp['polys']], key=lambda g: -g.area)
for k, g in enumerate(P[:3]):
    r = np.array(g.minimum_rotated_rectangle.exterior.coords); e1, e2 = r[1] - r[0], r[2] - r[1]
    ax = e1 if np.linalg.norm(e1) > np.linalg.norm(e2) else e2; ax /= np.linalg.norm(ax); n = np.array([-ax[1], ax[0]])
    c = np.array(g.centroid.coords[0]); cam = c - ax * 25 + n * 6; tg = c + ax * 20
    L.append('terre_plein_%d;%d;%d;170;%d;%d;80' % (k, cam[0] * 100, cam[1] * 100, tg[0] * 100, tg[1] * 100))
L.append('ilots_4_5;-57000;10500;400;-58200;7400;0')
L.append('jardin_12;-46000;93500;180;-40000;91800;300')
vus = set()
for c, f, t in zip(E['corps'], E['facades'], E['traces']):
    if t in vus: continue
    vus.add(t); f = np.array(f); m = f.mean(0); d = f[1] - f[0]; d /= np.linalg.norm(d); n = np.array([-d[1], d[0]])
    if shapely.Polygon(c).contains(Point(*(m + n * 3))): n = -n
    best = None
    for k in np.arange(6, 18, 0.5):                                         # au milieu de la rue (loin des emprises posées)
        q = m + n * k; dq = 0 if OCC.contains(Point(*q)) else OCC.distance(Point(*q))
        if best is None or dq > best[1] + 0.05: best = (q, dq)
    q = best[0] - d * 6
    L.append('trace_%d;%d;%d;170;%d;%d;900' % (t, q[0] * 100, q[1] * 100, (m[0] + d * 4)[0] * 100 if False else (m[0] + d[0] * 4) * 100, (m[1] + d[1] * 4) * 100))
(CMP / 'tour.csv').write_text('\n'.join(L) + '\n'); print('\n'.join(L))
