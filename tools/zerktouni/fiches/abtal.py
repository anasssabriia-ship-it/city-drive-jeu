"""Immeuble « ABTAL » (planche assets/bourgonne/planches/abtal.png) : 5 niveaux, partie gauche à balcons filants arrondis
(bandeaux gris aluminium, garde-corps inox à lisses), dalle-auvent arrondie au sommet, édicule en retrait ; travée droite
plus haute : bande de pierre grise, cadres gris en saillie autour de panneaux rouge brique ; magasin ABTAL (enseigne rouge,
store rouge) et petite boutique à store jaune.
Pas d'élévation vraie : la grande vue (à gauche) sert d'élévation ; la partie gauche y est presque de face (rect), la travée
droite fuit en perspective (quad redressé). 73 px/m. Côtés et arrière : vue de côté (en bas à droite)."""
import math
S = 73.0; X = lambda px: (px - 98) / S; Zf = lambda py: (1050 - py) / S
XR = X(703); WD = 4.6; W = XR + WD; D = 10.6
HG = Zf(85); HD = Zf(19); ZTG = HG - 0.7; ZTD = HD - 0.7
TEXTURES = dict(avant=dict(rect=(78, 19, 703, 1050), l=XR - X(78), h=HD, px_m=73),
                droite=dict(quad=((703, 19), (869, 138), (869, 1048), (703, 1050)), l=WD, h=HD, px_m=73),
                cote=dict(rect=(1118, 745, 1355, 1060), l=D, h=HD),
                mur=dict(rect=(1150, 860, 1230, 940), l=2.5, h=2.5))
RETOUCHES = [(1235, 758, 1295, 793, 60, -13), (1160, 758, 1200, 783, -45, -8)]   # vue de côté : garde-corps du toit -> enduit
RETOUCHES.append((78, 112, 330, 142, 0, -47))   # fond blanc au-dessus du bout gauche de la dalle-auvent -> alu
PLANS = dict(avant=dict(o=(X(78), 0), d=(1, 0), l=XR - X(78), z0=0, z1=HD),
             droite=dict(o=(XR, 0), d=(1, 0), l=WD, z0=0, z1=HD),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=HD),
             cote_g=dict(tex='mur', o=(0, D), d=(0, -1), l=2.5, z0=0, z1=2.5),     # flanc gauche / arrière : absents de la planche
             arriere=dict(tex='mur', o=(W, D), d=(-1, 0), l=2.5, z0=0, z1=2.5))    # -> enduit de la planche + petites baies
MURS = [dict(sol=[(0, 0), (XR, 0), (XR, D), (0, D)], z0=0, z1=HG, plans=['avant', None, 'arriere', 'cote_g'], toit=dict(z=ZTG)),
        dict(sol=[(XR, 0), (W, 0), (W, D), (XR, D)], z0=0, z1=HD, plans=['droite', 'cote', 'arriere', None], toit=dict(z=ZTD)),
        dict(sol=[(X(505), 1.6), (XR, 1.6), (XR, 5.5), (X(505), 5.5)], z0=ZTG, z1=Zf(22), plans=['avant', None, None, None],
             toit=dict(z=Zf(22) - 0.3))]                                                    # édicule en retrait sur le toit
COULEURS = dict(inox=(0.48, 0.49, 0.51), alu=(0.3, 0.31, 0.33), toit=(0.42, 0.41, 0.4), toile=(0.5, 0.08, 0.08))
SG = 1.5                                               # saillie des balcons arrondis
NIV = [(Zf(800), Zf(740)), (Zf(600), Zf(530)), (Zf(390), Zf(322))]      # (dessous, dessus) des dalles de balcon
AUVENTS = [dict(plan='avant', u0=X(100) - X(78), u1=X(725) - X(78), zh=Zf(860), zb=Zf(905), saillie=1.3, joue=Zf(905) - Zf(930)),
           dict(plan='droite', u0=3.0, u1=4.55, zh=2.1, zb=1.88, saillie=0.7, joue=0.17)]          # store jaune
# travée droite (u, z en m dans la texture redressée) : cadres gris en saillie, fenêtres et rideaux en creux
RD = [(1.85, 9.75, 4.6, 12.5, 0.45), (2.45, 10.25, 4.6, 12.05, 0.0), (1.95, 3.95, 4.6, 7.25, 0.45), (2.6, 4.6, 4.6, 6.75, 0.0),
      (0.1, 0, 1.1, 2.0, -0.3), (3.0, 0, 4.6, 1.7, -0.25), (1.75, 2.1, 4.6, 3.1, 0.3)]
RELIEFS = dict(droite=RD, avant=[(X(130) - X(78), 0, X(700) - X(78), Zf(930), -0.2)])

def EXTRA(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']; ba = k['boite_axe']; up = np.array([0, 0, 1.0])
    def contour(xl, xr, s, n=14):
        """contour extérieur d'un balcon : du mur à gauche, quart de cercle, devant, jusqu'au mur à droite."""
        c = [(xl + s - s * math.cos(math.radians(90 * i / n)), -s * math.sin(math.radians(90 * i / n))) for i in range(n + 1)]
        return c + [(xr, -s), (xr, 0.0)]
    def dalle_ronde(zb, zh, xl, xr, s, gc=None):
        C = contour(xl, xr, s)
        face([(x, y, zh) for (x, y) in C], 'beton', None, up); face([(x, y, zb) for (x, y) in C], 'beton', None, -up)
        for (a, b) in zip(C, C[1:]):
            e = np.array(b) - np.array(a); n = np.array([e[1], -e[0], 0.0])
            face([(*a, zb), (*b, zb), (*b, zh), (*a, zh)], 'alu', None, -n if a[1] == 0 and b[1] == 0 else n)   # bandeau alu uni (la photo, en perspective, y peignait des courbes fausses)
        if gc:                                           # garde-corps inox : 5 lisses + poteaux
            I = contour(xl + 0.07, xr - 0.05, s - 0.07, 14)[:-1]
            for f in (0.18, 0.36, 0.54, 0.72, 0.95):
                for (a, b) in zip(I, I[1:]): ba(a, b, zh + gc * f - 0.02, zh + gc * f + 0.02, 0.035, 'inox')
            L = [0] + list(np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(I, I[1:])])); pas = 1.4; t = 0.0
            while t <= L[-1] + 1e-6:
                i = max(0, min(len(I) - 2, int(np.searchsorted(L, t) - 1))); f = (t - L[i]) / max(1e-6, L[i + 1] - L[i])
                p = np.array(I[i]) + (np.array(I[i + 1]) - np.array(I[i])) * f; ba(p - [0.02, 0], p + [0.02, 0], zh, zh + gc, 0.04, 'inox'); t += pas
    for (zb, zh) in NIV: dalle_ronde(zb, zh, -0.3, XR - 0.1, SG, gc=1.15)
    dalle_ronde(Zf(185), HG, -0.3, XR - 0.1, SG)        # dalle-auvent arrondie du dernier étage
    # caisson lumineux de l'enseigne ABTAL (photo sur la face avant)
    xa, xb, zb, zh, s = X(80), X(700), Zf(860), Zf(795), 0.3
    face_plan([(xa, -s, zb), (xb, -s, zb), (xb, -s, zh), (xa, -s, zh)], 'avant', np.array([0, -1, 0.0]))
    for (x, sg) in ((xa, -1), (xb, 1)): face_plan([(x, 0, zb), (x, -s, zb), (x, -s, zh), (x, 0, zh)], 'avant', np.array([sg, 0, 0.0]))
    face([(xa, 0, zb), (xb, 0, zb), (xb, -s, zb), (xa, -s, zb)], 'alu', None, -up)
# petits garde-corps inox sur le flanc droit, près de l'angle (au droit des cadres)
GARDE_CORPS = [dict(chemin=[(W, 0.35), (W + 0.4, 0.35), (W + 0.4, 1.35), (W, 1.35)], z=z, h=0.9) for z in (4.3, 7.0, 9.7, 12.5)]

# ---- vraies fenêtres (passe d'affinage)
HEROS = 'g'
SOMBRE = (0.18, 0.18, 0.2)                     # volets roulants anthracite de la planche
def fa(x0, y0, x1, y1, v=0.0): return dict(u0=X(x0) - X(78), u1=X(x1) - X(78), z0=Zf(y1), z1=Zf(y0),
                                            etat='roulant' if v else 'vitre', volet=v, c_volet=SOMBRE)
# baies relevées sur la photo (px de la planche ; y = haut / bas de la baie, du linteau au sol du balcon)
FA = [fa(118, 205, 240, 319, 0.85), fa(293, 205, 471, 319, 0.8), fa(533, 222, 640, 319, 0.45),
      fa(98, 371, 200, 524), fa(200, 371, 300, 524), fa(300, 371, 400, 524), fa(400, 371, 497, 524), fa(540, 424, 640, 524, 0.25),
      fa(108, 609, 240, 724, 0.8), fa(293, 609, 471, 724, 0.85), fa(533, 609, 640, 724, 0.45)]
def fd(u0, z0, u1, z1, v=0.6): return dict(u0=u0, z0=z0, u1=u1, z1=z1, etat='roulant' if v else 'vitre', volet=v, c_volet=SOMBRE)
# travée droite (texture redressée 'droite' : 72,8 px/m, z = (1031 - y) / 73)
def fdp(x0, y0, x1, y1, v): return fd(x0 / 72.8, (1031 - y1) / 73, x1 / 72.8, (1031 - y0) / 73, v)
FD = [fdp(15, 58, 92, 108, 0.0), fdp(18, 195, 95, 290, 0.6), fdp(18, 370, 100, 460, 0.6), fdp(22, 600, 102, 690, 0.2),
      fdp(172, 20, 278, 110, 0.75), fdp(190, 190, 300, 320, 0.3), fdp(185, 390, 305, 520, 0.35), fdp(198, 590, 305, 720, 0.9)]
# flanc droit (vue de côté) : 2 colonnes x 4 niveaux, vitrées (l'auto les prenait pour des volets)
FC = [dict(u0=a * D, u1=b * D, z0=c * HD, z1=d * HD) for (a, b) in ((0.516, 0.605), (0.79, 0.875))
      for (c, d) in ((0.763, 0.854), (0.594, 0.678), (0.417, 0.506), (0.257, 0.341))]
FG = [dict(u0=a, u1=a + 1.0, z0=z, z1=z + 1.1) for a in (3.0, 6.5) for z in (4.6, 7.4, 10.2, 12.9)]
FR = [dict(u0=a, u1=a + 1.0, z0=z, z1=z + 1.1) for a in (2.5, 6.0, 10.5) for z in (4.6, 7.4, 10.2, 12.9)]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, appui=False, cadre=(0.12, 0.12, 0.13)), droite=dict(auto=False, ajouter=FD, cadre=(0.15, 0.15, 0.17)),
                  cote=dict(auto=False, ajouter=FC, cadre=(0.15, 0.15, 0.17)), cote_g=dict(auto=False, ajouter=FG, cadre=(0.15, 0.15, 0.17)),
                  arriere=dict(auto=False, ajouter=FR, cadre=(0.15, 0.15, 0.17)))

ECHELLES = dict(alu=1.4)
