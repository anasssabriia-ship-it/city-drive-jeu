"""Immeuble blanc R+5 à fresque (planche assets/bourgonne/planches/fresque_lapin.png) : panneaux orange en saillie, angle
arrondi (rayon 1,8 m) entre la façade et le pignon peint (lapin violet et bleu), rez-de-chaussée gris foncé vitré avec auvent
« OCEAN VIEW », jardinière basse le long de la façade.
Façade : élévation de face (16,6 px/m) ; palmier et plantes devant retirés (fenêtres / vitrage recopiés d'un étage voisin).
Pignon (x = W) : « mural side elevation » ; arrière : « rear 3/4 view » (face arrière presque frontale) ; flanc gauche (absent
de la planche, sauf le profil des balcons) : enduit de la planche + fenêtres alignées + balcons."""
import math
S = 16.6; X = lambda px: (px - 1047) / S; Zf = lambda py: (345 - py) / S
W = X(1275); H = Zf(22); D = 13.6; RC = 1.8; ZT = H - 0.7; ZR = Zf(248)
# palmier devant la colonne de droite : on recopie la fenêtre du haut sur les 3 étages ; plantes devant le rez-de-chaussée :
# on recopie la bande vitrée haute sur la bande basse ; palme sur la 4e travée vitrée : on recopie la 3e
RETOUCHES = [(1205, 34, 1276, 84, 0, 54), (1205, 34, 1276, 84, 0, 108), (1205, 34, 1276, 84, 0, 162),
             (1205, 30, 1276, 34, 0, 46), (1205, 30, 1276, 34, 0, 50), (1205, 30, 1276, 34, 0, 100), (1205, 30, 1276, 34, 0, 104),
             (1205, 30, 1276, 34, 0, 154), (1205, 30, 1276, 34, 0, 158), (1205, 30, 1276, 34, 0, 208), (1205, 30, 1276, 34, 0, 212),
             (1205, 36, 1276, 40, 0, 48), (1205, 36, 1276, 40, 0, 102), (1205, 36, 1276, 40, 0, 156),
             (1160, 250, 1215, 286, 58, 0), (1047, 250, 1275, 286, 0, 52), (1047, 250, 1275, 264, 0, 81),
             (1062, 645, 1280, 655, 0, 12)]
TEXTURES = dict(avant=dict(rect=(1047, 22, 1275, 345), l=W, h=H, px_m=40),
                cote=dict(quad=((1095, 407), (1280, 410), (1280, 668), (1095, 668)), l=D - RC, h=H, px_m=40),
                arriere=dict(quad=((1137, 727), (1320, 775), (1320, 1043), (1137, 1043)), l=W, h=H, px_m=36),
                mur=dict(rect=(1150, 300, 1185, 330), l=2.0, h=2.0))
TEXTURES['mur'] = dict(rect=(1202, 165, 1222, 200), l=1.5, h=2.0)
ARC = [(W - RC + RC * math.sin(math.radians(90 * i / 12)), RC - RC * math.cos(math.radians(90 * i / 12))) for i in range(13)]
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(W, RC), d=(0, 1), l=D - RC, z0=0, z1=H),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=H),
             cote_g=dict(tex='mur', o=(0, D), d=(0, -1), l=1.5, z0=0, z1=2.0))
MURS = [dict(sol=[(0, 0)] + ARC + [(W, D), (0, D)], z0=0, z1=H, plans=['avant'] * 13 + ['cote', 'arriere', 'cote_g'], toit=dict(z=ZT))]
HEROS = 'd'
COULEURS = dict(toit=(0.6, 0.58, 0.55), toile=(0.85, 0.8, 0.7), plante=(0.18, 0.3, 0.12), gris=(0.25, 0.26, 0.27))
# panneaux orange en saillie (px)
ORANGE = [(1060, 27, 1095, 56), (1060, 76, 1095, 107), (1113, 27, 1202, 56), (1113, 76, 1202, 107)] + \
         [(a, y0, b, y1) for (a, b) in ((1060, 1095), (1113, 1145), (1168, 1202)) for (y0, y1) in ((127, 158), (179, 210), (230, 249))]
R = [(X(a), Zf(y1), X(b), Zf(y0), 0.12) for (a, y0, b, y1) in ORANGE]
R += [(X(1052), 0.05, X(1270), Zf(300), -0.3), (X(1052), Zf(286), X(1270), Zf(250), -0.25)]       # vitrages du rez-de-chaussée
RELIEFS = dict(avant=R)
AUVENTS = [dict(plan='avant', u0=X(1050), u1=X(1262), zh=Zf(286), zb=Zf(298), saillie=1.6, joue=Zf(298) - Zf(304))]
# fenêtres (px) : 'v' vitrée, 'r' volet roulant beige fermé
BEIGE = (0.82, 0.76, 0.64)
FEN = [('r', 1065, 58, 1090, 73), ('v', 1065, 108, 1090, 125), ('v', 1065, 160, 1090, 177), ('r', 1065, 210, 1090, 228),
       ('v', 1115, 58, 1143, 73), ('v', 1115, 108, 1143, 125), ('r', 1115, 160, 1143, 177), ('r', 1115, 210, 1143, 228),
       ('v', 1170, 58, 1200, 73), ('v', 1170, 108, 1200, 125), ('v', 1170, 160, 1200, 177), ('r', 1170, 210, 1200, 228),
       ('v', 1225, 46, 1257, 72), ('v', 1225, 101, 1257, 127), ('v', 1225, 154, 1257, 180), ('v', 1225, 208, 1257, 234)]
def _f(e, x0, y0, x1, y1):
    o = dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0))
    if e == 'r': o.update(etat='roulant', volet=1.0, c_volet=BEIGE)
    return o
# flanc gauche (absent) : une fenêtre par étage alignée sur la façade
ETAGES = [Zf(228), Zf(177), Zf(125), Zf(73), Zf(46)]
FG = [dict(u0=u, u1=u + 1.1, z0=z, z1=z + 1.1) for u in (4.5, 9.0) for z in ETAGES]
OUVERTURES = dict(avant=dict(auto=False, ajouter=[_f(*w) for w in FEN], profondeur=0.2),
                  arriere=dict(zmin=ZR), cote_g=dict(auto=False, ajouter=FG))
# balcons du flanc gauche (profil visible au bord gauche de l'élévation), dalle + garde-corps
# profil visible au bord gauche de l'élévation : petits balcons de 0,5 m à parapet plein blanc, un par étage, près de la façade
DALLES = [dict(chemin=[(0, 3.0), (0, 0.4)], z=z - 0.15, ep=0.15, saillie=0.55) for z in ETAGES]
ZBAL = (1 - 562 / 700) * H - 0.15                                            # balcon filant du 1er étage à l'arrière (vue arrière)
DALLES.append(dict(chemin=[(W - 0.2, D), (0.2, D)], z=ZBAL, ep=0.18, saillie=1.1, plan='arriere', gc=dict(h=1.0)))
OBJETS = [('boite', 0.0, -1.3, W - RC, 0.9, 0, 0.55, 'gris'), ('boite', 0.05, -1.25, W - RC - 0.1, 0.8, 0.55, 0.35, 'plante'),
          ('boite', 3.0, 5.0, 3.0, 3.0, ZT, 2.0), ('boite', 9.0, 8.0, 1.6, 1.6, ZT, 1.2),
          ('cylindre', 2.0, 1.2, 0.25, ZT, 0.9, 'metal'), ('parabole', W - 1.4, D - 2.0, ZT, 90)]

# arrière : positions détectées (ouvertures.py), vitrées (portes-fenêtres à garde-corps) ; 3 baies manquées ajoutées
import json as _js, os as _os
_J = 'C:/dev/game/assets/bourgonne/textures/fresque_lapin/arriere.ouv.json'
_R = [dict(u0=o['u0'] * W, u1=o['u1'] * W, z0=o['v0'] * H, z1=o['v1'] * H) for o in (_js.load(open(_J)) if _os.path.exists(_J) else [])]
_R += [dict(u0=288 / 494 * W, u1=330 / 494 * W, z0=(1 - 298 / 700) * H, z1=(1 - 222 / 700) * H),
       dict(u0=288 / 494 * W, u1=330 / 494 * W, z0=(1 - 478 / 700) * H, z1=(1 - 420 / 700) * H),
       dict(u0=458 / 494 * W, u1=490 / 494 * W, z0=(1 - 467 / 700) * H, z1=(1 - 420 / 700) * H)]
OUVERTURES['arriere'] = dict(auto=False, ajouter=[o for o in _R if o['z0'] > ZR - 0.2] +
    [dict(u0=a / 494 * W, u1=b / 494 * W, z0=(1 - 562 / 700) * H, z1=(1 - 530 / 700) * H) for (a, b) in ((26, 78), (154, 205), (376, 417))])

_EX0 = EXTRA if 'EXTRA' in dir() else (lambda k: None)
def EXTRA(k):
    _EX0(k); ba = k['boite_axe']
    for z in ETAGES:                                   # parapets pleins des balcons du flanc gauche
        z0 = z - 0.15
        ba((-0.5, 0.4), (-0.5, 3.0), z0, z0 + 1.0, 0.1, 'mur')
        for y in (0.45, 2.95): ba((-0.55, y), (0, y), z0, z0 + 1.0, 0.1, 'mur')
