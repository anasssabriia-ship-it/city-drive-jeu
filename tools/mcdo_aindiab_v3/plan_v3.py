"""McDo d'Aïn Diab, troisième version (2026-11-09, capture annotée de l'utilisateur tools/mcdo_aindiab_v3/annotations.png,
traits ramenés au sol par traits.py -> traits.json) :
  - vert : le nouveau tracé du mur végétal (la bande sombre entre l'ancienne haie et la promenade rejoint la pelouse) ;
  - bleu : le commissariat déplacé dans le rectangle (même orientation, centré) ; son ancienne place : trottoir ;
  - mauve : deux terrasses (le sol à damier ; à gauche, pergolas et bancs de la première version) ;
  - rouge : la terrasse aux parasols entre la haie et la promenade retirée (terrasse2) ;
  - bleu ciel / rose : le chemin de béton qui monte du commissariat à la promenade retiré, trottoir continu.
Écrit plan_v3.json (coordonnées monde x, z).
    python3 tools/mcdo_aindiab_v3/plan_v3.py"""
import json, math
from pathlib import Path
import numpy as np, cv2
from shapely.geometry import Polygon, LineString, Point, MultiPoint
from shapely.ops import unary_union, nearest_points
D = Path(__file__).parent; ROOT = D.parents[1]
T = json.loads((D / 'traits.json').read_text())
PL = json.loads((ROOT / 'tools/aindiab_mcdo_plan.json').read_text())
OLD = Polygon(PL['zone']).buffer(0)
pts = lambda k: np.array(T[k]['monde'], float)

def order(P, start):
    """les points d'un trait (nuage de pixels) en polyligne : plus proche voisin depuis start, lissée"""
    P = P.copy(); out = [P[np.argmin(np.linalg.norm(P - start, axis=1))]]
    left = np.ones(len(P), bool)
    while left.any():
        d = np.linalg.norm(P - out[-1], axis=1); d[~left] = 1e9; i = int(d.argmin())
        if d[i] > 3.0: break
        left &= np.linalg.norm(P - P[i], axis=1) > .6; out.append(P[i])
    Q = np.array(out); k = 4
    return np.array([Q[max(0, i - k):i + k + 1].mean(0) for i in range(len(Q))])

# --- le commissariat : son empreinte actuelle déplacée au centre du rectangle bleu ---
FP = np.array(PL['police_footprint'], float)
r_old = cv2.minAreaRect(FP.astype(np.float32)); r_blue = cv2.minAreaRect(pts('bleu').astype(np.float32))
MOVE = np.array(r_blue[0]) - np.array(r_old[0])
FP2 = FP + MOVE
POL2 = Polygon(FP2)
# --- la zone : l'ancienne + la bande jusqu'au trait vert, arrêtée au commissariat (1 m) et à l'ouest de son flanc ---
G = pts('vert')
top = G[[not OLD.buffer(1.2).contains(Point(p)) for p in G]]            # (l'arc extérieur : hors de l'ancienne zone)
arc = order(top, np.array([-4092.3, 926.9]))
ring = OLD.exterior
s = [ring.project(Point(p)) for p in arc]
band = Polygon(list(map(tuple, arc)) + [tuple(ring.interpolate(x).coords[0]) for x in np.linspace(s[-1], s[0], 80)]).buffer(0)
Z = unary_union([OLD, band]).buffer(.6).buffer(-.6)
# (l'est : coupé par le flanc ouest du commissariat déplacé, prolongé)
c = FP2.mean(0); e = sorted(range(4), key=lambda i: (FP2[i] + FP2[(i + 1) % 4])[0])
a, b = FP2[e[0]], FP2[(e[0] + 1) % 4]                                     # (le côté le plus à l'ouest)
t = (b - a) / np.linalg.norm(b - a); n = np.array([-t[1], t[0]]);
if n @ (c - a) < 0: n = -n                                               # (n vers le commissariat)
a1 = a - n * 0.0             # (2026-11-09, suite : le dos du commissariat collé au mur végétal)
cut = Polygon([a1 - t * 80, a1 + t * 80, a1 + t * 80 + n * 200, a1 - t * 80 + n * 200])
EAST = OLD.intersection(cut)                                              # (l'ancienne zone à l'est : trottoir)
Z = Z.difference(cut).difference(POL2)
if Z.geom_type != 'Polygon': Z = max(Z.geoms, key=lambda g: g.area)
Z = Z.simplify(.15)
# --- les terrasses mauves ---
M = pts('mauve'); PX = np.array(T['mauve']['pix'], float)
# (les deux contours : séparés dans l'image, à gauche et à droite du McDo ; gauche = celui de la pointe ouest)
gauche = PX[:, 0] < 800
terr = []
for side in (M[gauche], M[~gauche]):
    h = MultiPoint([tuple(p) for p in side]).convex_hull.buffer(0)
    terr.append(h.intersection(Z.buffer(-1.0)))
# (la terrasse de droite : convexe pour tools/build_mcdo_terrace.py)
terr[1] = terr[1].convex_hull.intersection(Z.buffer(-.8)).convex_hull
# --- bleu ciel, rose ---
cy = order(pts('cyan'), np.array([-4072, 932])); ro = order(pts('rose'), np.array([-4078, 922]))
# (le chemin prolongé d'un mètre à ses deux bouts)
def prolonge(Q, m=1.5):
    a = Q[0] + (Q[0] - Q[3]) / np.linalg.norm(Q[0] - Q[3]) * m; b = Q[-1] + (Q[-1] - Q[-4]) / np.linalg.norm(Q[-1] - Q[-4]) * m
    return np.vstack([a, Q, b])
cy = prolonge(cy); ro = prolonge(ro, 1.0)
# --- les surfaces, en triangles (le sol de la ville découpé sous elles : src/city.js cutHoles, polygones convexes) ---
SITE = np.array(PL['site']); xd = np.array([0.66, -0.75]); xd /= np.linalg.norm(xd); zd = np.array([-xd[1], xd[0]])
PARVIS = Polygon([SITE + xd * a_ * 18.6 + zd * b_ * 13.5 for a_, b_ in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
TERR = unary_union(terr)
parvis = PARVIS.intersection(Z).difference(TERR)
gazon = Z.difference(PARVIS).difference(TERR)
# le trottoir : l'ancienne zone et les abords des deux commissariats hors de la nouvelle zone, plus la bande du trait
# rose (2,5 m côté est : le chemin) ; le bord du côté de la route (la bordure, les boules) = le trait rose
def cote(Q, w):
    L = LineString(Q); return L.buffer(w, single_sided=True)
rose_band = max([cote(ro, 2.5), cote(ro, -2.5)], key=lambda g: g.centroid.distance(LineString(cy)) * -1)
# (2026-11-09, suite, capture tools/mcdo_aindiab_v3/annotations2.png -> traits2.json : en rouge, la chaussée rendue pour
# que la route continue ; en jaune, les boules en inox au bord de cette route ; en bleu, la promenade prolongée)
T2 = json.loads((D / 'traits2.json').read_text())
p2 = lambda k: np.array(T2[k]['monde'], float)
# (suite, 2026-11-09, l'utilisateur, cercle jaune de annotations3.png : « pas fluide, pas de bonne transition, l'entrée
# de la petite route n'a pas la même épaisseur que le reste ») : une seule route de 5 m (la largeur de la bande le long
# de la haie), en courbe douce, jusqu'à la rue en diagonale, angles arrondis (3 m) ; les restes de route des tuiles
# autour deviennent du trottoir
sys_path = __import__('sys').path; sys_path.insert(0, str(ROOT / 'tools')); sys_path.insert(0, str(ROOT / 'tools/corniche_elargie'))
import glb_reader
from geometry import road_boundaries
RP = json.loads((ROOT / 'tools/corniche_elargie/route_plan.json').read_text()); SEA_E = road_boundaries(RP)[0]
CL = np.array([(-4104, 922.7), (-4098, 923.0), (-4090, 924.2), (-4083.5, 925.9), (-4078.5, 928.4), (-4074.6, 932.2),
               (-4071.2, 936.8), (-4068.6, 941.0), (-4066.6, 945.5)])
for _ in range(4):                                                       # (Chaikin : courbe douce)
    CL = np.vstack([CL[:1]] + [np.array([.75 * a + .25 * b, .25 * a + .75 * b]) for a, b in zip(CL[:-1], CL[1:])] + [CL[-1:]])
seaL = SEA_E[780:900]
RUE = Polygon(list(map(tuple, seaL)) + [tuple(seaL[-1] + [0, 40]), tuple(seaL[0] + [0, 40])])     # (la rue en diagonale, du trottoir côté mer vers la terre)
ROAD = LineString(CL).buffer(2.5, cap_style=2)
ROUTE = unary_union([ROAD, RUE]).buffer(3.0).buffer(-3.0).difference(RUE.buffer(-.05))
ROUTE = ROUTE.intersection(Polygon([(-4104, 900), (-4040, 900), (-4040, 960), (-4104, 960)])).difference(POL2)
if ROUTE.geom_type != 'Polygon': ROUTE = max(ROUTE.geoms, key=lambda g: g.area)
# les routes des tuiles du coin (le débouché trop large) : trottoir, hors de la nouvelle route
tuiles = []
for nm, parts in glb_reader.read_meshes(str(ROOT / 'assets/casablanca_tiles/tile_-5_-1.glb')).items():
    if 'roads' not in nm: continue
    for _, pos, idx in parts:
        for t_ in pos[idx][:, :, [0, 2]]:
            c_ = t_.mean(0)
            if -4097 < c_[0] < -4050 and 918 < c_[1] < 960: tuiles.append(Polygon(t_).buffer(.05))
TUILES = unary_union(tuiles).difference(RUE.buffer(.3))
trott = unary_union([OLD, Polygon(FP).buffer(1.5), POL2.buffer(1.5), TUILES]).difference(Z.buffer(.02)).difference(ROUTE.buffer(.02)).difference(RUE.buffer(-.05))
chemin = LineString(cy).buffer(2.6).difference(trott.buffer(.02)).difference(Z).difference(ROUTE)
def tris(g):
    import shapely
    out_ = []
    for t_ in shapely.constrained_delaunay_triangles(g.buffer(0)).geoms:
        if t_.area > 1e-4: out_.append([[round(x, 3), round(z, 3)] for x, z in t_.exterior.coords[:3]])
    return out_
def ring(g):
    g = g if g.geom_type == 'Polygon' else max(g.geoms, key=lambda q: q.area)
    return [[round(x, 2), round(z, 2)] for x, z in g.exterior.coords[:-1]]
# les boules : le long du bord extérieur de la route (côté promenade, le trait jaune), sur le trottoir, tous les 2,6 m
bord = LineString(CL).offset_curve(-(2.5 + .45))
if bord.distance(Point(-4080, 920)) > LineString(CL).offset_curve(2.5 + .45).distance(Point(-4080, 920)): bord = LineString(CL).offset_curve(2.5 + .45)
boules = np.array([bord.interpolate(d_).coords[0] for d_ in np.arange(6.0, bord.length - 4.0, 2.6)])
boules = np.array([b for b in boules if RUE.distance(Point(b)) > 2.0])
# --- la promenade prolongée (bleu) : celle de tools/build_corniche_ain_diab.py (corniche_ain_diab_sud.glb) s'arrête à
# x = -4095,5 ; même dalle, même vague ocre, mêmes jardinières et palmiers jusqu'à la promenade de corniche_ain_diab.glb
import sys; sys.path.insert(0, str(ROOT / 'tools')); import glb_reader
def surf(path, name, box):
    out_ = []
    for _, pos, idx in glb_reader.read_meshes(str(ROOT / path))[name]:
        for t_ in pos[idx][:, :, [0, 2]]:
            c_ = t_.mean(0)
            if box[0] < c_[0] < box[1] and box[2] < c_[1] < box[3]: out_.append(Polygon(t_).buffer(0))
    return unary_union([g for g in out_ if g.area > 1e-6])
SUD = surf('assets/corniche_ain_diab_sud.glb', 'cad_promenade', (-4120, -4090, 895, 925))
NORD = surf('assets/corniche_ain_diab.glb', 'cad_promenade', (-4090, -4050, 895, 935))
BLEU = MultiPoint([tuple(q) for q in p2('bleu')]).convex_hull
dalle = Polygon([(-4099.6, 902.1), (-4060, 902.1), (-4060, 917.9), (-4095.5, 917.9), (-4095.5, 916.9)]).intersection(BLEU.buffer(2)).difference(SUD.buffer(.02)).difference(NORD.buffer(.05)).difference(POL2)
if dalle.geom_type != 'Polygon': dalle = max(dalle.geoms, key=lambda g: g.area)
xs_ = np.arange(-4098.6, -4060, .5)
oz = 907.2 + 1.9 * np.sin(2 * np.pi * (xs_ + 4101.5) / 17.5 - np.pi / 2)        # (creux à x = -4101,5, mesuré)
ocre = LineString(np.c_[xs_, oz]).buffer(1.12, cap_style=2).intersection(dalle.buffer(-.3))
lits = [Point(x_, 913.0).buffer(2.6, 24) for x_ in (-4090.3, -4078.0)]
lits = [g for g in lits if dalle.buffer(-.4).contains(g) and not g.intersects(ocre.buffer(.5))]
palms = [[k_, x_, .15, z_, 0.0] for k_, x_, z_ in (('palm_la_tall_free', -4088.0, 919.2), ('palm_la_free', -4075.8, 919.6))]
# (suite, annotations4.png) en rouge : la vague ocre raccordée à la piste de corniche_ain_diab.glb (son bout ouest à
# x = -4073,6, mesuré), une courbe de Bézier de même largeur ; en jaune (long trait) : au-delà, le béton clair de la
# promenade jusqu'à celle de corniche_ain_diab (les pointes de pavés sombres coupées)
T4 = json.loads((D / 'traits4.json').read_text())
def bez(p0, t0, p3, t3, n=40):
    p0, p3 = np.array(p0), np.array(p3); d_ = np.linalg.norm(p3 - p0) / 3
    p1, p2 = p0 + np.array(t0) / np.linalg.norm(t0) * d_, p3 - np.array(t3) / np.linalg.norm(t3) * d_
    return np.array([(1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3 for t in np.linspace(0, 1, n)])
x0 = -4079.0; z0 = 907.2 + 1.9 * np.sin(2 * np.pi * (x0 + 4101.5) / 17.5 - np.pi / 2)
dz0 = 1.9 * 2 * np.pi / 17.5 * np.cos(2 * np.pi * (x0 + 4101.5) / 17.5 - np.pi / 2)
ocre_r = LineString(bez((x0, z0), (1, dz0), (-4071.5, 906.9), (1, .42))).buffer(1.12, cap_style=2)
J4 = np.array(T4['jaune']['monde'], float); J4 = J4[J4[:, 1] < 935]                     # (le long trait)
J4 = J4[np.argsort(J4[:, 1])]
JL4 = np.array([J4[np.abs(J4[:, 1] - z_) < .8].mean(0) for z_ in np.arange(J4[0, 1], J4[-1, 1] + .01, 1.0)])
clair = Polygon(list(map(tuple, JL4)) + [(-4050, JL4[-1, 1]), (-4050, JL4[0, 1] - 3), (JL4[0, 0], JL4[0, 1] - 3)]).buffer(0)
CLAIR_FULL = clair
clair = clair.difference(NORD.buffer(.05)).difference(dalle.buffer(.02)).difference(ROUTE.buffer(.5))
# (le trottoir et le chemin coupés au trait jaune et au bord de la promenade de corniche_ain_diab.glb : ils la
# chevauchaient à la même hauteur, d'où les pointes de pavés sombres)
trott = trott.difference(CLAIR_FULL.difference(ROUTE.buffer(.5))).difference(NORD.buffer(.05))
chemin = chemin.difference(CLAIR_FULL).difference(NORD.buffer(.05))
clair = unary_union([g for g in (clair.geoms if clair.geom_type == 'MultiPolygon' else [clair]) if g.area > .5])
# (le sol des tuiles découpé à droite du trait jaune : leurs trottoirs, à 0,20 m, perçaient la promenade à 0,16 m)
coupe = unary_union([CLAIR_FULL.difference(ROUTE.buffer(.6)), NORD.buffer(-.05)]).intersection(Polygon([(-4090, 900), (-4040, 900), (-4040, 940), (-4090, 940)]))
PROM = {'coupe_tris': tris(coupe), 'ocre_raccord_tris': tris(ocre_r), 'clair_tris': tris(clair) if not clair.is_empty else [],
        'clair_rings': [ring(g) for g in (clair.geoms if clair.geom_type == 'MultiPolygon' else [clair])] if not clair.is_empty else [],
        'dalle_tris': tris(dalle), 'dalle': ring(dalle), 'ocre_tris': tris(ocre) if not ocre.is_empty else [],
        'lits': [ring(g) for g in lits], 'lits_tris': [tris(g) for g in lits], 'palmiers': palms}
out = {'_doc': __doc__.split('\n')[0],
       'police_move': MOVE.round(3).tolist(), 'police_footprint': FP2.round(2).tolist(),
       'zone': [list(map(lambda v: round(v, 2), q)) for q in Z.exterior.coords[:-1]],
       'east_old_zone': [list(map(lambda v: round(v, 2), q)) for q in (EAST.exterior.coords[:-1] if EAST.geom_type == 'Polygon' else [])],
       'terrasse_gauche': [list(map(lambda v: round(v, 2), q)) for q in terr[0].exterior.coords[:-1]],
       'terrasse_droite': [list(map(lambda v: round(v, 2), q)) for q in terr[1].exterior.coords[:-1]],
       'gazon_tris': tris(gazon), 'parvis_tris': tris(parvis), 'terrasse_gauche_tris': tris(terr[0]),
       'trottoir_tris': tris(trott), 'chemin_tris': tris(chemin), 'trottoir': ring(trott), 'trottoir_rings': [ring(g) for g in (trott.geoms if trott.geom_type == 'MultiPolygon' else [trott]) if g.area > 1.0],
       'route_tris': tris(ROUTE), 'route': ring(ROUTE), 'boules_jaunes': boules.round(2).tolist(),
       'promenade': PROM,
       'cyan': cy.round(2).tolist(), 'rose': ro.round(2).tolist(), 'vert_arc': arc.round(2).tolist()}
(D / 'plan_v3.json').write_text(json.dumps(out, indent=1))
print('raccord ocre', round(ocre_r.area), 'm2, béton clair', round(clair.area), 'm2')
print('promenade : dalle', round(dalle.area), 'm2, ocre', round(ocre.area), 'm2,', len(lits), 'jardinières ; route', round(ROUTE.area), 'm2 ;', len(boules), 'boules')
print('surfaces m2 : gazon', round(gazon.area), 'parvis', round(parvis.area), 'trottoir', round(trott.area), 'chemin', round(chemin.area))
print('déplacement commissariat', MOVE.round(2), 'zone', round(OLD.area), '->', round(Z.area), 'm2; terrasses', [round(t_.area) for t_ in terr], 'est', round(EAST.area))
print('cyan', cy[0].round(1), cy[-1].round(1), len(cy), 'rose', ro[0].round(1), ro[-1].round(1))
