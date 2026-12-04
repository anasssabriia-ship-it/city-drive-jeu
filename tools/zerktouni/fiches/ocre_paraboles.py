"""Immeuble ocre usé « paraboles » (planche assets/bourgonne/planches/ocre_paraboles.png) : 7 étages sur soubassement à
soupiraux grillagés, enduit orange très usé (taches, coulures) ; colonnes de bow-windows / loggias vitrées en saillie à
garde-corps en croix (colonne gauche, colonne des bow-windows, colonne centrale, colonne d'angle droite) ; paraboles bleues
et grises sur l'acrotère.
Façade : élévation de face (21,3 px/m, étage 3,0 m). Flanc droit : vue « side / rear angle » (quad) ; flanc gauche : vue
trois-quarts gauche (quad). Arrière : absent des vues (seul un schéma « REAR » montre une grille de fenêtres) -> enduit de
la planche + fenêtres simples en grille comme le schéma."""
import math
S = 21.3; X = lambda px: (px - 107) / S; Zf = lambda py: (598 - py) / S
W = X(643); H = Zf(90); D = 15.0; ZT = H - 0.8
RETOUCHES = [(107, 110, 186, 128, 0, -20), (598, 110, 645, 128, 0, -20),      # ciel au-dessus des parties plus basses du toit
             (186, 96, 230, 104, 0, -8), (230, 100, 598, 106, 0, -12)]
TEXTURES = dict(avant=dict(rect=(107, 90, 643, 598), l=W, h=H),
                cote=dict(quad=((703, 653), (1002, 761), (1002, 1040), (703, 1045)), l=D, h=H),
                cote_g=dict(quad=((789, 250), (899, 92), (899, 597), (789, 592)), l=D, h=H,
                            u_noeuds=[(0.5, 0), (1.0, 0.5), (0.5, 0.5005), (1.0, 1.0)]),   # moitié arrière (très floue) = moitié avant, nette
                mur=dict(rect=(712, 760, 752, 800), l=2.5, h=2.5))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H),
             arriere=dict(tex='mur', o=(W, D), d=(-1, 0), l=2.5, z0=0, z1=2.5))
MURS = [dict(sol=[(0, 0), (W, 0), (W, D), (0, D)], z0=0, z1=H, plans=['avant', 'cote', 'arriere', 'cote_g'], toit=dict(z=ZT))]
COULEURS = dict(parabole=(0.05, 0.13, 0.38), toit=(0.55, 0.45, 0.36))
ZB = Zf(567)                                                       # dessus du soubassement
COLS = [(150, 184, 0.5), (228, 276, 0.6), (393, 453, 0.6), (598, 643, 0.6)]    # colonnes de bow-windows / loggias vitrées
EP = 0.32                                                        # largeur des pans biais des bow-windows
PANS = [(X(a), X(b), p, True, b < 640) for (a, b, p) in COLS]    # (u0, u1, saillie, pan gauche, pan droit) ; la colonne d'angle n'a pas de pan à droite
RA = [(0, 0, W, ZB, 0.08)] + [(u0 + EP, ZB, (u1 - EP) if pd else u1, Zf(112), p) for (u0, u1, p, pg, pd) in PANS]
RELIEFS = dict(avant=RA)
# paraboles sur l'acrotère (positions de l'élévation ; bleues et grises)
PAR = [(145, 0), (222, -15), (293, 10), (343, 20), (440, -10), (470, 5), (515, 15), (608, -20), (625, 10), (270, 0), (330, -5), (400, 15)]
OBJETS = [('parabole', X(px), 0.7 + 0.3 * (i % 3), ZT, az) for i, (px, az) in enumerate(PAR)]
OBJETS += [('boite', 9.0, 6.0, 3.0, 3.0, ZT, 2.4), ('antenne', 14.0, 8.0, ZT, 3.0), ('antenne', 4.0, 10.0, ZT, 2.5)]

# ---- vraies fenêtres : relevées à la main sur les textures redressées (px de la texture ; avant 805 x 763, flancs 480 x 763)
HEROS = 'g'
def tp(L, Wt, Ht):
    return lambda x0, y0, x1, y1, v=0.0: dict(u0=x0 / Wt * L, u1=x1 / Wt * L, z0=(1 - y1 / Ht) * H, z1=(1 - y0 / Ht) * H,
                                              etat='roulant' if v else 'vitre', volet=v, c_volet=(0.42, 0.42, 0.42))
fa = tp(W, 805, 763)
FAV = [fa(272, 55, 326, 97, 0.3), fa(357, 55, 410, 95), fa(573, 63, 627, 113), fa(660, 63, 713, 113),
       fa(268, 150, 328, 192), fa(357, 152, 408, 190), fa(575, 157, 627, 205), fa(660, 158, 722, 205),
       fa(268, 243, 328, 296, 0.9), fa(357, 243, 410, 296, 0.9), fa(575, 244, 627, 296), fa(660, 244, 722, 296, 0.6),
       fa(268, 340, 328, 390), fa(357, 340, 418, 390), fa(575, 338, 627, 390), fa(660, 345, 728, 400),
       fa(268, 435, 328, 485, 0.8), fa(357, 435, 410, 485), fa(575, 435, 630, 485), fa(660, 435, 720, 485),
       fa(268, 527, 328, 577), fa(357, 527, 413, 577, 0.9), fa(575, 527, 630, 577), fa(663, 540, 718, 580),
       fa(268, 632, 328, 680), fa(357, 632, 410, 670), fa(578, 632, 630, 680), fa(663, 632, 718, 680)]
# colonnes en saillie : bow-windows / loggias vitrées, une baie par étage
FAV += [fa(62, 80, 110, 118), fa(62, 150, 115, 210), fa(62, 270, 108, 305), fa(75, 365, 110, 398), fa(75, 440, 108, 488),
        fa(70, 540, 125, 580), fa(65, 618, 125, 670)]
FAV += [fa(185, 30, 245, 90), fa(185, 150, 245, 190), fa(185, 225, 245, 285), fa(185, 320, 245, 380), fa(185, 415, 245, 475),
        fa(192, 525, 235, 572), fa(188, 620, 245, 668)]
FAV += [fa(434, 45, 516, 97), fa(440, 140, 515, 195), fa(434, 232, 516, 288), fa(434, 328, 516, 384), fa(434, 420, 516, 478),
        fa(434, 520, 516, 577), fa(434, 615, 516, 670)]
FAV += [fa(747, 50, 795, 108), fa(747, 150, 795, 200), fa(748, 240, 795, 290), fa(748, 335, 795, 385), fa(748, 430, 795, 488),
        fa(748, 530, 795, 585), fa(748, 620, 795, 670)]
fc = tp(D, 480, 763)
RG = [(35, 85), (140, 190), (243, 295), (348, 400), (453, 503), (560, 612)]
FC = [fc(a, y0, b, y1) for (a, b) in ((150, 172), (200, 238), (262, 278), (293, 320), (357, 370), (405, 428)) for (y0, y1) in RG]
FC += [fc(147, 660, 173, 712), fc(200, 660, 238, 712)]
fg = tp(D, 480, 763)
FG = [fg(a, y0, b, y1) for (a, b) in ((285, 322), (352, 383), (415, 458)) for (y0, y1) in
      ((60, 105), (155, 200), (252, 300), (347, 398), (443, 490), (540, 585), (635, 685))]
FG += [fg(a - 240, y0, b - 240, y1) for (a, b) in ((285, 322), (352, 383), (415, 458)) for (y0, y1) in
       ((60, 105), (155, 200), (252, 300), (347, 398), (443, 490), (540, 585), (635, 685))]          # moitié arrière (recopie de l'avant)
for o in FAV:                                                     # baies des bow-windows : sur la face avant (entre les pans)
    for (u0, u1, p, pg, pd) in PANS:
        if u0 - 0.2 < (o['u0'] + o['u1']) / 2 < u1 + 0.2:
            o['u0'] = max(o['u0'], u0 + EP + 0.06); o['u1'] = min(o['u1'], (u1 - EP - 0.06) if pd else u1 - 0.1)
OUVERTURES = dict(avant=dict(auto=False, ajouter=FAV, profondeur=0.22))
# flancs : fenêtres « légères » (baie creusée + vitre + meneau + appui) AUX VRAIES POSITIONS, pour tenir sous 25 000 triangles
LEGERES = dict(cote=FC)
OUVERTURES["cote_g"] = dict(auto=False, ajouter=FG, profondeur=0.2)          # flanc gauche (côté héros) : menuiseries complètes
for pl, L_ in LEGERES.items(): RELIEFS.setdefault(pl, []).extend([(o['u0'], o['z0'], o['u1'], o['z1'], -0.2) for o in L_])
# arrière : aucune vue -> fenêtres simples (baie en creux + vitre sombre + appui) en grille comme le schéma « REAR » (6 x 7)
SIMPLES = [dict(u0=u, u1=u + 1.2, z0=ZB + 1.0 + 3.0 * j, z1=ZB + 2.4 + 3.0 * j) for u in [2.5 + 3.9 * i for i in range(6)] for j in range(7)]
RELIEFS['arriere'] = [(o['u0'], o['z0'], o['u1'], o['z1'], -0.2) for o in SIMPLES]

def _pans(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']; z0, z1 = ZB, Zf(112)
    for (u0, u1, p, pg, pd) in PANS:
        for (a, b, sg) in ((u0, u0 + EP, -1), (u1, u1 - EP, 1)):
            if (sg < 0 and not pg) or (sg > 0 and not pd): continue
            A = (a, 0.0); B = (b, -p); n = np.array([sg * p, -EP * 1.0, 0.0])
            face_plan([(*A, z0), (*B, z0), (*B, z1), (*A, z1)], 'avant', n)
            for (z, nz) in ((z0, -1.0), (z1, 1.0)): face([(*A, z), (*B, z), (b, 0.0, z)], 'beton', None, np.array([0, 0, nz]))

def EXTRA(k):
    _pans(k)
    np = k['np']; face = k['face']; ba = k['boite_axe']
    q = k['PLANS']['arriere']; o = np.array(q['o'], float); d = np.array(q['d'], float); n = np.array([d[1], -d[0]])
    for pl, L_ in LEGERES.items():
        q2 = k['PLANS'][pl]; o2 = np.array(q2['o'], float); d2 = np.array(q2['d'], float); n2 = np.array([d2[1], -d2[0]])
        for w in L_:
            A = o2 + d2 * w['u0'] - n2 * 0.18; B = o2 + d2 * w['u1'] - n2 * 0.18
            face([(*A, w['z0']), (*B, w['z0']), (*B, w['z1']), (*A, w['z1'])], 'verre', None, np.array([n2[0], n2[1], 0]))
            ba(o2 + d2 * (w['u0'] - 0.05) + n2 * 0.05, o2 + d2 * (w['u1'] + 0.05) + n2 * 0.05, w['z0'] - 0.06, w['z0'], 0.14, 'beton')
            cm = o2 + d2 * ((w['u0'] + w['u1']) / 2) - n2 * 0.16
            ba(cm - d2 * 0.02, cm + d2 * 0.02, w['z0'], w['z1'], 0.05, 'blanc')
    for w in SIMPLES:
        A = o + d * w['u0'] - n * 0.18; B = o + d * w['u1'] - n * 0.18
        face([(*A, w['z0']), (*B, w['z0']), (*B, w['z1']), (*A, w['z1'])], 'verre', None, np.array([n[0], n[1], 0]))
        ba(o + d * (w['u0'] - 0.05) + n * 0.05, o + d * (w['u1'] + 0.05) + n * 0.05, w['z0'] - 0.06, w['z0'], 0.14, 'beton')
