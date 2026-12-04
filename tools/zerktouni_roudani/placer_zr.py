"""Zerktouni -> Roudani (2026-12-04) : immeubles des tracés de l'utilisateur sur la carte (tools/zerktouni_roudani/annotations.json,
consignes du message : 8 urbain 2, 9+22 résidentiel et commercial (faces cachées en murs), 10 Empire Hotel, 11 creme_balcons
(angle soigné : creme_angle au coin), 14 15 16 blanc_cheminees, 17 18 mélange façade Hi3D Gemini / deux_tours /
bureaux_vitrines / aizzaim renommé AL WAHA, 19 (partie sur le Bd Zerktouni) rangee_chantier, 20 loggias_grilles).
Méthode (même principe que tools/bourgogne4/placer.py, simplifiée) :
  - îlots = vides entre trottoirs des tuiles (ilots_zr.py -> comparaisons/zerktouni_roudani_20261204/ilots.json), côtés droits
    (tools/bourgogne4/geom.cotes, normale extérieure n) ; ligne de façade à 0,3 m du trottoir ;
  - chaque segment d'un tracé est rattaché au côté d'îlot parallèle le plus proche (rangée = portion projetée, bouts à moins de
    8 m d'un coin ramenés au coin) ; deux rangées d'un même tracé qui se rejoignent à un coin : modèle d'angle (s'il y en a un),
    l'autre rangée commence derrière son flanc ;
  - immeubles d'angle (urbain 2, commercial, creme_angle) : flanc 'd' (droit) ou 'g' (gauche) en façade sur l'autre rue ;
    Empire Hotel (plan en V, pan coupé) : rotation qui aligne ses deux ailes sur les deux rues, sommet du V au coin ;
  - tracés 14 15 16 dessinés sur l'arête des immeubles en L existants : chaque bras = une rangée de blanc_cheminees le long du
    bras, façade vers la rue la plus proche ; ces immeubles en L sont retirés entiers ;
  - rangées : modèles côte à côte, échelle commune 0,85..1,15 (gros modèles seuls : 0,8..1,15), jamais deux identiques voisins.
Sorties : assets/zerktouni_roudani/reperes.json, emprises.json ; comparaisons/zerktouni_roudani_20261204/zerktouni_roudani.json
(vider, couper), emprises_posees.json, placement.txt.
    python tools/zerktouni_roudani/placer_zr.py"""
import json, sys, random, math
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, MultiPoint, mapping, shape, box
from scipy.spatial import cKDTree
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); sys.path.insert(0, str(J / 'tools/bourgogne4'))
from glb_monde import triangles
import geom
CMP = J / 'comparaisons/zerktouni_roudani_20261204'; geom.CMP = CMP
from geom import charger_ilots, cotes, inter, unit, cross
ZONE = 'zerktouni_roudani'; OUT = J / 'assets/zerktouni_roudani'; RECUL = 0.3
A = {a['num']: a for a in json.load(open(J / 'tools/zerktouni_roudani/annotations.json', encoding='utf-8'))['annotations']}
LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a); print(s); LOG.append(s)
SOLP = np.load(CMP / 'sol_points.npy').astype(float); ks = cKDTree(SOLP[:, [0, 2]])
sol = lambda p: float(np.median(SOLP[ks.query(np.asarray(p, float), 8)[1], 1]))
ILOTS = charger_ilots()
# ------------------------------------------------------------------------------------------------------------ modèles
SRC = dict(urbain2='assets/immeuble_residentiel_urbain_2/immeuble_residentiel_urbain_2.glb',
           commercial='assets/zerktouni_roudani/modeles/commercial_murs.glb',            # (flancs + arrière en murs : murs_caches.py)
           empire='assets/zerktouni_roudani/modeles/empire_hotel.glb',
           creme_balcons='assets/bourgonne/creme_balcons.glb', creme_angle='assets/bourgonne/creme_angle.glb',
           blanc_cheminees='assets/zerktouni/blanc_cheminees.glb', rangee_chantier='assets/zerktouni/rangee_chantier.glb',
           loggias_grilles='assets/zerktouni/loggias_grilles.glb', facade_hi3d='assets/zerktouni_roudani/modeles/facade_hi3d.glb',
           deux_tours='assets/zerktouni/deux_tours.glb', bureaux_vitrines='assets/zerktouni/bureaux_vitrines.glb',
           aizzaim_alwaha='assets/zerktouni/aizzaim_alwaha.glb')
VARIANTES = dict(creme_balcons=['assets/bourgonne/creme_balcons.glb'] + ['assets/bourgogne4/creme_balcons_c%d.glb' % k for k in (1, 2, 3)],
                 creme_angle=['assets/bourgonne/creme_angle.glb'] + ['assets/bourgogne4/creme_angle_c%d.glb' % k for k in (1, 2, 3)])
INFO = {}
for c, u in SRC.items():
    T = triangles(J / u); P = T.reshape(-1, 3); q = np.percentile(P, [0.2, 99.8], axis=0)
    X = P[P[:, 1] < 6.0][:, [0, 2]][::3]
    INFO[c] = dict(q=q, W=float(q[1, 0] - q[0, 0]), x0=float(q[0, 0]), sail=float(max(0.0, q[1, 2])), D=float(-q[0, 2]), H=float(q[1, 1]), bas=X)
    log('modèle %-16s %5.1f x %5.1f x %5.1f m' % (c, INFO[c]['W'], INFO[c]['D'], INFO[c]['H']))
compte = {c: 0 for c in SRC}
def variante(c):
    V = VARIANTES.get(c, [SRC[c]]); k = compte[c] % len(V); compte[c] += 1; return V[k]
reperes, corps, noms, hauts, facades, traces_de, modeles_de = [], [], [], [], [], [], []
def matrice_R(O, d, s=1.0, y=0.0):
    d = unit(d); n = np.array([-d[1], d[0]])
    return [s * d[0], 0, s * d[1], 0, 0, 1, 0, 0, n[0], 0, n[1], 0, float(O[0]), y, float(O[1]), 1]
def monde(M, pts):
    Mm = np.array(M).reshape(4, 4); P = np.array([[p[0], 0, p[1]] for p in pts], float)
    return (P @ Mm[:3, :3] + Mm[3, :3])[:, [0, 2]]
def emprise_M(c, M):
    return MultiPoint(monde(M, INFO[c]['bas'])).convex_hull
def emprise(c, Pg, e, s):
    """modèle c dont le bord gauche (x = x0) est en Pg sur la ligne de façade (direction e), avant vers n = (-e.y, e.x)"""
    I = INFO[c]; e = unit(e); n = np.array([-e[1], e[0]]); O = Pg - e * I['x0'] * s - n * I['sail']
    M = matrice_R(O, e, s); return O, M, emprise_M(c, M)
def poser_M(c, M, trace, nom=None, url=None):
    I = INFO[c]; Mm = np.array(M).reshape(4, 4); q = I['q']
    O = Mm[3, [0, 2]]; e = Mm[0, [0, 2]] / np.linalg.norm(Mm[0, [0, 2]]); n = np.array([-e[1], e[0]])
    M = list(M); M[13] = sol(O + e * I['W'] / 2 + n * 2.0); Mm = np.array(M).reshape(4, 4)
    url = url or variante(c)
    cs = np.array([[x, h, z] for x in q[:, 0] for h in q[:, 1] for z in q[:, 2]]) @ Mm[:3, :3] + Mm[3, :3]
    reperes.append(dict(url=url, matrice=[round(float(v), 5) for v in M], bornes=[cs.min(0).round(3).tolist(), cs.max(0).round(3).tolist()], zone=ZONE))
    emp = emprise_M(c, M); corps.append(emp); noms.append(nom or '%s_%d' % (c, compte[c])); hauts.append(I['H']); traces_de.append(trace); modeles_de.append(c)
    facades.append(monde(M, [(q[0, 0], 0), (q[1, 0], 0)]).round(3).tolist())
    return emp
def poser(c, Pg, e, s, trace, nom=None):
    _, M, _ = emprise(c, Pg, e, s); return poser_M(c, M, trace, nom)
# ------------------------------------------------------------------------------------------------------------ côtés d'îlots
SIDES = {}
def sides(i):
    if i not in SIDES:
        S = cotes(ILOTS[i])
        for s in S: s['F'] = s['p'] - s['n'] * RECUL
        m = len(S)
        for j in range(m):                                                    # bornes = coins avec les voisins
            a, b = S[j - 1], S[j]
            if abs(cross(a['e'], b['e'])) < 0.06: a['tb'] = float(a['L']); b['ta'] = 0.0
            else:
                C = inter(a['F'], a['e'], b['F'], b['e']); a['tb'] = float(np.dot(C - a['F'], a['e'])); b['ta'] = float(np.dot(C - b['F'], b['e']))
        SIDES[i] = S
    return SIDES[i]
def cote_de_segment(p, q, tol=13.0):
    """côté d'îlot parallèle (< 25°) le plus proche du segment p-q -> (i, j, t0, t1) (t le long de la ligne de façade)"""
    p, q = np.asarray(p, float), np.asarray(q, float); m = (p + q) / 2; d = unit(q - p); best = None
    for i, g in enumerate(ILOTS):
        if g.distance(Point(*m)) > tol + 10: continue
        for j, s in enumerate(sides(i)):
            if abs(np.dot(d, s['e'])) < math.cos(math.radians(25)): continue
            h = abs(np.dot(m - s['F'], s['n'])); t = np.dot(m - s['F'], s['e'])
            if h > tol or t < s['ta'] - 5 or t > s['tb'] + 5: continue
            if best is None or h < best[0]: best = (h, i, j)
    if best is None: return None
    _, i, j = best; s = sides(i)[j]
    t0, t1 = sorted((float(np.dot(p - s['F'], s['e'])), float(np.dot(q - s['F'], s['e']))))
    t0, t1 = max(t0, s['ta']), min(t1, s['tb'])
    if t0 - s['ta'] < 8: t0 = s['ta']
    if s['tb'] - t1 < 8: t1 = s['tb']
    return i, j, t0, t1
def occupe_sur(emp, s, C):
    """étendue (depuis C, le long de s['e']) occupée par l'emprise emp près de la ligne de façade du côté s (16 m de profondeur)"""
    P = np.array(emp.exterior.coords); h = -((P - s['F']) @ s['n']); u = (P - C) @ s['e']; m = h < 16.0
    return (float(u[m].min()), float(u[m].max())) if m.any() else (0.0, 0.0)
def glisser(c, P, e, s, sens, ilot, tmax=14.0, tol=3.0):
    """recule le modèle (bord gauche en P) le long de e : position où il sort le moins de l'îlot"""
    G = ILOTS[ilot].buffer(0.05); best = None
    for k in range(int(tmax / 0.25) + 1):
        Pk = P + e * sens * 0.25 * k; dehors = emprise(c, Pk, e, s)[2].difference(G).area; cout = dehors + 0.15 * 0.25 * k
        if best is None or cout < best[0]: best = (cout, Pk, 0.25 * k, dehors)
    return (best[1], best[2]) if best[3] <= tol else (None, None)
# ------------------------------------------------------------------------------------------------------------ rangées
RNG = random.Random(20261204); usage = {c: 0 for c in SRC}
def choisir(L, modeles, gauche=None, smin=0.85, smax=1.15):
    best = None
    for n in range(1, 9):
        for _ in range(400 if len(modeles) > 1 else 1):
            seq = []
            for k in range(n):
                ch = [c for c in modeles if (not seq or c != seq[-1] or len(modeles) == 1) and not (k == 0 and c == gauche and len(modeles) > 1)]
                w = [1.0 / (1 + usage[c] + 3 * seq.count(c)) for c in ch]; seq.append(RNG.choices(ch, w)[0])
            s = L / sum(INFO[c]['W'] for c in seq)
            cout = abs(s - 1) * 10 + (0 if smin <= s <= smax else 100 + abs(s - 1) * 50) + 0.05 * sum(usage[c] for c in seq)
            if best is None or cout < best[0]: best = (cout, seq, s)
        if best and best[0] < 0.6: break
    return best if best and best[0] < 100 else None
def rangee(i, j, t0, t1, modeles, trace, gauche=None, echelle=None):
    s = sides(i)[j]; L = t1 - t0
    if L < 6: log('  tracé %d : rangée îlot %d côté %d trop courte (%.1f m)' % (trace, i, j, L)); return []
    smin = 0.8 if all(INFO[c]['W'] > 35 for c in modeles) else 0.85
    if echelle: smin = echelle[0]
    b = choisir(L, modeles, gauche, smin, echelle[1] if echelle else 1.15)
    if b is None:                                                          # (trop court pour un modèle entier : un seul, centré,
        c = min(modeles, key=lambda c: INFO[c]['W']); sc = max(0.7, min(smin, L / INFO[c]['W']))   #  réduit jusqu'à 0,7, ou rien)
        if INFO[c]['W'] * sc > L + 1.0: log('  tracé %d : RIEN sur îlot %d côté %d (%.1f m < %s %.1f m)' % (trace, i, j, L, c, INFO[c]['W'] * sc)); return []
        seq = [c]; t0 = t0 + (L - INFO[c]['W'] * sc) / 2
    else: _, seq, sc = b; sc = float(np.clip(sc, smin, 1.15))
    out = []; t = t0
    G = ILOTS[i].buffer(0.1)
    for c in seq:
        Pg = s['F'] + s['e'] * t
        if emprise(c, Pg, s['e'], sc)[2].difference(G).area > 2.0:            # (bord ondulé / trottoir élargi : repoussé vers
            for k_ in range(1, 17):                                           #  l'intérieur de l'îlot, 4 m au plus)
                if emprise(c, Pg - s['n'] * 0.25 * k_, s['e'], sc)[2].difference(G).area < 2.0: Pg = Pg - s['n'] * 0.25 * k_; break
        out.append(poser(c, Pg, s['e'], sc, trace)); usage[c] += 1; t += INFO[c]['W'] * sc
    log('  tracé %d : îlot %d côté %d [%.1f, %.1f] %.1f m = %s x %.3f' % (trace, i, j, t0, t1, L, '+'.join(seq), sc))
    return out
# ------------------------------------------------------------------------------------------------------------ coins
def coin_cote(c, i, ja, jb, cote_, trace, scales=(1.0, 0.92, 0.85)):
    """modèle d'angle au coin (côté ja -> côté jb) : 'd' = posé au bout du côté ja, flanc droit sur la rue de jb ;
    'g' = posé au début du côté jb, flanc gauche sur la rue de ja. -> emprise"""
    S = sides(i); a, b = S[ja], S[jb]; C = inter(a['F'], a['e'], b['F'], b['e']); I = INFO[c]
    for s_ in scales:
        if cote_ == 'd': Pg, rec = glisser(c, C - a['e'] * I['W'] * s_, a['e'], s_, -1, i)
        else: Pg, rec = glisser(c, C, b['e'], s_, +1, i)
        if Pg is not None:
            emp = poser(c, Pg, a['e'] if cote_ == 'd' else b['e'], s_, trace, 'coin_%s_%d' % (c, trace)); usage[c] += 1
            log('  tracé %d : angle îlot %d côtés %d/%d : %s (%s) x %.2f, recul %.2f m' % (trace, i, ja, jb, c, cote_, s_, rec)); return emp, C
    log('  tracé %d : angle îlot %d côtés %d/%d : %s ne tient pas' % (trace, i, ja, jb, c)); return None, C
def coin_V(c, i, ja, jb, K, uA, uB, trace, recul_max=12.0):
    """modèle en V (ailes partant du point K du modèle, directions uA / uB) : rotation qui aligne au mieux les ailes sur les
    deux rues du coin (côté ja entrant, jb sortant), K au coin, reculé le long de la bissectrice si l'emprise sort de l'îlot"""
    S = sides(i); a, b = S[ja], S[jb]; C = inter(a['F'], a['e'], b['F'], b['e'])
    w1, w2 = -a['e'], b['e']; uA, uB = unit(uA), unit(uB); K = np.asarray(K, float)
    if np.sign(cross(uA, uB)) != np.sign(cross(w1, w2)): uA, uB = uB, uA
    best = None
    for th in np.radians(np.arange(0, 360, 0.5)):
        R = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
        err = math.acos(np.clip(np.dot(R @ uA, w1), -1, 1)) ** 2 + math.acos(np.clip(np.dot(R @ uB, w2), -1, 1)) ** 2
        if best is None or err < best[0]: best = (err, th, R)
    _, th, R = best; d = np.array([math.cos(th), math.sin(th)]); bis = unit(w1 + w2)
    G = ILOTS[i].buffer(0.05); res = None
    for k in range(int(recul_max / 0.25) + 1):
        O = C + bis * 0.25 * k - R @ K; M = matrice_R(O, d); dehors = emprise_M(c, M).difference(G).area
        if res is None or dehors + 0.1 * k * 0.25 < res[0]: res = (dehors + 0.1 * k * 0.25, M, k * 0.25, dehors)
    _, M, rec, dehors = res
    emp = poser_M(c, M, trace, 'coin_%s_%d' % (c, trace)); usage[c] += 1
    log('  tracé %d : angle en V îlot %d côtés %d/%d : %s, rotation %.1f°, écart des ailes %.1f°, recul %.2f m, %.1f m2 hors îlot' %
        (trace, i, ja, jb, c, math.degrees(th), math.degrees(math.sqrt(best[0] / 2)), rec, dehors))
    return emp, C

def trace_rangees(k, segments, modeles, coin=None, tol=13.0, echelle=None):
    """segments (p, q) d'un tracé -> rangées ; coin = (modèle, 'd' | 'g' | 'V', K, uA, uB) pour les coins entre deux rangées"""
    R = []
    for p, q in segments:
        r = cote_de_segment(p, q, tol)
        if r is None: log('  tracé %d : segment %s-%s sans côté d îlot' % (k, np.round(p, 1).tolist(), np.round(q, 1).tolist())); continue
        R.append(list(r))
    # fusion des rangées sur un même côté
    F = []
    for r in R:
        m = next((f for f in F if f[0] == r[0] and f[1] == r[1]), None)
        if m: m[2] = min(m[2], r[2]); m[3] = max(m[3], r[3])
        else: F.append(r)
    log('tracé %d : %s' % (k, [(i, j, round(t0, 1), round(t1, 1)) for i, j, t0, t1 in F]))
    # coins entre rangées consécutives du même îlot
    placees = []
    for x in range(len(F) - 1):
        i, j, t0, t1 = F[x]; i2, j2, u0, u1 = F[x + 1]
        if i != i2: continue
        S = sides(i); m = len(S)
        if j2 == (j + 1) % m and abs(t1 - S[j]['tb']) < 1 and abs(u0 - S[j2]['ta']) < 1: ja, jb, xa, xb = j, j2, x, x + 1
        elif j == (j2 + 1) % m and abs(u1 - S[j2]['tb']) < 1 and abs(t0 - S[j]['ta']) < 1: ja, jb, xa, xb = j2, j, x + 1, x
        else: continue
        a, b = S[ja], S[jb]
        if coin:
            emp, C = (coin_V(coin[0], i, ja, jb, coin[2], coin[3], coin[4], k) if coin[1] == 'V' else coin_cote(coin[0], i, ja, jb, coin[1], k))
            if emp is not None:
                F[xa][3] = min(F[xa][3], a['tb'] + occupe_sur(emp, a, C)[0] - 0.05); F[xb][2] = max(F[xb][2], b['ta'] + occupe_sur(emp, b, C)[1] + 0.05)
                continue
        F[xb][2] = max(F[xb][2], b['ta'] + max(INFO[c_]['D'] for c_ in modeles) + 0.8)   # (sans modèle d'angle : la rangée de jb commence derrière)
    for i, j, t0, t1 in F: placees += rangee(i, j, t0, t1, modeles, k, echelle=echelle)
    return F

def bras(k, segments, c, cote_rue=None):
    """tracés sur l'arête d'immeubles en L (14, 15, 16) : chaque bras (segment) reçoit une rangée de c le long du bras,
    façade vers la rue la plus proche ; bras suivants commencés derrière le précédent (demi-profondeur)"""
    I = INFO[c]; Dm = I['D']; prev = None
    for x, (p, q) in enumerate(segments):
        p, q = np.asarray(p, float), np.asarray(q, float); e = unit(q - p); n = np.array([-e[1], e[0]])
        g = max(ILOTS, key=lambda g_: g_.intersection(LineString([p, q]).buffer(3)).area)
        dist = lambda v: next((t for t in np.arange(0, 60, 0.5) if not g.contains(Point(*((p + q) / 2 + v * t)))), 60)
        if dist(-n) < dist(n): e = -e; n = -n; p, q = q, p                  # (avant vers la rue la plus proche)
        L = float(np.linalg.norm(q - p))
        a0 = 0.0; a1 = L
        if x > 0 and prev is not None and np.linalg.norm(segments[x][0] - segments[x - 1][1]) < 4.0:
            if np.linalg.norm(p - np.asarray(segments[x][0])) < 1e-6: a0 = Dm / 2
            else: a1 = L - Dm / 2
        if x < len(segments) - 1 and np.linalg.norm(np.asarray(segments[x][1]) - np.asarray(segments[x + 1][0])) < 4.0:
            if np.linalg.norm(q - np.asarray(segments[x][1])) < 1e-6: a1 = L + Dm / 2
            else: a0 = -Dm / 2
        Fl = p + n * (Dm / 2)                                               # ligne de façade : arête + demi-profondeur vers la rue
        Lr = a1 - a0; nb = max(1, int(round(Lr / I['W']))); sc = float(np.clip(Lr / (nb * I['W']), 0.8, 1.15))
        t = a0 + (Lr - nb * I['W'] * sc) / 2
        for _ in range(nb): poser(c, Fl + e * t, e, sc, k); usage[c] += 1; t += I['W'] * sc
        log('  tracé %d bras %d : %.1f m = %d x %s x %.3f' % (k, x, Lr, nb, c, sc)); prev = (p, q)

pts = lambda k: [np.array(p, float) for p in A[k]['points']]
seg = lambda P: [(P[x], P[x + 1]) for x in range(len(P) - 1) if np.linalg.norm(P[x + 1] - P[x]) > 2.0]
# ---- 8 : urbain 2 à l'angle (pan coupé avant droit)
trace_rangees(8, seg(pts(8)), ['urbain2'], coin=('urbain2', 'd'))
# ---- 9 (+ 22 : contour) : résidentiel et commercial à l'angle
trace_rangees(9, seg(pts(9)), ['commercial'], coin=('commercial', 'g'), tol=18.0, echelle=(1.0, 1.0))
# ---- 10 : Empire Hotel (V : ailes depuis le pan coupé)
trace_rangees(10, seg(pts(10)), [], coin=('empire', 'V', (0.4, 6.3), (-16.5, -19.4), (17.9, -29.9)))
# ---- 11 : creme_balcons, creme_angle au coin
trace_rangees(11, seg(pts(11)), ['creme_balcons'], coin=('creme_angle', 'd'))
# ---- 14 15 16 : blanc_cheminees sur les bras des L
bras(14, [(np.array([-505.9, 977.3]), np.array([-476.4, 963.5])), (np.array([-476.4, 963.5]), np.array([-469.7, 1015.1]))], 'blanc_cheminees')
bras(15, [(np.array([-461.4, 1064.6]), np.array([-457.5, 1108.0])), (np.array([-457.5, 1108.0]), np.array([-482.9, 1106.1]))], 'blanc_cheminees')
bras(16, [(np.array([-516.4, 1013.9]), np.array([-504.7, 1011.7])), (np.array([-504.7, 1011.7]), np.array([-493.0, 1075.4])), (np.array([-493.0, 1075.4]), np.array([-502.5, 1076.6]))], 'blanc_cheminees')
# ---- 17 18 : mélange
MIX = ['facade_hi3d', 'deux_tours', 'bureaux_vitrines', 'aizzaim_alwaha']
P17 = pts(17); trace_rangees(17, seg(P17 + P17[:1]), MIX, tol=9.0)
trace_rangees(18, seg(pts(18)), MIX)
# ---- 19 : partie le long du Bd Zerktouni seulement (1er segment) ; 20 : loggias_grilles
trace_rangees(19, [(pts(19)[0], pts(19)[1])], ['rangee_chantier'], tol=21.0)
trace_rangees(20, seg(pts(20)), ['loggias_grilles'], tol=21.0)

# ------------------------------------------------------------------------------------------------------------ contrôles
TOUS_IL = shapely.union_all(ILOTS).buffer(0.2)
for b_ in range(len(corps) - 1, -1, -1):                                         # recouvrements entre posés : le dernier retiré
    for a_ in range(b_):
        ar = corps[a_].buffer(-0.5).intersection(corps[b_].buffer(-0.5)).area
        fx = max(LineString(facades[b_]).intersection(corps[a_].buffer(-0.6)).length, LineString(facades[a_]).intersection(corps[b_].buffer(-0.6)).length)
        if fx > 4.0:
            log('  retiré : %s (façade dans %s sur %.1f m)' % (noms[b_], noms[a_], fx))
            for L_ in (reperes, corps, noms, hauts, facades, traces_de, modeles_de): L_.pop(b_)
            break
        if ar > 2.0: log('  recouvrement %s / %s : %.1f m2 (dos à dos)' % (noms[a_], noms[b_], ar))
for a_ in range(len(corps)):
    ar = corps[a_].difference(TOUS_IL).area
    if ar > 1.0: log('  DÉBORD %s : %.1f m2 hors des îlots' % (noms[a_], ar))
# ------------------------------------------------------------------------------------------------------------ retraits
# immeubles en L des tracés 14 15 16 (bâtiments indépendants traversés par l'arête), tracés fermés 9+22 et 17, emprises posées
B = json.load(open(J / 'assets/independants/batiments.json', encoding='utf-8'))['batiments']
L_bras = shapely.union_all([LineString(pts(k)) for k in (14, 15, 16)])
EL = [Polygon(b['emprise']).buffer(0) for b in B if Polygon(b['emprise']).buffer(0).intersects(L_bras) and b['hauteur'] > 3]
P9 = Polygon([tuple(p) for p in A[9]['points']] + [tuple(p) for p in A[22]['points'][::-1]]).buffer(0)
bati = shapely.union_all(corps)
VID = shapely.union_all([bati.buffer(0.5), P9.buffer(1.0), Polygon(A[17]['points']).buffer(1.0)] + [g.buffer(0.5) for g in EL])
couper = [dict(poly=[list(map(float, p_)) for p_ in g_.buffer(-0.3).exterior.coords], haut=round(float(h_), 2)) for g_, h_ in zip(corps, hauts) if g_.area > 20]
json.dump(dict(vider=mapping(VID), couper=couper), open(CMP / 'zerktouni_roudani.json', 'w'))
OUT.mkdir(exist_ok=True)
# jardins (jardinières du Bd Zerktouni, jardin du tracé 12, îlots 4 / 5 = assets/grand_chantier/ilots_1_2.glb refait) :
# GLB en coordonnées du monde, repère à l'identité (tools/zerktouni_roudani/geom_jardin.py + blender_jardin.py)
for u in ('assets/zerktouni_roudani/jardins/terre_pleins_zerktouni.glb', 'assets/zerktouni_roudani/jardins/jardin_12.glb', 'assets/grand_chantier/ilots_1_2.glb'):
    if not (J / u).exists(): log('  jardin absent', u); continue
    P_ = triangles(J / u).reshape(-1, 3)
    reperes.append(dict(url=u, matrice=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], bornes=[P_.min(0).round(3).tolist(), P_.max(0).round(3).tolist()], zone=ZONE))
json.dump(dict(reperes=reperes), open(OUT / 'reperes.json', 'w'), indent=1)
json.dump(mapping(bati.buffer(0.5)), open(OUT / 'emprises.json', 'w'))
json.dump(dict(noms=noms, corps=[list(e.exterior.coords) for e in corps], facades=facades, traces=traces_de, modeles=modeles_de,
               urls=[r['url'] for r in reperes], vider=mapping(VID)), open(CMP / 'emprises_posees.json', 'w'))
log('REPÈRES %d : %s' % (len(reperes), {c: modeles_de.count(c) for c in set(modeles_de)}))
(CMP / 'placement.txt').write_text('\n'.join(LOG), encoding='utf8')
