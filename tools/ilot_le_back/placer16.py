"""Îlot « le Back » posé au repère #16 (2026-12-04) : angle de l'îlot i8 au rond-point (plan16.py d'abord).
Rangée avant (01 Le Back + 05 blanc, assets/ilot_le_back/ilot_le_back_avant.glb) sur la rue nord-est (p1 -> p0),
rangée de gauche (02..04, ilot_le_back_gauche.glb) sur la rue sud (p2 -> p3) ; même sens que la photo (angle vitré vers le
rond-point). Lignes de façade = bords réels de l'îlot (ajustés) reculés de RECUL. Sorties : assets/ilot_le_back/reperes.json
(zone ilot_le_back), comparaisons/ilot_le_back_place_20261204/ilot_le_back.json (pts, vider), placer16.jpg.
    python tools/ilot_le_back/placer16.py"""
import json, sys
from pathlib import Path
import numpy as np
from shapely.geometry import shape, Polygon, LineString, Point, mapping
from scipy.spatial import cKDTree
J = Path('C:/dev/game'); CMP = J / 'comparaisons/ilot_le_back_place_20261204'; OUT = J / 'assets/ilot_le_back'
sys.path.insert(0, str(J / 'tools/zone24')); from glb_monde import triangles
T16 = np.array([[-299.665, 1439.529], [-290.212, 1457.300], [-293.993, 1476.205], [-327.267, 1489.060]])
RECUL = 0.6; DEPTH = 12.15; LG = (42.63, 33.17)              # longueurs des rangées (avant, gauche, depuis l'angle)
IL = [shape(g) for g in json.load(open(CMP / 'ilots.json'))]
i8 = max(IL, key=lambda g: g.intersection(LineString(T16).buffer(3)).area)
SOLP = np.load(CMP / 'sol_points.npy').astype(float); ks = cKDTree(SOLP[:, [0, 2]])
sol = lambda p: float(np.median(SOLP[ks.query(np.asarray(p, float), 8)[1], 1]))
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
def bord(a, b, L):
    """droite du bord de l'îlot le long du tracé a -> b, sur L m depuis a : (point, direction), ajustement aux moindres carrés"""
    d = unit(b - a); ext = i8.exterior; pts = np.array([ext.interpolate(s).coords[0] for s in np.arange(0, ext.length, 0.5)])
    u = (pts - a) @ d; v = (pts - a) @ np.array([-d[1], d[0]])
    k = (u > 6) & (u < L) & (np.abs(v) < 9)
    q = pts[k]; c = q.mean(0); _, _, W = np.linalg.svd(q - c); e = W[0] if W[0] @ d > 0 else -W[0]
    return c, e, len(q)
# (lignes de façade = tracé de l'utilisateur p1 -> p0 et p2 -> p3 ; l'îlot a un pan coupé face au rond-point : l'angle vif,
# à l'intersection des deux lignes, tombe sur la chaussée -> l'ensemble recule sur la bissectrice jusqu'à MARGE dans l'îlot)
MARGE = 0.8
d1 = unit(T16[0] - T16[1]); d2 = unit(T16[3] - T16[2]); c1 = T16[1]; c2 = T16[2]
def dedans(c, d):                     # normale vers l'intérieur de l'îlot
    n = np.array([-d[1], d[0]]); return n if n @ (np.array(i8.centroid.coords[0]) - c) > 0 else -n
n1 = dedans(c1, d1); n2 = dedans(c2, d2)
t, s = np.linalg.solve(np.array([d1, -d2]).T, c2 - c1); W0 = c1 + t * d1
bis = unit(d1 + d2)
for k in np.arange(0, 20, 0.1):
    W = W0 + bis * k
    if i8.buffer(-MARGE).contains(Point(*W)): break
print('angle %.1f°, coin tracé %s -> reculé de %.1f m : %s ; recul des façades %.1f m (rue NE) / %.1f m (rue S)' % (
    np.degrees(np.arccos(d1 @ d2)), W0.round(2), k, W.round(2), (W - W0) @ n1, (W - W0) @ n2))
def matrice(o, ex, ey, y):
    """Blender x -> ex, Blender y -> ey (plan du jeu) ; glTF : x = Blender x, z = -Blender y ; lignes = axes locaux"""
    lx = np.array([ex[0], 0, ex[1]]); lz = -np.array([ey[0], 0, ey[1]]); ly = np.array([0, 1.0, 0])
    R = np.array([lx, ly, lz]); assert np.linalg.det(R) > 0.99, 'repère miroir : %.2f' % np.linalg.det(R)
    t = np.array([o[0], y, o[1]]); return [round(float(v), 5) for v in [*lx, 0, *ly, 0, *lz, 0, *t, 1]]
y0 = sol(W + n1 * 3 + n2 * 3)
# avant : Blender (0,0) = angle ; x -> d1 ; y -> n1 (vers l'intérieur). gauche : Blender (0, DEPTH) sur la ligne sud à DEPTH de
# l'angle ; y -> d2 ; x -> n2  (pour une rotation directe il faut Blender x -> n2 = -d1 environ, y -> d2)
Ma = matrice(W, d1, n1, y0)
Og = W + d2 * DEPTH; Mg_ = matrice(np.zeros(2), n2, d2, y0)
R = np.array(Mg_).reshape(4, 4)[:3, :3]; tg = np.array([Og[0], y0, Og[1]]) - np.array([0, 0, -DEPTH]) @ R
Mg = Mg_[:12] + [round(float(v), 5) for v in tg] + [1]
# (2026-12-04, retour de l'utilisateur : « aligne ceux qui sont à gauche ») rangée de gauche dans le prolongement exact de la
# façade latérale de Le Back (même repère que la rangée avant), plus de décrochement à la jonction
Mg = Ma
def bornes(url, M):
    T = triangles(J / url).reshape(-1, 3); Mm = np.array(M).reshape(4, 4); P = T @ Mm[:3, :3] + Mm[3, :3]
    return [P.min(0).round(3).tolist(), P.max(0).round(3).tolist()], P
reps = []; emp = []
for url, M in [('assets/ilot_le_back/ilot_le_back_avant.glb', Ma), ('assets/ilot_le_back/ilot_le_back_gauche.glb', Mg)]:
    b, P = bornes(url, M); reps.append(dict(url=url, matrice=M, bornes=b, zone='ilot_le_back'))
    emp.append(Polygon(P[:, [0, 2]][np.unique(np.round(P[:, [0, 2]], 1), axis=0, return_index=True)[1]]).convex_hull)
    print(url, 'bornes', b)
json.dump(dict(reperes=reps), open(OUT / 'reperes.json', 'w'), indent=1)
E = emp[0].union(emp[1]); vider = E.buffer(1.5, join_style=2)
# bâtiments existants (tools/independants) à 20 % ou plus sous les nouveaux immeubles : retirés en entier
for bt in json.load(open(J / 'assets/independants/batiments.json', encoding='utf-8'))['batiments']:
    g = Polygon(bt['emprise']).buffer(0)
    if g.area > 0 and g.intersection(E).area >= 0.2 * g.area: vider = vider.union(g.buffer(0.5)); print('  vidé', bt['id'])
vider = vider if vider.geom_type == 'Polygon' else max(vider.geoms, key=lambda h: h.area)
json.dump(dict(pts=[list(map(lambda v: round(v, 3), p)) for p in vider.exterior.coords], vider=mapping(vider)), open(CMP / 'ilot_le_back.json', 'w'))
json.dump(mapping(E), open(OUT / 'emprises.json', 'w'))
print('chevauchement des deux rangées %.1f m², hors îlot %.1f m²' % (emp[0].intersection(emp[1]).area, E.difference(i8).area))
sys.path.insert(0, str(J / 'tools/bourgogne4')); from annotations import fond
from PIL import ImageDraw
X0, Y0, X1, Y1, PPM = -380, 1400, -240, 1530, 7
im = fond(X0, Y0, X1, Y1, PPM); dr = ImageDraw.Draw(im); px = lambda p: ((p[0] - X0) * PPM, (p[1] - Y0) * PPM)
dr.line([px(p) for p in i8.exterior.coords], fill=(0, 90, 255), width=3)
for g, col in zip(emp, [(255, 140, 0), (200, 0, 200)]): dr.polygon([px(p) for p in g.exterior.coords], outline=col, width=4)
dr.line([px(p) for p in vider.exterior.coords], fill=(0, 200, 0), width=2)
dr.line([px(p) for p in T16], fill=(255, 30, 30), width=3)
for c, d in [(W, d1), (W, d2)]: dr.line([px(c - d * 30), px(c + d * 30)], fill=(255, 255, 0), width=1)
im.save(CMP / 'placer16.jpg', quality=88); print('IMAGE placer16.jpg')
