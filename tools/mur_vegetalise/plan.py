"""Le mur végétalisé autour de l'îlot à droite du complexe à terrasses (2026-11-14, trait rouge de l'utilisateur sur
comparaisons/val_anfa_mall_haut_20261114/009_haut_r1_c01, planche reference.png) :
- tracé : sommets du trait (calage SIFT : tools/corniche_escaliers/), les deux bouts collés à la façade est du complexe
  (0,3 m dedans), angles arrondis en arcs (rayon jusqu'à 7 m) ;
- travées : mur haut (3 m) avec fenêtre, piliers de pierre + portail en fer forgé côté boulevard, ailleurs 2,3-2,7 m ;
- végétation (instances Unreal) : petits arbres, haies et palmiers derrière le mur, dans l'îlot.
    python tools/mur_vegetalise/plan.py  ->  plan.json, instances.json"""
import json, math, os, random, struct
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, LineString, Point
ICI = Path(__file__).parent; CE = ICI.parent / 'corniche_escaliers'
rnd = random.Random(1114)
# (2026-11-14) deux murs : SITE=complexe (trait rouge, îlot à droite du complexe à terrasses : plan.json, instances.json)
# et SITE=go_slow (arbres posés par l'utilisateur dans l'éditeur, du GO SLOW au GO SLOW, le 2e arbre = le portail :
# tools/unreal/plantes_posees.json -> plan_go_slow.json, instances_go_slow.json)
SITE = os.environ.get('MUR_SITE', 'complexe'); SUF = '' if SITE == 'complexe' else '_' + SITE
if SITE == 'complexe':
    # sommets du trait rouge (px de la capture -> monde, voir corniche_escaliers/calage.json)
    S = [[-4320.2, 1657.3], [-4277.2, 1681.9], [-4240.9, 1623.8], [-4238.3, 1576.9], [-4247.0, 1567.5], [-4331.7, 1642.5]]
    E = np.array(json.load(open(CE / 'emprise_complexe.json'))['enveloppe'])
    B, C = E[1], E[2]                                    # façade est du complexe (côté îlot)
    FERME = [C.tolist(), B.tolist()]                     # (l'îlot est fermé par le bâtiment)
    def colle(p, q):
        """p (bout) projeté sur la façade BC, prolongé de 0,3 m dans le bâtiment selon q -> p."""
        p, q = np.array(p), np.array(q); d = (p - q) / np.linalg.norm(p - q)
        u = C - B; t = np.cross(B - q, u) / np.cross(d, u) if abs(np.cross(d, u)) > 1e-6 else 0
        return q + d * (t + .3)
    BATS = 'batiments.json'
else:
    pp = {a['etiquette']: a for a in json.load(open(ICI.parent / 'unreal' / 'plantes_posees.json', encoding='utf8')) if a['bp'] == 'BP_Arbre'}
    S = [[pp[k]['x'], pp[k]['z']] for k in ['BP_Arbre'] + ['BP_Arbre%d' % i for i in range(2, 9)]]
    PORTE = np.array(S[1])                               # le 2e arbre : le portail
    EMP = Polygon(json.load(open(ICI / 'emprise_go_slow.json'))['enveloppe'])
    FERME = []
    def colle(p, q):
        """p (bout, au GO SLOW) : là où q -> p touche l'emprise du GO SLOW, 0,3 m dedans."""
        p, q = np.array(p, float), np.array(q, float); d = (p - q) / np.linalg.norm(p - q)
        x = LineString([q, p + d * 20]).intersection(EMP.exterior)
        pts = [np.array(g.coords[0]) for g in getattr(x, 'geoms', [x]) if not g.is_empty]
        h = min(pts, key=lambda v: np.linalg.norm(v - q)) if pts else p
        return h + d * .3
    BATS = 'batiments_go_slow.json'
S[0] = colle(S[0], S[1]).tolist(); S[-1] = colle(S[-1], S[-2]).tolist()
P = [np.array(p) for p in S]
# angles en arcs
ligne = [P[0]]
for i in range(1, len(P) - 1):
    a, b, c = P[i - 1], P[i], P[i + 1]
    d1 = (b - a) / np.linalg.norm(b - a); d2 = (c - b) / np.linalg.norm(c - b)
    ang = math.acos(max(-1, min(1, d1 @ d2)))
    r = min(7.0, .45 * min(np.linalg.norm(b - a), np.linalg.norm(c - b)) / max(1e-6, math.tan(ang / 2)))
    k = r * math.tan(ang / 2)
    t1, t2 = b - d1 * k, b + d2 * k
    nrm = np.array([-d1[1], d1[0]]) * (1 if np.cross(d1, d2) > 0 else -1); ctr = t1 + nrm * r
    a1, a2 = math.atan2(*(t1 - ctr)[::-1]), math.atan2(*(t2 - ctr)[::-1])
    da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    n = max(3, int(abs(da) * r / .6))
    ligne += [ctr + r * np.array([math.cos(a1 + da * j / n), math.sin(a1 + da * j / n)]) for j in range(n + 1)]
    print('angle %d : %.0f°, rayon %.1f m' % (i, math.degrees(ang), r))
ligne.append(P[-1])
if SITE == 'go_slow':                                    # (l'utilisateur : « le mur doit suivre la forme du trottoir » -> trottoir.py)
    ligne = [np.array(p) for p in json.load(open(ICI / 'ligne_trottoir_go_slow.json'))['ligne']]
L = LineString(ligne); cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(ligne), axis=0).T))])
print('mur %.1f m' % L.length)
if SITE == 'complexe':
    # côté boulevard : le dernier tronçon droit (P4 -> P5), son début et sa fin le long du tracé
    s_rue0 = cum[-1] - (np.linalg.norm(P[-1] - P[-2]) - 6); s_rue1 = cum[-1] - 2
    G0 = s_rue0 + .42 * (s_rue1 - s_rue0); FLEURS = cum[-1]; COURANT = 'mur'
else:
    G0 = L.project(Point(PORTE)) - 1.8; s_rue0 = G0 - 16.1; FLEURS = G0 + 45; COURANT = 'sobre'
# travées (s0, s1, hauteur, sorte) : mur haut avec fenêtre, pilier, portail, pilier, retrait au lierre, puis mur bas fleuri
# (go_slow : 1,5 km de mur -> fleuri sur 40 m après le portail, ailleurs « sobre » : moins de plantes sur le chaperon)
trav = []; s = 0.; h = 2.5
while s < s_rue0 - .1:
    l = min(rnd.uniform(6, 10), s_rue0 - s); h = min(2.7, max(2.3, h + rnd.choice((-.2, .2, 0))))
    trav.append([round(s, 2), round(s + l, 2), round(h, 2), 'mur']); s += l
if G0 - 16 > s + .05: trav.append([round(s, 2), round(G0 - 16, 2), 2.5, 'mur'])
trav.append([round(max(s, G0 - 16), 2), round(G0 - .6, 2), 3.0, 'haut'])      # mur haut (fenêtre au milieu)
trav.append([round(G0 - .6, 2), round(G0, 2), 3.05, 'pilier'])
trav.append([round(G0, 2), round(G0 + 3.6, 2), 2.55, 'portail'])
trav.append([round(G0 + 3.6, 2), round(G0 + 4.2, 2), 3.05, 'pilier'])
trav.append([round(G0 + 4.2, 2), round(G0 + 5.0, 2), 2.45, 'retrait'])  # (retrait couvert de lierre, comme la planche)
trav.append([round(G0 + 5.0, 2), round(G0 + 5.6, 2), 3.05, 'pilier'])
s = G0 + 5.6
while s < cum[-1] - .05:
    l = min(rnd.uniform(7, 11), cum[-1] - s)
    if s < FLEURS: trav.append([round(s, 2), round(s + l, 2), round(rnd.uniform(2.25, 2.4), 2), 'bas'])
    else: h = min(2.7, max(2.3, h + rnd.choice((-.2, .2, 0)))); trav.append([round(s, 2), round(s + l, 2), round(h, 2), COURANT])
    s += l
# (2026-11-16, l'utilisateur, 3e précision : « le mur à droite de GO SLOW » = le tronçon le long de la corniche, du GO SLOW
# jusqu'au mur haut du portail) : mur uni de 3,2 m, une seule hauteur, sans plantes ni arbres derrière ; le portail et la
# suite gardent leurs fleurs
S_UNI = s_rue0 if SITE == 'go_slow' else -1
if SITE == 'go_slow':
    for tv in trav:
        if tv[1] <= S_UNI + .05 and tv[3] == 'mur': tv[2] = 3.2; tv[3] = 'uni'
# intérieur (îlot fermé par le complexe) et végétation derrière le mur
zone = Polygon(ligne + FERME).buffer(0)
def pt(s):
    q = L.interpolate(s); a = np.array(q.coords[0]); b = np.array(L.interpolate(min(s + .3, L.length)).coords[0])
    t = (b - a) / max(1e-6, np.linalg.norm(b - a)); n = np.array([-t[1], t[0]])
    if not zone.contains(Point(a + n * 1.0)): n = -n                  # n : vers l'intérieur
    return a, t, n
arbres, buissons, palmiers = [], [], []
s = 1.5
while s < L.length - 1.5:
    a, t, n = pt(s)
    for d, k0, k1 in ((1.6, 1.9, 2.3), (3.0, 2.2, 2.7)):              # deux rangs de haies (masse verte au-dessus du mur)
        q = a + n * (d + rnd.uniform(-.2, .2)) + t * rnd.uniform(-.4, .4)
        if zone.contains(Point(q)): buissons.append([*np.round(q, 2).tolist(), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(k0, k1), 2), rnd.choice(('tree_10', 'tree_11'))])
    if rnd.random() < .35:
        q = a + n * rnd.uniform(4.2, 5.5)
        if zone.contains(Point(q)): arbres.append([*np.round(q, 2).tolist(), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(.5, .62), 2)])
    if rnd.random() < .07:
        q = a + n * 3.8
        if zone.contains(Point(q)): palmiers.append([*np.round(q, 2).tolist(), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(.75, .95), 2)])
    s += rnd.uniform(1.5, 1.9)
# (2026-11-14) bâtiments de la carte (batiments.py) : le mur s'arrête dans leurs façades (0,3 m dedans) au lieu de les
# traverser, et rien n'est planté dans leur emprise (sinon les instances finissent sur les toits)
from shapely.ops import unary_union
# (2026-11-14, l'utilisateur : « les bâtiments à l'intérieur du mur doivent être supprimés » -> vider_ilot.py les retire de
# la tuile ; ceux de l'îlot et ceux que le mur traverse ne comptent donc plus)
_tous = [Polygon(q) for q in json.load(open(ICI / BATS))]
_ilot = Polygon(ligne + FERME).buffer(0)
BAT = unary_union([b for b in _tous if not (_ilot.contains(b.centroid) or b.intersects(L))])
exclus = []
for g in getattr(L.intersection(BAT), 'geoms', [L.intersection(BAT)]):
    if g.is_empty or g.length < .5: continue
    a_, b_ = sorted((L.project(Point(g.coords[0])), L.project(Point(g.coords[-1]))))
    exclus.append([round(a_ + .3, 2), round(b_ - .3, 2)])
print('mur coupé dans les bâtiments :', exclus)
loin = BAT.buffer(1.5)
arbres = [a for a in arbres if not loin.contains(Point(a[0], a[1]))]
buissons = [a for a in buissons if not loin.contains(Point(a[0], a[1]))]
palmiers = [a for a in palmiers if not loin.buffer(1.5).contains(Point(a[0], a[1]))]
# routes croisées ?
d = open(r'C:\dev\Casa\Donnees\routes.bin', 'rb').read(); p = 4
NN, NT = struct.unpack('<II', d[p:p + 8]); p += 8 + NN * 8; croise = 0
for _ in range(NT):
    A_, B_, Lg, Pr, SU, N = struct.unpack('<IIfBBH', d[p:p + 16]); p += 16
    pts = np.frombuffer(d[p:p + N * 8], '<f4').reshape(-1, 2); p += N * 8
    if N >= 2 and L.intersects(LineString(pts).buffer(Lg / 2)): croise += 1; print('  croise une chaussée (largeur %.1f m) près de' % Lg, np.round(pts[len(pts) // 2], 1))
json.dump({'_doc': __doc__.split('\n')[0], 'ligne': [np.round(q, 3).tolist() for q in ligne], 'travees': trav, 'exclus': exclus,
           'zone': [list(np.round(c, 2)) for c in zone.exterior.coords[:-1]]}, open(ICI / ('plan%s.json' % SUF), 'w'))
if S_UNI > 0:
    _loin = lambda a: L.project(Point(a[0], a[1])) > S_UNI + 3
    arbres = [a for a in arbres if _loin(a)]; buissons = [a for a in buissons if _loin(a)]; palmiers = [a for a in palmiers if _loin(a)]
INST = {'arbres': arbres, 'buissons': buissons, 'palmiers': palmiers}
if SITE != 'complexe':                                  # (l'enclos vidé : bâtiments-instances, mobilier, arbres de rue)
    INST['retirer'] = [{'sortes': ['*'], 'poly': [list(np.round(c, 2)) for c in zone.buffer(-.4).exterior.coords[:-1]]}]
json.dump(INST, open(ICI / ('instances%s.json' % SUF), 'w'))
print(len(trav), 'travées ;', len(arbres), 'arbres,', len(buissons), 'haies,', len(palmiers), 'palmiers ; chaussées croisées :', croise)
