"""Immeuble blanc d'angle de 9 niveaux : angle arrondi (rayon 4,7 m) à balcons courbes, bandeaux filants, balconnets,
toit-terrasse couvert d'une dalle en porte-à-faux sur poteaux, aile droite plus basse (joint creux) avec enseigne bleue
inclinée et pylône télécom, café vitré au rez-de-chaussée avec auvents blancs festonnés qui tournent l'angle
(planche assets/zerktouni/planches/angle_cafe.png). Élévation avant en haut à droite : 13,5 px/m.
Façade latérale (rue de gauche) = partie gauche de l'élévation en miroir ; arrière = vue arrière (en bas à droite)."""
import math
S = 13.5; X = lambda px: (px - 940) / S; Z = lambda py: (501 - py) / S; U = lambda px: (px - 924) / S   # U : abscisse dans le plan 'avant'
W = X(1381); R = X(1004); XA = X(1174); D = R + (1170 - 1004) / S
H1 = Z(112); H2 = Z(119); ZT1 = H1 - 1.1; ZT2 = H2 - 1.1; ZC = Z(92); EPC = Z(92) - Z(101)
LR = 15.0                                            # largeur de la vraie façade arrière (vue arrière, à l'échelle)
us = lambda px: (1170 - px) / S                     # abscisse dans le plan 'cote_g' (élévation en miroir)
TEXTURES = dict(avant=dict(rect=(924, 92, 1381, 501), l=U(1381), h=Z(92)),
                cote_g=dict(rect=(1004, 92, 1170, 501), l=D - R, h=Z(92), u_noeuds=[(1, 0), (0, 1)]),
                arriere=dict(quad=((1169, 640), (1321, 579), (1321, 897), (1169, 872)), l=LR, h=H1,
                             u_noeuds=[(0, 0), (0.40, 0.46), (0.53, 0.465), (1, 1)]),     # (bande d'ombre du flanc de la cage retirée)
                flanc=dict(quad=((1326, 592), (1406, 632), (1406, 770), (1326, 752)), l=D, h=H2),   # mur mitoyen droit (aveugle)
                mur=dict(rect=(1345, 640, 1395, 700), l=2.5, h=2.5))
PLANS = dict(avant=dict(o=(X(924), 0), d=(1, 0), l=U(1381), z0=0, z1=Z(92)),
             cote_g=dict(o=(0, D), d=(0, -1), l=D - R, z0=0, z1=Z(92)),
             cote=dict(tex='flanc', o=(W, 0), d=(0, 1), l=D, z0=0, z1=H2),
             arriere=dict(o=(XA, D), d=(-1, 0), l=LR, z0=0, z1=H1),
             mur_a=dict(tex='mur', o=(W, D), d=(-1, 0), l=2.5, z0=0, z1=2.5))
ARC = [(R + R * math.cos(math.radians(a)), R + R * math.sin(math.radians(a))) for a in range(180, 271, 6)]
MURS = [dict(sol=[(R, 0), (XA, 0), (XA, D), (XA - LR, D), (0, D)] + ARC[:-1], z0=0, z1=H1,
             plans=['avant', None, 'arriere', 'mur_a', 'cote_g'] + ['avant'] * (len(ARC) - 1), toit=dict(z=ZT1)),
        dict(sol=[(XA, 0), (W, 0), (W, D), (XA, D)], z0=0, z1=H2, plans=['avant', 'cote', 'mur_a', None], toit=dict(z=ZT2))]

# ---- creux : fenêtres, café, joint entre le corps principal et l'aile
COLS_A = [(1006, 1038), (1049, 1079), (1090, 1120), (1131, 1163)]
ROWS_A = [(142, 162), (183, 202), (223, 243), (264, 283), (305, 324), (345, 365), (386, 405)]
COLS_B = [(1190, 1215), (1226, 1255), (1270, 1290), (1310, 1333), (1345, 1360)]
ROWS_B = [(144, 158), (183, 200), (224, 242), (264, 283), (305, 323), (345, 364), (385, 403), (421, 430)]
RA = [(U(1004), 0, U(1381), Z(441), -0.35), (U(1172), Z(431), U(1188), H2, -0.35)]
RG = [(0, 0, D - R, Z(441), -0.35)]
FA_, FG_ = [], []
for (a, b) in COLS_A:
    for (t, bo) in ROWS_A:
        FA_.append((a, t, b, bo)); FG_.append(dict(u0=us(b), z0=Z(bo), u1=us(a), z1=Z(t)))
for (a, b) in COLS_B:
    for (t, bo) in ROWS_B: FA_.append((a, t, b, bo))
# arrière (vue arrière, u = part de LR) : annexe basse de 2 niveaux en saillie, cage d'escalier claire en saillie au-dessus
RR = [(0, 0, 0.5 * LR, 0.32 * H1, 4.0), (0.25 * LR, 0.32 * H1, 0.46 * LR, H1, 1.6)]
RELIEFS = dict(avant=RA, cote_g=RG, arriere=RR)

# ---- bandeaux filants, balcons courbes de l'angle, balconnets
YS = [165, 205, 246, 286, 327, 368, 408]
ARC_B = [(0, R + 0.5)] + ARC + [(R + 0.5, 0)]
DALLES, GARDE_CORPS, GC_L = [], [], []
for y in YS:
    z = Z(y)
    DALLES.append(dict(chemin=[(R, 0), (XA, 0)], z=z, ep=0.12, saillie=0.15, plan='avant'))
    DALLES.append(dict(chemin=[(0, D - 0.2), (0, R)], z=z, ep=0.12, saillie=0.15, plan='cote_g'))
    DALLES.append(dict(chemin=ARC_B, z=z, ep=0.22, saillie=1.1, plan='avant'))
    GARDE_CORPS.append(dict(chemin=[(-1.05, R + 0.5)] + [(R + (R + 1.05) * math.cos(math.radians(t)), R + (R + 1.05) * math.sin(math.radians(t)))
                                                       for t in range(180, 271, 15)] + [(R + 0.5, -1.05)], z=z, h=1.0))   # (garde-corps : 11 segments, plus léger)
    for (a, b) in ((1004, 1040), (1129, 1165)):
        xa, xb = X(a), X(b)
        DALLES.append(dict(chemin=[(xa, 0), (xb, 0)], z=z, ep=0.14, saillie=0.45, plan='avant'))
        GC_L.append(dict(chemin=[(xa + 0.03, 0), (xa + 0.03, -0.42), (xb - 0.03, -0.42), (xb - 0.03, 0)], z=z, h=0.9))
        ya, yb = D - us(b), D - us(a)                  # même balconnet sur la façade latérale (miroir)
        if yb > D - 0.1 or ya < R - 0.1: continue
        DALLES.append(dict(chemin=[(0, yb), (0, max(R, ya))], z=z, ep=0.14, saillie=0.45, plan='cote_g'))
        GC_L.append(dict(chemin=[(0, yb - 0.03), (-0.42, yb - 0.03), (-0.42, ya + 0.03), (0, ya + 0.03)], z=z, h=0.9))
# dalle de couverture du toit-terrasse en porte-à-faux (sur l'angle et les deux rues)
R_IN = R - 1.6
ARC_IN = [(R + R_IN * math.cos(math.radians(a)), R + R_IN * math.sin(math.radians(a))) for a in range(180, 271, 6)]
DALLES.append(dict(chemin=ARC_IN + [(X(1158), 1.6)], z=ZC, ep=EPC, saillie=2.2, plan='avant'))
DALLES.append(dict(chemin=[(1.6, 12.5), (1.6, R)], z=ZC, ep=EPC, saillie=2.2, plan='cote_g'))
GARDE_CORPS.append(dict(chemin=[(R, 0.12), (X(1160), 0.12)], z=H1, h=0.9))
GARDE_CORPS.append(dict(chemin=[(XA + 0.2, 0.12), (X(1228), 0.12)], z=H2, h=0.8))

AUVENTS = [dict(plan='avant', u0=U(986), u1=U(1092), zh=Z(441), zb=Z(458), saillie=1.6, joue=Z(458) - Z(466)),
           dict(plan='avant', u0=U(1234), u1=U(1380), zh=Z(441), zb=Z(458), saillie=1.6, joue=Z(458) - Z(466)),
           dict(plan='avant', u0=U(1092), u1=U(1234), zh=Z(441), zb=Z(446), saillie=0.4, joue=Z(446) - Z(454)),
           dict(plan='cote_g', u0=0.3, u1=D - R - 0.02, zh=Z(441), zb=Z(458), saillie=1.6, joue=Z(458) - Z(466))]
COULEURS = dict(toit=(0.5, 0.5, 0.48), acier=(0.55, 0.56, 0.58), bleu=(0.03, 0.08, 0.4), blanc=(0.82, 0.82, 0.8),
                toile=(0.8, 0.78, 0.72))
OBJETS = [('boite', 9.0, 10.0, 3.2, 3.0, ZT1, 2.8), ('boite', 8.94, 9.94, 3.32, 3.12, ZT1 + 2.8, 0.08, 'beton'),
          ('boite', 22.0, 11.0, 2.6, 2.4, ZT2, 2.2), ('cylindre', 14.0, 12.5, 0.8, ZT1, 1.6, 'blanc')]
POTEAUX = [X(981), X(1022), X(1065), X(1110), X(1151)]
CLIMS = [(1204, 1217, 155, 167), (1226, 1240, 155, 167), (1190, 1204, 196, 210), (1215, 1229, 196, 210),
         (1317, 1331, 239, 251), (1004, 1013, 355, 365), (1122, 1131, 392, 403)]

def EXTRA(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']; ba = k['boite_axe']; up = np.array([0, 0, 1.0])
    def barre(p, q, w=0.08, m='acier'):
        p, q = np.array(p, float), np.array(q, float); e = q - p; e /= np.linalg.norm(e)
        a = np.cross(e, up) if abs(e[2]) < 0.9 else np.cross(e, np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(e, a)
        c = [(a + b) * w / 2, (-a + b) * w / 2, (-a - b) * w / 2, (a - b) * w / 2]
        for i in range(4): face([p + c[i], q + c[i], q + c[(i + 1) % 4], p + c[(i + 1) % 4]], m, None, c[i] + c[(i + 1) % 4])
    # poteaux sous la dalle du toit-terrasse
    for x in POTEAUX: ba((x - 0.15, 0.25), (x + 0.15, 0.25), H1, ZC - EPC, 0.3, 'beton')
    for y in (8.0, 12.0): ba((0.1, y), (0.4, y), H1, ZC - EPC, 0.3, 'beton')
    # auvent festonné qui tourne l'angle (même photo projetée)
    zh, zb, s, j = Z(441), Z(458), 1.6, Z(458) - Z(466)
    P = [np.array(p, float) for p in ARC]; Q = [np.array(q) for q in k['decaler'](ARC, s, ferme=False)]
    for i in range(len(P) - 1):
        a, b, c, d = P[i], P[i + 1], Q[i + 1], Q[i]; n2 = k['normale_ext'](a, b)
        nh = np.array([n2[0], n2[1], s / (zh - zb)])
        face_plan([(*a, zh), (*b, zh), (*c, zb), (*d, zb)], 'avant', nh)
        face([(*a, zh - 0.015), (*b, zh - 0.015), (*c, zb - 0.015), (*d, zb - 0.015)], 'toile', None, -nh)
        face_plan([(*d, zb - j), (*c, zb - j), (*c, zb), (*d, zb)], 'avant', np.array([n2[0], n2[1], 0]))
    # enseigne bleue inclinée devant l'attique de l'aile (contour relevé sur l'élévation)
    def pt(px, py):
        t = (Z(py) - Z(138)) / (Z(124) - Z(138)); return (X(px), -1.2 + 1.0 * t, Z(py))
    cont = [pt(1224, 136), pt(1372, 138), pt(1375, 137), pt(1310, 126), pt(1231, 124)]
    face_plan(cont, 'avant', np.array([0, -1.0, 1.0])); face(cont, 'bleu', None, np.array([0, 1.0, -1.0]))
    for x in (X(1245), X(1340)): ba((x - 0.03, -1.0), (x + 0.03, 0.0), Z(132), Z(130), 0.06, 'metal')
    # climatiseurs (photo sur la face avant)
    for (x0, x1, y0, y1) in CLIMS:
        a, b, zb_, zh_ = X(x0), X(x1), Z(y1), Z(y0); yf = -0.32
        face_plan([(a, yf, zb_), (b, yf, zb_), (b, yf, zh_), (a, yf, zh_)], 'avant', np.array([0, -1, 0.0]))
        for (xx, sg) in ((a, -1), (b, 1)): face([(xx, 0, zb_), (xx, yf, zb_), (xx, yf, zh_), (xx, 0, zh_)], 'blanc', None, np.array([sg, 0, 0.0]))
        face([(a, 0, zh_), (b, 0, zh_), (b, yf, zh_), (a, yf, zh_)], 'blanc', None, up)
    # pylône télécom en treillis sur le toit de l'aile
    cx, cy, z0, zt, zm = X(1331), 4.0, ZT2, Z(53), Z(15)
    def coin(i, z):
        f = (z - z0) / (zt - z0); h = 1.15 * (1 - f) + 0.35 * f; sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[i]
        return (cx + sx * h, cy + sy * h, z)
    N = 6; zs = [z0 + (zt - z0) * i / N for i in range(N + 1)]
    for i in range(4): barre(coin(i, z0), coin(i, zt), 0.1)
    for n in range(N + 1):
        for i in range(4): barre(coin(i, zs[n]), coin((i + 1) % 4, zs[n]), 0.06)
    for n in range(N):
        for i in range(4):
            barre(coin(i, zs[n]), coin((i + 1) % 4, zs[n + 1]), 0.05); barre(coin((i + 1) % 4, zs[n]), coin(i, zs[n + 1]), 0.05)
    barre((cx, cy, zt), (cx, cy, zm), 0.12)
    for ang in (90, 210, 330):
        a = math.radians(ang); px, py = cx + 0.5 * math.cos(a), cy + 0.5 * math.sin(a); t = np.array([-math.sin(a), math.cos(a)]) * 0.18
        ba((px - t[0], py - t[1]), (px + t[0], py + t[1]), Z(50), Z(22), 0.12, 'blanc')
        barre((cx, cy, Z(30)), (px, py, Z(30)), 0.05); barre((cx, cy, Z(45)), (px, py, Z(45)), 0.05)

# ---- vraies fenêtres (passe d'affinage) : positions relevées, état (volet roulant) pris sur la détection automatique
import json as _js, os as _os
HEROS = 'g'
_T = 'C:/dev/game/assets/zerktouni/textures/angle_cafe/'
_J = _js.load(open(_T + 'avant.ouv.json')) if _os.path.exists(_T + 'avant.ouv.json') else []
LA_ = U(1381); HA_ = Z(92)
def _etat(u0, z0, u1, z1):
    for o in _J:
        a, b, c, d = o['u0'] * LA_, o['u1'] * LA_, o['v0'] * HA_, o['v1'] * HA_
        if a < (u0 + u1) / 2 < b and c < (z0 + z1) / 2 < d and o['etat'] == 'roulant':
            return dict(etat='roulant', volet=max(0.35, min(0.8, o['volet'])), c_volet=tuple(o['c_volet']))
    return {}
FA = []
for (a, t, b, bo) in FA_:
    o = dict(u0=U(a), z0=Z(bo), u1=U(b), z1=Z(t)); o.update(_etat(o['u0'], o['z0'], o['u1'], o['z1'])); FA.append(o)
FG = [dict(u0=us(b), z0=Z(bo), u1=us(a), z1=Z(t), **_etat(U(a), Z(bo), U(b), Z(t))) for (a, t, b, bo) in FA_ if a < 1170]
# arrière : baies relevées sur la texture redressée (480 x 922 px) : u = x / 480 * LR, z = (1 - y / 922) * H1
def _fr(x0, y0, x1, y1): return dict(u0=x0 / 480 * LR, u1=x1 / 480 * LR, z0=(1 - y1 / 922) * H1, z1=(1 - y0 / 922) * H1)
FR = [_fr(168, y0, 202, y1) for (y0, y1) in ((75, 108), (195, 252), (312, 368), (432, 488), (553, 605))] +      [_fr(258, y0, 290, y1) for (y0, y1) in ((57, 107), (177, 228), (293, 345), (415, 468), (537, 590), (657, 708))] +      [_fr(150, 668, 186, 715), _fr(25, 832, 55, 915), _fr(100, 832, 126, 915), _fr(150, 828, 188, 915)]
FM = [dict(u0=u, u1=u + 1.2, z0=z, z1=z + 1.4) for u in (3.5, 8.5, 12.5) for z in (6.0, 9.0, 12.0, 15.0, 18.0, 21.0)]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA), cote_g=dict(auto=False, ajouter=FG),
                  arriere=dict(auto=False, ajouter=FR), mur_a=dict(auto=False, ajouter=FM))
# volets roulants (la détection en voit peu) : comme sur la planche, volets beiges à moitié baissés une travée sur deux
# dans le corps principal, volets bruns sur presque toute l'aile
# état de CHAQUE fenêtre relevé sur la photo (rangées du haut vers le bas ; v = vitrée, nombre = part fermée par le volet)
ETATS = {1006: ['f', 'f', 'v', 'v', 'v', 'v', 'f'], 1049: ['v', 'v', 'v', 'f', 'v', .6, 'f'], 1090: ['v', .5, 'v', .5, 'v', 'v', 'v'],
         1131: ['f', 'f', 'v', 'v', .6, .7, 'f'], 1190: [.7, 'f', 'v', 'v', .5, 'v', .5, 'v'], 1226: [.7, 'f', 'f', 'f', 'f', 'f', 'f', 'v'],
         1270: [.7, 'f', 'v', 'v', .5, .5, .4, 'v'], 1310: [.7, 'f', 'v', 'f', 'f', 'f', 'f', 'v'], 1345: [.7, .3, 'v', .6, .6, .5, 'f', 'v']}
_RANG = {}
for (a_, b_) in COLS_A + COLS_B:
    for r_, (t_, bo_) in enumerate(ROWS_A if a_ < 1170 else ROWS_B): _RANG[(a_, t_)] = r_
def _volet(o, a, t=None):
    e = ETATS[a][_RANG[(a, t)]]
    if e == 'v' or e is None: o.update(etat='vitre', volet=0.0)
    else:
        c = (0.66, 0.6, 0.52) if (a < 1170 or _RANG[(a, t)] < 2) else (0.42, 0.35, 0.3)
        o.update(etat='roulant', volet=1.0 if e == 'f' else e, c_volet=c)
for o, (a, t, b, bo) in zip(FA, FA_): _volet(o, a, t)
for o, (a, t, b, bo) in zip(FG, [f for f in FA_ if f[0] < 1170]): _volet(o, a, t)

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
# menuiseries complètes : corps principal (rue avant) ; fenêtres légères : aile, rue de gauche, arrière
COULEURS.update(volet_b=(0.42, 0.35, 0.3), volet_c=(0.66, 0.6, 0.52), verre=(0.12, 0.15, 0.18))
def _leger(o): return dict(o, mat='volet_b' if o.get('c_volet') == (0.42, 0.35, 0.3) else 'volet_c', volet=o.get('volet', 0.0) if o.get('etat') == 'roulant' else 0.0)
# 2e passe : toutes les faces vues sur la planche (avant, rue de gauche, arrière) ont des fenêtres à leur vraie place.
# Vitrées -> menuiseries complètes ; à volet roulant -> modèle allégé (baie en creux avec la photo du volet au fond,
# coffre et glissières), pour tenir sous 25 000 triangles. mur_a (partie arrière absente de la planche) : fenêtres légères.
VOLETS = {pl: [o for o in L if o.get('etat') == 'roulant'] for pl, L in (('avant', FA), ('cote_g', FG))}
OUVERTURES = dict(avant=dict(auto=False, ajouter=[o for o in FA if o.get('etat') != 'roulant']),
                  cote_g=dict(auto=False, ajouter=[o for o in FG if o.get('etat') != 'roulant']),
                  arriere=dict(auto=False, ajouter=FR))
for pl, L in VOLETS.items(): RELIEFS[pl].extend([(o['u0'], o['z0'], o['u1'], o['z1'], -0.18) for o in L])
POSES = poser_simples(dict(mur_a=FM))
def _volets(k):
    np = k['np']; ba = k['boite_axe']
    for pl, L_ in VOLETS.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for w in L_:
            P = lambda u, t: o + d * u + n * t
            zc = w['z1'] - 0.14
            ba(P(w['u0'], -0.1), P(w['u1'], -0.1), zc, w['z1'], 0.12, 'blanc')
            for u in (w['u0'] + 0.025, w['u1'] - 0.025): ba(P(u - 0.02, -0.12), P(u + 0.02, -0.12), w['z0'], zc, 0.05, 'blanc')
            ba(P(w['u0'] - 0.05, 0.04), P(w['u1'] + 0.05, 0.04), w['z0'] - 0.05, w['z0'], 0.12, 'blanc')
_EX0 = EXTRA
def EXTRA(k): _EX0(k); EXTRA_SIMPLES(k, POSES); _volets(k)

# ---- 2e passe : portes-fenêtres MODÉLISÉES sur l'angle arrondi (une par étage, au milieu de l'arc, comme sur la planche)
# et « sourcils » en croissant au-dessus (casquette courbe qui suit l'arc)
_EX1 = EXTRA
def EXTRA(k):
    _EX1(k); np = k['np']; face = k['face']; ba = k['boite_axe']; up = np.array([0, 0, 1.0])
    C = np.array([R, R])
    for y in YS:
        z0 = Z(y); z1 = z0 + 2.25
        for ang in (225,):                                      # une porte-fenêtre au milieu de l'arc
            a = math.radians(ang); e = np.array([math.cos(a), math.sin(a)]); t = np.array([-e[1], e[0]])
            c = C + e * (R + 0.03)
            A, B = c - t * 0.75, c + t * 0.75
            face([(*A, z0), (*B, z0), (*B, z1), (*A, z1)], 'verre', None, np.array([e[0], e[1], 0]))
            for (p, q) in ((A, B),):
                ba(p + e * 0.03, q + e * 0.03, z1 - 0.07, z1, 0.06, 'blanc'); ba(p + e * 0.03, q + e * 0.03, z0, z0 + 0.06, 0.06, 'blanc')
            for f in (0.0, 0.5, 1.0):
                m = A + (B - A) * f; ba(m - t * 0.03 + e * 0.03, m + t * 0.03 + e * 0.03, z0, z1, 0.06, 'blanc')
            m = A + (B - A) * 0.5; ba(A + e * 0.03, B + e * 0.03, z0 + 1.0, z0 + 1.05, 0.05, 'blanc')
        # sourcil : croissant de 200° à 250°, saillie max 0,45 m, 8 cm d'épaisseur, juste sous la dalle du balcon du dessus
        zs = z1 + 0.25; N = 14; Pi, Po = [], []
        for i in range(N + 1):
            a = math.radians(196 + 58 * i / N); e = np.array([math.cos(a), math.sin(a)]); s_ = 0.45 * math.sin(math.pi * i / N)
            Pi.append(C + e * R); Po.append(C + e * (R + 0.02 + s_))
        for i in range(N):
            for zz, nn in ((zs, up), (zs - 0.08, -up)):
                face([(*Pi[i], zz), (*Pi[i + 1], zz), (*Po[i + 1], zz), (*Po[i], zz)], 'blanc', None, nn)
            e = (Po[i] + Po[i + 1]) / 2 - C
            face([(*Po[i], zs - 0.08), (*Po[i + 1], zs - 0.08), (*Po[i + 1], zs), (*Po[i], zs)], 'blanc', None, np.array([e[0], e[1], 0]))

# garde-corps des balconnets : main courante + lisse basse + 2 poteaux (léger)
_EX2 = EXTRA
def EXTRA(k):
    _EX2(k); ba = k['boite_axe']
    for g in GC_L:
        c = g['chemin']; z = g['z']
        for i in range(3):
            ba(c[i], c[i + 1], z + g['h'] - 0.05, z + g['h'], 0.05, 'metal'); ba(c[i], c[i + 1], z + 0.45, z + 0.48, 0.03, 'metal')
        for p in (c[1], c[2]): ba((p[0] - 0.02, p[1]), (p[0] + 0.02, p[1]), z, z + g['h'], 0.04, 'metal')
