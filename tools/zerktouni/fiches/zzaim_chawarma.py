"""Immeuble d'angle « ZZAIM CHAWARMA » (planche assets/bourgonne/planches/zzaim_chawarma.png, vues petites et floues :
l'élévation « Façade principale » fait foi) : R+3 + étage d'attique, angle gauche en QUART DE CERCLE (rayon 6,5 m, arc de 16
segments) blanc à bandeaux arrondis filants et bandes de grilles en moucharabieh ; aile droite beige à loggias et balcons
filants ; rez-de-chaussée noir à enseigne rouge ZZAIM CHAWARMA (gardée, photo) et stores beige.
Mesures : « Façade principale » (15,7 px/m) ; côtés : « Côté gauche » / « Côté droit » ; arrière : « Façade arrière »."""
import math
S = 15.7; X = lambda px: (px - 92) / S; Zf = lambda py: (927 - py) / S
W = X(395); D = 14.0; RR = 6.5; XW = X(232)                   # largeur, profondeur, rayon de l'angle, fin de la partie blanche
H = Zf(702); HB = Zf(707); ZB = Zf(853)
HEROS = 'g'
# arbres devant le rez-de-chaussée (façade, arrière) : recopie de la travée voisine
RETOUCHES = [(135, 545, 149, 600, -15, 0), (322, 852, 357, 906, 38, 0), (1018, 880, 1040, 925, 26, 0), (898, 885, 915, 925, 18, 0)]
TEXTURES = dict(avant=dict(rect=(92, 700, 395, 927), l=W, h=Zf(700)),
                cote=dict(quad=((120, 255), (205, 215), (205, 650), (120, 650)), l=D - RR, h=H),      # aile gauche à balcons (vue héros)
                cote_d=dict(rect=(657, 712, 792, 925), l=D, h=HB),
                arriere=dict(rect=(842, 713, 1093, 925), l=W, h=HB),
                mur=dict(rect=(478, 760, 520, 800), l=2.5, h=2.5))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=Zf(700)),
             cote=dict(o=(0, D), d=(0, -1), l=D - RR, z0=0, z1=H),
             cote_d=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=HB),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=HB))
ARC = [(RR - RR * math.cos(math.radians(90 * j / 16)), RR - RR * math.sin(math.radians(90 * j / 16))) for j in range(17)]   # (0, RR) -> (RR, 0)
MURS = [dict(sol=ARC + [(XW, 0), (XW, D), (0, D)], z0=0, z1=H, plans=['avant'] * len(ARC) + [None, 'arriere', 'cote'], toit=dict(z=H - 0.6)),
        dict(sol=[(XW, 0), (W, 0), (W, D), (XW, D)], z0=0, z1=HB, plans=['avant', 'cote_d', 'arriere', None], toit=dict(z=HB - 0.6))]
# aile beige : baie de loggias en creux ; rez-de-chaussée en léger retrait sous les balcons
RELIEFS = dict(avant=[(XW, 0, W, ZB - 0.3, -0.3), (X(232), ZB, X(279), Zf(712), -0.9)])
# bandeaux blancs arrondis (suivent le quart de cercle) entre les bandes de moucharabieh
CHB = ARC + [(XW, 0)]
DALLES = [dict(chemin=CHB, z=zt, ep=zt - zb, saillie=0.3) for (zb, zt) in ((Zf(853), Zf(842)), (Zf(819), Zf(797)), (Zf(772), Zf(750)), (H - 0.8, H))]
DALLES += [dict(chemin=CHB, z=Zf(853), ep=0.15, saillie=0.45)]      # nez au-dessus de l'enseigne
# balcons filants de l'aile beige (garde-corps à barreaux)
ZBAL = [Zf(y) for y in (762, 806, 851)]
DALLES += [dict(chemin=[(X(279), 0), (W, 0)], z=z, ep=0.12, saillie=0.2, plan='avant') for z in ZBAL]      # cordons entre les étages
# balcons SÉPARÉS en caisson (comme la perspective) : façade (travée des loggias) et aile gauche (deux travées)
TC = lambda y: (1 - y / 458) * H                         # px (vertical) de la texture 'cote' -> m
CAISSONS = [((XW + 0.1, 0), (X(279) - 0.05, 0), ZBAL), ((0, D - 3.9), (0, D - 6.9), [TC(95), TC(185), TC(275)])]
def _caissons(k):
    np = k['np']; face = k['face']; S_ = 1.1
    for (A, B, ZL) in CAISSONS:
        A = np.array(A, float); B = np.array(B, float); e = (B - A) / np.linalg.norm(B - A); n = np.array([e[1], -e[0]])
        pl = 'avant' if abs(n[1]) > 0.5 else 'cote'
        for z in ZL:
            k['dalle']([tuple(A), tuple(B)], z, 0.2, S_, pl)
            C, Dd = A + n * S_, B + n * S_
            for (P0, P1, nn) in ((C, Dd, n), (A, C, -e), (Dd, B, e)):                 # allège pleine (devant + joues)
                k['face_plan']([(*P0, z), (*P1, z), (*P1, z + 0.55), (*P0, z + 0.55)], pl, np.array([nn[0], nn[1], 0.0]))
            k['garde_corps']([tuple(A + n * (S_ - 0.04)), tuple(B + n * (S_ - 0.04))], z + 0.55, 0.45, 'tubes')
AUVENTS = [dict(plan='avant', u0=X(a), u1=X(b), zh=Zf(889), zb=Zf(903), saillie=1.2) for (a, b) in ((236, 287), (290, 352), (360, 392))]
AUVENTS.append(dict(plan='avant', u0=X(184), u1=XW - 0.05, zh=Zf(889), zb=Zf(903), saillie=1.2))
COULEURS = dict(enduit=(0.9, 0.88, 0.84), tableau=(0.82, 0.8, 0.76), beton=(0.88, 0.86, 0.82), toit=(0.66, 0.62, 0.56))
OBJETS = [('boite', 9.0, 4.5, 3.5, 3.0, H - 0.6, 1.5, 'beton'), ('boite', 13.5, 5.0, 2.5, 2.5, HB - 0.6, 1.2, 'beton'),
          ('boite', 4.5, 7.0, 2.0, 2.0, H - 0.6, 1.1, 'beton'), ('parabole', 15.0, 2.0, HB - 0.6, 180), ('cylindre', 17.0, 8.0, 0.6, HB - 0.6, 1.2)]

# ---- vraies fenêtres (px de la planche, élévation)
def f(x0, y0, x1, y1): return dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0))
RANGS = ((735, 755), (780, 799), (824, 842))
FA = [f(a, y0, b, y1) for (y0, y1) in RANGS for (a, b) in ((290, 315), (322, 349), (357, 385))]
FA += [f(236, y0 - 1, 275, y1 + 6) for (y0, y1) in RANGS]                               # portes-fenêtres des loggias
FA += [f(216, y0, 225, y1 - 2) for (y0, y1) in RANGS]                                   # petites fenêtres de la partie blanche
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, profondeur=0.22, cadre=(0.35, 0.33, 0.3)), arriere=dict(zmin=ZB - 1.0, zmax=HB - 1.5),
                  cote_d=dict(zmin=ZB), cote=dict(auto=False, profondeur=0.22, cadre=(0.35, 0.33, 0.3), ajouter=[
                      dict(u0=x0 / 240 * (D - RR), u1=x1 / 240 * (D - RR), z0=TC(y1), z1=TC(y0)) for (x0, y0, x1, y1) in
                      ((30, 50, 90, 90), (30, 135, 90, 175), (30, 220, 90, 262), (185, 50, 218, 95), (185, 138, 218, 185), (185, 225, 216, 275))]))
def EXTRA(k): _caissons(k)
