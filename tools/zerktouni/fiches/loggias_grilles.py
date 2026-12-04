"""Immeuble moderniste 4 niveaux à loggias : bandeaux pleins / dalles à garde-corps verts, cage d'escalier à ventelles
en creux, grande dalle de toit en débord sur consoles, porche d'entrée en creux, clôture (muret + grille verte + portail +
piliers) avec haies derrière (planche assets/zerktouni/planches/loggias_grilles.png). Mesures en px de la planche
(élévation avant : 31,5 px/m, sol y = 577, façade x 831 -> 1431)."""
S = 31.5; X = lambda px: (px - 831) / S; Z = lambda py: (577 - py) / S
W = X(1431); D = 11.0; H = Z(141); EP = Z(141) - Z(154)          # dalle du toit : 0,41 m
YF = -1.5                                                        # axe de la clôture (cour de 1,5 m)
RETOUCHES = []
TEXTURES = dict(avant=dict(rect=(831, 141, 1431, 577), l=W, h=H),
                # côté droit pris sur la vue plongeante avant-droite (perspective)
                cote=dict(quad=((1222, 688), (1340, 773), (1347, 1041), (1222, 1059)), l=D, h=H),
                # arrière pris sur la vue arrière (perspective forte)
                arriere=dict(quad=((250, 701), (615, 807), (615, 1042), (250, 1061)), l=W, h=H),
                mur=dict(rect=(1236, 860, 1266, 940), l=2.5, h=3.0),
                toit=dict(rect=(1236, 868, 1270, 950), l=4.0, h=4.0),
                haie=dict(rect=(135, 527, 245, 548), l=3.0, h=0.6))     # feuillage pur (vue trois-quarts) : dessus et flancs des haies
ECHELLES = dict(haie=1.4)
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             cote_g=dict(tex='cote', o=(0, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=H))
MURS = [dict(sol=[(0, 0), (W, 0), (W, D), (0, D)], z0=0, z1=H, plans=['avant', 'cote', 'arriere', 'cote_g'],
             toit=dict(z=H, acrotere=False))]
# ------------------------------------------------------------------ reliefs de la façade avant (y = 0 : piliers d'angle et bandeaux)
XL0, XL1 = X(841), X(1033)          # loggias de gauche
XE0, XE1 = X(1034), X(1105)         # cage d'escalier à ventelles
XM1 = X(1310)                       # loggias du milieu (dalles minces + garde-corps) | loggias de droite (allèges pleines)
XR1 = X(1423)                       # pilier d'angle droit 1423 -> 1431
R = []
R.append((XL0, 0, XE1, Z(446), -0.8))            # rez-de-chaussée gauche en retrait sous le premier bandeau
R.append((XE1, 0, X(1335), Z(448), -2.4))        # porche d'entrée
R.append((X(1335), 0, XR1, Z(448), -0.8))        # rez-de-chaussée droit
for (h, b) in [(156, 221), (258, 311), (348, 411)]:
    R.append((XL0, Z(b), XL1, Z(h), -1.35))
for (h, b) in [(156, 225), (252, 319), (346, 412)]:
    R.append((XE1, Z(b), XM1, Z(h), -1.35))
for (h, b) in [(156, 221), (256, 311), (348, 411)]:
    R.append((XM1, Z(b), XR1, Z(h), -1.35))
R.append((XE0, Z(446), XE1, Z(156), -0.95))      # fente de la cage d'escalier
RELIEFS = dict(avant=R, arriere=[(3.2, 0, 5.0, H, 0.35)])
# ------------------------------------------------------------------ dalle du toit en débord
DALLES = [dict(chemin=[(-0.3, 0), (W + 0.3, 0)], z=H, ep=EP, saillie=1.0, plan='avant'),
          dict(chemin=[(W, 0), (W, D)], z=H, ep=EP, saillie=0.3, plan='cote'),
          dict(chemin=[(W + 0.3, D), (-0.3, D)], z=H, ep=EP, saillie=0.3, plan='arriere'),
          dict(chemin=[(0, D), (0, 0)], z=H, ep=EP, saillie=0.3, plan='cote_g')]
# garde-corps verts (barreaux) posés sur les bandeaux : (x0, x1, haut du bandeau px, haut du garde-corps px)
GC = [(XE1, XM1, 225, 209), (XE1, XM1, 319, 300), (XE1, XM1, 412, 392),
      (XM1, XR1, 311, 300), (XM1, XR1, 411, 392), (XL0, XL1, 311, 300), (XL0, XL1, 411, 396)]
GARDE_CORPS = [dict(chemin=[(a + 0.04, -0.06), (b - 0.04, -0.06)], z=Z(zb), h=Z(zh) - Z(zb), style='barreaux') for (a, b, zb, zh) in GC]
OBJETS = [('boite', X(1128), D - 3.6, X(1217) - X(1128), 3.0, H, Z(110) - Z(141)),     # édicule de l'escalier
          ('boite', W - 3.0, D - 1.6, 1.4, 1.1, H, 0.55), ('boite', 0.8, D - 1.7, 1.3, 1.2, H, 0.5)]
COULEURS = dict(metal=(0.03, 0.045, 0.036))


def _boite(k, x0, x1, y0, y1, z0, z1, plan='avant', haut=True, flancs=None):
    n = k['np'].array; fp = k['face_plan']
    if flancs: fp = lambda pts, pl, nn, _f=k['face_plan']: (_f(pts, pl, nn) if nn[1] < -0.5 else k['face'](pts, flancs, None, nn))
    fp([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], plan, n([0, -1.0, 0]))
    fp([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], plan, n([0, 1.0, 0]))
    fp([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], plan, n([-1.0, 0, 0]))
    fp([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], plan, n([1.0, 0, 0]))
    if haut: fp([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], plan, n([0, 0, 1.0]))


def EXTRA(k):
    np = k['np']; fp = k['face_plan']; ba = k['boite_axe']
    # consoles sous le débord du toit (photo projetée)
    zt = H - EP; zb = Z(177)
    for px in (835, 892, 952, 975, 1032, 1067, 1105, 1150, 1184, 1232, 1270, 1312, 1350, 1377, 1424):
        x = X(px); w = 0.09
        for sg in (-1, 1):
            xx = x + sg * w; fp([(xx, 0, zb), (xx, 0, zt), (xx, -0.95, zt)], 'avant', np.array([sg, 0, 0.0]))
        fp([(x - w, 0, zb), (x + w, 0, zb), (x + w, -0.95, zt), (x - w, -0.95, zt)], 'avant', np.array([0, -1.0, -1.0]))
    # ventelles de la cage d'escalier (lames horizontales dans la fente)
    z = Z(414)
    while z < Z(184):
        _boite(k, XE0 + 0.03, XE1 - 0.03, -0.78, -0.45, z - 0.025, z + 0.025); z += 0.275
    # clôture : muret, piliers, portail, grille à barreaux, haies derrière
    MU = [(0, X(1149)), (X(1247), X(1328)), (X(1345), X(1420))]
    for (a, b) in MU: _boite(k, a, b, YF - 0.12, YF + 0.12, 0, Z(547))
    for (a, b, h) in [(X(1228), X(1247), 495), (X(1328), X(1345), 503), (X(1419), W, 495)]:
        _boite(k, a, b, YF - 0.28, YF + 0.28, 0, Z(h))
        _boite(k, a - 0.03, b + 0.03, YF - 0.31, YF + 0.31, Z(h), Z(h) + 0.06)
    _boite(k, X(1149), X(1228), YF - 0.03, YF + 0.03, Z(572), Z(505))
    for (a, b) in MU:
        b2 = b if b < X(1420) else X(1419)
        for zz in (Z(547) + 0.03, Z(516), Z(508)): ba((a, YF), (b2, YF), zz, zz + 0.04, 0.035)
        m = max(1, int((b2 - a) / 0.16))
        for t in range(m + 1):
            x = a + (b2 - a) * t / m; ba((x - 0.012, YF), (x + 0.012, YF), Z(547), Z(506), 0.024)
    for (a, b, h) in [(X(833), X(950), 488), (X(950), X(1005), 497), (X(1005), X(1088), 470), (X(1250), X(1326), 510),
                      (X(1347), X(1417), 512)]:
        _boite(k, a, b, YF + 0.2, YF + 0.95, Z(547), Z(h), flancs='haie')
# passe d'affinage 2026-11-26 : vraies fenêtres (détection ; ventelles de la cage d'escalier exclues)
_px = lambda x: x / 609.0 * W; _pz = lambda y: H * (1 - y / 442.0)
_RG = [((42, 80), [(15, 60, 1), (105, 145, 0), (182, 205, 0), (320, 388, 0), (428, 470, 0), (522, 585, 0)]),
       ((130, 170), [(15, 70, 0), (105, 145, 0), (160, 205, 0), (320, 385, 0), (428, 470, 0), (522, 585, 0)]),
       ((222, 262), [(15, 70, 0), (105, 145, 0), (148, 205, 0), (320, 385, 0), (428, 470, 0), (522, 585, 0)]),
       ((315, 360), [(50, 100, 1), (135, 195, 0), (528, 580, 0)])]
OUVERTURES = dict(avant=dict(auto=False, profondeur=0.15, ajouter=[
                      dict(u0=_px(a), z0=_pz(y1), u1=_px(b), z1=_pz(y0), etat='roulant' if v else 'vitre', volet=float(v),
                           c_volet=(0.62, 0.6, 0.55)) for ((y0, y1), lst) in _RG for (a, b, v) in lst]), cote=dict(zmin=0.6), cote_g=dict(zmin=0.6),
                  arriere=dict(zmin=0.6))
HEROS = 'g'
for _c in OUVERTURES.values(): _c['cadre'] = (0.3, 0.29, 0.26)       # menuiseries anciennes, sombres comme sur la planche
