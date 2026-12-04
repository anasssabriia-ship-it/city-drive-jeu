"""Implantation du complexe balnéaire dans la zone rouge de la carte (2026-11-21, zone.json) :
  - bâtiment (Codex v2, 56 x 25,8 m) façade (terrasse du café + trottoir) vers l'avenue, parallèle à elle (bord de l'avenue
    ajusté sur le trait rouge : X = 0,0373 Y - 2526,4), centre à Y = 330 ;
  - jardin sur le reste de la zone : pelouse surélevée (bordure en pierre), palmiers le long des bords et au sud du
    bâtiment, haie le long des bords (sans piscine, demande de l'utilisateur du 21/11), sauf côté avenue.
Repère : carte X,Y (m) = jeu x,z ; hauteur = jeu y. Sortie plan.json.    python tools/complexe_balneaire_2/plan.py"""
from pathlib import Path
import json, math
import numpy as np, shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely import affinity
ICI = Path(__file__).resolve().parent
Z = Polygon(json.load(open(ICI / 'zone.json'))['polygone'])
K, B = 0.0373, -2526.4; ANG = math.degrees(math.atan(K))         # bord de l'avenue X = K*Y + B
SOL = 0.12; YC = 330.0
XF = K * YC + B                                                  # façade (bord du trottoir du modèle) sur la ligne de l'avenue
def rect(xc, yc, larg_x, long_y, ang=-ANG):                      # rectangle aligné sur l'avenue
    return affinity.rotate(box(xc - larg_x / 2, yc - long_y / 2, xc + larg_x / 2, yc + long_y / 2), ang, origin=(xc, yc))
# bâtiment : profondeur locale -10,3 (bordure rue) .. +15,5, longueur -28 .. 28 (+0,3 de marge)
batiment = affinity.rotate(box(XF - 25.8, YC - 28.3, XF, YC + 28.3), -ANG, origin=(XF, YC))
# (2026-11-21, l'utilisateur : « il doit être orienté vers la route, on doit le voir depuis la route ») façade (café +
# terrasse) tournée vers la grande route de la plage (bord nord-ouest de la zone, (-2545,5 ; 298,8) -> (-2562,7 ; 330,8)) ;
# le trottoir du modèle est retiré (profondeur : socle -9,5 .. dos de la villa reposée au sol 19,7 = 29,2 m). Position
# cherchée : rectangle 56 x 29,2 dans la zone, angle proche de la route, façade le plus près possible d'elle.
ROUTE_B = (np.array([-2545.5, 298.8]), np.array([-2562.7, 330.8])); PROF, Y_AV = 29.2, -9.5
_t = (ROUTE_B[1] - ROUTE_B[0]) / np.linalg.norm(ROUTE_B[1] - ROUTE_B[0]); _c = (ROUTE_B[0] + ROUTE_B[1]) / 2
_n = np.array([-_t[1], _t[0]]); _in = _n if Z.contains(Point(*(_c + _n * 5))) else -_n
_meilleur = None
for _da in np.arange(-30, 31, 1.0):
    _a = math.atan2(_t[1], _t[0]) + math.radians(_da); tt = np.array([math.cos(_a), math.sin(_a)]); nn = np.array([-tt[1], tt[0]])
    if nn @ _in < 0: nn = -nn
    for _s in np.arange(-30, 31, 1.0):
        for _off in np.arange(0, 16, 0.5):
            f = _c + _t * _s + _in * _off
            R_ = Polygon([f - tt * 28.3, f + tt * 28.3, f + tt * 28.3 + nn * PROF, f - tt * 28.3 + nn * PROF])
            cle = (round(R_.difference(Z).area, 0), _off, abs(_da))
            if _meilleur is None or cle < _meilleur[0]: _meilleur = (cle, f, tt, nn, R_)
(_hors, _off, _), FB, TB, NB, batiment = _meilleur
_vx, _vy = -NB                                                   # normale de la façade (vers la route) dans la carte
ROT_B = math.degrees(math.atan2(_vx, _vy))                       # local -Y -> carte (sin, cos)
print('façade vers la route : hors zone %.0f m2, retrait %.1f m, rotation %.1f deg' % (_hors, _off, ROT_B))
u = np.array([1, -K]) / math.hypot(1, K)                         # vers l'avenue (est)
v = np.array([K, 1]) / math.hypot(1, K)                          # le long de l'avenue (vers +Y)
# bassin dans le bas de la zone (la partie la plus large après le bâtiment), allée depuis le bout du bâtiment
c_bassin = np.array([XF, YC]) - u * 12.9 + v * (28.3 + 12.5)
bassin = rect(*c_bassin, 7, 16); plage = rect(*c_bassin, 12, 21)
for _ in range(60):                                              # recule / glisse jusqu'à tenir dans la zone
    if Z.buffer(-1.5).contains(plage): break
    zc = np.array(Z.buffer(-1.5).centroid.coords[0]); c_bassin = c_bassin + (zc - c_bassin) * 0.06
    bassin = rect(*c_bassin, 7, 16); plage = rect(*c_bassin, 12, 21)
allee = LineString([np.array([XF, YC]) - u * 12.9 + v * 28.3, c_bassin - v * 10.5]).buffer(1.4, cap_style=2)
# (2026-11-21, l'utilisateur : pas de piscine) bassin, plage et allée retirés : pelouse partout
SANS_PISCINE = True
dalle = Polygon() if SANS_PISCINE else shapely.union_all([plage, allee]).difference(bassin).intersection(Z.buffer(-0.3))
pelouse = Z.buffer(-0.3).difference(batiment.buffer(0.2)).difference(dalle)
if not SANS_PISCINE: pelouse = pelouse.difference(bassin)
else: bassin = Polygon()
# bordure de pierre autour de la pelouse (anneau de 0,3 m le long du bord de la zone, hors bâtiment)
bordure = Z.difference(Z.buffer(-0.3)).difference(batiment.buffer(0.2))
def tri(poly, z):
    """triangles (liste de [x, y, z] par sommet) d'un polygone à trous, hauteur z."""
    out = []
    for g in getattr(poly, 'geoms', [poly]):
        if g.is_empty or g.area < 0.05: continue
        for t in shapely.constrained_delaunay_triangles(g).geoms:
            if t.area < 1e-4: continue
            pts = list(t.exterior.coords)[:3]
            if shapely.Polygon(pts).representative_point().within(g.buffer(1e-6)): out.append([[p[0], p[1], z] for p in pts])
    return out
def contour(poly):
    return [[list(map(float, p)) for p in g.exterior.coords] for g in getattr(poly, 'geoms', [poly]) if not g.is_empty]
# palmiers : bord ouest (côté villas) tous les ~9 m, dessus arrondi, autour du bassin ; pas sur l'eau ni les dalles
palmiers = []
bord = Z.buffer(-2.2).exterior
for d in np.arange(0, bord.length, 9.0):
    p = bord.interpolate(d)
    if (np.array([p.x, p.y]) - [K * p.y + B, p.y]) @ u > -3.0: continue                  # côté avenue : déjà des palmiers de rue
    if batiment.buffer(2.5).contains(p) or dalle.buffer(1.0).contains(p): continue
    palmiers.append([p.x, p.y, 11 + (len(palmiers) * 7 % 5)])
for s in (-1, 1):
    for t in (-1, 1):
        q = c_bassin + u * s * 7.0 + v * t * 9.5
        if Z.buffer(-1).contains(Point(q)) and not batiment.buffer(2.5).contains(Point(q)): palmiers.append([float(q[0]), float(q[1]), 12.5])
# haie le long des bords (sauf avenue), segments de 2,2 m à 0,7 m du bord
haies = []
anneau = Z.buffer(-0.7).exterior
n = int(anneau.length / 2.2)
for i in range(n):
    a_, b_ = anneau.interpolate(i * anneau.length / n), anneau.interpolate((i + 1) * anneau.length / n)
    m_ = Point((a_.x + b_.x) / 2, (a_.y + b_.y) / 2)
    if (np.array([m_.x, m_.y]) - [K * m_.y + B, m_.y]) @ u > -2.0: continue
    if batiment.buffer(0.5).contains(m_) or dalle.contains(m_): continue
    haies.append([m_.x, m_.y, math.degrees(math.atan2(b_.y - a_.y, b_.x - a_.x)), math.hypot(b_.x - a_.x, b_.y - a_.y)])
plan = dict(sol=SOL, angle_avenue=ANG, facade=[XF, YC],
            batiment=dict(rotation_z_blender=ROT_B, ancre_locale=[0, Y_AV], ancre_monde=[float(FB[0]), float(FB[1])], z=SOL, contour=contour(batiment),
                          villa_au_sol=dict(dy=4.6, dz=-7.4), sans_trottoir=True),
            pelouse=tri(pelouse, SOL + 0.13), dalle=tri(dalle, SOL + 0.23), bordure=tri(bordure, SOL + 0.17),
            eau=tri(bassin.buffer(-0.35), SOL + 0.15), margelle=tri(bassin.difference(bassin.buffer(-0.35)), SOL + 0.33),
            contours=dict(pelouse=contour(pelouse), dalle=contour(dalle), bordure=contour(bordure), bassin=contour(bassin), eau=contour(bassin.buffer(-0.35)), zone=contour(Z)),
            palmiers=palmiers, haies=haies)
json.dump(plan, open(ICI / 'plan.json', 'w'))
print('pelouse %.0f m2, dalles %.0f m2, bassin %.0f m2, %d palmiers, %d haies' % (pelouse.area, dalle.area, bassin.area, len(palmiers), len(haies)))
# plan de contrôle
from PIL import Image, ImageDraw
x0, y0, x1, y1 = Z.bounds; S = 8
im = Image.new('RGB', (int((x1 - x0) * S) + 40, int((y1 - y0) * S) + 40), (120, 118, 125)); d = ImageDraw.Draw(im)
P = lambda p: (20 + (p[0] - x0) * S, 20 + (p[1] - y0) * S)
for poly, col in ((Z, (90, 90, 95)), (pelouse, (80, 140, 60)), (dalle, (215, 205, 180)), (batiment, (240, 240, 235))):
    for g in getattr(poly, 'geoms', [poly]):
        if not g.is_empty: d.polygon([P(p) for p in g.exterior.coords], fill=col)
for p in palmiers: d.ellipse([P(p)[0] - 6, P(p)[1] - 6, P(p)[0] + 6, P(p)[1] + 6], fill=(30, 90, 30))
for h in haies: d.ellipse([P(h)[0] - 3, P(h)[1] - 3, P(h)[0] + 3, P(h)[1] + 3], fill=(20, 60, 20))
try: im.save(r'C:\dev\game\comparaisons\complexe_balneaire_20261121\plan.png')
except OSError as e: print('plan.png non écrit :', e)
