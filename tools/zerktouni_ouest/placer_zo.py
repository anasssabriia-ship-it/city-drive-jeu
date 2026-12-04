"""Zerktouni ouest (2026-12-04 soir) : éléments uniques des tracés de l'utilisateur (tools/zerktouni_ouest/annotations.json) :
  #4  cimetière (assets/zerktouni_ouest/cimetiere.glb, cimetiere.py = build_cemetery.py généralisé) ;
  #11 station Shell (assets/station_shell/station_shell.glb) face à la rue ;
  #9  jardin : gazon, arbres, terrain de foot synthétique (lignes, buts), grillage vert de 3 m autour de tout ;
  #12 mosquée Ibn Hayane (assets/ibn_hayane/mosquee_ibn_hayane.glb, « mosquée Badr » pour l'utilisateur) face à la rue ;
  #13 collège Zerktouni (comme le collège Idrissi) : mur blanc à soubassement bleu, cour, 2 bâtiments d'école
      (assets/bourgogne3/ecole_5.glb), rideau d'arbres derrière le mur ; #15 porte bleue + panneau ; #14 maison
      (assets/zone24/modules/maison.glb) dans l'enceinte, visible de la rue.
Sorties : assets/zerktouni_ouest/reperes.json (zone zerktouni_ouest), build/enceintes.npz (-> enceintes.glb par
blender_zo.py), plantes.json (instances), terrain.png / panneau_college.png, plan_zo.png.
    python tools/zerktouni_ouest/placer_zo.py"""
import json, math, random, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, shape, mapping
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageFont
J = Path('C:/dev/game'); ICI = J / 'tools/zerktouni_ouest'; CMP = J / 'comparaisons/zerktouni_ouest_20261204'
sys.path.insert(0, str(J / 'tools/zone24')); sys.path.insert(0, str(J / 'tools/zerktouni_roudani'))
from glb_monde import triangles
from geom_jardin import Maillage, surface, mur, anneaux, garde_corps
ZONE = 'zerktouni_ouest'; OUT = J / 'assets/zerktouni_ouest'; (ICI / 'build').mkdir(exist_ok=True)
A = {a['num']: a for a in json.load(open(ICI / 'annotations.json', encoding='utf-8'))['annotations']}
IL = [shape(g) for g in json.load(open(CMP / 'ilots.json'))]
SOLP = np.load(CMP / 'sol_points.npy').astype(float); ks = cKDTree(SOLP[:, [0, 2]])
sol = lambda p: float(np.median(SOLP[ks.query(np.asarray(p, float), 8)[1], 1]))
rng = random.Random(1204); LOG = []
def log(*a): s = ' '.join(str(x) for x in a); print(s); LOG.append(s)
P = lambda n: Polygon(A[n]['points']).buffer(0)
def dans_ilot(p):
    il = max(IL, key=lambda g: g.intersection(p).area); c = p.intersection(il)
    return il, max(anneaux(c.buffer(0)), key=lambda g: g.area)
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def cote_rue(c, il, min_l=10):
    """plus long côté de c sur le bord de l'îlot (rue) -> (milieu, d, n sortante, longueur)"""
    c = max(anneaux(c.buffer(0)), key=lambda g: g.area).simplify(1.5)              # (bord d'îlot très découpé)
    co = list(c.exterior.coords); bord = il.exterior.buffer(2.0); best = None
    for a, b in zip(co[:-1], co[1:]):
        s = LineString([a, b])
        if s.length >= min_l and bord.intersection(s).length > 0.8 * s.length and (best is None or s.length > best[3]):
            d = unit(np.subtract(b, a)); n = np.array([-d[1], d[0]]); m = (np.array(a) + np.array(b)) / 2
            if c.contains(Point(*(m + n * 1.0))): n = -n
            best = (m, d, n, s.length)
    return best
reperes = []; EMPRISES = []
def bornes(url, M):
    T = triangles(J / url).reshape(-1, 3); q = np.percentile(T, [0.1, 99.9], axis=0)
    cs = np.array([[x, h, z] for x in q[:, 0] for h in q[:, 1] for z in q[:, 2]]); Mm = np.array(M).reshape(4, 4)
    W = cs @ Mm[:3, :3] + Mm[3, :3]; return [W.min(0).round(3).tolist(), W.max(0).round(3).tolist()]
def poser(url, d, O, y, nom, c0=(0.0, 0.0)):
    """modèle : axe x local -> d, axe z local -> n = (-d.y, d.x) ; point local (c0.x, 0, c0.y) en O (monde X, Z=Y du jeu)"""
    d = unit(d); n = np.array([-d[1], d[0]]); R = np.array([[d[0], 0, d[1]], [0, 1, 0], [n[0], 0, n[1]]])   # lignes = axes
    t = np.array([O[0], y, O[1]]) - np.array([c0[0], 0, c0[1]]) @ R
    M = [R[0, 0], R[0, 1], R[0, 2], 0, R[1, 0], R[1, 1], R[1, 2], 0, R[2, 0], R[2, 1], R[2, 2], 0, t[0], t[1], t[2], 1]
    M = [round(float(v), 5) for v in M]
    reperes.append(dict(url=url, matrice=M, bornes=bornes(url, M), zone=ZONE)); log('pose', nom, url, np.round(O, 1))
    return M
def face_rue(url, c, il, avant, recul, nom, xc=None):
    """modèle à façade glTF +z : avant = z de la façade (m), centré en x (xc) sur le plus long côté sur rue"""
    m, d, n, L = cote_rue(c, il); T = triangles(J / url).reshape(-1, 3)
    xc = float(np.percentile(T[:, 0], 0.1) + np.percentile(T[:, 0], 99.9)) / 2 if xc is None else xc
    # axe z local = n (vers la rue) : d choisi pour que (-d.y, d.x) = n
    d = np.array([n[1], -n[0]]); O = m - n * recul
    return poser(url, d, O, sol(m - n * 3), nom, (xc, avant))

mm = Maillage()            # enceintes : #9 et #13 (coordonnées du jeu : x, y haut, z = Y du jeu)
PL = dict(arbre=[], ficus=[])
def arbre(p, h, y): PL['arbre'].append([float(p[0]), float(p[1]), y, rng.uniform(0, 360), h / 9.12, h / 9.12, h / 9.12])

# ---------------------------------------------------------------------------------------------------- #4 cimetière, #11 station
cim = json.load(open(OUT / 'cimetiere.json'))['origine']
reperes.append(dict(url='assets/zerktouni_ouest/cimetiere.glb', matrice=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, cim[0], sol(cim), cim[1], 1],
                    bornes=None, zone=ZONE)); reperes[-1]['bornes'] = bornes(reperes[-1]['url'], reperes[-1]['matrice'])
EMPRISES.append(Polygon(json.load(open(ICI / 'cimetiere.json'))['contour']))
il48 = shape(json.load(open(ICI / 'ilot_4_11.json'))['ilot']); c11 = shape(json.load(open(ICI / 'ilot_4_11.json'))['c11'])
face_rue('assets/station_shell/station_shell.glb', c11, il48, 7.4, 1.2, 'station #11')
EMPRISES.append(c11)

# ---------------------------------------------------------------------------------------------------- #9 jardin + terrain
il9, c9 = dans_ilot(P(9)); c9 = c9.buffer(-0.3, join_style=2); y9 = sol(c9.centroid.coords[0]) + 0.02
for g in anneaux(c9): surface(mm, 'M_Casa_Gazon', g, y9, 4.0)
r = c9.minimum_rotated_rectangle; co = np.array(r.exterior.coords)[:4]
e1, e2 = co[1] - co[0], co[2] - co[1]; ax = unit(e1 if np.linalg.norm(e1) >= np.linalg.norm(e2) else e2); nx = np.array([-ax[1], ax[0]])
cen = np.array(c9.centroid.coords[0])
LT, WT = 40.0, 20.0                                                          # terrain de 40 x 20 m (foot à 7)
for k in range(30):                                                          # décalé jusqu'à ce qu'il tienne (3 m de marge)
    q = cen + ax * rng.uniform(-12, 12) + nx * rng.uniform(-6, 6) if k else cen
    T4 = [q + ax * a * LT / 2 + nx * b * WT / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if c9.buffer(-3).contains(Polygon(T4)): break
yt = y9 + 0.03
UVT = [(0, 0), (1, 0), (1, 1), (0, 1)]
mm.quad('terrain', [(p[0], yt, p[1]) for p in T4][::-1], UVT[::-1]) if Polygon(T4).exterior.is_ccw else mm.quad('terrain', [(p[0], yt, p[1]) for p in T4], UVT)
for s_ in (-1, 1):                                                           # buts (3 x 2 m, tubes blancs)
    b0 = q + ax * s_ * LT / 2
    for (u0, u1, h0, h1) in ((-1.5, -1.42, 0, 2.0), (1.42, 1.5, 0, 2.0), (-1.5, 1.5, 1.92, 2.0)):
        a_ = b0 + nx * u0; b_ = b0 + nx * u1; e_ = ax * -s_ * 0.08
        for P4 in ([a_, b_, b_ + e_, a_ + e_],):
            for i in range(4):
                p_, p2 = P4[i], P4[(i + 1) % 4]; mm.quad('blanc', [(p_[0], yt + h0, p_[1]), (p2[0], yt + h0, p2[1]), (p2[0], yt + h1, p2[1]), (p_[0], yt + h1, p_[1])], UVT)
            mm.quad('blanc', [(p_[0], yt + h1, p_[1]) for p_ in P4], UVT)
grill = c9.buffer(-0.25, join_style=2)
for g in anneaux(grill): garde_corps(mm, list(g.exterior.coords), 3.0, pas_barreau=0.11, pas_poteau=2.5, y0=y9)
terrain_p = Polygon(T4).buffer(4)
Lb = LineString(c9.buffer(-3.5).exterior.coords)                             # arbres le long du grillage + quelques-uns dans le jardin
for i in range(int(Lb.length / 9)):
    p = np.array(Lb.interpolate(i * 9 + rng.uniform(-1, 1)).coords[0])
    if not terrain_p.contains(Point(*p)): arbre(p, rng.uniform(7, 9.5), y9)
for _ in range(60):
    p = np.array(c9.representative_point().coords[0]) + np.array([rng.uniform(-40, 40), rng.uniform(-40, 40)])
    if c9.buffer(-6).contains(Point(*p)) and not terrain_p.contains(Point(*p)) and min([math.dist(p, a[:2]) for a in PL['arbre']] + [99]) > 7: arbre(p, rng.uniform(7, 9.5), y9)
EMPRISES.append(c9)
# image du terrain (gazon synthétique à bandes, lignes blanches) : u le long de ax (40 m), v le long de nx (20 m)
Wp, Hp = 2048, 1024; k_ = Wp / LT; im = Image.new('RGB', (Wp, Hp)); dr = ImageDraw.Draw(im)
for i in range(10): dr.rectangle([i * Wp / 10, 0, (i + 1) * Wp / 10, Hp], fill=(46, 120, 52) if i % 2 else (52, 132, 58))
L_ = lambda *a: dr.line(a, fill=(240, 240, 235), width=9)
m_ = 1.0 * k_; L_((m_, m_), (Wp - m_, m_), (Wp - m_, Hp - m_), (m_, Hp - m_), (m_, m_)); L_((Wp / 2, m_), (Wp / 2, Hp - m_))
dr.ellipse([Wp / 2 - 4 * k_, Hp / 2 - 4 * k_, Wp / 2 + 4 * k_, Hp / 2 + 4 * k_], outline=(240, 240, 235), width=9)
for x0 in (m_, Wp - m_):
    s = 1 if x0 < Wp / 2 else -1; L_((x0, Hp / 2 - 6 * k_), (x0 + s * 6 * k_, Hp / 2 - 6 * k_), (x0 + s * 6 * k_, Hp / 2 + 6 * k_), (x0, Hp / 2 + 6 * k_))
im.save(OUT / 'terrain.jpg', quality=90)

# ---------------------------------------------------------------------------------------------------- #12 mosquée
il12, c12 = dans_ilot(P(12))
face_rue('assets/ibn_hayane/mosquee_ibn_hayane.glb', c12, il12, 2.0, 0.6, 'mosquée #12'); EMPRISES.append(c12)
c12p = c12.buffer(-0.3, join_style=2); y12 = sol(c12p.centroid.coords[0]) + 0.02           # parvis dallé + arbres (îlot vidé)
for g in anneaux(c12p): surface(mm, 'cour', g, y12, 3.0)
Mq = np.array(reperes[-1]['matrice']).reshape(4, 4); Tq = triangles(J / reperes[-1]['url']).reshape(-1, 3)[::5]
hq = __import__('shapely').geometry.MultiPoint((Tq @ Mq[:3, :3] + Mq[3, :3])[:, [0, 2]]).convex_hull.buffer(4)
L12 = LineString(c12p.buffer(-4).exterior.coords)
for i in range(int(L12.length / 10)):
    p = np.array(L12.interpolate(i * 10).coords[0])
    if not hq.contains(Point(*p)): arbre(p, rng.uniform(7, 9), y12)

# ---------------------------------------------------------------------------------------------------- #13 #14 #15 collège
il13, c13 = dans_ilot(P(13).union(P(14)).buffer(0.5).buffer(-0.5)); c13 = c13.buffer(-0.3, join_style=2)
c13 = max(anneaux(c13), key=lambda g: g.area).simplify(0.2); y13 = sol(c13.centroid.coords[0]) + 0.02
porte = np.array(A[15]['points'][0]); ring = list(c13.exterior.coords)
Lr = LineString(ring); tp = Lr.project(Point(*porte)); LP = 5.0                  # ouverture de 5 m sur le mur, en face de #15
H_M, E_M = 3.2, 0.3
def mur_seg(a, b):
    d = unit(np.subtract(b, a)); n = np.array([-d[1], d[0]])
    if c13.contains(Point(*((np.array(a) + np.array(b)) / 2 + n * 0.5))): n = -n   # n = dehors
    a, b = np.array(a), np.array(b); ai, bi = a - n * E_M, b - n * E_M; l = np.linalg.norm(b - a)
    for (y0, y1, mat) in ((y13 - 0.1, y13 + 1.0, 'bleu_college'), (y13 + 1.0, y13 + H_M, 'enduit_blanc')):
        for (p, q_, nn) in ((a, b, n), (bi, ai, -n)):
            mm.quad(mat, [(p[0], y0, p[1]), (q_[0], y0, q_[1]), (q_[0], y1, q_[1]), (p[0], y1, p[1])][::-1], [(0, y0), (l, y0), (l, y1), (0, y1)][::-1])
    for (p, q_) in ((a, ai), (bi, b)):                                       # bouts
        mm.quad('enduit_blanc', [(p[0], y13 - 0.1, p[1]), (q_[0], y13 - 0.1, q_[1]), (q_[0], y13 + H_M, q_[1]), (p[0], y13 + H_M, p[1])][::-1], UVT[::-1])
    c4 = [a + n * 0.06, b + n * 0.06, bi - n * 0.06, ai - n * 0.06]          # couvertine bleue
    mm.quad('bleu_college', [(p[0], y13 + H_M + 0.12, p[1]) for p in c4][::-1], UVT[::-1])
    for i in range(4):
        p, q_ = c4[i], c4[(i + 1) % 4]; mm.quad('bleu_college', [(p[0], y13 + H_M, p[1]), (q_[0], y13 + H_M, q_[1]), (q_[0], y13 + H_M + 0.12, q_[1]), (p[0], y13 + H_M + 0.12, p[1])][::-1], UVT[::-1])
s = 0.0
for a, b in zip(ring[:-1], ring[1:]):
    l = math.dist(a, b)
    if l < 0.05: s += l; continue
    d = unit(np.subtract(b, a)); g0, g1 = tp - LP / 2 - s, tp + LP / 2 - s
    if g1 <= 0 or g0 >= l: mur_seg(a, b)
    else:
        if g0 > 0.1: mur_seg(a, np.array(a) + d * g0)
        if g1 < l - 0.1: mur_seg(np.array(a) + d * g1, b)
    s += l
# porte #15 : piliers bleus, deux vantaux bleus pleins (entrouverts), panneau du collège au-dessus
pg = np.array(Lr.interpolate(tp).coords[0]); pa = np.array(Lr.interpolate(tp + 0.5).coords[0]); dg = unit(pa - pg); ng = np.array([-dg[1], dg[0]])
if c13.contains(Point(*(pg + ng * 1.0))): ng = -ng
def boite(c, d, n, l, w, y0, y1, mat):
    Q = [c - d * l / 2 - n * w / 2, c + d * l / 2 - n * w / 2, c + d * l / 2 + n * w / 2, c - d * l / 2 + n * w / 2]
    for i in range(4):
        p, q_ = Q[i], Q[(i + 1) % 4]; mm.quad(mat, [(p[0], y0, p[1]), (q_[0], y0, q_[1]), (q_[0], y1, q_[1]), (p[0], y1, p[1])][::-1], [(0, 0), (1, 0), (1, 1), (0, 1)][::-1])
    mm.quad(mat, [(p[0], y1, p[1]) for p in Q][::-1], UVT[::-1])
for sg in (-1, 1): boite(pg + dg * sg * (LP / 2 + 0.35) - ng * 0.15, dg, ng, 0.7, 0.7, y13, y13 + 4.2, 'bleu_fonce')
for sg in (-1, 1): boite(pg + dg * sg * LP / 4 - ng * 0.25, dg, ng, LP / 2 - 0.05, 0.08, y13 + 0.05, y13 + 3.0, 'bleu_college')
boite(pg - ng * 0.15, dg, ng, LP + 1.4, 0.4, y13 + 3.4, y13 + 4.4, 'bleu_fonce')
q0 = pg + ng * 0.06; a_, b_ = q0 - dg * (LP / 2 + 0.6), q0 + dg * (LP / 2 + 0.6)       # panneau (face rue = +ng)
mm.quad('panneau_college', [(a_[0], y13 + 3.45, a_[1]), (b_[0], y13 + 3.45, b_[1]), (b_[0], y13 + 4.35, b_[1]), (a_[0], y13 + 4.35, a_[1])] if np.cross(np.append(dg, 0), np.append(ng, 0))[2] < 0 else
        [(b_[0], y13 + 3.45, b_[1]), (a_[0], y13 + 3.45, a_[1]), (a_[0], y13 + 4.35, a_[1]), (b_[0], y13 + 4.35, b_[1])], [(0, 0), (1, 0), (1, 1), (0, 1)])
for g in anneaux(c13.buffer(-E_M)): surface(mm, 'cour', g, y13, 3.0)              # cour en béton
# panneau : COLLÈGE ZERKTOUNI + arabe (formes de présentation, comme l'enseigne du café)
exec(open(ICI / 'angle_bandeaux_modules.py', encoding='utf-8').read().split('# ---- 2. enseigne')[1].split('W, H = 2048')[0].split('\n', 1)[1])
im = Image.new('RGB', (2048, 320), (240, 240, 232)); dr = ImageDraw.Draw(im)
dr.rectangle([8, 8, 2039, 311], outline=(20, 60, 140), width=10)
FORMES.update({'إ': ('\uFE87', '\uFE88', None, None), 'ع': ('\uFEC9', '\uFECA', '\uFECB', '\uFECC'), 'ز': ('\uFEAF', '\uFEB0', None, None),
               'ر': ('\uFEAD', '\uFEAE', None, None), 'ة': ('\uFE93', '\uFE94', None, None), 'ي': ('\uFEF1', '\uFEF2', '\uFEF3', '\uFEF4'),
               'ط': ('\uFEC1', '\uFEC2', '\uFEC3', '\uFEC4'), 'و': ('\uFEED', '\uFEEE', None, None), 'ت': ('\uFE95', '\uFE96', '\uFE97', '\uFE98'),
               'ب': ('\uFE8F', '\uFE90', '\uFE91', '\uFE92'), 'د': ('\uFEA9', '\uFEAA', None, None)})
dr.text((50, 160), 'COLLÈGE ZERKTOUNI', font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 120), fill=(20, 60, 140), anchor='lm')
dr.text((2000, 168), arabe('إعدادية الزرقطوني'), font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 120), fill=(20, 60, 140), anchor='rm')
im.save(OUT / 'panneau_college.jpg', quality=92)
# bâtiments d'école (ecole_5 : coordonnées du monde, centre ~(-553.45, 574.25), long axe = Y du jeu)
E5 = 'assets/bourgogne3/ecole_5.glb'; T5 = triangles(J / E5).reshape(-1, 3)
c5 = np.array([(np.percentile(T5[:, 0], 0.2) + np.percentile(T5[:, 0], 99.8)) / 2, (np.percentile(T5[:, 2], 0.2) + np.percentile(T5[:, 2], 99.8)) / 2])
emp5 = lambda O, d: Polygon([O + d * a * 26 + np.array([-d[1], d[0]]) * b * 12.6 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
r = c13.minimum_rotated_rectangle; co = np.array(r.exterior.coords)[:4]; e1, e2 = co[1] - co[0], co[2] - co[1]
ax13 = unit(e1 if np.linalg.norm(e1) >= np.linalg.norm(e2) else e2); n13 = np.array([-ax13[1], ax13[0]]); cen = np.array(c13.centroid.coords[0])
poses_e = []
for t in np.arange(-70, 71, 2.0):
    for u in np.arange(-25, 26, 2.0):
        O = cen + ax13 * t + n13 * u; e = emp5(O, ax13)
        if c13.buffer(-6).contains(e) and all(e.distance(f) > 10 for f in poses_e) and len(poses_e) < 2: poses_e.append(e); poser(E5, ax13 * 0 + np.array([n13[1] * 0 + ax13[1], -ax13[0]]) * 0 + np.array([-n13[0], -n13[1]]) if False else np.array([ax13[1], -ax13[0]]), O, y13, 'école', (c5[0], c5[1]))
log('écoles', len(poses_e))
# #14 maison (8,4 x 7,7 m, façade glTF z ~ 0) : façade vers la rue la plus proche
p14 = P(14); m14 = np.array(p14.centroid.coords[0]); _, bord = min(((il13.exterior.distance(Point(*m14)), 0),)), il13.exterior
q14 = np.array(bord.interpolate(bord.project(Point(*m14))).coords[0]); n14 = unit(q14 - m14); d14 = np.array([n14[1], -n14[0]])
poser('assets/zone24/modules/maison.glb', d14, m14, y13, 'maison #14', (4.2, -3.85))
# rideau d'arbres derrière le mur (cache l'intérieur), plus serré côté rue
Lc = LineString(c13.buffer(-3.0).exterior.coords)
for i in range(int(Lc.length / 5.5)):
    p = np.array(Lc.interpolate(i * 5.5 + rng.uniform(-0.6, 0.6)).coords[0])
    if math.dist(p, porte) > 6 and not p14.buffer(3).contains(Point(*p)) and all(not e.buffer(2).contains(Point(*p)) for e in poses_e): arbre(p, rng.uniform(8, 10.5), y13)
for _ in range(80):
    p = cen + ax13 * rng.uniform(-80, 80) + n13 * rng.uniform(-40, 40)
    if c13.buffer(-8).contains(Point(*p)) and all(not e.buffer(4).contains(Point(*p)) for e in poses_e) and min([math.dist(p, a[:2]) for a in PL['arbre']] + [99]) > 8: arbre(p, rng.uniform(7, 9), y13)
EMPRISES.append(c13)

# cimetière : arbres de build_cemetery (props) -> arbres de rue réduits
for k_, x, _, z, ang in json.load(open(OUT / 'cimetiere.props.json')): arbre((x, z), rng.uniform(5.5, 8), sol((x, z)))

nt = mm.sauver(ICI / 'build' / 'enceintes.npz')
reperes.append(dict(url='assets/zerktouni_ouest/enceintes.glb', matrice=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], bornes=None, zone=ZONE, fabrique=True))
if (OUT / 'enceintes.glb').exists(): reperes[-1]['bornes'] = bornes(reperes[-1]['url'], reperes[-1]['matrice'])
json.dump(dict(reperes=reperes), open(OUT / 'reperes.json', 'w'), indent=1)
json.dump(PL, open(ICI / 'plantes.json', 'w'))
json.dump([mapping(e) for e in EMPRISES], open(OUT / 'emprises_uniques.json', 'w'))
log('enceintes', nt, 'triangles ; arbres', len(PL['arbre']), '; repères', len(reperes))
open(ICI / 'placer_zo.txt', 'w', encoding='utf-8').write('\n'.join(LOG))
