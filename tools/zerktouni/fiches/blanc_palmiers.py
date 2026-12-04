"""Immeuble blanc / crème « aux palmiers » (planche assets/bourgonne/planches/blanc_palmiers.png, découpée d'une planche de
4 immeubles et agrandie x1,9 : vues petites et floues). L'élévation « Façade principale » fait foi : longue façade de
~45 m, rez-de-chaussée de boutiques sombres (rideaux), 5 étages ; partie gauche crème (petit corps plus bas au bout
gauche), partie droite blanche ; balcons à bouts arrondis à l'angle droit (vue aérienne / vue héros).
Échelle de l'élévation : 8 px/m. Palmiers devant la façade retirés (RETOUCHES par bandes d'un étage, de haut en bas).
Côtés : élévations « Côté gauche » / « Côté droit » (murs aveugles + une colonne de fenêtres). Arrière : « Façade
arrière » (31 m à son échelle : posée sur 31 m, les 14,4 m restants reprennent sa moitié gauche)."""
import math
S = 8.0; X = lambda px: (px - 22) / S; Zf = lambda py: (877 - py) / S
W = X(385); H = Zf(708); HL = Zf(732); XL = X(60); D = 14.5; ZT = H - 0.7
# palmiers : chaque zone recopiée depuis 2 étages plus haut (48 px), par bandes de 24 px de haut en bas ; troncs du
# rez-de-chaussée recopiés depuis la travée voisine
RETOUCHES = []
for (x0, x1, ya) in ((133, 173, 778), (205, 242, 770), (253, 294, 788), (310, 350, 806), (46, 66, 812)):
    y = ya
    while y < 840:
        y1 = min(840, y + 24); RETOUCHES.append((x0, y - 48, x1, y1 - 48, 0, 48)); y = y1
for (x0, x1) in ((143, 158), (217, 231), (266, 282), (320, 336), (48, 64)):
    RETOUCHES.append((x0 - (x1 - x0) - 2, 840, x0 - 2, 877, (x1 - x0) + 2, 0))
UR = lambda px: (px - 827) / 8.3; LR = (1085 - 827) / 8.3
TEXTURES = dict(avant=dict(rect=(22, 708, 385, 877), l=W, h=H),
                cote_g=dict(rect=(474, 707, 584, 875), l=D, h=H),
                cote=dict(rect=(668, 707, 780, 875), l=D, h=H),
                arriere=dict(rect=(827, 700, 1085, 875), l=LR, h=H),
                arriere_b=dict(rect=(827, 700, 827 + (W - LR) * 8.3, 875), l=W - LR, h=H),
                mur=dict(rect=(500, 740, 540, 780), l=2.5, h=2.5),
                toit=dict(rect=(500, 760, 540, 790), l=4.0, h=3.0))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(o=(W, D), d=(-1, 0), l=LR, z0=0, z1=H),
             arriere_b=dict(o=(W - LR, D), d=(-1, 0), l=W - LR, z0=0, z1=H),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H),
             mur_l=dict(tex='mur', o=(XL, 0), d=(0, 1), l=2.5, z0=0, z1=2.5))
# angle droit arrondi (baie d'angle arrondie de la vue héros / vue aérienne) : arc de 14 segments, rayon 1,8 m
RT = 1.8
AR_C = [(W - RT + RT * math.sin(math.radians(90 * j / 14)), RT - RT * math.cos(math.radians(90 * j / 14))) for j in range(15)]
MURS = [dict(sol=[(0, 0), (XL, 0), (XL, D), (0, D)], z0=0, z1=HL, plans=['avant', 'mur_l', 'arriere_b', 'cote_g'], toit=dict(z=HL - 0.6)),
        dict(sol=[(XL, 0)] + AR_C + [(W, D), (W - LR, D), (XL, D)], z0=0, z1=H, plans=['avant'] * len(AR_C) + ['cote', 'arriere', 'arriere_b', None], toit=dict(z=ZT))]
COULEURS = dict(toit=(0.72, 0.7, 0.66))
# rez-de-chaussée : boutiques en léger retrait sous le bandeau
PIL_ = [(300, 320), (440, 452), (650, 665), (805, 822), (1100, 1120), (1250, 1270)]   # pilastres (px de la texture 'avant')
RELIEFS = dict(avant=[(0.2, 0, W - 0.2, Zf(842), -0.3), (680 / 1452 * W, Zf(840), 812 / 1452 * W, H - 1.2, -0.9)]
               + [(a / 1452 * W, Zf(840), b / 1452 * W, H - 0.3, 0.3) for (a, b) in PIL_], arriere=[(0.3, 0, LR - 0.3, Zf(842), -0.25)],
               arriere_b=[(0.3, 0, W - LR - 0.3, Zf(842), -0.25)])
# balcons à bouts arrondis à l'angle droit (arc de 14 segments, rayon 1,2 m) : un par étage
CH = [(W - RT - 2.0, 0.0)] + AR_C + [(W, RT + 2.0)]               # balcons courbes qui suivent l'angle arrondi
RW = [722, 745, 769, 793, 817]                                   # hauts des fenêtres des étages (px)
DALLES = [dict(chemin=CH, z=Zf(t + 21), ep=0.2, saillie=1.0, plan=None, gc=dict(h=0.95)) for t in RW]
OBJETS = [('boite', 6.0, 5.0, 3.0, 3.0, ZT, 2.2), ('boite', 20.0, 6.0, 4.0, 3.0, ZT, 2.2), ('boite', 34.0, 5.0, 3.0, 3.0, ZT, 2.2),
          ('cylindre', 12.0, 9.0, 0.6, ZT, 1.3), ('cylindre', 28.0, 9.0, 0.6, ZT, 1.3), ('antenne', 40.0, 8.0, ZT, 3.0),
          ('parabole', 16.0, 2.0, ZT, 0), ('parabole', 30.0, 2.0, ZT, 15)]

# ---- vraies fenêtres : relevées sur la texture redressée 'avant' (1452 x 676 px, 32 px/m)
HEROS = 'd'
ft = lambda x0, y0, x1, y1, Wt=1452, Ht=676, L=W: dict(u0=x0 / Wt * L, u1=x1 / Wt * L, z0=(1 - y1 / Ht) * H, z1=(1 - y0 / Ht) * H)
RGS = [(55, 110), (145, 210), (240, 305), (338, 400), (432, 500)]
CLS = [(165, 250), (262, 300), (343, 405), (452, 497), (503, 568), (585, 647), (700, 738), (748, 800), (850, 925), (970, 1045),
       (1060, 1097), (1135, 1232), (1242, 1270), (1302, 1348), (1375, 1392)]
FAV = [ft(a, y0, b, y1) for (a, b) in CLS for (y0, y1) in RGS] + [ft(35, y0, 97, y1) for (y0, y1) in RGS[1:]]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FAV, profondeur=0.2, cadre=(0.3, 0.3, 0.3), appui=False))
# côtés et arrière : fenêtres « légères » aux vraies positions (baie creusée + vitre + meneau + appui)
RGL = [(63, 127), (148, 218), (244, 315), (344, 411), (438, 508)]
zl = lambda y0, y1: dict(z0=(1 - y1 / 676) * H, z1=(1 - y0 / 676) * H)
FG = [dict(u0=(569 - 474) / 110 * D, u1=(579 - 474) / 110 * D, **zl(*r)) for r in RGL]
FC = [dict(u0=(768 - 668) / 112 * D, u1=(777 - 668) / 112 * D, **zl(*r)) for r in RGL]
RGR = [(54, 121), (163, 236), (276, 345), (403, 484)]
CR = [(105, 141), (211, 268), (344, 425), (492, 552), (589, 667), (712, 816), (885, 954)]
FR = [dict(u0=a / 994 * LR, u1=b / 994 * LR, **zl(*r)) for (a, b) in CR for r in RGR]
FRB = [dict(u0=a / 457 * (W - LR), u1=b / 457 * (W - LR), **zl(*r)) for (a, b) in CR[:3] for r in RGR]
LEGERES = dict(arriere=FR, arriere_b=FRB)
OUVERTURES.update(cote_g=dict(auto=False, ajouter=FG, profondeur=0.2), cote=dict(auto=False, ajouter=FC, profondeur=0.2))   # flancs : menuiseries complètes
for pl, L_ in LEGERES.items(): RELIEFS.setdefault(pl, []).extend([(o['u0'], o['z0'], o['u1'], o['z1'], -0.2) for o in L_])

def EXTRA(k):
    np = k['np']; face = k['face']; ba = k['boite_axe']
    for pl, L_ in LEGERES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for w in L_:
            A = o + d * w['u0'] - n * 0.18; B = o + d * w['u1'] - n * 0.18
            face([(*A, w['z0']), (*B, w['z0']), (*B, w['z1']), (*A, w['z1'])], 'verre', None, np.array([n[0], n[1], 0]))
            ba(o + d * (w['u0'] - 0.05) + n * 0.05, o + d * (w['u1'] + 0.05) + n * 0.05, w['z0'] - 0.06, w['z0'], 0.14, 'beton')
            cm = o + d * ((w['u0'] + w['u1']) / 2) - n * 0.16
            ba(cm - d * 0.02, cm + d * 0.02, w['z0'], w['z1'], 0.05, 'blanc')
# balcons de la loggia crème (un par étage, garde-corps à barreaux)
DALLES += [dict(chemin=[(680 / 1452 * W, 0), (812 / 1452 * W, 0)], z=(1 - (yb + 4) / 676) * H, ep=0.22, saillie=0.6, plan='avant',
                gc=dict(h=0.95, style='barreaux')) for (ya, yb) in RGS]
