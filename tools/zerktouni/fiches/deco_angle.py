"""Immeuble Art déco d'angle, 7 niveaux, loggias à balcons filants, cage d'escalier à ventelles, angle arrondi à balcons
courbes (planche assets/zerktouni/planches/deco_angle.png). Mesures en px de la planche (élévation avant : 15,3 px/m)."""
import math
S = 15.3; X = lambda px: (px - 778) / S; Zf = lambda py: (495 - py) / S
W = X(1209); D = 12.0; H = Zf(118); Rc = 1.8; ZT = 23.7
# palmiers devant la façade : couronnes recopiées deux étages plus haut, troncs recopiés à côté (rideaux, portes)
RETOUCHES = [(822, 216, 912, 280, 0, 92), (1000, 223, 1080, 281, 0, 92), (1126, 221, 1208, 280, 0, 92),
             (853, 326, 877, 372, 0, 46), (1031, 326, 1053, 372, 0, 46), (1156, 326, 1180, 372, 0, 46),
             (881, 418, 897, 495, -24, 0), (1058, 418, 1072, 495, -23, 0), (1183, 418, 1198, 495, -23, 0)]
TEXTURES = dict(avant=dict(rect=(778, 118, 1235, 495), l=29.87, h=H),
                cote=dict(rect=(1280, 118, 1392, 492), l=D, h=H, u_noeuds=[(0, 0), (0.30, 0.575), (1, 1)]),
                arriere=dict(rect=(200, 790, 600, 1058), l=W, h=H))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=29.87, z0=0, z1=H),
             cote=dict(o=(W, D), d=(0, -1), l=D, z0=0, z1=H),
             cote_g=dict(tex='cote', o=(0, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=H))
arc = [(W - Rc + Rc * math.sin(math.radians(a)), Rc - Rc * math.cos(math.radians(a))) for a in range(0, 91, 15)]
SOL = [(0, 0)] + arc + [(W, D), (0, D)]
MURS = [dict(sol=SOL, z0=0, z1=H, plans=['avant'] * (len(arc)) + ['cote', 'arriere', 'cote_g'], toit=dict(z=ZT))]
yt = [168.6 + 46.24 * k for k in range(6)]                       # dessus des dalles de balcon (px)
BAIES = [(X(830), X(935)), (X(1000), W - Rc)]
R = []
R.append((0, 0, W, Zf(418), -0.35))                                # rez-de-chaussée en retrait sous le bandeau
R.append((0, Zf(418), W, Zf(399.8), 0.3))                          # bandeau au-dessus des boutiques
for (a, b) in BAIES:
    R.append((a, Zf(399.8), b, Zf(145), -1.2))                     # loggias
    for y in yt[:5]: R.append((a, Zf(y + 12), b, Zf(y), 0.0))      # nez de dalle au nu de la façade
R.append((X(935), Zf(418), X(1000), H, 0.45))                      # cage d'escalier à ventelles en saillie
R.append((X(945), 0, X(995), Zf(425), -0.6))                       # entrée de l'immeuble
RELIEFS = dict(avant=R, arriere=[(15.2, 0, 24.2, H, 0.8)])
GARDE_CORPS = [dict(chemin=[(a + 0.05, -0.04), (b - 0.05, -0.04)], z=Zf(y), h=0.9, style='tubes') for (a, b) in BAIES for y in yt]
ARC_B = [(W - Rc - 0.8, 0)] + arc + [(W, Rc + 0.6)]
DALLES = [dict(chemin=ARC_B, z=Zf(y), ep=0.75, saillie=1.6, plan='avant', gc=dict(h=0.9)) for y in yt]
DALLES.append(dict(chemin=ARC_B, z=H, ep=Zf(118) - Zf(136), saillie=1.6, plan='avant'))
AUVENTS = [dict(plan='avant', u0=X(793), u1=X(880), zh=Zf(425), zb=Zf(447), saillie=1.0),
           dict(plan='avant', u0=X(1093), u1=X(1155), zh=Zf(425), zb=Zf(447), saillie=1.0)]
OBJETS = [('boite', 4.0, 2.6, 10.5, 5.4, ZT, 3.1), ('boite', X(1060), 3.0, 5.2, 4.0, ZT, 2.2),
          ('boite', X(935), -0.45, X(1000) - X(935), 1.0, H, 1.2),
          ('parabole', 5.0, 4.0, ZT + 3.1, 200), ('parabole', 6.3, 4.3, ZT + 3.1, 165), ('parabole', 24.2, 4.0, ZT, 185),
          ('parabole', 25.6, 4.6, ZT, 205), ('antenne', 15.6, 6.5, ZT, 4.5), ('cheminee', 2.4, 6.0, ZT, 0.6, 1.4),
          ('cheminee', 26.2, 9.0, ZT, 0.6, 1.4), ('cylindre', 21.0, 8.8, 0.7, ZT, 1.3)]
TEXTURES['mur'] = dict(rect=(1282, 300, 1314, 345), l=2.5, h=3.0)       # mur nu (édicules du toit, acrotères)
TEXTURES['toit'] = dict(rect=(1185, 668, 1245, 700), l=4.0, h=4.0)      # dalles du toit (vue plongeante)
OBJETS[-1] = ('cylindre', 21.0, 8.8, 0.7, ZT, 1.3, 'metal')
# (2026-11-26) vraies fenêtres (menuiseries modélisées) : détection tools/zerktouni/ouvertures.py, ventelles de la cage exclues
OUVERTURES = dict(avant=dict(zmin=6.3, exclure=[(X(930), 0, X(1005), 30)]), cote=dict(), cote_g=dict(), arriere=dict(zmin=0.5))
