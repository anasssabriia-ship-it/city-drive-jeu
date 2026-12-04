"""Immeuble « SAHAM » (planche assets/bourgonne/planches/saham.png, découpée d'une planche de 4 immeubles et agrandie x1,9 :
vues petites et floues ; l'élévation « Façade principale » fait foi). Rez-de-chaussée de boutiques (rideaux, enseignes
jaunes) + mezzanine ; corps central haut en saillie (fenêtres en bandeau, enseignes bleue et SAHAM) ; partie droite un peu
plus basse (fenêtres séparées, climatiseurs) ; aile gauche plus basse vue de biais sur l'élévation (redressée par quad),
colonne de balcons pleins à climatiseurs entre l'aile et le corps central.
Élévation : 16,7 px/m (étage ~3,0 m). Côté gauche : élévation « Côté gauche » (mur aveugle) ; côté droit : vue « Côté
droit » (quad) ; arrière : élévation « Arrière »."""
import math
S = 16.7; X = lambda px: (px - 105) / S; Zf = lambda py: (598 - py) / S
XB, XC, XR, W = X(265), X(310), X(555), X(785)
HL, HC, HR = Zf(88), Zf(52), Zf(68)
D = 20.0
RETOUCHES = [(112, 722, 130, 742, -20, -20), (131, 480, 156, 598, -26, 0), (118, 150, 129, 245, -12, 0)]   # (dernier : liseré de ciel au bord gauche de l'aile)           # côté gauche : ciel au-dessus du gradin le plus bas
TEXTURES = dict(gauche=dict(quad=((106, 150), (265, 108), (265, 598), (106, 596)), l=XB, h=HL),
                avant=dict(rect=(265, 52, 785, 598), l=W - XB, h=HC),
                cote_g=dict(rect=(92, 702, 280, 858), l=D, h=HL),
                cote=dict(quad=((566, 660), (632, 700), (632, 852), (566, 858)), l=D, h=HR),
                arriere=dict(rect=(746, 690, 996, 858), l=W, h=HR),
                mur=dict(rect=(150, 760, 200, 800), l=2.5, h=2.5),
                toit=dict(rect=(1192, 702, 1222, 716), l=4.0, h=2.0))
Z1 = (1 - 190 / 977) * HL; Z2 = (1 - 95 / 977) * HL           # terrasses en gradins du haut de l'aile gauche (corniches de la texture)
R1, R2 = 1.0, 2.0                                               # retraits des deux étages en gradin
PLANS = dict(gauche=dict(o=(0, 0), d=(1, 0), l=XB, z0=0, z1=HL),
             gauche1=dict(tex='gauche', o=(0, R1), d=(1, 0), l=XB, z0=0, z1=HL),
             gauche2=dict(tex='gauche', o=(0, R2), d=(1, 0), l=XB, z0=0, z1=HL),
             avant=dict(o=(XB, 0), d=(1, 0), l=W - XB, z0=0, z1=HC),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=HR),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=HR),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=HL),
             m=dict(tex='mur', o=(0, 0), d=(0, 1), l=2.5, z0=0, z1=2.5))
MURS = [dict(sol=[(0, 0), (XB, 0), (XB, D), (0, D)], z0=0, z1=Z1, plans=['gauche', None, 'arriere', 'cote_g'], toit=dict(z=Z1, acrotere=False)),
        dict(sol=[(0, R1), (XB, R1), (XB, D), (0, D)], z0=Z1, z1=Z2, plans=['gauche1', None, 'arriere', 'cote_g'], toit=dict(z=Z2, acrotere=False)),
        dict(sol=[(0, R2), (XB, R2), (XB, D), (0, D)], z0=Z2, z1=HL, plans=['gauche2', None, 'arriere', 'cote_g'], toit=dict(z=HL - 0.7)),
        dict(sol=[(XB, 0), (XC, 0), (XC, D), (XB, D)], z0=0, z1=HL, plans=['avant', None, 'arriere', None], toit=dict(z=HL - 0.7)),
        dict(sol=[(XC, 0), (XR, 0), (XR, D), (XC, D)], z0=0, z1=HC, plans=['avant', None, 'arriere', None], toit=dict(z=HC - 0.7)),
        dict(sol=[(XR, 0), (W, 0), (W, D), (XR, D)], z0=0, z1=HR, plans=['avant', 'cote', 'arriere', None], toit=dict(z=HR - 0.7))]
COULEURS = dict(toit=(0.55, 0.3, 0.25))                   # toit rouge brique (vue aérienne)
U = lambda px: X(px) - XB                                  # abscisse dans le plan 'avant'
RA = [(U(310), Zf(480), U(555), HC, 1.2),                  # corps central en saillie
      (U(345), Zf(392), U(480), Zf(365), 1.4), (U(405), Zf(478), U(560), Zf(445), 1.35),   # caissons des enseignes
      (0, 0, W - XB, Zf(545), -0.25)]                       # rideaux / vitrines en retrait
RELIEFS = dict(avant=RA, gauche=[(0, 0, XB, Zf(545), -0.25)], arriere=[(0.3, 0, W - 0.3, 2.6, -0.2)])
# balcons pleins de la colonne entre l'aile gauche et le corps central
BAL = [158, 207, 256, 305, 354, 403, 452, 501]
DALLES = [dict(chemin=[(XB, 0), (XC, 0)], z=Zf(t), ep=0.25, saillie=1.2, plan='avant') for t in BAL]
OBJETS = [('boite', 15.0, 6.0, 3.5, 3.0, HC - 0.7, 2.4), ('boite', 30.0, 8.0, 3.0, 3.0, HR - 0.7, 2.2), ('boite', 4.0, 8.0, 3.0, 2.5, HL - 0.7, 2.2),
          ('parabole', X(330), 1.0, HC - 0.7, 0), ('antenne', 20.0, 10.0, HC - 0.7, 3.0), ('cylindre', 35.0, 14.0, 0.6, HR - 0.7, 1.3)]

def EXTRA(k):
    np = k['np']; ba = k['boite_axe']
    for t in BAL:                                           # garde-corps pleins (enduit) des balcons
        z = Zf(t)
        C = [(XB + 0.05, -0.05), (XB + 0.05, -1.15), (XC - 0.05, -1.15), (XC - 0.05, -0.05)]
        for p, q in zip(C, C[1:]): ba(p, q, z, z + 1.0, 0.1, 'enduit')

# ---- vraies fenêtres (relevées à la grille, px de la planche ; aile gauche et arrière : px des textures redressées)
HEROS = 'g'
def fa(x0, y0, x1, y1, **kw): o = dict(u0=U(x0), u1=U(x1), z0=Zf(y1), z1=Zf(y0)); o.update(kw); return o
RC_ = [(96, 113), (138, 152), (181, 197), (223, 242), (271, 290)]
fx = lambda x0, y0, x1, y1, **kw: dict(u0=x0 / 996 * (W - XB), u1=x1 / 996 * (W - XB), z0=(1 - y1 / 1046) * HC, z1=(1 - y0 / 1046) * HC, **kw)
FAV = [fx(a, y0, b, y1) for (a, b) in ((130, 215), (225, 315), (335, 425), (455, 545))                            # bandeaux du corps central
       for (y0, y1) in ((65, 88), (145, 170), (235, 272), (325, 362), (418, 455))]
FAV += [fx(340, 553, 425, 600, etat='roulant', volet=1.0, c_volet=(0.88, 0.86, 0.82))]
RR_ = [(96, 117), (144, 165), (196, 217), (250, 271), (302, 319)]
FAV += [fa(a, y0, b, y1) for (a, b) in ((577, 619), (650, 695), (727, 771)) for (y0, y1) in RR_ if not (a == 577 and y0 == 302)]
FAV += [fa(a, 341, b, 368) for (a, b) in ((330, 374), (380, 422), (505, 548), (573, 621), (646, 694), (717, 769))]   # étages bas
FAV += [fa(a, 420, b, 445) for (a, b) in ((330, 370), (380, 420), (440, 502), (565, 620), (644, 694), (715, 769))]
FAV += [dict(u0=U(280), u1=U(305), z0=Zf(t) + 0.03, z1=Zf(t) + 2.0) for t in BAL[:-1]]                             # portes des balcons
ft = lambda x0, y0, x1, y1, Wt, Ht, L, Hh: dict(u0=x0 / Wt * L, u1=x1 / Wt * L, z0=(1 - y1 / Ht) * Hh, z1=(1 - y0 / Ht) * Hh)
FG = [ft(a, y0, b, y1, 306, 977, XB, HL) for (a, b) in ((30, 79), (122, 167), (191, 242))
      for (y0, y1) in ((32, 76), (122, 165), (228, 280), (338, 390), (450, 503), (568, 625), (680, 735))]
_g = lambda lo, hi: [o for o in FG if lo <= (o['z0'] + o['z1']) / 2 < hi]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FAV, profondeur=0.2), gauche=dict(auto=False, ajouter=_g(0, Z1), profondeur=0.2),
                  gauche1=dict(auto=False, ajouter=_g(Z1, Z2), profondeur=0.2), gauche2=dict(auto=False, ajouter=_g(Z2, 99), profondeur=0.2))
# garde-corps des terrasses en gradins
GARDE_CORPS = [dict(chemin=[(0.1, R1 - 0.1), (0.1, 0.1), (XB - 0.1, 0.1)], z=Z1, h=1.0), dict(chemin=[(0.1, R2 - 0.1), (0.1, R1 + 0.1), (XB - 0.1, R1 + 0.1)], z=Z2, h=1.0)]
# balcons ARRONDIS de l'angle gauche (vue perspective) : un par étage courant, arc de 14 segments autour du coin avant gauche
RB = 1.2
ARB = [(RB - RB * math.cos(math.radians(90 * j / 14)), RB - RB * math.sin(math.radians(90 * j / 14))) for j in range(15)]
DALLES += [dict(chemin=[(0, 2.6)] + ARB + [(2.6, 0)], z=(1 - (yb + 3) / 977) * HL, ep=0.22, saillie=1.0, plan=None, gc=dict(h=0.95))
           for yb in (280, 390, 503, 625, 735)]
# arrière : fenêtres « légères » aux vraies positions (budget)
FR = [ft(a, y0, b, y1, 1302, 1015, W, HR) for (a, b) in ((286, 412), (569, 694), (924, 1007), (1062, 1151))
      for (y0, y1) in ((108, 207), (374, 483), (615, 719), (857, 965)) if not (a == 569 and y0 == 108)]
FR += [ft(569, 175, 690, 235, 1302, 1015, W, HR)]                 # petite baie basse du dernier étage
LEGERES = dict()
OUVERTURES['arriere'] = dict(auto=False, ajouter=FR, profondeur=0.2, cadre=(0.35, 0.33, 0.3))       # arrière : menuiseries complètes (budget suffisant)
for pl, L_ in LEGERES.items(): RELIEFS.setdefault(pl, []).extend([(o['u0'], o['z0'], o['u1'], o['z1'], -0.2) for o in L_])
_EX0 = EXTRA
def EXTRA(k):
    _EX0(k); np = k['np']; face = k['face']; ba = k['boite_axe']
    for pl, L_ in LEGERES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for w in L_:
            A = o + d * w['u0'] - n * 0.18; B = o + d * w['u1'] - n * 0.18
            face([(*A, w['z0']), (*B, w['z0']), (*B, w['z1']), (*A, w['z1'])], 'verre', None, np.array([n[0], n[1], 0]))
            ba(o + d * (w['u0'] - 0.05) + n * 0.05, o + d * (w['u1'] + 0.05) + n * 0.05, w['z0'] - 0.06, w['z0'], 0.14, 'beton')
            cm = o + d * ((w['u0'] + w['u1']) / 2) - n * 0.16
            ba(cm - d * 0.02, cm + d * 0.02, w['z0'], w['z1'], 0.05, 'blanc')
