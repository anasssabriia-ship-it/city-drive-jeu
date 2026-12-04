"""Bourgogne 3 (2026-11-27) : annotations 1..10 de l'utilisateur (comparaisons/annotations_carte_20261127.json, image
comparaisons/bourgogne3_20261127/annotations.jpg). Même méthode que tools/bourgogne2/placer.py (zone « bourgogne3 » de
tools/zone24/zones.json) :
  - #1 + #9 + #10 : îlot entier (contour = bord intérieur des trottoirs de la tuile -1_-1 ; coins de 125°, 66°, 92°, 78°)
    habillé avec angle_loggias_rouges découpé (tools/bourgogne3/decouper_alr.py) : la TOUR d'angle (loggias rouges sur
    l'arc) sur chacun des 4 coins de rue (dont le coin #10), pan étroit sur la rue « entrante », coin avant droit (K) sur la
    rue « sortante » ; entre deux tours, ailes beige (après une tour) et blanche (avant la suivante), x 0,85..1,15 ;
  - #2 #3 : flancs droit et gauche de l'immeuble « abtal » d'hier (#5 Bourgogne) -> abtal_rouge.glb (tools/bourgogne3/
    abtal_rouge.py), même matrice ; l'entrée abtal des retouches Bourgogne est retirée (sauvegarde .avant_bourgogne3) ;
  - #4 : impasse (tronçon 26053 de roads.json) : chaussée + trottoirs retirés des tuiles ('vider_routes'), tronçon fermé à la
    circulation (tools/bourgogne3/fermer_route.py, lancé par run.ps1) ;
  - #5 : immeuble vitré bleu derrière le mur #19 retiré -> école (bâtiment blanc R+1 à bandeau brun, tools/bourgogne3/ecole.py),
    mur d'enceinte blanc plein 3 m à portail vert (remplace mur_19 de Bourgogne 2, retiré de assets/bourgogne2/reperes.json),
    3 palmiers dans la cour ;
  - #6 : la clôture métal #1 d'hier remplacée par la palissade de tôle à graffitis (texture de la rangée chantier de Codex),
    3 m, même tracé, portail à deux battants sur le boulevard (tools/bourgogne3/palissade.py) ; cloture_metal retirée de
    assets/bourgogne_retouches/reperes.json ;
  - #7 #8 : bâtiments existants (zb_-2_1_deco, zb_-2_1_white) retirés -> rangée de Codex sans chantier (tools/bourgogne3/
    rangee_codex.py) : coin nord-ouest = immeuble 1 de la rangée ouest (son côté gauche à balcons sur la rue nord), rangée
    nord (immeubles 1-2-3, immeuble 1 au coin nord-est, côté à balcons sur la rue est), immeuble 1 seul sur la rue est.
Sorties : assets/bourgogne3/reperes.json, emprises.json, ecole_5.json, palissade_6.json ;
comparaisons/bourgogne3_20261127/bourgogne3.json (vider, couper, vider_routes), emprises_posees.json (vue_placement.py).
Matrices : convention des modules (glTF : façade en z = 0, immeuble vers -z, x = largeur) : lignes [s d, haut, n, origine],
n = normale extérieure de la façade, d = (n.y, -n.x).
    python tools/bourgogne3/placer.py"""
import json, sys, struct, shutil
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, MultiPoint, mapping, box
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); from glb_monde import triangles
A = {a['num']: a for a in json.load(open(J / 'comparaisons/annotations_carte_20261127.json'))}
ZONE = 'bourgogne3'; OUT = J / 'assets/bourgogne3'; OUT.mkdir(exist_ok=True)
CMP = J / 'comparaisons/bourgogne3_20261127'; CMP.mkdir(exist_ok=True)
BOITE = box(-800, 200, -420, 620)
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
cross = lambda a, b: float(a[0] * b[1] - a[1] * b[0])
# ------------------------------------------------------------------------------------------------ sol (chaussées / trottoirs)
man = json.load(open(J / 'export_unreal/manifeste.json')); SOL = []; ROUTES = []
for t in man['tuiles']:
    b = t['bornes']
    if not shapely.box(b[0], b[2], b[1], b[3]).intersects(BOITE): continue
    src = J / 'export_unreal' / (t['fichier'] + '.avant_zone24')
    for nom, T in triangles(src if src.exists() else J / 'export_unreal' / t['fichier'], par_noeud=True):
        if 'roads_' in nom.lower() or nom.lower().startswith('sidewalk'):
            W = T + np.array(t['origine'], float); SOL.append(W.reshape(-1, 3)); ROUTES.append(W)
SOL = np.vstack(SOL); SOL = SOL[shapely.contains_xy(BOITE.buffer(20), SOL[:, 0], SOL[:, 2])]; ks = cKDTree(SOL[:, [0, 2]])
sol = lambda p: float(np.median(SOL[ks.query(np.asarray(p, float), 8)[1], 1]))
ROUTES = np.vstack(ROUTES)
_EXT = {}
def ext(url):
    if url not in _EXT:
        X = triangles(J / url).reshape(-1, 3); _EXT[url] = np.percentile(X, [0.2, 99.8], axis=0)
    return _EXT[url]

reperes, emprises, corps, noms, angles, facades, hauts = [], [], [], [], [], [], []
def matrice(O, d, s=1.0, y=0.0):
    d = unit(d); n = np.array([-d[1], d[0]])
    return [s * d[0], 0, s * d[1], 0, 0, 1, 0, 0, n[0], 0, n[1], 0, float(O[0]), y, float(O[1]), 1]
def monde(M, pts):
    Mm = np.array(M).reshape(4, 4); P = np.array([[p[0], 0, p[1]] for p in pts], float)
    return (P @ Mm[:3, :3] + Mm[3, :3])[:, [0, 2]]
def pose(url, O, d, s=1.0, nom=None, facade=None, angle=None, y=None):
    """url : x du modèle le long de d (échelle s), façade (z = 0) sur la ligne passant par O, origine du modèle en O.
    facade : polyligne (x, z) du modèle à tracer en trait épais ; angle : point (x, z) de l'angle du modèle (rond jaune)."""
    q = ext(url); d = unit(d); n = np.array([-d[1], d[0]])
    if y is None: y = sol(np.asarray(O) + d * (q[0, 0] + q[1, 0]) / 2 * s + n * 2.0)
    M = matrice(O, d, s, y); Mm = np.array(M).reshape(4, 4)
    cs = np.array([[x, h, z] for x in q[:, 0] for h in q[:, 1] for z in q[:, 2]]) @ Mm[:3, :3] + Mm[3, :3]
    reperes.append(dict(url=url, matrice=[round(float(v), 5) for v in M], bornes=[cs.min(0).round(3).tolist(), cs.max(0).round(3).tolist()], zone=ZONE))
    X = triangles(J / url).reshape(-1, 3); X = X[X[:, 1] < 6.0]                        # emprise au sol réelle (bas du modèle)
    emp = MultiPoint(monde(M, X[:, [0, 2]][::7])).convex_hull
    emprises.append(emp); corps.append(emp); noms.append(nom or url.split('/')[-1][:-4]); hauts.append(float(q[1, 1]))
    facades.append(monde(M, facade if facade is not None else [(q[0, 0], 0), (q[1, 0], 0)]).round(3).tolist())
    if angle is not None: a_ = monde(M, [angle])[0]; angles.append((float(a_[0]), float(a_[1]), noms[-1]))
    return M

# ================================================================================================ #1 #9 #10 : îlot
# contour libre (pas de chaussée / trottoir) qui contient le centre de l'îlot
BI = box(-580, 200, -420, 390); polys = []
for tri in ROUTES:
    c = tri.mean(0)
    if BI.contains(Point(c[0], c[2])):
        p = Polygon(tri[:, [0, 2]])
        if p.area > 1e-4: polys.append(p.buffer(0.05))
libre = BI.difference(shapely.union_all(polys))
ILOT = [g for g in getattr(libre, 'geoms', [libre]) if g.contains(Point(-500, 300))][0].buffer(-0.05)
# côtés (droites ajustées sur le contour, loin des coins arrondis) : NO (rue nord-ouest), O (boulevard), SE, NE
Pc = np.array(ILOT.exterior.coords)
def droite(a, b, marge=6.0):
    """droite ajustée (moindres carrés) sur les points du contour entre a et b (hors marge des coins)"""
    a, b = np.asarray(a, float), np.asarray(b, float); e = unit(b - a); L = np.linalg.norm(b - a)
    pts = np.array([ILOT.exterior.interpolate(t).coords[0] for t in np.linspace(0, ILOT.exterior.length, 3000)])
    t = (pts - a) @ e; h = np.abs(cross_v(pts - a, e))
    m = (t > marge) & (t < L - marge) & (h < 4.0); P = pts[m]
    c = P.mean(0); _, _, vt = np.linalg.svd(P - c); e2 = vt[0] if np.dot(vt[0], e) > 0 else -vt[0]
    return c, e2
cross_v = lambda P, e: P[:, 0] * e[1] - P[:, 1] * e[0]
def inter(l1, l2):
    (p, e), (q, f) = l1, l2; t = cross(q - p, f) / cross(e, f); return p + e * t
COINS0 = dict(N=(-494.1, 224.8), NO=(-546.0, 271.5), S=(-530.9, 376.9), E=(-439.1, 315.6))   # (repérés sur le contour)
L_NO = droite(COINS0['N'], COINS0['NO']); L_O = droite(COINS0['NO'], COINS0['S']); L_SE = droite(COINS0['S'], COINS0['E']); L_NE = droite(COINS0['E'], COINS0['N'])
RECUL = 0.3                                                                       # (façade 0,3 m en retrait du trottoir)
def recule(l):
    p, e = l; ni = np.array([e[1], -e[0]])                                          # (intérieur = à droite du sens de parcours, repère carte)
    if not ILOT.contains(Point(*(p + ni * 2))): ni = -ni
    return p + ni * RECUL, e
# parcours N -> NO -> S -> E -> N (îlot à droite, x des modèles dans le sens du parcours)
COTES = [('NO', recule(L_NO)), ('O', recule(L_O)), ('SE', recule(L_SE)), ('NE', recule(L_NE))]
COINS = []                                                                        # coin i = fin du côté i, début du côté i+1
for i in range(4):
    (n1, l1), (n2, l2) = COTES[i], COTES[(i + 1) % 4]
    C = inter(l1, l2); e1, e2 = l1[1], l2[1]
    th = 180 - np.degrees(np.arccos(np.clip(np.dot(e1, e2), -1, 1)))
    COINS.append(dict(nom='%s/%s' % (n1, n2), C=C, e1=e1, e2=e2, angle=th)); print('coin %s : %s, %.0f°' % (COINS[-1]['nom'], C.round(1), th))
PI = json.load(open(OUT / 'alr_pieces.json')); KX, KV = PI['K_tour']
TOUR, BLANC, BEIGE = 'assets/bourgogne3/alr_tour.glb', 'assets/bourgogne3/alr_aile_blanche.glb', 'assets/bourgogne3/alr_aile_beige.glb'
COURTE = 'assets/bourgogne3/alr_aile_blanche_courte.glb'
LW = 31.0
FAC_T = [(0, 0), (1.77, 0), (5.40, -0.81), (KX, -KV)]                                 # pan, arc, façade de la tour (z glTF = -v)
for c in COINS:
    d = c['e1']; n = np.array([-d[1], d[0]])
    # K = O + KX d - KV n (n = extérieur) doit être sur la rue sortante : (KX - t) cross(d, e2) - KV cross(n, e2) = 0
    t = KX - KV * cross(n, c['e2']) / cross(d, c['e2'])
    O = c['C'] - d * t; c['O'] = O; c['K'] = O + d * KX - n * KV
    pose(TOUR, O, d, 1.0, 'tour_%s' % c['nom'], facade=FAC_T, angle=(3.6, -0.3))
TOUR_PTS = triangles(J / TOUR).reshape(-1, 3); TOUR_PTS = TOUR_PTS[TOUR_PTS[:, 1] < 6.0][:, [0, 2]][::5]
for c in COINS:                                                                   # (coin aigu : le côté droit de la tour longe la rue
    Mt = matrice(c['O'], c['e1']); P = monde(Mt, TOUR_PTS) - c['K']                 #  sortante -> l'aile commence au bout de la tour)
    e2 = c['e2']; n2 = np.array([-e2[1], e2[0]]); h = -(P @ n2); u = P @ e2
    c['debut'] = float(max(0.0, u[(h > -0.5) & (h < 2.0)].max()))
    if c['debut'] > 0.5: print('  coin %s : la tour longe la rue sortante sur %.1f m' % (c['nom'], c['debut']))
for i in range(4):                                                               # côté i : de K (coin i-1) à O (coin i)
    nm, (p, e) = COTES[i]; ca, cb = COINS[i - 1], COINS[i]
    K, O = ca['K'] + e * ca['debut'], cb['O']; L = float(np.dot(O - K, e))
    # combinaison d'ailes entières (31 m) et d'une demi-aile blanche (15,5 m) la plus proche de l'échelle 1 (x 0,88..1,12)
    best = None
    for nf in range(0, 5):
        for nc in (0, 1):
            if nf + nc == 0: continue
            s_ = L / ((nf + nc / 2) * LW); cle = (abs(s_ - 1) if 0.88 <= s_ <= 1.12 else 9 + abs(s_ - 1), nc)
            if best is None or cle < best[0]: best = (cle, nf, nc, s_)
    _, nf, nc, s = best; s = float(np.clip(s, 0.85, 1.12))
    nb = (nf + 1) // 2 if nf > 1 else (1 if nf == 1 and nc == 1 else (1 if i % 2 == 0 else 0))
    seq = [(BEIGE, LW)] * nb + ([(COURTE, LW / 2)] if nc else []) + [(BLANC, LW)] * (nf - nb)
    jeu = L - sum(w for _, w in seq) * s; t = 0.0
    for j, (u, w) in enumerate(seq):
        if j == nb and jeu > 0: t += jeu                                          # (passage éventuel entre beige et blanc)
        pose(u, K + e * t, e, s, 'aile_%s_%d' % (nm, j)); t += w * s
    print('côté %s : %.1f m entre les tours, %s x %.3f %s' % (nm, L, '+'.join(u.split('_')[-1][:-4] for u, _ in seq), s, '' if abs(jeu) < 0.3 else ('(passage de %.1f m)' % jeu if jeu > 0 else '(recouvrement %.1f m)' % -jeu)))
N_ILOT = len(corps)
VIDER = [ILOT.buffer(0.5)]

# ================================================================================================ #2 #3 : abtal rouge
RB = json.load(open(J / 'assets/bourgogne_retouches/reperes.json'))
ab = [r for r in RB['reperes'] if r['url'] in ('assets/bourgonne/abtal.glb', 'assets/bourgogne3/abtal_rouge.glb')]
if not ab:                                                                        # (déjà retiré : relire la sauvegarde)
    ab = [r for r in json.load(open(J / 'assets/bourgogne_retouches/reperes.json.avant_bourgogne3'))['reperes'] if r['url'] == 'assets/bourgonne/abtal.glb']
rab = dict(ab[0]); rab['url'] = 'assets/bourgogne3/abtal_rouge.glb'; rab['zone'] = ZONE; reperes.append(rab)
Mab = np.array(rab['matrice']).reshape(4, 4); qa = ext('assets/bourgonne/abtal.glb')
noms.append('abtal_rouge'); emp = MultiPoint(monde(rab['matrice'], [(x, z) for x in qa[:, 0] for z in qa[:, 2]])).convex_hull
emprises.append(emp); corps.append(emp); hauts.append(float(qa[1, 1])); facades.append(monde(rab['matrice'], [(qa[0, 0], 0), (qa[1, 0], 0)]).round(3).tolist())
ROUGE = [monde(rab['matrice'], [(12.89, 0), (12.89, -10.6)]).round(3).tolist(), monde(rab['matrice'], [(0, 0), (0, -10.6)]).round(3).tolist()]

# ================================================================================================ #4 : impasse retirée
L4 = LineString(A[4]['points'])
bord = LineString([(-800, 529.0), (-705.0, 480.5), (-680.0, 468.0)])           # bord sud de la grande rue (ne pas toucher)
nord = Polygon([(-800, 529.0), (-705.0, 480.5), (-680.0, 468.0), (-680, 400), (-800, 400)])
L4v = LineString([q for q in A[4]['points'] if q[1] < 505])                    # (partie nord-sud : trottoir ouest plus large)
JONCTION = box(-699.5, 474.8, -688.5, 480.0)                                     # (raccords de chaussée de l'impasse sous la grande rue)
VR = shapely.union_all([L4.buffer(8.5), L4v.buffer(10.5)]).difference(nord.buffer(0.6)).union(JONCTION)

# ================================================================================================ #5 : école + mur blanc
M19 = json.load(open(J / 'assets/bourgogne2/mur_19.json')); ch = [np.array(p) for p in M19['chemin']]
nb_ = np.array(M19['normale'])                                                    # (vers le boulevard, à l'est)
# ligne des retours (côté ouest du mur) : ch[0] (nord-ouest) -> ch[3] (sud-ouest) ; l'école a sa façade est dessus
u5 = unit(ch[0] - ch[3]); w5 = -nb_                                                # u : vers le nord ; w : vers l'ouest
PROF5 = 16.5; Y0S, Y1S = 13.0, np.linalg.norm(ch[0] - ch[3]) - 0.4                 # (l'école de y0 à y1 le long de la ligne)
E0 = ch[3] + u5 * Y0S; E1 = ch[3] + u5 * Y1S
ECOLE = [E0, E1, E1 + w5 * PROF5, E0 + w5 * PROF5]
chemin5 = [E1, ch[1], ch[2], ch[3], E0]                                           # (NE de l'école -> NE -> SE -> SO -> SE de l'école)
y5 = sol((ch[1] + ch[2]) / 2 + nb_ * 2)
palm = [ch[2] + (ch[1] - ch[2]) * f_ - nb_ * 4.5 for f_ in (0.2, 0.62, 0.84)]
json.dump(dict(chemin=[p.round(3).tolist() for p in chemin5], sol=round(y5, 3), portail=[round(float(v), 3) for v in M19['portail']],
               normale=M19['normale'], ecole=[p.round(3).tolist() for p in ECOLE], u=u5.round(5).tolist(), w=w5.round(5).tolist(),
               haut_mur=3.0), open(OUT / 'ecole_5.json', 'w'), indent=1)
ID = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
for u, h in (('assets/bourgogne3/mur_5.glb', 3.6), ('assets/bourgogne3/ecole_5.glb', 9.0)):
    P_ = np.array(chemin5 if 'mur' in u else ECOLE)
    reperes.append(dict(url=u, matrice=ID, zone=ZONE, fabrique=True, bornes=[[float(P_[:, 0].min()), y5, float(P_[:, 1].min())], [float(P_[:, 0].max()), y5 + h, float(P_[:, 1].max())]]))
noms.append('ecole_5'); g5 = Polygon(ECOLE); emprises.append(g5); corps.append(g5); hauts.append(8.2); facades.append([E0.round(3).tolist(), E1.round(3).tolist()])
MUR5 = LineString(chemin5).buffer(0.6)
qp = ext('assets/godot/palm_tree_tall.glb')
for k_, p in enumerate(palm):
    a_ = 0.7 + 1.3 * k_; c_, s_ = np.cos(a_), np.sin(a_)
    reperes.append(dict(url='assets/godot/palm_tree_tall.glb', matrice=[c_, 0, s_, 0, 0, 1.0, 0, 0, -s_, 0, c_, 0, float(p[0]), y5, float(p[1]), 1], zone=ZONE,
                        bornes=[[float(p[0] - 3), y5, float(p[1] - 3)], [float(p[0] + 3), y5 + 12.4, float(p[1] + 3)]]))
# immeuble vitré bleu (bloc zerktouni_buildings_0, nœud zb_-3_2_glass) : enveloppes de ses composantes
def composantes(f, garder):
    out = []
    for n_, T in triangles(f, par_noeud=True):
        if not garder(n_): continue
        P = T.reshape(-1, 3); q = np.round(P / 0.02).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True); I = inv.ravel().reshape(-1, 3)
        nv = I.max() + 1; g = coo_matrix((np.ones(2 * len(I)), (np.r_[I[:, 0], I[:, 1]], np.r_[I[:, 1], I[:, 2]])), shape=(nv, nv))
        lab = connected_components(g, directed=False)[1][I[:, 0]]
        for l in np.unique(lab):
            Q = T[lab == l].reshape(-1, 3)
            if np.ptp(Q[:, 0]) > 0.05: out.append((n_, MultiPoint(Q[:, [0, 2]]).convex_hull, float(Q[:, 1].max())))
    return out
ZB = J / 'assets/zerktouni_buildings_parts/zerktouni_buildings_0.glb.avant_zone24'
CZ = composantes(ZB, lambda n_: n_ in ('zb_-3_2_glass', 'zb_-2_1_deco', 'zb_-2_1_white'))
VERRE = shapely.union_all([h for n_, h, _ in CZ if n_ == 'zb_-3_2_glass' and h.intersects(box(-570, 545, -540, 600))])
VIDER += [VERRE.buffer(0.6), g5.buffer(0.5)]

# ================================================================================================ #6 : palissade de chantier
A26 = {a['num']: a for a in json.load(open(J / 'comparaisons/annotations_carte_20261126.json'))}
p6 = [np.array(q, float) for q in A26[1]['points']]; o6 = [p6[0]]                 # (même tracé que la clôture métal #1 d'hier)
for q in p6[1:]:
    if np.linalg.norm(q - o6[-1]) > 0.3: o6.append(q)
while len(o6) > 3 and np.linalg.norm(o6[-1] - o6[0]) < 1.5: o6.pop()
chg = True
while chg and len(o6) > 3:
    chg = False
    for i in range(len(o6)):
        a_, b_, c_ = o6[i - 1], o6[i], o6[(i + 1) % len(o6)]; t_ = c_ - a_
        if abs(cross(unit(t_), b_ - a_)) < 0.8: o6.pop(i); chg = True; break
y6 = sol(np.mean(o6, 0))
json.dump(dict(chemin=[p.round(3).tolist() for p in o6], sol=round(y6, 3), haut=3.0), open(OUT / 'palissade_6.json', 'w'), indent=1)
P6 = np.array(o6)
reperes.append(dict(url='assets/bourgogne3/palissade_6.glb', matrice=ID, zone=ZONE, fabrique=True,
                    bornes=[[float(P6[:, 0].min()), y6, float(P6[:, 1].min())], [float(P6[:, 0].max()), y6 + 3.4, float(P6[:, 1].max())]]))
PAL6 = LineString(list(map(tuple, o6)) + [tuple(o6[0])]).buffer(0.5)

# ================================================================================================ #7 #8 : rangée de Codex
R123, R12, R1 = 'assets/bourgogne3/codex_rangee.glb', 'assets/bourgogne3/codex_rangee_12.glb', 'assets/bourgogne3/codex_rangee_1.glb'
p7, p8 = np.array(A[7]['points']), np.array(A[8]['points'])
NE_ = inter((p8[1], unit(p8[1] - p7[3])), (p8[2], unit(p8[3] - p8[2])))          # coin rue nord / rue est
nord_l = (NE_, unit(p7[2] - NE_))                                                 # rue nord : du coin NE vers le point nord-ouest de #7
ouest_l = (p7[1], unit(p7[0] - p7[1]))                                            # rue ouest (#7, vers le sud)
NO_ = inter(nord_l, ouest_l); print('#7/#8 : coin NO %s, coin NE %s' % (NO_.round(1), NE_.round(1)))
# rangée ouest : façade vers l'ouest, x vers le sud ; immeuble 1 (x = 0) au coin NO, son côté gauche sur la rue nord
dO = unit(p7[0] - NO_); LO = float(np.dot(p7[0] - NO_, dO)); sO = float(np.clip(LO / 28.47, 0.88, 1.12))
pose(R12, NO_, dO, sO, 'codex_ouest_12', angle=(0, 0))
# rangée nord : façade vers le nord, x vers l'ouest ; immeuble 1 (x = 0) au coin NE, s'arrête au dos de l'immeuble 1 ouest
dN = unit(NO_ - NE_); fin = NO_ + (-np.array([dO[1], -dO[0]])) * 0 + unit(np.array([-dO[1], dO[0]]) * -1) * 0
dos = NO_ - np.array([-dO[1], dO[0]]) * 11.95                                     # (n de la rangée ouest = (-dO.y, dO.x) : dos = -n x 11,95)
LN = float(np.dot(dos - NE_, dN)); sN = float(np.clip(LN / 42.22, 0.88, 1.12))
pose(R123, NE_, dN, sN, 'codex_nord_123', angle=(0, 0))
# rue est : immeuble 1 seul, façade vers l'est, x vers le nord ; il commence (bout gauche) au sud et finit au dos de la rangée nord
dE = unit(p8[2] - p8[3]); nN = np.array([-dN[1], dN[0]])
dosN = NE_ - nN * 11.95                                                           # (dos de l'immeuble 1 nord, sur la rue est)
fE = inter((dosN, dN), (p8[3], dE)); LE = float(np.dot(fE - p8[3], dE)); sE = float(np.clip(LE / 11.46, 0.88, 1.12))
pose(R1, fE - dE * 11.46 * sE, dE, sE, 'codex_est_1')
print('#7/#8 : ouest %.1f m (x %.3f), nord %.1f m (x %.3f), est %.1f m (x %.3f)' % (LO, sO, LN, sN, LE, sE))
VIDER += [shapely.union_all([h for n_, h, _ in CZ if n_ in ('zb_-2_1_deco', 'zb_-2_1_white') and h.intersection(LineString(list(p7) + list(p8)).buffer(12)).area > 0.4 * h.area]).buffer(0.5)]

# ================================================================================================ sorties
json.dump(dict(reperes=reperes), open(OUT / 'reperes.json', 'w'), indent=1)
bati = shapely.union_all(emprises)
json.dump(mapping(shapely.union_all([bati, MUR5, PAL6]).buffer(0.5)), open(OUT / 'emprises.json', 'w'))
couper = [dict(poly=[list(map(float, p_)) for p_ in g_.buffer(-0.3).exterior.coords], haut=round(float(h_), 2)) for g_, h_ in zip(corps, hauts) if g_.area > 20]
json.dump(dict(vider=mapping(shapely.union_all([v.buffer(0) for v in VIDER] + [bati.buffer(0.5)])), couper=couper,
               vider_routes=mapping(VR)), open(CMP / 'bourgogne3.json', 'w'))
json.dump(dict(noms=noms, corps=[list(e.exterior.coords) for e in corps], angles=[[float(x), float(y), c] for x, y, c in angles], facades=facades,
               murs=[[list(map(float, p)) for p in chemin5], [list(map(float, p)) for p in o6 + [o6[0]]]], rouge=ROUGE,
               ilot=list(ILOT.exterior.coords), routes=list(VR.exterior.coords) if VR.geom_type == 'Polygon' else [list(g.exterior.coords) for g in VR.geoms][0],
               palmiers=[p.tolist() for p in palm]), open(CMP / 'emprises_posees.json', 'w'))
print('REPÈRES', len(reperes))
for i in range(len(corps)):                                                       # chevauchements entre bâtiments posés
    for j in range(i + 1, len(corps)):
        ar = corps[i].buffer(-0.3).intersection(corps[j].buffer(-0.3)).area
        if ar > 1.0: print('  recouvrement %s / %s : %.1f m2' % (noms[i], noms[j], ar))
for i in range(N_ILOT):                                                           # débord hors de l'îlot (sur le trottoir / la rue)
    ar = corps[i].difference(ILOT.buffer(0.2)).area
    if ar > 1.0: print('  DÉBORD %s : %.1f m2 hors de l\'îlot' % (noms[i], ar))
