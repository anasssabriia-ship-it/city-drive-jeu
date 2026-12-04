"""Barre de 4 niveaux : balcons crème filants (en saillie, main courante), arrondis à l'angle avant droit qui est arrondi,
deux cages d'escalier en saillie qui dépassent la corniche, pile de loggias d'angle à gauche sous une dalle débordante,
auvents en toile au dernier étage, toit en croupe bas en tuiles grises (vue plongeante) (planche
assets/zerktouni/planches/barre_creme.png). Mesures en px de la planche (élévation avant : 23,5 px/m, sol y = 1060,
x 19 = bout de la dalle de gauche, façade x 41 -> 883)."""
import math
S = 23.5; X = lambda px: (px - 19) / S; Z = lambda py: (1060 - py) / S
X0 = X(41); XA = X(93); W = X(883); D = 13.0; Rc = 2.0
H = Z(750); HA = Z(766)
RETOUCHES = []
TEXTURES = dict(avant=dict(rect=(19, 727, 899, 1060), l=X(899), h=Z(727)),
                # flanc droit : on reprend la travée droite de l'élévation (balcons + fenêtres), le vrai flanc est trop fuyant
                cote=dict(rect=(655, 750, 812, 1060), l=D - Rc, h=H),
                # pignon gauche aveugle et arrière : vue arrière gauche (perspective)
                cote_g=dict(quad=((1302, 573), (1391, 607), (1391, 823), (1303, 833)), l=D, h=H),
                arriere=dict(quad=((1060, 707), (1300, 578), (1300, 833), (1060, 821)), l=W - X0, h=H),
                mur=dict(rect=(1320, 650, 1370, 720), l=3.0, h=4.0))
COULEURS = dict(toit=(0.30, 0.28, 0.26))                             # tuiles grises (la vue plongeante est trop petite pour une texture)
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=X(899), z0=0, z1=Z(727)),
             cote=dict(o=(W, Rc), d=(0, 1), l=D - Rc, z0=0, z1=H),
             cote_g=dict(o=(X0, D), d=(0, -1), l=D, z0=0, z1=H),
             arriere=dict(o=(W, D), d=(-1, 0), l=W - X0, z0=0, z1=H))
arc = [(W - Rc + Rc * math.sin(math.radians(a)), Rc - Rc * math.cos(math.radians(a))) for a in range(0, 91, 15)]
SOL_B = [(XA, 0)] + arc + [(W, D), (XA, D)]
MURS = [dict(sol=[(X0, 0), (XA, 0), (XA, D), (X0, D)], z0=0, z1=HA, plans=['avant', None, 'arriere', 'cote_g'], toit=dict(z=HA, mat='beton')),
        dict(sol=SOL_B, z0=0, z1=H, plans=['avant'] * len(arc) + ['cote', 'arriere', None], toit=dict(z=H, mat='beton'))]
CAGES = [(193, 260, 742, 0.75), (567, 651, 728, 0.55)]          # (x0 px, x1 px, haut px, débord de la corniche m)
for (a, b, h, dc) in CAGES:
    MURS.append(dict(sol=[(X(a), -0.6), (X(b), -0.6), (X(b), 1.4), (X(a), 1.4)], z0=0, z1=Z(h),
                     plans=['avant', 'avant', None, 'avant'], toit=dict(z=Z(h), mat='beton')))
# ------------------------------------------------------------------ reliefs de la façade
R = [(X(93), 0, W, Z(1028), 0.06),                                   # soubassement
     (X(52), Z(1028), X(93), Z(778), -1.8)]                          # loggias d'angle de gauche
for (h, b) in [(829, 853), (893, 918), (959, 985)]: R.append((X(52), Z(b), X(93), Z(h), 0.0))
# arrière (texture de la vue arrière, u = fraction x 35,8 m depuis le bout droit) : loggias à allèges crème
RA = []
L_AR = W - X0; za = lambda yt: H * (1 - yt / 422.0)                  # yt : ligne de la texture arriere.jpg (422 px de haut)
for (f0, f1, yh, yb, bandes) in [(448, 772, 15, 312, [(68, 105), (170, 207), (270, 312)]),
                                 (6, 136, 5, 310, [(75, 110), (172, 210), (272, 310)])]:
    RA.append((f0 / 1146 * L_AR, za(yb), f1 / 1146 * L_AR, za(yh), -1.5))
    for (h, b) in bandes: RA.append((f0 / 1146 * L_AR, za(b), f1 / 1146 * L_AR, za(h), -0.15))
RA.append((972 / 1146 * L_AR, za(68), 1128 / 1146 * L_AR, za(12), -1.2))
RELIEFS = dict(avant=R, arriere=RA)
# ------------------------------------------------------------------ balcons crème en saillie
SAIL = 1.4
BALCONS = [([(X(102), 0), (X(193), 0)], [(816, 840), (883, 909), (953, 979)]),
           ([(X(267), 0), (X(567), 0)], [(811, 836), (881, 907), (952, 978)]),
           ([(X(651), 0), (X(779), 0)], [(807, 832), (878, 904), (951, 977)])]
DALLES = []
for (ch, bandes) in BALCONS:
    for (h, b) in bandes: DALLES.append(dict(chemin=ch, z=Z(h), ep=Z(h) - Z(b), saillie=SAIL, plan='avant'))
BOUT = [(X(812), 0), (W - Rc, 0)]                                   # balcons du bout droit (la partie arrondie : EXTRA)
BANDES_BOUT = [(812, 838), (880, 907), (952, 978)]
for (h, b) in BANDES_BOUT: DALLES.append(dict(chemin=BOUT, z=Z(h), ep=Z(h) - Z(b), saillie=SAIL, plan='avant'))
COTE = [(W, Rc + 0.5), (W, Rc + 0.79 * (D - Rc))]                    # balcons du flanc droit (texture de la travée droite)
SAIL_C = 0.85
for (h, b) in [(807, 832), (878, 904), (951, 977)]:
    DALLES.append(dict(chemin=COTE, z=Z(h), ep=Z(h) - Z(b), saillie=SAIL_C, plan='cote'))
# corniches : bâtiment principal, pile de gauche (grand débord sur le pignon), cages d'escalier
EPC = 0.38
DALLES += [dict(chemin=[(XA - 0.3, 0)] + arc, z=H, ep=EPC, saillie=0.3, plan='avant'),
           dict(chemin=[(W, Rc), (W, D)], z=H, ep=EPC, saillie=0.3, plan='cote'),
           dict(chemin=[(W + 0.3, D), (XA - 0.3, D)], z=H, ep=EPC, saillie=0.3, plan='arriere'),
           dict(chemin=[(XA, D), (XA, 0)], z=H, ep=EPC, saillie=0.3, plan=None),
           dict(chemin=[(X0 - 0.9, 0), (XA, 0)], z=HA, ep=Z(766) - Z(777), saillie=0.3, plan='avant'),
           dict(chemin=[(X0, D), (X0, 0)], z=HA, ep=Z(766) - Z(777), saillie=0.9, plan='cote_g'),
           dict(chemin=[(XA, D), (X0 - 0.9, D)], z=HA, ep=Z(766) - Z(777), saillie=0.3, plan='arriere')]
for (a, b, h, dc) in CAGES:
    DALLES.append(dict(chemin=[(X(a), -0.6), (X(b), -0.6), (X(b), 1.4), (X(a), 1.4)], z=Z(h), ep=0.45, saillie=dc,
                       plan='avant', ferme=True))
AUVENTS = [dict(plan='avant', u0=X(268), u1=X(350), zh=Z(773), zb=Z(793), saillie=1.3),
           dict(plan='avant', u0=X(356), u1=X(432), zh=Z(773), zb=Z(793), saillie=1.3)]
OBJETS = [('cheminee', X(672), 1.2, H, 0.6, 0.9)]


def EXTRA(k):
    np = k['np']; ba = k['boite_axe']
    # mains courantes fines au-dessus des allèges pleines des balcons
    chemins = [(ch, [h for (h, b) in bandes], SAIL) for (ch, bandes) in BALCONS] + [(BOUT, [h for (h, b) in BANDES_BOUT], SAIL),
                                                                                    (COTE, [807, 878, 951], SAIL_C)]
    for (ch, hs, sl) in chemins:
        P = k['decaler'](ch, sl - 0.07, ferme=False)
        for h in hs:
            z = Z(h)
            for i in range(len(P) - 1):
                ba(P[i], P[i + 1], z + 0.27, z + 0.31, 0.035)
                L = float(np.linalg.norm(np.array(P[i + 1]) - np.array(P[i]))); m = max(1, int(L / 1.2))
                for t in range(m + (1 if i == len(P) - 2 else 0)):
                    q = np.array(P[i]) + (np.array(P[i + 1]) - np.array(P[i])) * t / m
                    ba(q - np.array([0.012, 0]), q + np.array([0.012, 0]), z, z + 0.29, 0.024)
    # angle avant droit : dalle de balcon qui suit le mur arrondi (R = Rc) et dont le nez s'arrondit (R = SAIL) pour finir
    # au nu du pignon ; UV : projection de la façade avant, colonne bornée au bout de la bande crème (x 876 px)
    N = 16; s_ = SAIL; Lav = PLANS['avant']['l']; Zav = PLANS['avant']['z1']
    def ext(t):                                    # chemin extérieur paramétré par la longueur (0..1)
        l1, l2, l3 = Rc - s_, math.pi / 2 * s_, Rc; L = (l1 + l2 + l3) * t
        if L <= l1: return (W - Rc + L, -s_)
        L -= l1
        if L <= l2: a = L / s_; return (W - s_ + s_ * math.sin(a), -s_ * math.cos(a))
        return (W, min(Rc, L - l2))
    O = [np.array(ext(i / N)) for i in range(N + 1)]
    I = [np.array((W - Rc + Rc * math.sin(math.pi / 2 * i / N), Rc - Rc * math.cos(math.pi / 2 * i / N))) for i in range(N + 1)]
    uv = lambda p, z: (min(p[0], X(876)) / Lav, z / Zav)
    for (h, b) in BANDES_BOUT:
        zt, zb = Z(h), Z(b)
        for i in range(N):
            k['face']([(*I[i], zt), (*I[i + 1], zt), (*O[i + 1], zt), (*O[i], zt)], 'beton', None, np.array([0, 0, 1.0]))
            k['face']([(*I[i], zb), (*I[i + 1], zb), (*O[i + 1], zb), (*O[i], zb)], 'beton', None, np.array([0, 0, -1.0]))
            e = O[i + 1] - O[i]; nn = np.array([e[1], -e[0], 0.0])
            pts = [(*O[i], zb), (*O[i + 1], zb), (*O[i + 1], zt), (*O[i], zt)]
            k['face'](pts, 'avant', [uv(q, q[2]) for q in pts], nn)
        # main courante sur le nez arrondi
        Q = [O[i] + (I[i] - O[i]) / max(1e-6, np.linalg.norm(I[i] - O[i])) * 0.07 for i in range(N + 1)]
        for i in range(N):
            ba(Q[i], Q[i + 1], zt + 0.27, zt + 0.31, 0.035)
            if i % 4 == 0: ba(Q[i] - np.array([0.012, 0]), Q[i] + np.array([0.012, 0]), zt, zt + 0.29, 0.024)
    # toit en croupe bas (10°) en tuiles grises, posé sur la terrasse derrière la corniche
    x0, x1, y0, y1, z = XA + 0.3, W - 0.6, 0.6, D - 0.3, H
    d2 = (y1 - y0) / 2; ym = (y0 + y1) / 2; hz = d2 * math.tan(math.radians(10)); zr = z + hz
    f = k['face']
    f([(x0, y0, z), (x1, y0, z), (x1 - d2, ym, zr), (x0 + d2, ym, zr)], 'toit', None, np.array([0, -1.0, 3.0]))
    f([(x1, y1, z), (x0, y1, z), (x0 + d2, ym, zr), (x1 - d2, ym, zr)], 'toit', None, np.array([0, 1.0, 3.0]))
    f([(x0, y1, z), (x0, y0, z), (x0 + d2, ym, zr)], 'toit', None, np.array([-1.0, 0, 3.0]))
    f([(x1, y0, z), (x1, y1, z), (x1 - d2, ym, zr)], 'toit', None, np.array([1.0, 0, 3.0]))
    ba((x0 + d2, ym), (x1 - d2, ym), zr - 0.02, zr + 0.08, 0.22, 'toit')                      # faîtage
# passe d'affinage 2026-11-26 : vraies fenêtres (détection)
_pu = lambda x: x / 1198.0 * X(899); _pz = lambda y: Z(727) * (1 - y / 453.0)
_HAUT = [165, 395, 478, 607, 685, 902, 977, 1100]; _LG = 37
_RANGS = [(80, 112), (172, 208), (265, 305)]
_AJ = [dict(u0=_pu(x), z0=_pz(b), u1=_pu(x + _LG), z1=_pz(h), etat='vitre') for (h, b) in _RANGS for x in _HAUT]
_AJ += [dict(u0=_pu(a), z0=_pz(408), u1=_pu(b), z1=_pz(362), etat='roulant', volet=0.5, c_volet=(0.35, 0.3, 0.25))
        for (a, b) in [(157, 200), (372, 395), (467, 505), (520, 557), (573, 607), (623, 658), (903, 947), (973, 1017), (1123, 1170)]]
OUVERTURES = dict(avant=dict(zmin=Z(1028), umin=3.5, ajouter=_AJ, cadre=(0.55, 0.5, 0.42)), cote=dict(zmin=Z(1028)), cote_g=dict(zmin=1.2), arriere=dict(zmin=1.2, exclure=[(472 / 1146 * L_AR, za(65), 585 / 1146 * L_AR, za(10)), (598 / 1146 * L_AR, za(383), 623 / 1146 * L_AR, za(364))],
                                 ajouter=[dict(u0=a / 1146 * L_AR, z0=za(b), u1=c / 1146 * L_AR, z1=za(h), etat='vitre') for (a, c, h, b) in
                                          [(315, 366, 13, 63), (146, 171, 324, 367), (265, 286, 324, 354), (548, 579, 333, 371), (824, 881, 329, 371)]]))
HEROS = 'd'
DETECTION = {'avant': dict(seuil=0.7, hmin=0.7), 'cote': dict(seuil=0.7, hmin=0.7)}
