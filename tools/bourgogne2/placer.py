"""Bourgogne 2 (2026-11-26) : annotations #19..#35 de l'utilisateur (comparaisons/annotations_carte_20261126b.json), au nord
de Bourgogne le long du grand boulevard nord-sud (x ~ -510..-470). Même méthode que tools/bourgogne_retouches/placer.py :
  - immeubles des kits Zerktouni / Bourgonne posés sur les emprises, façade vers le boulevard (ou la rue), largeur ajustée
    au plus de x 0,88..1,12 (règle de l'utilisateur : pas d'étirement, on répète ou on combine), profondeur à l'échelle 1 :
    #20 boutiques_courbe x 4, #21 rangee_sans_chantier x 2, #22 maison blanche ancienne (maison_opera de la corniche),
    #23 balustres (angle au sud), #24 bureaux_minimaliste (angle boulevard / rue nord, façade au nord), #25 boutiques_courbe,
    #26 barre_creme, #27 angle_cafe (angle arrondi sur le coin boulevard / rue nord), #28 + #29 bureaux_vitrines x 3,
    #30 blanc_cheminees + blanc_angle (angle au nord), #31 deux_tours, #32 + #33 boutiques_courbe x 3 + ocre_mitoyen,
    #34 et #35 blanc_angle dupliqué tout autour de l'îlot (rangées continues le long des rues, immeuble d'angle à chaque coin) ;
  - #19 : mur d'enceinte blanc à portail (tools/bourgogne2/mur_19.py, chemin écrit ici dans assets/bourgogne2/mur_19.json) ;
  - bâtiments existants (blocs zerktouni_buildings / centre_buildings / cafes) : 'vider' = annotations + emprises des
    immeubles posés (bâtiments retirés EN ENTIER, règle des 40 % de tools/zone24/retirer.py), 'couper' = emprises des
    immeubles posés (triangle par triangle : le bout d'un grand bâtiment gardé qui passerait sous un immeuble posé)
    -> comparaisons/bourgogne2_20261126/bourgogne2.json ;
  - assets/bourgogne2/reperes.json (zone « bourgogne2 », lu par tools/zone24/manifeste.py), emprises.json (objets
    instanciés retirés dessous, tools/grand_chantier/instances_gc.py), placement.jpg (contrôle sur la carte HD).
Matrices : convention des modules (glTF : façade en z = 0, immeuble vers -z, x = largeur) : lignes [d, haut, n, origine],
n = normale extérieure de la façade, d = (n.y, -n.x) (= droite d'un passant qui regarde la façade).
    python tools/bourgogne2/placer.py"""
import json, sys, struct, math
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, mapping, box
from scipy.spatial import cKDTree
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); from glb_monde import triangles
A = {a['num']: a for a in json.load(open(J / 'comparaisons/annotations_carte_20261126b.json'))}
poly = lambda n: Polygon(A[n]['points']).buffer(0)
ZONE = 'bourgogne2'; OUT = J / 'assets/bourgogne2'; OUT.mkdir(exist_ok=True)
CMP = J / 'comparaisons/bourgogne2_20261126'; CMP.mkdir(exist_ok=True)
BOITE = box(-660, 480, -380, 1010)
# routes (axes de circulation) et hauteur du sol (sommets des chaussées / trottoirs des tuiles)
d_ = Path('C:/dev/Casa-builds/Windows/Casa/Donnees/routes.bin').read_bytes(); nr = struct.unpack_from('<I', d_, 4)[0]
RP = np.frombuffer(d_[12:12 + nr * 8], '<f4').reshape(-1, 2).astype(float); kr = cKDTree(RP)
man = json.load(open(J / 'export_unreal/manifeste.json')); SOL = []
for t in man['tuiles']:
    b = t['bornes']
    if not shapely.box(b[0], b[2], b[1], b[3]).intersects(BOITE): continue
    for nom, T in triangles(J / 'export_unreal' / t['fichier'], par_noeud=True):
        if 'roads_' in nom.lower() or nom.lower().startswith('sidewalk'): SOL.append(T.reshape(-1, 3) + np.array(t['origine'], float))
SOL = np.vstack(SOL); SOL = SOL[shapely.contains_xy(BOITE.buffer(20), SOL[:, 0], SOL[:, 2])]; ks = cKDTree(SOL[:, [0, 2]])
sol = lambda p: float(np.median(SOL[ks.query(np.asarray(p, float), 8)[1], 1]))
_EXT = {}
def ext(url):
    if url not in _EXT:
        X = triangles(J / url).reshape(-1, 3); _EXT[url] = np.percentile(X, [0.2, 99.8], axis=0)   # [[xmin, ymin, zmin], [xmax, ymax, zmax]]
    return _EXT[url]
largeur = lambda u: float(ext(u)[1, 0] - ext(u)[0, 0])
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)

# boulevard (axe) : direction nord -> sud ; normales des façades qui le regardent (côté ouest : vers l'est, côté est : vers l'ouest)
TB = unit([56.0, 500.0]); N_E = np.array([TB[1], -TB[0]]); N_O = -N_E; N_N = np.array([0.0, -1.0])

# côté de l'angle de chaque modèle (fiches tools/zerktouni/fiches/*.py + rendus) : 'g' = x min, 'd' = x max ; consigne de
# l'utilisateur : l'angle (courbe, 2e façade) du modèle doit tomber sur le coin de rue réel
ANGLE = {'angle_cafe': 'g', 'deux_tours': 'g', 'boutiques_courbe': 'g', 'blanc_angle': 'd', 'blanc_angle_miroir': 'g',
         'balustres': 'd', 'barre_creme': 'd', 'ocre_mitoyen': 'd', 'bureaux_minimaliste': 'g'}
reperes, emprises, corps, noms, angles, facades = [], [], [], [], [], []
def pose(url, p_g, n, s=1.0, nom=None):
    """Pose url : façade (z = 0) sur la ligne qui passe par p_g, x = xmin du modèle en p_g, largeur x s (profondeur x 1)."""
    q = ext(url); n = unit(n); dv = np.array([n[1], -n[0]]); W = q[1, 0] - q[0, 0]
    p0 = np.asarray(p_g, float) - dv * q[0, 0] * s; y = sol(np.asarray(p_g) + dv * W * s / 2 + n * 2.0)
    M = [s * dv[0], 0, s * dv[1], 0, 0, 1, 0, 0, n[0], 0, n[1], 0, float(p0[0]), y, float(p0[1]), 1]
    Mm = np.array(M).reshape(4, 4); cs = np.array([[x, h, z] for x in q[:, 0] for h in q[:, 1] for z in q[:, 2]]); Wc = cs @ Mm[:3, :3] + Mm[3, :3]
    emp = shapely.MultiPoint(Wc[:, [0, 2]]).convex_hull
    cb = np.array([[x, 0, z] for x in q[:, 0] for z in (q[0, 2], min(q[1, 2], 0.0))]) @ Mm[:3, :3] + Mm[3, :3]   # corps (sans les saillies)
    reperes.append(dict(url=url, matrice=[round(v, 5) for v in M], bornes=[Wc.min(0).round(3).tolist(), Wc.max(0).round(3).tolist()], zone=ZONE))
    emprises.append(emp); corps.append(shapely.MultiPoint(cb[:, [0, 2]]).convex_hull); noms.append(nom or url.split('/')[-1][:-4])
    cle = url.split('/')[-1][:-4]
    fa = np.array([[q[0, 0], 0, 0], [q[1, 0], 0, 0]]) @ Mm[:3, :3] + Mm[3, :3]; facades.append(fa[:, [0, 2]].round(3).tolist())
    if cle in ANGLE:                                                                 # (marque du coin : bas de façade, côté de l'angle)
        xa = q[0, 0] if ANGLE[cle] == 'g' else q[1, 0]; pa = np.array([xa, 0, 0]) @ Mm[:3, :3] + Mm[3, :3]; angles.append((pa[0], pa[2], cle))
    return emp

def cote(fp, face):
    """Côté du rectangle minimal de fp dont la normale extérieure est la plus proche de face : (a, b, n), a -> b dans le sens d."""
    R = np.array(fp.minimum_rotated_rectangle.exterior.coords)[:4]; c = np.array(fp.centroid.coords[0]); best = None
    for i in range(4):
        a, b = R[i], R[(i + 1) % 4]; m = (a + b) / 2; e = unit(b - a); n = np.array([e[1], -e[0]])
        if np.dot(m - c, n) < 0: n = -n
        s = float(np.dot(n, face))
        if best is None or s > best[0]: best = (s, a, b, n)
    _, a, b, n = best; dv = np.array([n[1], -n[0]])
    return (a, b, n) if np.dot(b - a, dv) > 0 else (b, a, n)

def rangee(a, b, n, urls, ech=(0.88, 1.12), aligne='centre', nom=None):
    """Modèles urls côte à côte de a à b (sens d), même échelle en largeur ; si l'échelle sort de ech : bornée et alignée."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); e = (b - a) / L; Ws = [largeur(u) for u in urls]
    s = float(np.clip(L / sum(Ws), *ech)); tot = s * sum(Ws)
    t = {'gauche': 0.0, 'droite': L - tot, 'centre': (L - tot) / 2}[aligne]
    for u, w in zip(urls, Ws):
        pose(u, a + e * t, n, s, nom); t += w * s
    return s

# ---------------------------------------------------------------------------------------------------------------- #19
# mur d'enceinte blanc à portail : côté boulevard (est) + retours nord et sud jusqu'au bâtiment gardé derrière
a, b, n = cote(poly(19), N_E); dv = np.array([n[1], -n[0]]); IN = 0.35            # (a au sud, b au nord : d vers le nord)
R19 = np.array(poly(19).minimum_rotated_rectangle.exterior.coords)[:4]; prof = max(abs(np.dot(p - a, n)) for p in R19)
mur = [a - n * prof + dv * IN, a - n * IN + dv * IN, b - n * IN - dv * IN, b - n * prof - dv * IN]
y19 = sol((a + b) / 2 + n * 2)
json.dump(dict(chemin=[[round(float(p[0]), 3), round(float(p[1]), 3)] for p in mur], sol=round(y19, 3),
               portail=[round(float(v), 3) for v in (a + b) / 2 - n * IN], normale=[round(float(v), 4) for v in n]),
          open(OUT / 'mur_19.json', 'w'), indent=1)
reperes.append(dict(url='assets/bourgogne2/mur_19.glb', matrice=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], zone=ZONE, fabrique=True,
                    bornes=[[float(min(p[0] for p in mur)), y19, float(min(p[1] for p in mur))], [float(max(p[0] for p in mur)), y19 + 4, float(max(p[1] for p in mur))]]))
MUR19 = LineString(mur).buffer(0.6)

# ---------------------------------------------------------------------------------------------------------------- #20
BC = 'assets/zerktouni/boutiques_courbe.glb'
a, b, n = cote(poly(20), N_E); k = max(1, round(np.linalg.norm(b - a) / largeur(BC))); rangee(a, b, n, [BC] * k)
# ---------------------------------------------------------------------------------------------------------------- #21 #22 #23
RSC = 'assets/zerktouni/rangee_sans_chantier.glb'
if not (J / RSC).exists(): RSC = 'assets/zerktouni/rangee_chantier.glb'          # (avant tools/bourgogne2/rangee_sans_chantier.py : mesures)
a21, b21, n21 = cote(poly(21), N_O); rangee(a21, b21, n21, [RSC, RSC])
# #22 : maison blanche ancienne de la corniche (assets/villa_corniche/maison_opera.glb, GLB en coordonnées du monde) : son
# repère d'origine (tools/villa_corniche/plan.json 'opera' : K, d, n ; façade et clôture à portillon en v ~ 0, maison vers +n)
PLV = json.load(open(J / 'tools/villa_corniche/plan.json'))['opera']; K = np.array(PLV['K']); dop = np.array(PLV['d']); nop = np.array(PLV['n'])
a, b, n = cote(poly(22), N_O); m = -n; dt = np.array([-m[1], m[0]])                 # (rotation : (dop, nop) -> (dt, m))
if (dop[0] * nop[1] - dop[1] * nop[0]) * (dt[0] * m[1] - dt[1] * m[0]) < 0: dt = -dt
R2 = np.outer(dt, dop) + np.outer(m, nop); UMIN, UMAX = -1.9, 10.6; uc = (UMIN + UMAX) / 2
P = (a + b) / 2 - dt * uc                                                            # (milieu de la façade au milieu du côté)
y22 = sol((a + b) / 2 + n * 2.0); y0 = 0.0
Mv = np.eye(4); Mv[0, [0, 2]] = R2[:, 0]; Mv[2, [0, 2]] = R2[:, 1]; Mv[1, 1] = 1
t2 = P - R2 @ K; Mv[3, [0, 1, 2]] = [t2[0], y22, t2[1]]
qv = ext('assets/villa_corniche/maison_opera.glb'); cs = np.array([[x, h, z] for x in qv[:, 0] for h in qv[:, 1] for z in qv[:, 2]]) @ Mv[:3, :3] + Mv[3, :3]
reperes.append(dict(url='assets/villa_corniche/maison_opera.glb', matrice=[round(v, 5) for v in Mv.ravel()], bornes=[cs.min(0).round(3).tolist(), cs.max(0).round(3).tolist()], zone=ZONE))
_uv = np.array([[u, v] for u in (UMIN, UMAX) for v in (-0.4, 13.6)]); _w = (R2 @ (K[None, :] + _uv[:, :1] * dop + _uv[:, 1:] * nop).T).T + t2
emprises.append(shapely.MultiPoint(_w).convex_hull); corps.append(emprises[-1]); noms.append('maison_22')
_f = (R2 @ (K[None, :] + np.array([[UMIN], [UMAX]]) * dop).T).T + t2; facades.append(_f.round(3).tolist())
BAL = 'assets/bourgonne/balustres.glb'
a, b, n = cote(poly(23), N_O); rangee(a, b, n, [BAL], aligne='droite')
# ---------------------------------------------------------------------------------------------------------------- #24 #25
# bureaux_minimaliste (40,8 x 32 m) : plus grand que l'emprise -> à l'échelle 1, façade sur la rue au nord, son côté gauche
# (x = 0) sur le boulevard (angle nord-est) ; il déborde vers l'ouest (bâtiment existant) et vers le sud (#25 commence après)
BM = 'assets/zerktouni/bureaux_minimaliste.glb'
a, b, n = cote(poly(24), N_N); e24 = pose(BM, a, n, 1.0)
a, b, n = cote(poly(25), N_E)                                                       # (a au sud, b au nord)
tt = [np.dot(np.array(c) - a, unit(b - a)) for c in corps[-1].exterior.coords]   # côté boulevard : la rangée s'arrête au
b = a + unit(b - a) * min(min(tt) - 0.2, np.linalg.norm(b - a))                     # sud du corps des bureaux
k = max(1, round(np.linalg.norm(b - a) / largeur(BC))); rangee(a, b, n, [BC] * k)
# ---------------------------------------------------------------------------------------------------------------- #26
a, b, n = cote(poly(26), N_O); rangee(a, b, n, ['assets/zerktouni/barre_creme.glb'])
# ---------------------------------------------------------------------------------------------------------------- #27
# angle_cafe : angle arrondi (x = 0, côté gauche) sur le coin boulevard / rue au nord, façade avant sur la rue au nord,
# façade latérale (cote_g) sur le boulevard
AC = 'assets/zerktouni/angle_cafe.glb'
a, b, n = cote(poly(27), N_N); pose(AC, a, n, 1.0)
# ---------------------------------------------------------------------------------------------------------------- #28 #29
BV = 'assets/zerktouni/bureaux_vitrines.glb'
a, b, n = cote(poly(28).union(poly(29)).buffer(0.5).buffer(-0.5), N_O); rangee(a, b, n, [BV] * 3)
# ---------------------------------------------------------------------------------------------------------------- #30 #31
BA = 'assets/zerktouni/blanc_angle.glb'
a, b, n = cote(poly(30), N_E); rangee(a, b, n, ['assets/zerktouni/blanc_cheminees.glb', BA])    # (d vers le nord : angle au nord)
a, b, n = cote(poly(31), N_E); rangee(a, b, n, ['assets/zerktouni/deux_tours.glb'])
# ---------------------------------------------------------------------------------------------------------------- #32 #33
a, b, n = cote(poly(32).union(poly(33)).buffer(0.5).buffer(-0.5), N_O); rangee(a, b, n, [BC] * 3 + ['assets/zerktouni/ocre_mitoyen.glb'])

# ---------------------------------------------------------------------------------------------------------------- #34 #35
MIROIR = 'assets/bourgogne2/blanc_angle_miroir.glb' if (J / 'assets/bourgogne2/blanc_angle_miroir.glb').exists() else None
def couronne(P, rues, url, nom, ech=(0.85, 1.15), coins_gauche=()):
    """Îlot P : sur chaque côté i de rues (indices des côtés du polygone simplifié), rangée de url façade sur la rue ; chaque
    rangée finit (à droite, sens d) sur son coin avec l'immeuble d'angle (côté droit = 2e façade sur la rue suivante) ; elle
    commence après l'immeuble d'angle de la rangée voisine. Nombre de copies au plus près de la longueur (échelle ech)."""
    V = np.array(P.exterior.coords)[:-1]; c = np.array(P.centroid.coords[0]); q = ext(url); W = q[1, 0] - q[0, 0]; D = -q[0, 2]
    cotes = []
    for i in range(len(V)):
        a, b = V[i], V[(i + 1) % len(V)]; e = unit(b - a); n = np.array([e[1], -e[0]])
        if np.dot((a + b) / 2 - c, n) < 0 or not P.contains(Point((a + b) / 2 - n * 1.0)): n = -n
        dv = np.array([n[1], -n[0]])
        cotes.append((a, b, n) if np.dot(b - a, dv) > 0 else (b, a, n))
    coins = {}
    for i in rues:                                                                   # immeubles d'angle (bout droit de chaque rangée)
        a, b, n = cotes[i]; dv = np.array([n[1], -n[0]])
        print('  %s côté %d : coin (angle) en %s' % (nom, i, b.round(1)))
        coins[i] = Polygon([b, b - dv * W, b - dv * W - n * D, b - n * D])
    for i in rues:
        a, b, n = cotes[i]; dv = np.array([n[1], -n[0]]); L = np.linalg.norm(b - a); t0 = 0.0
        # coin de rue au bout GAUCHE sans immeuble d'angle (le côté voisin n'est pas une rue) : 1re copie en miroir (angle à gauche)
        gauche_libre = not any(np.linalg.norm(cotes[j][1] - a) < 0.5 for j in rues if j != i) and i in coins_gauche
        autres = [coins[j] for j in rues if j != i]
        while t0 < L - 4 and any(Polygon([a + dv * t0, a + dv * (t0 + 3), a + dv * (t0 + 3) - n * D, a + dv * t0 - n * D]).intersection(o).area > 0.5 for o in autres):
            t0 += 0.25
        Lr = L - t0
        if Lr < W * ech[0] * 0.6: print('  %s côté %d : %.1f m libres, rien posé' % (nom, i, Lr)); continue
        k = max(1, round(Lr / W)); s = Lr / (k * W)
        if s > ech[1]: k += 1; s = Lr / (k * W)
        if s < ech[0] and k > 1 and Lr / ((k - 1) * W) <= ech[1] * 1.0001: k -= 1; s = Lr / (k * W)
        s = float(np.clip(s, *ech)); t = L - k * W * s                               # (aligné sur le coin de droite)
        for j in range(k):
            u_ = MIROIR if (j == 0 and gauche_libre and MIROIR) else url
            pose(u_, a + dv * (t + j * W * s), n, s, '%s_%d' % (nom, i))
        print('  %s côté %d : %.1f m, %d x %s (x %.3f)%s' % (nom, i, Lr, k, url.split('/')[-1], s, '' if t >= t0 - 0.3 else ' déborde %.1f m' % (t0 - t)))

P35 = poly(35).simplify(1.6)
P34 = poly(34).simplify(1.6)
for nm, P_ in (('35', P35), ('34', P34)):
    V = np.array(P_.exterior.coords)[:-1]
    for i in range(len(V)):
        m_ = (V[i] + V[(i + 1) % len(V)]) / 2; e = unit(V[(i + 1) % len(V)] - V[i]); n = np.array([e[1], -e[0]])
        if P_.contains(Point(m_ + n)): n = -n
        print('#%s côté %d : %s -> %s  L %.1f  route à %.1f m' % (nm, i, V[i].round(1), V[(i + 1) % len(V)].round(1), np.linalg.norm(V[(i + 1) % len(V)] - V[i]), kr.query(m_ + n * 6)[0]))
RUES = json.loads(sys.argv[1]) if len(sys.argv) > 1 else None
R35 = [0, 1, 3, 4, 5] if RUES is None else RUES['35']
R34 = [1, 2, 3] if RUES is None else RUES['34']
couronne(P35, R35, BA, 'ilot35')
# #34 (27,5 x 38 m) : trop étroit pour une couronne de blanc_angle (15 m de profondeur) : rangée de 2 sur le boulevard (ouest)
# -- angle à droite (sud) sur le coin sud-ouest, copie EN MIROIR (angle à gauche) sur le coin nord-ouest -- puis un immeuble
# sur la rue nord et un sur la rue sud derrière elle (bout est mitoyen des immeubles voisins)
V34 = np.array(P34.exterior.coords)[:-1]
a, b, n = cote(P34, N_O); rangee(a, b, n, [MIROIR or BA, BA], nom='ilot34_O')
dO = corps[-1].union(corps[-2]).convex_hull
for face_ in (np.array([0.0, -1.0]), np.array([0.0, 1.0])):
    a, b, n = cote(P34, face_); e = unit(b - a)
    t_ = [np.dot(np.array(c) - a, e) for c in dO.exterior.coords if abs(np.dot(np.array(c) - a, n)) < 20]
    if face_[1] < 0: b = a + e * min(t_)                                             # (rue nord : d vers l'ouest -> s'arrête au dos de la rangée)
    else: a = a + e * max(t_)                                                        # (rue sud : d vers l'est -> commence au dos de la rangée)
    rangee(a, b, n, [BA], aligne='droite' if face_[1] < 0 else 'gauche', nom='ilot34_%s' % ('N' if face_[1] < 0 else 'S'))
    print('  ilot34 %s : %.1f m libres, x %.3f' % ('N' if face_[1] < 0 else 'S', np.linalg.norm(b - a), np.linalg.norm(b - a) / largeur(BA)))

# ---------------------------------------------------------------------------------------------------------------- sorties
json.dump(dict(reperes=reperes), open(OUT / 'reperes.json', 'w'), indent=1)
bati = shapely.union_all(emprises)
json.dump(mapping(shapely.union_all([bati, MUR19]).buffer(0.5)), open(OUT / 'emprises.json', 'w'))
annot = shapely.union_all([poly(n) for n in range(20, 36)] + [poly(19).difference(poly(19).buffer(-0.01)).union(MUR19), poly(19)])
# 'couper' : corps des immeubles posés (rétréci de 0,3 m) avec leur hauteur (tools/zone24/retirer.py ne coupe un bâtiment gardé
# que s'il n'est pas plus haut que l'immeuble posé dessus)
H_ = [r_['bornes'][1][1] - r_['bornes'][0][1] for r_ in reperes if not r_.get('fabrique')]
couper = [dict(poly=[list(map(float, p_)) for p_ in g_.buffer(-0.3).exterior.coords], haut=round(float(h_), 2)) for g_, h_ in zip(corps, H_)]
json.dump(dict(vider=mapping(shapely.union_all([annot.buffer(0.5), bati.buffer(0.5)])), couper=couper), open(CMP / 'bourgogne2.json', 'w'))
json.dump(dict(noms=noms, emprises=[list(e.exterior.coords) for e in emprises], corps=[list(e.exterior.coords) for e in corps],
               angles=[[float(x), float(y), c] for x, y, c in angles], facades=facades, mur=[list(map(float, p)) for p in mur]), open(CMP / 'emprises_posees.json', 'w'))
print('REPÈRES', len(reperes))
for r_ in reperes:
    if not r_.get('fabrique'): print('  ', r_['url'].split('/')[-1], [round(v, 1) for v in r_['bornes'][0]], [round(v, 1) for v in r_['bornes'][1]])
# chevauchements entre immeubles posés (corps, sans les saillies)
for i in range(len(corps)):
    for j in range(i + 1, len(corps)):
        ar = corps[i].buffer(-0.2).intersection(corps[j].buffer(-0.2)).area
        if ar > 1.0: print('  CHEVAUCHEMENT %s / %s : %.1f m2' % (noms[i], noms[j], ar))
