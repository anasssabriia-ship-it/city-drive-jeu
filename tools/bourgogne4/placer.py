"""Bourgogne 4 (2026-11-27) : tracés 1..10 de l'utilisateur (comparaisons/annotations_carte_20261127b.json, image
comparaisons/bourgogne4_20261127/annotations.jpg). Même méthode que tools/bourgogne3/placer.py (ALGORITHME_V2 étape 7) :
  - îlots réels = bord des trottoirs des tuiles (tools/bourgogne4/ilots.py -> ilots.json), côtés droits ajustés
    (tools/bourgogne4/geom.py), façades à 0,3 m du trottoir + saillie du modèle, rien sur le trottoir / la chaussée ;
  - chaque tracé possède des morceaux de côtés d'îlots (règle : 6 m à l'intérieur de l'îlot, le point est à moins de 9 m du
    tracé fermé ; tracés ouverts 1, 2, 10 : à moins de 13 m de la ligne, extrémités + 4 m) ; ce qui est déjà posé par
    bourgogne / bourgogne2 / bourgogne3 (leurs emprises.json) n'est jamais recouvert ;
  - COINS de rue (virage > 30° entre deux morceaux posés) : un modèle d'angle d'abord ('d' : son flanc droit est une vraie
    façade, posé au bout du côté qui arrive ; 'g' : flanc / angle gauche, posé au début du côté qui part), reculé par pas
    de 0,25 m jusqu'à ce que son emprise soit dans l'îlot (coins aigus) ; le côté suivant commence derrière son flanc ;
  - RANGÉES : entre les coins, modèles du tracé côte à côte sans trou, une échelle en largeur par rangée x 0,85..1,15,
    jamais deux identiques côte à côte, usage équilibré ; profondeur x 1 ;
  - couleurs : chaque nouvelle copie d'un modèle prend la variante suivante (tools/bourgogne4/couleurs.py ->
    assets/bourgogne4/<cle>_c<k>.glb, k = 1..3 ; k = 0 = original), tracés 1 et 2 : jamais l'original deux fois.
Tracés : 1, 2 : creme_balcons (B18) + quatre_couleurs (B28) ; 3 : beige_climatiseurs (B08) ; 4 : zzaim_chawarma (B34) au
coin sud-ouest de l'îlot de 3 ; 6 : zzaim_chawarma aux deux coins sud de l'îlot (reste : mélange de 5) ; 5, 7, 9 : mélange
pluriel (B27), saham (B31), creme_angle (B17), blanc_antenne (B09), rangée Z13 sans chantier (rangee_sans_chantier), petite
maison de Bourgogne 2 #22 (villa_opera = maison_opera ramenée aux modules) ; 10 : blanc_vitre (B13) en L, copies droite /
miroir alternées ; 8 : non traité (pas dans la demande).
Sorties : assets/bourgogne4/reperes.json, emprises.json ; comparaisons/bourgogne4_20261127/bourgogne4.json (vider, couper),
emprises_posees.json (tools/bourgogne4/vue_placement.py), placement.txt (compte rendu).
    python tools/bourgogne4/placer.py"""
import json, sys, random
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, MultiPoint, mapping, shape, box
from scipy.spatial import cKDTree
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); sys.path.insert(0, str(J / 'tools/bourgogne4'))
from glb_monde import triangles
from geom import charger_ilots, cotes, inter, unit, cross
A = {a['num']: a for a in json.load(open(J / 'comparaisons/annotations_carte_20261127b.json'))}
ZONE = 'bourgogne4'; OUT = J / 'assets/bourgogne4'; CMP = J / 'comparaisons/bourgogne4_20261127'
RECUL = 0.3
LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a); print(s); LOG.append(s)
SOLP = np.load(CMP / 'sol_points.npy').astype(float); ks = cKDTree(SOLP[:, [0, 2]])
sol = lambda p: float(np.median(SOLP[ks.query(np.asarray(p, float), 8)[1], 1]))
ILOTS = charger_ilots()
# déjà posé par les autres zones de Bourgogne : jamais recouvert
OCC = shapely.union_all([shape(json.load(open(J / f))) for f in ('assets/bourgogne_retouches/emprises.json', 'assets/bourgogne2/emprises.json',
                                                                 'assets/bourgogne3/emprises.json')]).buffer(0.3)
# ------------------------------------------------------------------------------------------------------------ modèles
SRC = dict(creme_balcons='assets/bourgonne/creme_balcons.glb', quatre_couleurs='assets/bourgonne/quatre_couleurs.glb',
           beige_climatiseurs='assets/bourgonne/beige_climatiseurs.glb', zzaim_chawarma='assets/bourgonne/zzaim_chawarma.glb',
           pluriel='assets/bourgonne/pluriel.glb', saham='assets/bourgonne/saham.glb', creme_angle='assets/bourgonne/creme_angle.glb',
           blanc_antenne='assets/bourgonne/blanc_antenne.glb', rangee_sans_chantier='assets/zerktouni/rangee_sans_chantier.glb',
           villa_opera='assets/bourgogne4/villa_opera.glb', blanc_vitre='assets/bourgonne/blanc_vitre.glb',
           blanc_vitre_miroir='assets/bourgogne4/blanc_vitre_miroir.glb', beige_court='assets/bourgogne4/beige_court.glb')
NVAR = dict(creme_balcons=4, quatre_couleurs=4, beige_climatiseurs=4, zzaim_chawarma=4, pluriel=4, saham=4, creme_angle=4,
            blanc_antenne=4, rangee_sans_chantier=4, villa_opera=3, blanc_vitre=1, blanc_vitre_miroir=1, beige_court=4)
INFO = {}
for c, u in SRC.items():
    T = triangles(J / u); P = T.reshape(-1, 3); q = np.percentile(P, [0.2, 99.8], axis=0)
    X = P[P[:, 1] < 6.0][:, [0, 2]][::5]
    INFO[c] = dict(q=q, W=float(q[1, 0] - q[0, 0]), x0=float(q[0, 0]), sail=float(max(0.0, q[1, 2])), D=float(-q[0, 2]), H=float(q[1, 1]), bas=X)
compte = {c: 0 for c in SRC}
def variante(c, interdit=()):
    """url de la prochaine variante de couleur du modèle c (k = 0 : original)"""
    n = NVAR[c]
    for _ in range(n):
        k = compte[c] % n; compte[c] += 1
        if k not in interdit: break
    return SRC[c] if k == 0 else 'assets/bourgogne4/%s_c%d.glb' % (c, k)

reperes, corps, noms, hauts, facades, angles, traces_de = [], [], [], [], [], [], []
def matrice(O, d, s=1.0, y=0.0):
    d = unit(d); n = np.array([-d[1], d[0]])
    return [s * d[0], 0, s * d[1], 0, 0, 1, 0, 0, n[0], 0, n[1], 0, float(O[0]), y, float(O[1]), 1]
def monde(M, pts):
    Mm = np.array(M).reshape(4, 4); P = np.array([[p[0], 0, p[1]] for p in pts], float)
    return (P @ Mm[:3, :3] + Mm[3, :3])[:, [0, 2]]
def emprise(c, Pg, e, s):
    """emprise au sol du modèle c dont le bord gauche (x = x0) est en Pg sur la ligne de façade (direction e)"""
    I = INFO[c]; n = np.array([-e[1], e[0]]); O = Pg - e * I['x0'] * s - n * I['sail']
    return O, MultiPoint(monde(matrice(O, e, s), I['bas'])).convex_hull
def pose(c, Pg, e, s, trace, nom=None, angle=None, interdit=()):
    I = INFO[c]; e = unit(e); n = np.array([-e[1], e[0]]); O, emp = emprise(c, Pg, e, s)
    y = sol(Pg + e * I['W'] * s / 2 + n * 2.0)
    url = variante(c, interdit); M = matrice(O, e, s, y); Mm = np.array(M).reshape(4, 4); q = I['q']
    cs = np.array([[x, h, z] for x in q[:, 0] for h in q[:, 1] for z in q[:, 2]]) @ Mm[:3, :3] + Mm[3, :3]
    reperes.append(dict(url=url, matrice=[round(float(v), 5) for v in M], bornes=[cs.min(0).round(3).tolist(), cs.max(0).round(3).tolist()], zone=ZONE))
    corps.append(emp); noms.append(nom or '%s_%d' % (c, compte[c])); hauts.append(I['H']); traces_de.append(trace)
    facades.append(monde(M, [(q[0, 0], 0), (q[1, 0], 0)]).round(3).tolist())
    if angle: a_ = monde(M, [(q[0, 0] if angle == 'g' else q[1, 0], 0)])[0]; angles.append((float(a_[0]), float(a_[1]), c))
    return emp, url

# ------------------------------------------------------------------------------------------------------------ tracés
MIX = ['pluriel', 'saham', 'creme_angle', 'blanc_antenne', 'rangee_sans_chantier', 'villa_opera']
CFG = {
    4: dict(rangee=['beige_climatiseurs', 'beige_court'], coin_d=[], coin_g=['zzaim_chawarma']),
    3: dict(rangee=['beige_climatiseurs', 'beige_court'], coin_d=['beige_climatiseurs'], coin_g=['beige_climatiseurs']),
    6: dict(rangee=MIX, coin_d=['creme_angle'], coin_g=['blanc_antenne', 'pluriel']),
    10: dict(rangee=['blanc_vitre', 'blanc_vitre_miroir'], coin_d=['blanc_vitre'], coin_g=[]),
    2: dict(rangee=['creme_balcons', 'quatre_couleurs'], coin_d=['creme_balcons'], coin_g=[]),
    1: dict(rangee=['creme_balcons', 'quatre_couleurs'], coin_d=['creme_balcons'], coin_g=[]),
    9: dict(rangee=MIX, coin_d=['creme_angle'], coin_g=['blanc_antenne', 'pluriel']),
    5: dict(rangee=MIX, coin_d=['creme_angle'], coin_g=['blanc_antenne', 'pluriel']),
    7: dict(rangee=MIX, coin_d=['creme_angle'], coin_g=['blanc_antenne', 'pluriel']),
}
PRIO = [4, 6, 10, 2, 1, 3, 9, 5, 7]
FERMES = (3, 5, 6, 7, 9)
POLY = {k: Polygon(A[k]['points']).buffer(0) for k in FERMES}
def ligne_ouverte(k, ext=4.0):
    P = [np.array(p, float) for p in A[k]['points']]; Q = [P[0]]
    for p in P[1:]:
        if np.linalg.norm(p - Q[-1]) > 0.5: Q.append(p)
    Q[0] = Q[0] + unit(Q[0] - Q[1]) * ext; Q[-1] = Q[-1] + unit(Q[-1] - Q[-2]) * ext
    return LineString(Q)
LIG = {k: ligne_ouverte(k) for k in (1, 2, 10)}
LIG[4] = ligne_ouverte(4, 2.0)
# îlots de chaque tracé (un îlot fermé n'appartient qu'à un tracé fermé, sauf 6 (dans 5) et 9/2 qui se partagent i29)
def ilot_de_ligne(L):
    return max(range(len(ILOTS)), key=lambda i: ILOTS[i].buffer(14).intersection(L).length)
IL = {k: [ilot_de_ligne(LIG[k])] for k in (1, 2, 10, 4)}
for k in FERMES:
    IL[k] = [i for i, g in enumerate(ILOTS) if g.intersection(POLY[k].buffer(8)).area > max(250.0, 0.12 * g.area)]
for k in (5, 7, 9):                                                     # (îlot partagé entre deux grands tracés : au plus couvrant)
    for i in list(IL[k]):
        a_ = ILOTS[i].intersection(POLY[k].buffer(8)).area
        if any(i in IL[j] and ILOTS[i].intersection(POLY[j].buffer(8)).area > a_ for j in (5, 7, 9) if j != k): IL[k].remove(i)
for k in PRIO: log('tracé %d : îlots %s' % (k, IL[k]))
def possede(k, P, n):
    """le point P de la ligne de façade (normale extérieure n) appartient-il au tracé k ?"""
    if k in FERMES:
        return POLY[k].distance(Point(*(P - n * 6.0))) < 9.0
    return LIG[k].distance(Point(*P)) < 13.0 and LIG[k].distance(Point(*(P - n * 6.0))) < 13.0

# ------------------------------------------------------------------------------------------------------------ côtés
COINS_FORCES = {}     # (îlot, côté, 'debut'|'fin') -> modèle
def cote_pres(i, p):
    S = SIDES[i]; p = np.asarray(p, float)
    return int(np.argmin([LineString([s['F'] + s['e'] * s['ta'], s['F'] + s['e'] * s['tb']]).distance(Point(*p)) for s in S]))
SIDES = {}
tous = sorted({i for k in PRIO for i in IL[k]})
for i in tous:
    S = cotes(ILOTS[i])
    for s in S: s['F'] = s['p'] - s['n'] * RECUL
    m = len(S)
    for j in range(m):                                                    # bornes des côtés = coins avec les voisins
        a, b = S[j - 1], S[j]
        if abs(cross(a['e'], b['e'])) < 0.06: a['tb'] = float(a['L']); b['ta'] = 0.0          # (décrochement parallèle : deux bouts libres)
        else:
            C = inter(a['F'], a['e'], b['F'], b['e'])
            a['tb'] = float(np.dot(C - a['F'], a['e'])); b['ta'] = float(np.dot(C - b['F'], b['e']))
        tour = np.degrees(np.arctan2(cross(a['e'], b['e']), np.dot(a['e'], b['e'])))
        b['tour_debut'] = tour; a['tour_fin'] = tour                         # (tour < 0 : coin convexe)
    SIDES[i] = S
# morceaux possédés (pas de 0,5 m), en retirant ce qui est déjà occupé
MORCEAUX = {}         # (îlot, côté) -> [[a, b, tracé], ...]
for i in tous:
    for j, s in enumerate(SIDES[i]):
        ts = np.arange(s['ta'], s['tb'] + 1e-6, 0.5); own = []
        for t in ts:
            P = s['F'] + s['e'] * t; o = None
            if not OCC.contains(Point(*(P - s['n'] * 3.0))):
                for k in PRIO:
                    if i in IL[k] and possede(k, P, s['n']): o = k; break
            own.append(o)
        runs = []
        for t, o in zip(ts, own):
            if runs and runs[-1][2] == o: runs[-1][1] = t
            else: runs.append([t, t, o])
        runs = [r for r in runs if r[2] is not None and r[1] - r[0] >= 8.0]
        if runs and runs[0][0] - s['ta'] < 6.0: runs[0][0] = s['ta']                # (bouts de côté près des coins : rattachés)
        if runs and s['tb'] - runs[-1][1] < 6.0: runs[-1][1] = s['tb']
        for r0, r1 in zip(runs[:-1], runs[1:]):                                    # (deux tracés qui se touchent : sans jour)
            if r1[0] - r0[1] < 3.0: m_ = (r0[1] + r1[0]) / 2; r0[1] = m_; r1[0] = m_
        if runs: MORCEAUX[(i, j)] = runs
# tracé 4 : zzaim au coin sud-ouest de l'îlot de 3 (début du côté sud, arc sur l'arrondi du coin)
i37 = IL[4][0]; j4 = cote_pres(i37, (-508.0, 432.0)); s4 = SIDES[i37][j4]
COINS_FORCES[(i37, j4)] = ('zzaim_chawarma', 'g', 4)
if (i37, j4) in MORCEAUX: MORCEAUX[(i37, j4)][0][0] = s4['ta']
else: MORCEAUX[(i37, j4)] = [[s4['ta'], s4['tb'], 3]]
# tracé 3 : beige_climatiseurs = immeuble d'ANGLE (son angle gauche : aile gauche + balcons arrondis + côté gauche à fenêtres ;
# flanc droit aussi en façade) : coin sud-est = angle gauche au début de la rue est, coin nord-est (aigu, 78°) = flanc droit au
# bout de la rue est -> rue est = exactement 2 immeubles (69,5 m)
jE = cote_pres(i37, (-445.0, 385.0)); nS = len(SIDES[i37])
COINS_FORCES[(i37, jE)] = ('beige_climatiseurs', 'g', 3); COINS_FORCES[(i37, (jE + 1) % nS)] = ('beige_climatiseurs', 'd', 3)
MORCEAUX.pop((i37, cote_pres(i37, (-528.0, 410.0))), None)                       # (côté ouest de l'îlot de 3 : placette, rien de posé)
# tracé 6 : zzaim aux coins sud-ouest (façade sur la rue sud) et sud-est (façade sur la rue est), arcs sur les coins
i41 = IL[6][0]
for p_ in ((-320.0, 393.0),):
    j6 = cote_pres(i41, p_); COINS_FORCES[(i41, j6)] = ('zzaim_chawarma', 'g', 6)

# ------------------------------------------------------------------------------------------------------------ coins
def glisser(c, P, e, s, sens, ilot, tmax=20.0, tol=2.0):
    """recule le modèle (bord gauche en P) le long de e (sens -1 / +1) : position où son emprise sort le moins de l'îlot
    (coût = surface dehors + 0,15 x recul) ; None si elle déborde encore de plus de tol m² (coin arrondi du trottoir)"""
    G = ILOTS[ilot].buffer(0.05); best = None
    for k in range(int(tmax / 0.25) + 1):
        Pk = P + e * sens * 0.25 * k; dehors = emprise(c, Pk, e, s)[1].difference(G).area
        cout = dehors + 0.15 * 0.25 * k
        if best is None or cout < best[0]: best = (cout, Pk, 0.25 * k, dehors)
    if best[3] > tol: return None, None
    return best[1], best[2]
def profondeur_dispo(i, s, a, b):
    """profondeur libre derrière le morceau [a, b] du côté s : moitié de la largeur de l'îlot (le côté d'en face est bâti)"""
    G = ILOTS[i]; w = []
    for f in np.linspace(0.12, 0.88, max(3, int((b - a) / 4))):
        M = s['F'] + s['e'] * (a + (b - a) * f)
        r = LineString([M - s['n'] * 0.5, M - s['n'] * 120]).intersection(G)
        r = [g for g in getattr(r, 'geoms', [r]) if g.length > 0]
        w.append(r[0].length if r else 120.0)
    LARG[0] = float(np.percentile(w, 20))
    return float(np.percentile(w, 20)) / 2 + 1.5
LARG = [999.0]
def occupe_sur(emp, s, C):
    """étendue (depuis C, le long de s['e']) occupée par l'emprise emp près de la ligne de façade du côté s"""
    P = np.array(emp.exterior.coords); h = -((P - s['F']) @ s['n']); u = (P - C) @ s['e']
    m = h < 16.0
    return float(u[m].min()) if m.any() else 0.0, float(u[m].max()) if m.any() else 0.0
RNG = random.Random(20261127)
usage = {c: 0 for c in SRC}
FIN, DEBUT = {}, {}; SANS_FIN = set()     # (îlot, côté) -> t de fin / début imposé par un coin
DERNIER = {}            # (îlot, côté, 'debut'|'fin') -> modèle posé contre cette extrémité
for i in tous:
    S = SIDES[i]; m = len(S)
    for j in range(m):
        a, b = S[j - 1], S[j]; ja = (j - 1) % m
        Ma, Mb = MORCEAUX.get((i, ja)), MORCEAUX.get((i, j))
        force = COINS_FORCES.get((i, j))
        ok_a = Ma and abs(Ma[-1][1] - a['tb']) < 1.5; ok_b = Mb and abs(Mb[0][0] - b['ta']) < 1.5
        if not ok_b and not (force and force[1] == 'd' and ok_a): continue
        if not force and (not ok_a or b['tour_debut'] > -30): continue        # (pas un coin de rue posé : bout de rangée / courbe)
        C = b['F'] + b['e'] * b['ta']; Ta = Ma[-1][2] if ok_a else None; Tb = Mb[0][2]
        cand = []                                                               # (modèle, côté, tracé)
        if force: cand = [force]
        else:
            pa = profondeur_dispo(i, a, a['tb'] - 20, a['tb']) if ok_a else 99; pb = profondeur_dispo(i, b, b['ta'], b['ta'] + 20)
            if Ta is not None: cand += [(c, 'd', Ta) for c in CFG[Ta]['coin_d']]
            cand += [(c, 'g', Tb) for c in CFG[Tb]['coin_g']]
            cand.sort(key=lambda t: (INFO[t[0]]['D'] > (pa if t[1] == 'd' else pb) + 1.5, usage[t[0]]))
        fait = False
        for c, cote_, Tc in cand:
            I = INFO[c]
            for s_ in (1.0, 0.92, 0.85):
                if cote_ == 'd': Pg, rec = glisser(c, C - a['e'] * I['W'] * s_, a['e'], s_, -1, i)
                else: Pg, rec = glisser(c, C, b['e'], s_, +1, i)
                if Pg is not None: break
            if Pg is None: continue
            e_ = a['e'] if cote_ == 'd' else b['e']; emp0 = emprise(c, Pg, e_, s_)[1]
            fa0 = LineString(monde(matrice(Pg - e_ * INFO[c]['x0'] * s_ - np.array([-e_[1], e_[0]]) * INFO[c]['sail'], e_, s_), [(INFO[c]['q'][0, 0], 0), (INFO[c]['q'][1, 0], 0)]))
            gene = max([LineString(f_).intersection(emp0.buffer(-0.6)).length for f_ in facades] + [fa0.intersection(c_.buffer(-0.6)).length for c_ in corps] + [0.0])
            if gene > 2.0:                                                     # (îlot étroit : le modèle d'angle de l'autre bout
                log('  coin îlot %d côtés %d/%d : %s refusé (façade dans un modèle déjà posé sur %.0f m)' % (i, ja, j, c, gene)); continue   #  est déjà là)
            if cote_ == 'd':
                emp, url = pose(c, Pg, a['e'], s_, Tc, 'coin_%s' % c, angle='d')
                FIN[(i, ja)] = float(np.dot(Pg - a['F'], a['e'])); DEBUT[(i, j)] = b['ta'] + max(0.0, occupe_sur(emp, b, C)[1]) + 0.05
            else:
                emp, url = pose(c, Pg, b['e'], s_, Tc, 'coin_%s' % c, angle='g')
                DEBUT[(i, j)] = float(np.dot(Pg - b['F'], b['e'])) + I['W'] * s_
                if ok_a: FIN[(i, ja)] = a['tb'] + min(0.0, occupe_sur(emp, a, C)[0]) - 0.05
            DERNIER[(i, ja, 'fin')] = c; DERNIER[(i, j, 'debut')] = c; usage[c] += 1; fait = True
            log('coin îlot %d côtés %d/%d (%.0f°) : %s (%s) x %.2f tracé %d, recul %.2f m' % (i, ja, j, 180 + b['tour_debut'], c, cote_, s_, Tc, rec))
            break
        if not fait:                                                            # (aucun modèle d'angle ne tient : le côté qui arrive
            DEBUT[(i, j)] = b['ta'] + 16.3; SANS_FIN.add((i, ja))              #  va jusqu'au coin, l'autre commence derrière lui ;
                                                                                #  son dernier immeuble a au plus 16 m de profondeur)
            log('coin îlot %d côtés %d/%d (%.0f°) : SANS modèle d angle (aucun ne tient dans l îlot)' % (i, ja, j, 180 + b['tour_debut']))

# ------------------------------------------------------------------------------------------------------------ rangées
VILLA_MAX = {5: 3, 7: 3, 9: 1, 6: 1}; villas = {k: 0 for k in CFG}
def choisir(L, modeles, gauche=None, droite=None, prof=99.0, trace=None, fin_mince=False, larg=999.0):
    """séquence de modèles de largeur totale L (x 0,85..1,15), sans deux identiques côte à côte ; modèles plus profonds
    que la place libre derrière évités (îlots étroits : dos à dos)"""
    passes = []
    for prof_ok, cap in ((True, True), (False, True), (False, False)):
        ok = [c for c in modeles if (not prof_ok or INFO[c]['D'] <= prof + 2.5) and INFO[c]['D'] <= larg - 0.8]
        if cap and villas.get(trace, 0) >= VILLA_MAX.get(trace, 0): ok = [c for c in ok if c != 'villa_opera']
        if ok and ok not in passes: passes.append(ok)
    for ok in passes:
        b = _choisir(L, ok, gauche, droite, fin_mince)
        if b and b[0] < 100: return b
    return None
def _choisir(L, ok, gauche, droite, fin_mince=False):
    best = None
    for n in range(1, 9):
        for _ in range(500 if len(ok) > 2 else 60):
            seq = []
            for k in range(n):
                ch = [c for c in ok if (not seq or c != seq[-1]) and not (k == 0 and c == gauche and len(ok) > 1)]
                if not ch: break
                w = [1.0 / (1 + usage[c] + 3 * seq.count(c)) * (0.25 if c == 'villa_opera' else 1.0) for c in ch]
                seq.append(RNG.choices(ch, w)[0])
            if len(seq) < n or (droite and seq[-1] == droite and len(ok) > 1): continue
            if fin_mince and INFO[seq[-1]]['D'] > 16.3: continue
            if seq.count('villa_opera') > 1 or (n > 2 and 'villa_opera' in (seq[0], seq[-1])): continue
            W = sum(INFO[c]['W'] for c in seq); s = L / W
            cout = abs(s - 1) * 10 + (0 if 0.85 <= s <= 1.15 else 100 + abs(s - 1) * 50) + 0.08 * sum(usage[c] for c in seq) + 1.5 * seq.count('villa_opera')
            if best is None or cout < best[0]: best = (cout, seq, s)
        if best and best[0] < 0.6: break
    return best
TROUS = []
# morceaux bornés par les coins, puis CHAÎNES : morceaux du même tracé qui se suivent dans une courbe (virage < 35°, pas de
# modèle d'angle) remplis comme une seule rangée (largeur totale, une échelle) ; chaque immeuble est posé sur le côté qui
# porte son milieu
PIE = []
for i in tous:
    m = len(SIDES[i])
    for j in range(m):
        runs = MORCEAUX.get((i, j), [])
        for r, (a_, b_, k) in enumerate(runs):
            a2 = max(a_, DEBUT.get((i, j), a_)) if r == 0 else a_
            b2 = min(b_, FIN.get((i, j), b_)) if r == len(runs) - 1 else b_
            PIE.append(dict(i=i, j=j, a=a2, b=b2, k=k, premier=r == 0, dernier=r == len(runs) - 1,
                            libre_a=r == 0 and (i, j) not in DEBUT, libre_b=r == len(runs) - 1 and (i, j) not in FIN))
def suite(P, Q):
    if P['i'] != Q['i'] or P['k'] != Q['k'] or not P['dernier'] or not Q['premier']: return False
    m = len(SIDES[P['i']]); sP, sQ = SIDES[P['i']][P['j']], SIDES[Q['i']][Q['j']]
    if Q['j'] != (P['j'] + 1) % m or (Q['i'], Q['j']) in DEBUT or (P['i'], P['j']) in FIN: return False
    pe = sP['F'] + sP['e'] * P['b']; qa = sQ['F'] + sQ['e'] * Q['a']
    return abs(P['b'] - sP['tb']) < 1.5 and abs(Q['a'] - sQ['ta']) < 1.5 and abs(sQ['tour_debut']) < 35 and np.linalg.norm(pe - qa) < 3.0
CH = []; pris = set()
for x in range(len(PIE)):
    if x in pris: continue
    deb = x                                                                 # (remonter au début de la chaîne)
    for _ in range(len(PIE)):
        prev = [y for y in range(len(PIE)) if y not in pris and y != deb and suite(PIE[y], PIE[deb])]
        if not prev or prev[0] == x: break
        deb = prev[0]
    ch = [deb]; pris.add(deb)
    while True:
        nxt = [y for y in range(len(PIE)) if y not in pris and suite(PIE[ch[-1]], PIE[y])]
        if not nxt: break
        ch.append(nxt[0]); pris.add(nxt[0])
    CH.append([PIE[y] for y in ch])
def poser_chaine(ch, seq, sc, a0=0.0):
    """pose seq le long de la chaîne (distance a0 depuis son début), immeuble sur le côté qui porte son milieu"""
    bornes = []; t = 0.0
    for P in ch: bornes.append((t, t + P['b'] - P['a'], P)); t += P['b'] - P['a']
    dist = a0
    for c in seq:
        w = INFO[c]['W'] * sc; mid = dist + w / 2
        opts = []                                                           # (côté du milieu, sinon côté d'un des deux bouts :
        for x_ in (mid, dist + 0.5, dist + w - 0.5):                        #  le moins de débord sur le trottoir)
            t0, t1, P = next((b for b in bornes if b[0] <= x_ <= b[1]), bornes[0] if x_ < 0 else bornes[-1])
            s = SIDES[P['i']][P['j']]; tl = P['a'] + (mid - t0) - w / 2
            hors = emprise(c, s['F'] + s['e'] * tl, s['e'], sc)[1].difference(ILOTS[P['i']].buffer(0.1)).area
            opts.append((hors + (0 if x_ == mid else 0.5), P, s, tl))
        hors, P, s, tl = min(opts, key=lambda o: o[0]); Pg = s['F'] + s['e'] * tl
        if hors > 1.0:                                                      # (bord ondulé : immeuble repoussé vers l'intérieur,
            for k_ in range(1, 17):                                         #  4 m au plus, petite cour devant)
                Pk = Pg - s['n'] * 0.25 * k_
                if emprise(c, Pk, s['e'], sc)[1].difference(ILOTS[P['i']].buffer(0.1)).area < 1.0: Pg = Pk; break
        pose(c, Pg, s['e'], sc, P['k'], interdit=(0,) if P['k'] in (1, 2) and usage[c] > 0 else ())
        usage[c] += 1; dist += w
        if c == 'villa_opera': villas[P['k']] += 1
    return dist
for ch in CH:
    P0, P1 = ch[0], ch[-1]; i, k = P0['i'], P0['k']
    L = sum(P['b'] - P['a'] for P in ch); nom = 'îlot %d côtés %s tracé %d' % (i, '+'.join(str(P['j']) for P in ch), k)
    if L < 6.0:
        if L > 2.0: TROUS.append((i, P0['j'], k, round(L, 1))); log('  TROU %s : %.1f m' % (nom, L))
        continue
    g = DERNIER.get((i, P0['j'], 'debut')) if P0['premier'] else None; d = DERNIER.get((i, P1['j'], 'fin')) if P1['dernier'] else None
    pr, lg = 99.0, 999.0
    for P in ch:
        if P['b'] - P['a'] > 3: pr = min(pr, profondeur_dispo(i, SIDES[i][P['j']], P['a'], P['b'])); lg = min(lg, LARG[0])
    best = None; da = db = 0.0
    # bouts libres (pas contre un modèle d'angle ni une autre zone) : allongés de 6 m au plus (dans l'îlot, sans toucher), sinon
    # raccourcis de 6 m au plus (la rangée s'arrête un peu avant le bout du tracé)
    def essai_bout(P, t0, t1):
        s = SIDES[P['i']][P['j']]; seg = LineString([s['F'] + s['e'] * t0, s['F'] + s['e'] * t1])
        if not ILOTS[P['i']].buffer(0.1).contains(seg): return False
        dos = Polygon([s['F'] + s['e'] * t0, s['F'] + s['e'] * t1, s['F'] + s['e'] * t1 - s['n'] * 22, s['F'] + s['e'] * t0 - s['n'] * 22])
        if OCC.intersection(dos).area > 1.0 or any(c_.buffer(-0.3).intersection(seg).length > 1.5 for c_ in corps): return False
        return True
    for ext_ in (0.0, 1.0, 2.0, 3.0, 4.5, 6.0, -1.5, -3.0, -4.5, -6.0):
        for da_, db_ in ((0.0, ext_), (ext_, 0.0), (ext_ / 2, ext_ / 2)):
            if (da_ and not P0['libre_a']) or (db_ and not P1['libre_b']): continue
            if da_ > 0 and not essai_bout(P0, P0['a'] - da_, P0['a'] + 0.3): continue
            if db_ > 0 and not essai_bout(P1, P1['b'] - 0.3, P1['b'] + db_): continue
            best = choisir(L + da_ + db_, CFG[k]['rangee'], g, d, pr, k, (P1['i'], P1['j']) in SANS_FIN and P1['dernier'], lg)
            if best: da, db = da_, db_; break
        if best: break
    if best is None: log('  RIEN %s (%.1f m, largeur îlot %.1f m)' % (nom, L, lg)); TROUS.append((i, P0['j'], k, round(L, 1))); continue
    _, seq, sc = best; sc = float(np.clip(sc, 0.85, 1.15))
    poser_chaine(ch, seq, sc, -da)
    log('%s : %.1f m%s (prof. libre %.0f m) = %s x %.3f' % (nom, L, '' if not (da or db) else ' (bouts %+.1f / %+.1f m)' % (da, db), pr, '+'.join(seq), sc))
    if da < -2 or db < -2: TROUS.append((i, P0['j'], k, round(-min(da, 0) - min(db, 0), 1)))

# ------------------------------------------------------------------------------------------------------------ #8
# (précision de l'utilisateur, 2026-11-27 soir) « 8 doit être une petite villa comme la villa qu'on a faite hier à Zerktouni » :
# villa_opera sur le boulevard ouest de l'îlot de #1, dans le vide entre codex_rangee_12 (Bourgogne 3, finit en z 489) et la
# rangée Z13 (Bourgogne 2 #21, commence en z 518) : deux villas (variantes de couleur), façade + clôture à 0,3 m du trottoir,
# sans toucher aux repères voisins (aucun à retirer).
i36 = IL[1][0]; j8 = cote_pres(i36, (-510.0, 505.0)); s8 = SIDES[i36][j8]
ts = [t for t in np.arange(s8['ta'], s8['tb'], 0.25) if Polygon(A[8]['points']).buffer(6).contains(Point(*(s8['F'] + s8['e'] * t)))
      and not OCC.buffer(0.3).intersects(LineString([s8['F'] + s8['e'] * t, s8['F'] + s8['e'] * t - s8['n'] * 14]))]
a8, b8 = min(ts) + 0.3, max(ts) - 0.3; L8 = b8 - a8; W8 = INFO['villa_opera']['W']; n8 = 2 if L8 >= 2 * W8 * 0.85 else 1
sc8 = float(np.clip(L8 / (n8 * W8), 0.85, 1.15)); t8 = a8 + (L8 - n8 * W8 * sc8) / 2
for k_ in range(n8):
    pose('villa_opera', s8['F'] + s8['e'] * t8, s8['e'], sc8, 8, 'villa_8_%d' % k_, interdit=(0,)); usage['villa_opera'] += 1; t8 += W8 * sc8
log('tracé 8 : îlot %d côté %d, %.1f m libres entre les rangées voisines = %d villa_opera x %.3f' % (i36, j8, L8, n8, sc8))

# ------------------------------------------------------------------------------------------------------------ façades cachées
# un immeuble dont la façade entre de plus de 4 m dans un autre (îlot étroit, coin aigu) est retiré (le dernier posé)
RETIRES_POSE = []
for b_ in range(len(corps) - 1, -1, -1):
    for a_ in range(b_):
        fx = max(LineString(facades[b_]).intersection(corps[a_].buffer(-0.6)).length, LineString(facades[a_]).intersection(corps[b_].buffer(-0.6)).length)
        if fx > 4.0:
            log('  retiré : %s (façade dans %s sur %.1f m) (%.0f, %.0f)' % (noms[b_], noms[a_], fx, corps[b_].centroid.x, corps[b_].centroid.y))
            RETIRES_POSE.append(noms[b_])
            for L_ in (reperes, corps, noms, hauts, facades, traces_de): L_.pop(b_)
            break
TOUS_IL = shapely.union_all(ILOTS).buffer(0.2)
for b_ in range(len(corps) - 1, -1, -1):                                         # (et ce qui déborde encore sur le trottoir)
    ar = corps[b_].difference(TOUS_IL).area
    if ar > 5.0:
        log('  retiré : %s (%.1f m2 sur le trottoir) (%.0f, %.0f)' % (noms[b_], ar, corps[b_].centroid.x, corps[b_].centroid.y)); RETIRES_POSE.append(noms[b_])
        for L_ in (reperes, corps, noms, hauts, facades, traces_de): L_.pop(b_)
angles = [a for a in angles if any(np.hypot(a[0] - f[0][0], a[1] - f[0][1]) < 60 for f in facades)]

# ------------------------------------------------------------------------------------------------------------ contrôles
for a_ in range(len(corps)):
    for b_ in range(a_ + 1, len(corps)):
        ar = corps[a_].buffer(-0.4).intersection(corps[b_].buffer(-0.4)).area
        if ar > 2.0:
            fx = max(LineString(facades[a_]).intersection(corps[b_].buffer(-0.6)).length, LineString(facades[b_]).intersection(corps[a_].buffer(-0.6)).length)
            log('  recouvrement %s / %s : %.1f m2%s (%.0f, %.0f)' % (noms[a_], noms[b_], ar, ' FAÇADE DEDANS sur %.1f m' % fx if fx > 1.0 else ' (dos à dos, caché)', corps[a_].centroid.x, corps[a_].centroid.y))
for a_ in range(len(corps)):
    ar = corps[a_].difference(shapely.union_all(ILOTS).buffer(0.2)).area
    if ar > 1.0: log('  DÉBORD %s : %.1f m2 hors des îlots (trottoir / chaussée) (%.0f, %.0f)' % (noms[a_], ar, corps[a_].centroid.x, corps[a_].centroid.y))
    ar = corps[a_].intersection(OCC.buffer(-0.5)).area
    if ar > 1.0: log('  SUR UNE AUTRE ZONE %s : %.1f m2 (%.0f, %.0f)' % (noms[a_], ar, corps[a_].centroid.x, corps[a_].centroid.y))

# ------------------------------------------------------------------------------------------------------------ sorties
json.dump(dict(reperes=reperes), open(OUT / 'reperes.json', 'w'), indent=1)
bati = shapely.union_all(corps)
json.dump(mapping(bati.buffer(0.5)), open(OUT / 'emprises.json', 'w'))
# vider : tracés fermés (tous les immeubles qui y sont) + emprises posées ; jamais les autres zones
VID = [POLY[k].buffer(1.0) for k in FERMES] + [Polygon(A[8]['points']).buffer(1.0)] + [bati.buffer(0.5)]          # (tracés ouverts 1, 2, 10 : emprises seules)
VID = shapely.union_all(VID).intersection(shapely.union_all([ILOTS[i] for i in tous]).buffer(1.0)).difference(OCC.buffer(0.5))
couper = [dict(poly=[list(map(float, p_)) for p_ in g_.buffer(-0.3).exterior.coords], haut=round(float(h_), 2)) for g_, h_ in zip(corps, hauts) if g_.area > 20]
json.dump(dict(vider=mapping(VID), couper=couper), open(CMP / 'bourgogne4.json', 'w'))
json.dump(dict(noms=noms, corps=[list(e.exterior.coords) for e in corps], angles=[[float(x), float(y), c] for x, y, c in angles], facades=facades,
               traces=traces_de, urls=[r['url'] for r in reperes], ilots=[list(ILOTS[i].exterior.coords) for i in tous], vider=mapping(VID)),
          open(CMP / 'emprises_posees.json', 'w'))
log('REPÈRES %d ; modèles : %s' % (len(reperes), {c: compte[c] for c in compte if compte[c]}))
log('variantes utilisées : %s' % sorted({r['url'] for r in reperes}))
(CMP / 'placement.txt').write_text('\n'.join(LOG), encoding='utf8')
