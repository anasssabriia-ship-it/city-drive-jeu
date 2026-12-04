"""Rangée de 10 immeubles mitoyens R+4 de couleurs différentes (planche assets/bourgonne/planches/rangee_pastel.png,
découpée d'une planche de 4 et agrandie x1,9 : vues petites et floues). Un seul glb : un corps par immeuble (sa largeur,
sa hauteur, sa couleur = la photo), loggias en creux sur les immeubles jaune, gris, rose et blanc-rose ; rez-de-chaussée
commercial continu (rideaux, vitrines) ; édicules sur les toits.
L'élévation « Façade principale » fait foi (11 px/m). Côtés gauche / droit : murs mitoyens aveugles des petites vues ;
arrière : vue « Façade arrière » ; toit : vue aérienne."""
S = 11.0; X = lambda px: (px - 39) / S; Zf = lambda py: (920 - py) / S
W = X(424); D = 12.0; HT = Zf(712)
# corps : (bord gauche px, bord droit px, haut px)
CORPS = [(39, 80, 728), (80, 120, 724), (120, 155, 726), (155, 190, 722), (190, 224, 724), (224, 256, 721),
         (256, 296, 720), (296, 349, 723), (349, 399, 721), (399, 424, 726)]
# arbres devant la façade : étage recopié depuis l'étage du dessus, rez-de-chaussée depuis les boutiques voisines
RETOUCHES = [(309, 795, 366, 840, 0, 33), (250, 873, 307, 920, 59, 0), (164, 821, 189, 846, 0, 34), (150, 875, 160, 919, 14, 0)]
TEXTURES = dict(avant=dict(rect=(39, 712, 424, 921), l=W, h=HT),
                cote_g=dict(rect=(506, 727, 600, 920), l=D, h=Zf(728)),
                cote=dict(rect=(658, 728, 760, 920), l=D, h=Zf(726)),
                arriere=dict(rect=(828, 729, 1079, 922), l=W, h=Zf(721)),
                mur=dict(rect=(530, 770, 580, 820), l=3.0, h=3.0),
                toit=dict(rect=(1165, 768, 1195, 790), l=4.0, h=4.0))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=HT),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=Zf(728)),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=Zf(726)),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=Zf(721)))
MURS = []
for i, (a, b, t) in enumerate(CORPS):
    xa, xb = X(a), X(b)
    MURS.append(dict(sol=[(xa, 0), (xb, 0), (xb, D), (xa, D)], z0=0, z1=Zf(t),
                     plans=['avant', 'cote' if i == len(CORPS) - 1 else None, 'arriere', 'cote_g' if i == 0 else None],
                     toit=dict(z=Zf(t) - 0.6)))
RANGS = [(740, 761), (774, 793), (806, 826), (840, 861)]           # rangées de fenêtres (haut, bas px)
LOGGIAS = [(41, 78.5), (121, 153.5), (159.4, 188.8), (193, 222.6)]  # immeubles à loggias
R = [(0, 0, W, Zf(873), -0.25)]                                    # boutiques en léger retrait
for (yt, yb) in RANGS:
    for (a, b) in LOGGIAS: R.append((X(a), Zf(yb), X(b), Zf(yt - 3), -1.0))
for (a, b, t) in CORPS[1::2]: R.append((X(a), Zf(870), X(b), Zf(t), 0.15))   # un immeuble sur deux légèrement en avant (joints)
for (a, b) in LOGGIAS: R.extend([(X(a), Zf(yb), X(b), Zf(yt - 3), -1.0) for (yt, yb) in RANGS])
RELIEFS = dict(avant=R)
GARDE_CORPS = [dict(chemin=[(X(a) + 0.05, -0.05), (X(b) - 0.05, -0.05)], z=Zf(yb), h=0.95, style='barreaux')
               for (yt, yb) in RANGS for (a, b) in LOGGIAS]
OBJETS = [('boite', X(128), 0.6, X(156) - X(128), 3.0, Zf(726) - 0.6, 1.4), ('boite', X(160), 0.6, X(189) - X(160), 3.0, Zf(722) - 0.6, 1.0),
          ('boite', X(230), 0.6, X(254) - X(230), 2.6, Zf(721) - 0.6, 1.2), ('boite', X(262), 0.6, X(290) - X(262), 3.0, Zf(720) - 0.6, 1.3),
          ('boite', X(324), 0.6, X(349) - X(324), 3.0, Zf(723) - 0.6, 1.5), ('boite', X(365), 5.0, 3.0, 3.0, Zf(721) - 0.6, 2.2),
          ('parabole', X(70), 2.0, Zf(728) - 0.6, 190), ('parabole', X(300), 3.0, Zf(723) - 0.6, 170),
          ('antenne', X(210), 6.0, Zf(724) - 0.6, 2.5)]
COULEURS = dict(toit=(0.6, 0.58, 0.55))

# ---- vraies fenêtres : une par immeuble et par étage, aux positions relevées sur l'élévation
HEROS = 'g'
BLANC = (0.85, 0.84, 0.8)
FEN = [(53.5, 72.6, 0), (88.8, 109.4, 0), (127, 150.6, 0), (162, 186, 0), (199, 221, 0), (231.5, 250.6, 0.45),
       (265, 284.4, 0), (300.6, 334.4, 0), (338.8, 344.7, 0), (359.4, 380, 0.45), (402, 414, 0)]
FA = [dict(u0=X(a), u1=X(b), z0=Zf(yb), z1=Zf(yt), etat='roulant' if v else 'vitre', volet=v, c_volet=BLANC)
      for (yt, yb) in RANGS for (a, b, v) in FEN]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, profondeur=0.2, appui=False, cadre=(0.3, 0.3, 0.32)),
                  arriere=dict(auto=True, zmin=4.0))
# arrière : baies relevées à la main sur la texture redressée (1120 x 578 px) ; balcons en saillie des trois immeubles
# du milieu (allèges pleines)
_ur = lambda x: x / 1120 * W; _zr = lambda y: (1 - y / 578) * Zf(721)
_RG = [(65, 122), (192, 250), (325, 385)]
_CL = [(40, 125), (215, 325), (430, 505), (605, 680), (785, 883), (975, 1070)]
FR = [dict(u0=_ur(a), u1=_ur(b), z0=_zr(y1), z1=_zr(y0)) for (y0, y1) in _RG for (a, b) in _CL]
OUVERTURES['arriere'] = dict(auto=False, ajouter=FR, profondeur=0.2, appui=True, cadre=(0.3, 0.3, 0.32))
RELIEFS['arriere'] = [(_ur(a), _zr(y1), _ur(b), _zr(y0), 0.9) for (y0, y1) in ((122, 172), (250, 300), (385, 432))
                      for (a, b) in ((180, 335), (410, 545), (558, 720))]

# (passe 2) hauteurs des corps comme la vue en perspective : corps bas (jaune, petit corps de droite), corps hauts (rose,
# saumon, beige, grand blanc). Pour les corps rehaussés, l'acrotère de la photo est recopié vers le haut (retouche) :
# pas de texture étirée ni de ciel blanc sur le mur.
HAUTS = {0: 737, 1: 728, 2: 726, 3: 716, 4: 722, 5: 710, 6: 716, 7: 710, 8: 721, 9: 731}
RETOUCHES += [(155, 722, 190, 736, 0, -14), (224, 722, 256, 734, 0, -12), (256, 721, 296, 727, 0, -6), (296, 724, 349, 738, 0, -14),
              (296, 724, 349, 738, 0, -28)]
CORPS = [(a, b, HAUTS[i]) for i, (a, b, t) in enumerate(CORPS)]
TEXTURES['avant'] = dict(rect=(39, 700, 424, 921), l=W, h=Zf(700))
PLANS['avant'] = dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=Zf(700))
for i, (a, b, t) in enumerate(CORPS):
    MURS[i]['z1'] = Zf(t); MURS[i]['toit'] = dict(z=Zf(t) - 0.6)
def _haut(x):
    for (a, b, t) in CORPS:
        if X(a) - 1e-6 <= x <= X(b) + 1e-6: return Zf(t)
    return Zf(721)
OBJETS = [(o[0], o[1], o[2], o[3], o[4], _haut(o[1] + 0.3) - 0.6, *o[6:]) if o[0] == 'boite' else
          ((o[0], o[1], o[2], _haut(o[1]) - 0.6, *o[4:]) if o[0] in ('parabole', 'antenne') else o) for o in OBJETS]
# arrière : la photo couvre jusqu'au haut du corps le plus haut (sinon la texture se répète sur les corps rehaussés)
TEXTURES['arriere']['h'] = Zf(708); PLANS['arriere']['z1'] = Zf(708)
FR[:] = [dict(o, z0=o['z0'] * Zf(708) / Zf(721), z1=o['z1'] * Zf(708) / Zf(721)) for o in FR]
RELIEFS['arriere'] = [(a, z0 * Zf(708) / Zf(721), b, z1 * Zf(708) / Zf(721), p) for (a, z0, b, z1, p) in RELIEFS['arriere']]
