"""Tour brutaliste ~17 niveaux : 5 travées de loggias à dalles de balcon entre lames verticales beige (pieds évasés en
avant au-dessus du rez-de-chaussée double hauteur), couronnement en gradins, aile basse blanche à droite (balconnets),
annexe basse derrière l'aile, portail d'entrée jaune / violet en saillie (planche assets/zerktouni/planches/
tour_brutaliste.png). Mesures en px de la planche (élévation avant : 12 px/m, sol y = 688, tour x 649 -> 944, aile -> 1002)."""
S = 12.0; X = lambda px: (px - 649) / S; Z = lambda py: (688 - py) / S
WT = X(944); WW = X(1002) - WT; D = 18.0; DW = 12.0; ZM = Z(58.5); ZA = Z(290)
RETOUCHES = []
TEXTURES = dict(avant=dict(rect=(649, 24, 1002, 688), l=X(1002), h=Z(24)),
                # flanc droit de la tour au-dessus de l'aile (vue trois-quarts)
                cote=dict(quad=((400, 23), (521, 184), (526, 405), (400, 386)), l=D, h=Z(30) - ZA),
                # flanc droit de l'aile (vue trois-quarts)
                cote_aile=dict(quad=((504, 406), (567, 524), (585, 1050), (509, 1060)), l=DW, h=ZA),
                # arrière de la tour (vue arrière droite)
                arriere=dict(quad=((1249, 63), (1379, 102), (1379, 556), (1249, 566)), l=WT, h=ZM),
                enduit=dict(rect=(515, 640, 575, 760), l=5.0, h=10.0),
                mur=dict(rect=(515, 640, 575, 760), l=2.5, h=5.0),
                toit=dict(rect=(1150, 330, 1200, 380), l=4.0, h=4.0))
ECHELLES = dict(enduit=6.0)
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=X(1002), z0=0, z1=Z(24)),
             cote=dict(o=(WT, 0), d=(0, 1), l=D, z0=ZA, z1=Z(30)),
             cote_g=dict(tex='cote', o=(0, 0), d=(0, 1), l=D, z0=ZA, z1=Z(30)),
             cote_aile=dict(o=(WT + WW, 0), d=(0, 1), l=DW, z0=0, z1=ZA),
             arriere=dict(o=(WT, D), d=(-1, 0), l=WT, z0=0, z1=ZM))
MURS = [dict(sol=[(0, 0), (WT, 0), (WT, D), (0, D)], z0=0, z1=ZM, plans=['avant', 'cote', 'arriere', 'cote_g'],
             toit=dict(z=ZM, acrotere=False)),
        dict(sol=[(WT, 0), (WT + WW, 0), (WT + WW, DW), (WT, DW)], z0=0, z1=ZA, plans=['avant', 'cote_aile', None, None],
             toit=dict(z=ZA - 0.8)),
        dict(sol=[(WT, DW), (WT + WW, DW), (WT + WW, D), (WT, D)], z0=0, z1=9.0, plans=[None, None, None, None],
             toit=dict(z=8.3))]
# couronnement en gradins : (x0 px, x1 px, haut px) ; recul de 2 m sur l'arrière
for (a, b, h) in [(700, 750, 33), (750, 818, 27), (818, 836, 42), (836, 896, 25), (896, 944, 30)]:
    MURS.append(dict(sol=[(X(a), 0), (X(b), 0), (X(b), D - 2), (X(a), D - 2)], z0=ZM, z1=Z(h),
                     plans=['avant', 'cote' if b == 944 else None, None, None], toit=dict(z=Z(h) - 0.8)))
# ------------------------------------------------------------------ façade avant
LAMES = [(649, 663), (696, 718), (750, 753), (818, 838), (894, 899), (937, 944)]
TRAVEES = dict(A=(663, 696, 70, 549, [(98, 114), (133, 148), (167, 182), (201, 217), (236, 252), (272, 289), (308, 325),
                                     (346, 363), (383, 400), (420, 437), (459, 471), (497, 511), (531, 549)]),
               B=(718, 750, 50, 545, [(66, 83), (107, 116), (137, 150), (175, 185), (211, 221), (239, 257), (274, 293),
                                     (311, 331), (360, 369), (387, 407), (434, 444), (473, 482), (514, 522)]),
               C=(753, 818, 44, 545, [(67, 76), (99, 111), (131, 145), (168, 181), (201, 217), (235, 252), (275, 288),
                                     (310, 330), (347, 365), (383, 402), (421, 440), (470, 478), (509, 517)]),
               D=(838, 894, 40, 545, [(67, 76), (99, 110), (134, 146), (170, 181), (200, 217), (235, 251), (272, 289),
                                     (307, 322), (346, 365), (384, 402), (422, 440), (471, 478), (509, 517)]),
               E=(899, 937, 46, 545, [(75, 86), (111, 122), (144, 155), (176, 190), (208, 225), (243, 261), (280, 298),
                                     (316, 334), (353, 373), (391, 410), (426, 447), (475, 483), (493, 501)]))
R = []
R.append((0, 0, WT, Z(572), -0.6))                                  # rez-de-chaussée vitré double hauteur en retrait
for (a, b) in LAMES: R.append((X(a), 0, X(b), Z(572), 1.5))       # pieds des lames, avancés
R.append((X(854), 0, X(920), Z(599), 1.2))                         # portail jaune / violet en saillie
R.append((X(873), 0, X(903), Z(630), -0.6))                        # porte dans le cadre jaune
for (a, b, zh, zb, bandes) in TRAVEES.values():
    R.append((X(a), Z(zb), X(b), Z(zh), -2.0))                     # loggias
    for (h, bb) in bandes: R.append((X(a), Z(bb), X(b), Z(h), -0.45))   # dalles / allèges des balcons
RELIEFS = dict(avant=R, arriere=[(WT - 9.5, 0, WT - 8.8, ZM, 0.25)])   # descente d'eau
# balconnets de l'aile blanche
DALLES = [dict(chemin=[(X(954), 0), (X(996), 0)], z=Z(y), ep=0.15, saillie=0.38, plan='avant', gc=dict(h=0.9, style='barreaux'))
          for y in (346, 383, 426, 468, 510, 555, 609)]
OBJETS = [('boite', X(770), 6.0, 3.0, 4.0, Z(27) - 0.8, 0.75), ('boite', X(850), 9.0, 2.5, 2.5, Z(25) - 0.8, 0.75),
          ('boite', 2.0, 8.0, 3.0, 3.0, ZM, 0.9)]


def EXTRA(k):
    np = k['np']; fp = k['face_plan']
    za, zb, s = Z(545), Z(572), 1.5                                 # pieds évasés : la lame s'avance de 1,5 m vers le bas
    for (a, b) in LAMES:
        x0, x1 = X(a), X(b)
        fp([(x0, 0, za), (x1, 0, za), (x1, -s, zb), (x0, -s, zb)][::-1], 'avant', np.array([0, -1.0, s / (za - zb)]))
        fp([(x0, 0, za), (x0, 0, zb), (x0, -s, zb)], 'avant', np.array([-1.0, 0, 0]))
        fp([(x1, 0, za), (x1, 0, zb), (x1, -s, zb)], 'avant', np.array([1.0, 0, 0]))
# passe d'affinage 2026-11-26 : vraies fenêtres (détection ; rez-de-chaussée vitré et portail gardés)
# 2e passe (contrôle controle_fenetres.py) : la détection sur la façade avant tombait au hasard dans les loggias -> fenêtres
# mesurées : aile blanche (7 baies x 958 -> 993 px) ; les baies vitrées du fond des loggias restent la photo au fond du
# creux de 2 m (65 baies : menuiseries complètes trop lourdes) ; flanc : colonne de 6 baies à balconnet mesurée
_zc = lambda yf: ZA + (1 - yf) * (Z(30) - ZA)
OUVERTURES = dict(avant=dict(auto=False, ajouter=[dict(u0=X(958), z0=Z(b), u1=X(993), z1=Z(h), etat='vitre')
                                                  for (h, b) in [(321, 341), (362, 382), (402, 423), (443, 463), (483, 504), (524, 544), (575, 595)]] +
                                                 [dict(u0=X(a), z0=Z(600), u1=X(b), z1=Z(580), etat='vitre') for (a, b) in [(664, 697), (718, 746)]]),
                  cote=dict(auto=False, ajouter=[dict(u0=0.419 * D, z0=_zc(b / 983), u1=0.523 * D, z1=_zc(h / 983), etat='vitre')
                                                 for (h, b) in [(70, 160), (215, 300), (360, 445), (510, 590), (665, 750), (825, 905)]]),
                  arriere=dict(zmin=3.0, umax=20.5))
HEROS = 'd'
