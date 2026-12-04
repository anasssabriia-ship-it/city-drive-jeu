"""Immeuble blanc de 6 niveaux : oriel vitré en saillie au centre (façade plate + pan biais côté droit), fenêtres à
encadrements, travée de balcons en demi-ellipse à droite, rez-de-chaussée à vitrines et rideaux entre pilastres de granit
(une enseigne violette), garde-corps sur le toit, édicule d'escalier, arrière en gradins (bande en retrait + corps arrière
plus bas) comme sur l'élévation de côté (planche assets/bourgonne/planches/blanc_courbe.png).
Textures : façade = élévation de face (17,7 px/m, sol y 382, x 1020 -> 1374) ; flancs droits (3 volumes) = élévation de
côté (14,3 px/m, sol y 1068, coin avant x 1110) ; flanc gauche aveugle (grande vue : aucune fenêtre) ; arrière (jamais
montré) = mur aveugle de la planche + fenêtres modélisées aux mêmes niveaux que le corps arrière.
Passe d'affinage 2026-11-26 : vraies fenêtres (OUVERTURES), oriel en volume propre, balcons en demi-ellipse, volumes arrière."""
import math
S = 17.7; X = lambda px: (px - 1020) / S; Z = lambda py: (382 - py) / S
S2 = 14.3; Y2 = lambda px: (px - 1110) / S2; Z2 = lambda py: (1068 - py) / S2
W = X(1374); H = Z(25)
D1 = Y2(1298); D2 = Y2(1318); D3 = Y2(1365)          # corps principal, bande en retrait, corps arrière
H2 = Z2(793); H3 = Z2(806)
PO = 1.0                                             # avancée de l'oriel
# ciel au-dessus de la travée droite et de la pente du haut de la travée 3 : enduit recopié du mur aveugle de côté
RETOUCHES = [(1120, 900, 1174, 932, 200, -875), (1120, 900, 1188, 920, 134, -878)]
TEXTURES = dict(avant=dict(rect=(1020, 25, 1374, 382), l=W, h=H, px_m=40),
                oriel_b=dict(rect=(1212, 25, 1250, 382), l=2.3, h=H, px_m=40),
                cote=dict(rect=(1110, 775, 1298, 1068), l=D1, h=H, px_m=36),
                cote_s=dict(rect=(1298, 793, 1318, 1068), l=D2 - D1, h=H2, px_m=36),
                cote_ar=dict(rect=(1318, 806, 1365, 1068), l=D3 - D2, h=H3, px_m=36),
                aveugle=dict(rect=(1120, 790, 1240, 1000), l=8.0, h=14.0, px_m=24),
                mur=dict(rect=(1120, 880, 1160, 960), l=2.5, h=5.0))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             oriel=dict(tex='avant', o=(0, -PO), d=(1, 0), l=W, z0=0, z1=H),
             oriel_b=dict(o=(X(1212), -PO), d=(X(1250) - X(1212), PO - 0.15), l=2.3, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D1, z0=0, z1=H),
             cote_s=dict(o=(W, D1), d=(0, 1), l=D2 - D1, z0=0, z1=H2),
             cote_ar=dict(o=(W, D2), d=(0, 1), l=D3 - D2, z0=0, z1=H3),
             arriere=dict(tex='aveugle', o=(W, D3), d=(-1, 0), l=W, z0=0, z1=H3))
PLANS['oriel_b']['l'] = math.hypot(X(1250) - X(1212), PO - 0.15)
# 2e passe : côté droit de l'oriel en quart d'ellipse (14 segments), comme sur la planche
_N = 14; _ax, _ay = X(1250) - X(1212), PO - 0.15
ARC_O = [(X(1212) + _ax * math.sin(math.pi / 2 * i / _N), -0.15 - _ay * math.cos(math.pi / 2 * i / _N)) for i in range(_N + 1)]
SOL_O = [(X(1147), 0), (X(1147), -PO)] + ARC_O + [(X(1250), 0)]
COULEURS = dict(metal=(0.06, 0.065, 0.07))
MURS = [dict(sol=[(0, 0), (W, 0), (W, D1), (0, D1)], z0=0, z1=H, plans=['avant', 'cote', None, None], toit=dict(z=H, acrotere=False)),
        dict(sol=[(0, D1), (W, D1), (W, D2), (0, D2)], z0=0, z1=H2, plans=[None, 'cote_s', None, None], toit=dict(z=H2, acrotere=False)),
        dict(sol=[(0, D2), (W, D2), (W, D3), (0, D3)], z0=0, z1=H3, plans=[None, 'cote_ar', 'arriere', None], toit=dict(z=H3, acrotere=False)),
        # oriel vitré : façade plate + pan biais vers le mur, du 1er étage au toit
        dict(sol=SOL_O, z0=Z(305), z1=H, plans=[None, 'oriel'] + ['oriel_b'] * _N + [None, None], toit=dict(z=H, acrotere=False))]
# flanc gauche aveugle (la grande vue n'y montre aucune fenêtre) : un mur par volume, texture de mur nu
for (y0, y1, h) in [(0, D1, H), (D1, D2, H2), (D2, D3, H3)]:
    PLANS['g%.0f' % y0] = dict(tex='aveugle', o=(0, y1), d=(0, -1), l=y1 - y0, z0=0, z1=h)
MURS[0]['plans'][3] = 'g0'; MURS[1]['plans'][3] = 'g%.0f' % D1; MURS[2]['plans'][3] = 'g%.0f' % D2
# ------------------------------------------------------------------ façade : vitrines, encadrements
R = []
for (a, b) in [(1031, 1081), (1090, 1140), (1149, 1199), (1206, 1250), (1258, 1311), (1322, 1366)]:
    R.append((X(a), 0, X(b), Z(316), -0.35))                               # vitrines et rideaux en retrait entre pilastres
RANGS13 = [(50, 77), (103, 126), (157, 180), (210, 233), (263, 287)]
COLS = [((1035, 1076), RANGS13), ((1100, 1131), RANGS13),
        ((1265, 1283), [(62, 88), (115, 140), (165, 192), (218, 240), (270, 292)]),
        ((1295, 1314), [(70, 95), (120, 145), (172, 197), (222, 247), (272, 297)])]
for ((a, b), rangs) in COLS:
    for (h, bb) in rangs: R.append((X(a) - 0.12, Z(bb) - 0.12, X(b) + 0.12, Z(h) + 0.1, 0.1))    # encadrement en saillie
RELIEFS = dict(avant=R)
# ------------------------------------------------------------------ vraies fenêtres
_VOL = {(0, 1): 0.5, (0, 3): 1.0, (1, 0): 0.3, (1, 3): 0.75}      # (colonne, rang) : part fermée du volet roulant (photo)
OUV_AV = [dict(u0=X(a), z0=Z(bb), u1=X(b), z1=Z(h), etat='roulant' if _VOL.get((ci, ri)) else 'vitre', volet=_VOL.get((ci, ri), 0.0),
               c_volet=(0.42, 0.42, 0.42)) for ci, ((a, b), rangs) in enumerate(COLS) for ri, (h, bb) in enumerate(rangs)]
OUVERTURES = dict(
    avant=dict(auto=False, ajouter=OUV_AV + [dict(u0=X(1342), z0=Z(bb), u1=X(1360), z1=Z(h), etat='vitre')      # portes-fenêtres des balcons
                                             for (h, bb) in [(98, 120), (144, 167), (188, 211), (233, 255), (275, 299)]]),
    oriel=dict(auto=False, cadre=(0.92, 0.92, 0.9), ajouter=[dict(u0=X(1149), z0=Z(bb), u1=X(1210), z1=Z(h), etat='vitre')
                                                          for (h, bb) in [(48, 80), (103, 132), (155, 182), (208, 236), (262, 290)]]),
    # (oriel_b : vitrages courbes construits en EXTRA)
    cote=dict(auto=False, ajouter=[dict(u0=Y2(1257), z0=Z2(y + 20), u1=Y2(1276), z1=Z2(y), etat='vitre')
                                   for y in (812, 860, 908, 956, 1002)]),
    cote_ar=dict(auto=False, ajouter=[dict(u0=0.5, z0=Z2(y + 20), u1=1.3, z1=Z2(y), etat='vitre') for y in (834, 877, 920, 963)]),
    arriere=dict(auto=False, ajouter=[dict(u0=u, z0=Z2(y + 20), u1=u + 1.2, z1=Z2(y), etat='roulant', volet=0.35,
                                           c_volet=(0.75, 0.74, 0.72)) for u in (2.5, 7.0, 12.0, 16.5) for y in (834, 877, 920, 963)]))
# ------------------------------------------------------------------ corniches, garde-corps du toit
DALLES = [dict(chemin=[(0, 0), (X(1147), 0)], z=H, ep=0.25, saillie=0.12, plan='avant'),
          dict(chemin=[(X(1250), 0), (W, 0), (W, D1)], z=H, ep=0.25, saillie=0.12, plan='avant'),
          dict(chemin=SOL_O, z=H, ep=0.3, saillie=0.12,
               plan='oriel')]
GARDE_CORPS = [dict(chemin=[(0.15, D1 - 0.3), (0.15, 0.15), (X(1147), 0.15)], z=H, h=1.0, style='tubes'),
               dict(chemin=[(X(1147), 0.1), (X(1147), -PO + 0.1)] + [(x_, y_ + 0.1) for (x_, y_) in ARC_O], z=H, h=1.0, style='tubes'),
               dict(chemin=[(X(1252), 0.15), (W - 0.15, 0.15), (W - 0.15, D1 - 0.3)], z=H, h=1.0, style='tubes')]
OBJETS = [('boite', W - 7.5, Y2(1158), 7.5, Y2(1262) - Y2(1158), H, Z2(750) - H),     # édicule d'escalier (élévation de côté)
          ('boite', 3.0, 6.0, 2.5, 2.0, H, 1.0), ('clim', 'avant', X(1355), Z(143)), ('clim', 'avant', X(1355), Z(235))]
# balcons en demi-ellipse de la travée droite (dessus, dessous de dalle, haut du garde-corps en px de l'élévation)
BALC = [(126, 138, 110), (169, 180, 154), (216, 226, 200), (263, 272, 247), (304, 312, 290)]
XB0 = X(1318); SB = 1.5


def EXTRA(k):
    np = k['np']; f = k['face']; fp = k['face_plan']
    n = 14; xc = (XB0 + W) / 2; ax = (W - XB0) / 2
    def contour(s, a_=0.0):
        return [(xc - (ax - a_) * math.cos(math.pi * i / n), -(s - a_) * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (h, b, g) in BALC + [(42, 54, None)]:                  # + auvent en demi-ellipse au-dessus du dernier étage
        zt, zb = Z(h), Z(b); C = contour(SB)
        f([(*p, zt) for p in C][::-1], 'beton', None, np.array([0, 0, 1.0]))
        f([(*p, zb) for p in C], 'beton', None, np.array([0, 0, -1.0]))
        for i in range(n):
            a, c = C[i], C[i + 1]; e = np.array(c) - np.array(a); nn = np.array([-e[1], e[0], 0.0])
            if nn[1] > 0: nn = -nn
            fp([(*a, zb), (*c, zb), (*c, zt), (*a, zt)], 'avant', nn)
        if g is not None: k['garde_corps'](contour(SB, 0.06), zt, Z(g) - Z(h), 'barreaux')
    # dessous de l'oriel
    zo = Z(305)
    f([(*p, zo) for p in SOL_O], 'beton', None, np.array([0, 0, -1.0]))
    # vitrages courbes du côté droit de l'oriel (photo : bandeau vitré continu) : vitre posée sur l'arc + traverses et
    # montants blancs, aux hauteurs mesurées sur l'élévation
    ba = k['boite_axe']; Pn = [np.array(p) + np.array([0, -0.03]) for p in ARC_O]
    for (h, bb) in [(56, 90), (110, 140), (160, 190), (212, 242), (266, 296)]:
        z0, z1 = Z(bb), Z(h)
        for i in range(_N):
            a, c = Pn[i], Pn[i + 1]; e = c - a; nn = np.array([e[1], -e[0], 0.0])
            if nn[1] > 0 and nn[0] < 0: nn = -nn
            f([(*a, z0), (*c, z0), (*c, z1), (*a, z1)], 'verre', None, np.array([e[1], -e[0], 0.0]))
            ba(a, c, z0, z0 + 0.07, 0.06, 'blanc'); ba(a, c, z1 - 0.07, z1, 0.06, 'blanc')
            if i % 3 == 0: ba(a - e / np.linalg.norm(e) * 0.03, a + e / np.linalg.norm(e) * 0.03, z0, z1, 0.06, 'blanc')
HEROS = 'g'                                          # grande vue prise depuis l'avant gauche
