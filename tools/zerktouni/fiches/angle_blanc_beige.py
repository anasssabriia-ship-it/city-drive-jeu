"""Immeuble d'angle blanc / beige (planche assets/bourgonne/planches/angle_blanc_beige.png) : rez-de-chaussée commercial
vitré (bandeau brun), 8 étages. Rue A (élévation de face) : aile blanche à loggias en arc (colonne de droite), colonne de
balcons, puis tour d'angle beige à bandeaux vitrés ; pan coupé ; rue B (vue « side / rear ») : aile beige (bande grise,
balcons en saillie) qui fait avec la rue A un angle d'environ 117°, terminée par un pignon beige plus bas à petites
fenêtres. Flanc gauche de l'aile blanche : vue trois-quarts gauche (quad). Cour : aucune vue -> enduit + fenêtres simples.
Élévation de face : 16,8 px/m (étage 3,0 m) ; vue de la rue B : 15,1 px/m."""
import math
S = 16.8; X = lambda px: (px - 145) / S; Zf = lambda py: (540 - py) / S
HB = Zf(79); HW = Zf(98)                                   # hauteurs : partie beige, aile blanche
LA = X(455); XS = X(308)                                   # rue A jusqu'au pan coupé ; séparation blanc / beige
LC = 1.85; LB = 24.3; LBB = 6.0; HBB = (1043 - 680) / 15.1  # pan coupé, aile B, pignon bas
DA = 24.0; DB = 12.0                                        # profondeurs : aile blanche, aile beige
c30 = (math.cos(math.radians(30)), math.sin(math.radians(30))); e = (math.cos(math.radians(63)), math.sin(math.radians(63)))
ni = (-e[1], e[0])                                          # normale intérieure de la rue B
P1 = (LA, 0.0); P2 = (LA + LC * c30[0], LC * c30[1])
P3 = (P2[0] + LB * e[0], P2[1] + LB * e[1]); P4 = (P3[0] + LBB * e[0], P3[1] + LBB * e[1])
Q3 = (P3[0] + DB * ni[0], P3[1] + DB * ni[1]); Q4 = (P4[0] + DB * ni[0], P4[1] + DB * ni[1])
t_ = (Q3[0] - XS) / e[0]; Q = (XS, Q3[1] - t_ * e[1])     # rencontre de la cour B avec le mur de l'aile blanche
UB = lambda px: (px - 905) / 15.1; ZB = lambda py: (1043 - py) / 15.1      # vue de la rue B
RETOUCHES = [(148, 476, 198, 540, 52, 0), (335, 488, 367, 540, -35, 0), (545, 492, 575, 540, 35, 0),     # palmiers en pot
             (1105, 1000, 1130, 1043, 35, 0),
             (160, 498, 186, 541, 28, 0), (220, 498, 228, 541, 22, 0)]      # traces (ombre du tronc) sur le mur blanc
TEXTURES = dict(avant=dict(rect=(145, 79, 455, 540), l=LA, h=HB),
                chanfrein=dict(rect=(455, 79, 482, 540), l=LC, h=HB),
                rue_b=dict(rect=(905, 630, 1275, 1043), l=LB, h=HB),
                bout=dict(rect=(1275, 680, 1365, 1043), l=LBB, h=HBB),
                cote_g=dict(quad=((100, 808), (200, 686), (200, 1035), (100, 1035)), l=DA, h=HW),
                mur=dict(rect=(1300, 800, 1350, 850), l=2.5, h=2.5),
                murblanc=dict(rect=(229, 160, 247, 230), l=1.2, h=4.0))
def tuile(o, d, tex='mur', l=2.5, h=2.5): return dict(tex=tex, o=o, d=d, l=l, z0=0, z1=h)
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=LA, z0=0, z1=HB),
             chanfrein=dict(o=P1, d=c30, l=LC, z0=0, z1=HB),
             rue_b=dict(o=P2, d=e, l=LB, z0=0, z1=HB),
             bout=dict(o=P3, d=e, l=LBB, z0=0, z1=HBB),
             cote_g=dict(o=(0, DA), d=(0, -1), l=DA, z0=0, z1=HW),
             cour_b=tuile(Q3, (-e[0], -e[1])), bout_b=tuile(Q4, (-e[0], -e[1])), bout_c=tuile(P4, ni),
             cour_ae=tuile((XS, 0), (0, 1), 'murblanc', 1.2, 4.0), cour_a=tuile((XS, DA), (-1, 0), 'murblanc', 1.2, 4.0),
             mitoyen=tuile((XS, DA), (0, -1)))
# flanc gauche de l'aile blanche en redans (vue trois-quarts gauche) : 6 modules de 4 m, facette biaise de 0,7 m + retour
ZIG, PZ = [], []
for k_ in range(6):
    ZIG += [(-0.7, DA - 4.0 * (k_ + 1))] + ([(0.0, DA - 4.0 * (k_ + 1))] if k_ < 5 else []); PZ += ['cote_g', None]
MURS = [dict(sol=[(0, 0), (XS, 0), (XS, DA), (0, DA)] + ZIG, z0=0, z1=HW, plans=['avant', 'cour_ae', 'cour_a'] + PZ, toit=dict(z=HW - 0.8)),
        dict(sol=[(XS, 0), P1, P2, P3, Q3, Q], z0=0, z1=HB, plans=['avant', 'chanfrein', 'rue_b', None, 'cour_b', 'mitoyen'], toit=dict(z=HB - 0.8)),
        dict(sol=[P3, P4, Q4, Q3], z0=0, z1=HBB, plans=['bout', 'bout_c', 'bout_b', None], toit=dict(z=HBB - 0.6))]
COULEURS = dict(toit=(0.6, 0.58, 0.55), volet_b=(0.86, 0.84, 0.8))
# ---- rue A : loggias en arc (colonne blanche), retrait blanc, rez-de-chaussée vitré
AT = [121, 173, 225, 275, 327, 379, 429]                     # sommets des arcs (px)
AU0, AU1 = X(250), X(293); RARC = (AU1 - AU0) / 2
RA = [(X(298), Zf(460), XS, HW, -1.0)]                       # retrait blanc entre l'aile et la colonne de balcons
for t in AT: RA.append((AU0, Zf(t + 40), AU1, Zf(t), -1.2))
RA += [(X(218), 0, X(270), Zf(470), -0.3), (X(340), 0, LA, Zf(470), -0.35), (0, Zf(470), XS, Zf(460), 0.0)]
RELIEFS = dict(avant=RA, chanfrein=[(0, 0, LC, Zf(470), -0.35)], rue_b=[(0, 0, UB(1235), ZB(985), -0.35)])
# balcons de la colonne beige (rue A) : dalles + garde-corps
BT = [147, 194, 248, 295, 346, 396, 444]
DALLES = [dict(chemin=[(X(333), 0), (X(368), 0)], z=Zf(t), ep=0.25, saillie=1.0, plan='avant', gc=dict(h=0.95)) for t in BT]
DALLES += [dict(chemin=[(0, 0), (LA, 0)], z=Zf(458), ep=Zf(472) - Zf(458) + 0.0, saillie=0.35, plan='avant')]   # bandeau brun
OBJETS = [('boite', 3.0, 8.0, 3.0, 3.0, HW - 0.8, 2.2), ('parabole', X(268), 1.0, HW - 0.8, 0), ('boite', 18.0, 10.0, 3.0, 3.0, HB - 0.8, 2.4)]

def _arcs(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']
    for t in AT:
        zc = Zf(t) - RARC; uc = (AU0 + AU1) / 2; zt = Zf(t); n = 14
        A = [(uc + RARC * math.cos(math.pi * j / n), zc + RARC * math.sin(math.pi * j / n)) for j in range(n + 1)]   # de droite à gauche
        P = lambda u, z, dp=0.0: (u, -dp, z)
        for j in range(n):
            (u1, z1), (u2, z2) = A[j], A[j + 1]
            cu = AU1 if j < n // 2 else AU0                                     # coin du tympan
            face_plan([P(cu, zt), P(u1, z1), P(u2, z2)], 'avant', np.array([0, -1, 0.0]))
            face([P(u1, z1), P(u2, z2), P(u2, z2, -1.2), P(u1, z1, -1.2)], 'murblanc', None, np.array([uc - (u1 + u2) / 2, 0, zc - (z1 + z2) / 2]))

# ---- rue B : loggia centrale en creux et balcons en saillie de la colonne de droite (vue de la rue B)
RT_B = [655 + 47.5 * k for k in range(7)]                    # hauts des fenêtres par étage (px de la vue rue B)
# loggias de la rue B relevées sur la texture redressée 'rue_b' (777 x 878 px) : en creux de 1,1 m
tb = lambda x0, y0, x1, y1: (x0 / 777 * LB, (1 - y1 / 878) * HB, x1 / 777 * LB, (1 - y0 / 878) * HB)
R57 = [(232, 320), (335, 425), (440, 525), (540, 625), (650, 725)]                 # étages 3 à 7 (px)
LOGB = [tb(220, 47, 278, 118), tb(222, 145, 292, 222), tb(502, 65, 650, 150), tb(502, 165, 650, 245)]
LOGB += [tb(a, y0, b, y1) for (a, b) in ((140, 178), (245, 292), (585, 650), (380, 430)) for (y0, y1) in R57]
LOGB += [tb(710, y0, 770, y1) for (y0, y1) in ((75, 160), (165, 255), (265, 355), (360, 445)) + tuple(R57[2:])]
RELIEFS['rue_b'] += [(*r, -1.1) for r in LOGB]
def prof_b(u, z):
    return 1.1 if any(r[0] <= u <= r[2] and r[1] <= z <= r[3] for r in LOGB) else 0.0
DALLES += [dict(chemin=[(P2[0] + UB(1243) * e[0], P2[1] + UB(1243) * e[1]), (P2[0] + UB(1273) * e[0], P2[1] + UB(1273) * e[1])],
                z=ZB(t + 42), ep=0.25, saillie=1.0, plan='rue_b', gc=dict(h=0.95)) for t in RT_B]

# ---- vraies fenêtres (relevées à la grille, px de la planche)
HEROS = 'd'
def fa(x0, y0, x1, y1, **kw): o = dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0)); o.update(kw); return o
R1 = [(133, 155), (184, 207), (236, 258), (286, 309), (336, 360), (389, 410), (438, 458)]
FAV = [fa(149, a, 164, b) for (a, b) in R1]                                      # colonne étroite
for i, (a, b) in enumerate(R1):                                                    # fenêtres larges (doubles un étage sur deux)
    FAV += [fa(187, a, 225, b)] if i % 2 == 0 else [fa(187, a, 202, b), fa(211, a, 225, b)]
FAV += [fa(258, t + 12, 285, t + 36) for t in AT]                                 # au fond des loggias en arc
FAV += [dict(u0=X(337), u1=X(362), z0=Zf(t) + 0.02, z1=Zf(t) + 2.1) for t in BT]  # portes-fenêtres des balcons
RT = [(107, 129), (160, 179), (208, 230), (259, 280), (309, 330), (360, 382), (410, 432)]
FAV += [fa(413, a, 455, b, **(dict(etat='roulant', volet=1.0, c_volet=(0.88, 0.86, 0.82)) if a == 160 else {})) for (a, b) in RT] + [fa(379, a, 394, b) for (a, b) in RT]   # tour d'angle : bandeaux vitrés + petites
# fenêtres de la rue B relevées une à une sur la texture redressée (x0, y0, x1, y1, part fermée par le volet)
_FB = [(3, 40, 50, 92, 0), (80, 52, 113, 95, 0), (155, 58, 195, 105, 0), (228, 85, 262, 110, 0), (308, 68, 340, 112, 0), (380, 75, 410, 118, 0),
       (443, 80, 483, 122, .6), (520, 105, 565, 148, 0), (588, 100, 630, 148, 0), (662, 95, 692, 135, .6), (712, 105, 745, 140, 0),
       (3, 140, 50, 185, 1), (80, 150, 118, 190, 1), (155, 158, 197, 197, 1), (230, 178, 272, 210, 0), (308, 165, 342, 207, 1),
       (380, 170, 412, 210, .9), (443, 175, 483, 218, 1), (505, 195, 540, 230, 0), (548, 180, 588, 228, 0), (590, 175, 628, 222, 0),
       (662, 190, 692, 232, 1), (712, 210, 745, 240, 0),
       (20, 240, 50, 288, 0), (82, 250, 120, 292, .8), (142, 262, 172, 292, 0), (188, 258, 228, 300, .85), (250, 270, 288, 300, 0),
       (308, 270, 336, 310, 0), (382, 272, 410, 315, 0), (447, 278, 485, 320, .7), (520, 282, 560, 320, .4), (588, 298, 620, 330, 0),
       (662, 288, 692, 330, 1), (712, 305, 748, 335, 0),
       (20, 342, 50, 390, 0), (82, 352, 118, 395, 0), (142, 365, 170, 395, 0), (188, 362, 224, 402, 0), (248, 368, 285, 400, 0),
       (308, 368, 336, 410, .4), (382, 380, 410, 420, 0), (450, 378, 488, 420, 1), (520, 380, 560, 420, .6), (590, 395, 628, 430, 0),
       (662, 385, 692, 425, 1), (712, 400, 748, 430, 0),
       (20, 448, 50, 495, 0), (82, 453, 118, 497, .75), (142, 465, 168, 505, 0), (188, 462, 227, 500, .7), (248, 482, 290, 520, 0),
       (308, 470, 336, 512, 0), (382, 490, 410, 515, 0), (450, 478, 488, 518, 1), (523, 480, 562, 520, .6), (592, 492, 625, 525, 0),
       (662, 482, 692, 520, 1), (712, 495, 748, 530, 0),
       (20, 548, 50, 597, 0), (82, 556, 120, 600, .5), (143, 555, 172, 600, 0), (188, 560, 227, 605, .55), (250, 560, 290, 600, 0),
       (308, 568, 336, 610, .6), (382, 590, 410, 612, 0), (450, 575, 488, 615, 1), (523, 577, 562, 615, 1), (592, 590, 625, 625, 0),
       (662, 578, 692, 617, 1), (712, 590, 748, 625, 0),
       (20, 650, 50, 697, 0), (85, 660, 120, 698, 0), (152, 655, 177, 722, .5), (188, 665, 226, 703, 0), (250, 655, 290, 700, 0),
       (308, 666, 336, 708, 0), (382, 678, 410, 705, 0), (450, 670, 488, 710, 0), (523, 673, 562, 712, .4), (592, 680, 625, 720, 0),
       (662, 673, 692, 712, 1), (712, 675, 748, 720, 0)]
FB = []
for (x0, y0, x1, y1, v) in _FB:
    u0, z0, u1, z1 = tb(x0, y0, x1, y1); FB.append(dict(u0=u0, u1=u1, z0=z0, z1=z1, volet=v))
OUVERTURES = dict(avant=dict(auto=False, ajouter=FAV, profondeur=0.22, cadre=(0.2, 0.2, 0.22)))
# rue B, pignon et flanc gauche : fenêtres « légères » aux vraies positions (budget de triangles)
_T = 'C:/dev/game/assets/bourgonne/textures/angle_blanc_beige/'
import json as _js, os as _os
def _auto(nom, L, Hh):
    f = _T + nom + '.ouv.json'
    return [dict(u0=o['u0'] * L, u1=o['u1'] * L, z0=o['v0'] * Hh, z1=o['v1'] * Hh) for o in _js.load(open(f))] if _os.path.exists(f) else []
LEGERES = dict(rue_b=FB, bout=_auto('bout', LBB, HBB))
# cour (aucune vue de la planche) : fenêtres simples en grille, comme les étages des rues
GR = lambda u0, u1, pas: [dict(u0=u, u1=u + 1.2, z0=Zf(460) + 1.0 + 3.0 * j, z1=Zf(460) + 2.4 + 3.0 * j)
                          for u in [u0 + pas * i for i in range(int((u1 - u0 - 1.2) / pas) + 1)] for j in range(7)]
LEGERES.update(cour_b=GR(1.5, math.hypot(Q3[0] - Q[0], Q3[1] - Q[1]) - 1.0, 3.6), cour_a=GR(1.5, XS - 0.5, 3.4),
               cour_ae=GR(Q[1] + 1.5, DA - 0.5, 3.6))
for pl, L_ in LEGERES.items(): RELIEFS.setdefault(pl, []).extend([(o['u0'], o['z0'], o['u1'], o['z1'], -(prof_b((o['u0'] + o['u1']) / 2, (o['z0'] + o['z1']) / 2) if pl == 'rue_b' else 0) - 0.2) for o in L_])

def _legeres(k):
    np = k['np']; face = k['face']; ba = k['boite_axe']
    for pl, L_ in LEGERES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for w in L_:
            p0 = prof_b((w['u0'] + w['u1']) / 2, (w['z0'] + w['z1']) / 2) if pl == 'rue_b' else 0
            A = o + d * w['u0'] - n * (0.18 + p0); B = o + d * w['u1'] - n * (0.18 + p0)
            face([(*A, w['z0']), (*B, w['z0']), (*B, w['z1']), (*A, w['z1'])], 'verre', None, np.array([n[0], n[1], 0]))
            ba(o + d * (w['u0'] - 0.05) + n * (0.05 - p0), o + d * (w['u1'] + 0.05) + n * (0.05 - p0), w['z0'] - 0.06, w['z0'], 0.14, 'beton')
            if not pl.startswith('cour'):                      # (cour : sans meneau, budget de triangles)
                cm = o + d * ((w['u0'] + w['u1']) / 2) - n * (0.16 + p0)
                ba(cm - d * 0.02, cm + d * 0.02, w['z0'], w['z1'], 0.05, 'blanc')
            v = w.get('volet', 0)
            if v > 0.05:                                       # volet roulant blanc à sa hauteur (part du haut fermée)
                zv = w['z1'] - v * (w['z1'] - w['z0']); A2 = A + n * 0.05; B2 = B + n * 0.05
                face([(*A2, zv), (*B2, zv), (*B2, w['z1']), (*A2, w['z1'])], 'volet_b', None, np.array([n[0], n[1], 0]))

def EXTRA(k):
    _arcs(k); _legeres(k)

