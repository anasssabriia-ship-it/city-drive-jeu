"""Immeuble de bureaux de 8 niveaux, beige à bandeaux horizontaux en saillie (allèges filantes), cage d'escalier blanche
verticale en saillie à gauche, grandes verrières à grilles vertes au rez-de-chaussée, climatiseurs
(planche assets/zerktouni/planches/bureaux_vitrines.png). Élévation avant en haut au milieu : 19 px/m en largeur ; l'image
est prise d'en bas (les étages hauts y sont plus courts) : on remet des étages de 3,1 m avec une projection par étage
(plans av0..av9, même texture, chaque tranche de photo calée sur son étage). Côtés / arrière : vue en haut à droite."""
import math
SX = 19.0; X = lambda px: (px - 667) / SX
# repères verticaux (y de la planche -> z en m) : sol, haut du rez-de-chaussée, hauts des bandes de fenêtres, acrotère, cage
KN = [(575, 0.0), (456, 5.6), (391, 8.7), (332, 11.8), (275, 14.9), (223, 18.0), (174, 21.1), (129, 24.2), (86.5, 27.3),
      (57, 28.9), (50, 29.4)]
def Zk(py):
    for (pa, za), (pb, zb) in zip(KN, KN[1:]):
        if pb <= py <= pa: return za + (zb - za) * (pa - py) / (pa - pb)
    return KN[0][1] if py > KN[0][0] else KN[-1][1]
def seg(py):
    for i, ((pa, za), (pb, zb)) in enumerate(zip(KN, KN[1:])):
        if pb <= py <= pa: return i
    return 0
W = X(1065); Xt = X(732); D = 14.0; H = Zk(57); ZT = H - 1.1; ST = 0.7       # ST : saillie de la cage d'escalier
Y0, Y1 = 50, 575
TEXTURES = dict(avant=dict(rect=(667, Y0, 1065, Y1), l=W, h=H, px_m=24),
                cote=dict(quad=((1200, 87), (1367, 120), (1367, 445), (1200, 445)), l=D, h=H),
                mur=dict(rect=(1213, 150, 1245, 182), l=2.5, h=2.5))
PLANS = dict(cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(tex='cote', o=(W, D), d=(-1, 0), l=W / 2, z0=0, z1=H),      # vue arrière répétée 2 fois (pas d'étirement)
             cote_g=dict(tex='cote', o=(0, D), d=(0, -1), l=D, z0=0, z1=H))
for i, ((pa, za), (pb, zb)) in enumerate(zip(KN, KN[1:])):
    va, vb = (Y1 - pa) / (Y1 - Y0), (Y1 - pb) / (Y1 - Y0); sp = (zb - za) / (vb - va); z0 = za - va * sp
    PLANS['av%d' % i] = dict(tex='avant', o=(0, 0), d=(1, 0), l=W, z0=z0, z1=z0 + sp)
    PLANS['tw%d' % i] = dict(tex='avant', o=(0, -ST), d=(1, 0), l=W, z0=z0, z1=z0 + sp)
SOL = [(0, -ST), (Xt, -ST), (Xt, 0), (W, 0), (W, D), (0, D)]
MURS = []
for i in range(9):
    MURS.append(dict(sol=SOL, z0=KN[i][1], z1=KN[i + 1][1], plans=['tw%d' % i, None, 'av%d' % i, 'cote', 'arriere', 'cote_g'],
                     toit=dict(z=ZT) if i == 8 else None))
MURS.append(dict(sol=[(0, -ST), (Xt, -ST), (Xt, 4.5), (0, 4.5)], z0=H, z1=KN[-1][1], plans=['tw9', None, None, None],
                 toit=dict(z=H + 0.05, acrotere=False, mat='beton')))                      # haut de la cage d'escalier
# rez-de-chaussée : verrières, entrée de l'immeuble, entrée de la cage
def r0(x0, y0, x1, y1, p): return (X(x0), Zk(y1), X(x1), Zk(y0), p)
RELIEFS = dict(av0=[r0(865, 460, 910, 575, -0.3), r0(922, 460, 992, 575, -0.3), r0(1007, 460, 1060, 575, -0.3),
                    r0(742, 506, 838, 575, -0.45), r0(752, 460, 780, 482, -0.25)],
               tw0=[r0(675, 463, 717, 575, -0.6)])
# allèges filantes en saillie (bande grise entre deux rangs de fenêtres) et acrotère
RANGS = [(391, 420), (332, 355), (275, 295), (223, 249), (174, 193), (129, 146), (86.5, 101)]   # (haut, bas) des fenêtres
DALLES = []
for k, (yh, yb) in enumerate(RANGS, start=1):
    bas = 456 if k == 1 else RANGS[k - 2][0]
    DALLES.append(dict(chemin=[(Xt, 0), (W, 0)], z=Zk(yb), ep=Zk(yb) - Zk(bas), saillie=0.5, plan='av%d' % k))
DALLES.append(dict(chemin=[(Xt, 0), (W, 0)], z=H, ep=H - Zk(86.5), saillie=0.5, plan='av8'))
# marquise blanche au-dessus de l'entrée
DALLES.append(dict(chemin=[(X(742), 0), (X(792), 0)], z=Zk(487), ep=Zk(487) - Zk(507), saillie=0.6, plan='av0'))
COULEURS = dict(toit=(0.45, 0.43, 0.4), blanc=(0.8, 0.8, 0.78))
CLIMS = [(890, 907, 92, 110), (767, 785, 279, 295), (825, 842, 290, 305), (1012, 1030, 292, 307), (1032, 1052, 292, 307),
         (1037, 1052, 357, 370), (890, 907, 415, 430)]
OBJETS = [('boite', 8.0, 6.0, 2.4, 2.0, ZT, 1.8), ('boite', 7.94, 5.94, 2.52, 2.12, ZT + 1.8, 0.08, 'beton'),
          ('cylindre', 14.0, 9.0, 0.7, ZT, 1.5, 'metal'), ('antenne', 4.0, 8.0, ZT, 3.5)]

def EXTRA(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']
    for (x0, x1, y0, y1) in CLIMS:                     # climatiseurs accrochés aux allèges (photo sur la face avant)
        pl = 'av%d' % seg((y0 + y1) / 2); a, b = X(x0), X(x1); zb, zh = Zk(y1), Zk(y0); yf, yr = -0.8, -0.5
        face_plan([(a, yf, zb), (b, yf, zb), (b, yf, zh), (a, yf, zh)], pl, np.array([0, -1, 0.0]))
        for (p, q, n) in (((a, yr), (a, yf), (-1, 0)), ((b, yf), (b, yr), (1, 0))):
            face([(*p, zb), (*q, zb), (*q, zh), (*p, zh)], 'blanc', None, np.array([n[0], n[1], 0.0]))
        face([(a, yr, zh), (b, yr, zh), (b, yf, zh), (a, yf, zh)], 'blanc', None, np.array([0, 0, 1.0]))
        face([(a, yr, zb), (b, yr, zb), (b, yf, zb), (a, yf, zb)], 'blanc', None, np.array([0, 0, -1.0]))

# ---- vraies fenêtres (passe d'affinage) : relevées sur la planche (façade, cage d'escalier) et détectées sur la vue arrière
import json as _js, os as _os
HEROS = 'd'
COLS = [(742, 768), (787, 829), (836, 872), (877, 909), (922, 954), (963, 994), (1016, 1049)]
# état de chaque fenêtre relevé sur la photo (rangée k = 1 en bas .. 7 en haut ; colonnes de gauche à droite ;
# 'v' = vitrée, nombre = part du haut fermée par le volet roulant blanc)
ETATS = {7: [.5, .4, 'v', 'v', .4, .3, .3], 6: [.6, .85, .85, .85, .3, .3, .3], 5: [.85, .85, .3, .85, .3, .3, 'v'],
         4: ['v', 'v', 'v', 'v', .4, .5, .7], 3: ['v', .75, .75, .75, .25, .3, .25], 2: ['v', 'v', 'v', 'v', .55, .4, 'v'],
         1: ['v', 'v', 'v', 'v', .3, .3, .25]}
OUVERTURES = {}
for k, (yh, yb) in enumerate(RANGS, start=1):
    lst = []
    for j, (a, b) in enumerate(COLS):
        o = dict(u0=X(a) + 0.05, u1=X(b) - 0.05, z0=Zk(yb + 2), z1=Zk(yh - 1))
        e = ETATS[k][j]
        if e != 'v': o.update(etat='roulant', volet=e, c_volet=(0.8, 0.78, 0.74))
        lst.append(o)
    OUVERTURES['av%d' % k] = dict(auto=False, ajouter=lst, profondeur=0.25)
for (y0, y1) in ((92, 120), (137, 165), (184, 211), (232, 262), (285, 315), (344, 376), (404, 441)):
    pl = 'tw%d' % seg((y0 + y1) / 2); OUVERTURES.setdefault(pl, dict(auto=False, ajouter=[]))
    OUVERTURES[pl]['ajouter'].append(dict(u0=X(684), u1=X(711), z0=Zk(y1), z1=Zk(y0)))
_J = 'C:/dev/game/assets/zerktouni/textures/bureaux_vitrines/cote.ouv.json'
_O = _js.load(open(_J)) if _os.path.exists(_J) else []
_O = [o for o in _O if o['v1'] - o['v0'] < 0.08] + [dict(u0=0.555, u1=0.6, v0=0.255, v1=0.3), dict(u0=0.655, u1=0.72, v0=0.255, v1=0.3)]
def _liste(L):
    return [dict(u0=o['u0'] * L, u1=o['u1'] * L, z0=o['v0'] * H, z1=o['v1'] * H) for o in _O]
OUVERTURES['cote'] = dict(auto=False, ajouter=_liste(D))
OUVERTURES['cote_g'] = dict(auto=False, ajouter=[o for o in _liste(D) if o['u0'] > ST + 0.3])
OUVERTURES['arriere'] = dict(auto=False, ajouter=_liste(W / 2) + [dict(o, u0=o['u0'] + W / 2, u1=o['u1'] + W / 2) for o in _liste(W / 2)])
# édicule haut (cage d'ascenseur / escalier) dépassant du toit à l'arrière gauche, comme sur la vue arrière de la planche
OBJETS += [('boite', 0.0, D - 4.5, 4.2, 4.5, ZT, 4.2), ('boite', -0.05, D - 4.55, 4.3, 4.6, ZT + 4.2, 0.12, 'beton')]

# ---- fenêtres « simples » (faces peu vues ou très répétées) : baie en creux + vitre sombre + meneau + appui, volet roulant
# peint (aplat) ; beaucoup plus légères que les menuiseries complètes, pour rester sous 25 000 faces
def _base(pl, u, z):
    p = 0.0
    for r_ in RELIEFS.get(pl, []):
        if r_[0] <= u <= r_[2] and r_[1] <= z <= r_[3]: p = r_[4]
    return p
def poser_simples(S_):
    out = []
    for pl, L_ in S_.items():
        for w in L_:
            b = _base(pl, (w['u0'] + w['u1']) / 2, (w['z0'] + w['z1']) / 2); out.append((pl, w, b))
    for (pl, w, b) in out: RELIEFS.setdefault(pl, []).append((w['u0'], w['z0'], w['u1'], w['z1'], b - 0.22))
    return out
def EXTRA_SIMPLES(k, poses):
    np = k['np']; face = k['face']; ba = k['boite_axe']
    for (pl, w, b) in poses:
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        P = lambda u, dp: o + d * u + n * dp
        zv = w['z1'] - w.get('volet', 0.0) * (w['z1'] - w['z0'])
        A, B = P(w['u0'], b - 0.2), P(w['u1'], b - 0.2); n3 = np.array([n[0], n[1], 0])
        if zv > w['z0'] + 0.02: face([(*A, w['z0']), (*B, w['z0']), (*B, zv), (*A, zv)], 'verre', None, n3)
        if zv < w['z1'] - 0.02: face([(*A, zv), (*B, zv), (*B, w['z1']), (*A, w['z1'])], w.get('mat', 'volet'), None, n3)
        cm = P((w['u0'] + w['u1']) / 2, b - 0.17); ba(cm - d * 0.025, cm + d * 0.025, w['z0'], zv, 0.05, 'blanc')
        ba(P(w['u0'] - 0.05, b + 0.05), P(w['u1'] + 0.05, b + 0.05), w['z0'] - 0.06, w['z0'], 0.14, 'beton')
# côtés et arrière (fenêtres très répétées) : fenêtres légères
COULEURS.update(volet=(0.8, 0.78, 0.74), verre=(0.12, 0.15, 0.18))
POSES = poser_simples({pl: OUVERTURES.pop(pl)['ajouter'] for pl in ('cote', 'cote_g', 'arriere')})
_EX0 = EXTRA
def EXTRA(k): _EX0(k); EXTRA_SIMPLES(k, POSES)
