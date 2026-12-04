"""Immeuble « AIZZAIM » (planche assets/bourgonne/planches/aizzaim.png, découpée d'une planche de 4 et agrandie x1,9) :
trois corps mitoyens R+4 sur une même façade de 22 m ; à gauche corps blanc plus bas (bandeaux de fenêtres en longueur,
garde-corps blanc sur la terrasse), au milieu corps à volets bruns et balustrade sombre en haut, loggia sombre au 1er ;
à droite corps à deux colonnes de loggias (garde-corps à barreaux). Bandeau noir de l'enseigne AIZZAIM / الزعيم sur les
deux premiers corps (gardé : il est sur la façade), stores beiges, rideaux métalliques.
Élévation « Façade principale » (fait foi, 30 px/m) ; côtés et arrière : petites vues (côté gauche aveugle, côté droit
aveugle avec une colonne de fenêtres, arrière à 4 colonnes de fenêtres) ; toit : vue aérienne (dalle rouge brique)."""
import math
S = 30.0; X = lambda px: (px - 97.5) / S; Zf = lambda py: (617 - py) / S
W = X(757.5); D = 12.0
XL, XM = X(353), X(563)                         # limites des trois corps
HL, HM, HR = Zf(116), Zf(79), Zf(85)            # hauts des corps (gauche, milieu, droite)
HT = Zf(60)
# pots de plantes devant les boutiques : recopie de la vitrine / du rideau voisin
RETOUCHES = [(120, 572, 150, 617, -34, 0), (240, 578, 258, 617, -22, 0), (402, 570, 459, 617, -57, 0), (483, 570, 525, 617, 57, 0)]
TEXTURES = dict(avant=dict(rect=(97, 60, 758, 617), l=X(758) - X(97), h=HT),
                cote_g=dict(rect=(106, 736, 274, 941), l=D, h=HL),
                cote=dict(quad=((519, 713), (659, 723), (659, 941), (519, 941)), l=D, h=HR),
                arriere=dict(rect=(741, 714, 984, 941), l=W, h=HM),
                mur=dict(rect=(160, 800, 230, 850), l=2.5, h=2.0),
                toit=dict(rect=(1150, 790, 1190, 815), l=4.0, h=4.0))
PLANS = dict(avant=dict(o=(X(97), 0), d=(1, 0), l=X(758) - X(97), z0=0, z1=HT),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=HL),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=HR),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=HM))
MURS = [dict(sol=[(0, 0), (XL, 0), (XL, D), (0, D)], z0=0, z1=HL, plans=['avant', None, 'arriere', 'cote_g'], toit=dict(z=HL - 0.25)),
        dict(sol=[(XL, 0), (XM, 0), (XM, D), (XL, D)], z0=0, z1=HM, plans=['avant', None, 'arriere', None], toit=dict(z=HM - 0.6)),
        dict(sol=[(XM, 0), (W, 0), (W, D), (XM, D)], z0=0, z1=HR, plans=['avant', 'cote', 'arriere', None], toit=dict(z=HR - 0.6))]
COULEURS = dict(toit=(0.55, 0.3, 0.25), toile=(0.82, 0.76, 0.64))
u = lambda px: X(px) - X(97)                    # abscisse dans le plan 'avant'
# reliefs de la façade avant
RA = [(u(97), Zf(519), u(571), Zf(479), 0.28),                  # caisson noir de l'enseigne
      (u(100), 0, u(560), Zf(519), -0.25),                       # boutiques sous l'enseigne
      (u(578), 0, u(751), Zf(503), -0.25),
      (u(355), Zf(479), u(561), Zf(402), -1.0)]                  # loggia sombre du 1er (corps du milieu)
LOGG = [(133, 199), (212, 285), (300, 383), (406, 485)]           # loggias du corps de droite (haut, bas en px)
for (yt, yb) in LOGG:
    for (a, b) in ((566, 632), (659, 747)): RA.append((u(a), Zf(yb), u(b), Zf(yt), -1.2))
RELIEFS = dict(avant=RA)
AUVENTS = [dict(plan='avant', u0=u(100), u1=u(217), zh=Zf(519), zb=Zf(545), saillie=1.1, joue=0.18),
           dict(plan='avant', u0=u(220), u1=u(345), zh=Zf(519), zb=Zf(556), saillie=1.2, joue=0.2),
           dict(plan='avant', u0=u(372), u1=u(560), zh=Zf(521), zb=Zf(556), saillie=1.2, joue=0.2),
           dict(plan='avant', u0=u(578), u1=u(750), zh=Zf(503), zb=Zf(531), saillie=1.1, joue=0.2)]
GARDE_CORPS = ([dict(chemin=[(X(a) + 0.04, -0.06), (X(b) - 0.04, -0.06)], z=Zf(yb), h=0.9, style='barreaux')
                for (yt, yb) in LOGG for (a, b) in ((566, 632), (659, 747))] +
               [dict(chemin=[(0.1, D - 0.1), (0.1, 0.1), (XL - 0.05, 0.1)], z=HL, h=0.95, style='tubes'),       # terrasse du corps gauche
                dict(chemin=[(XL + 0.05, 0.1), (XM - 0.05, 0.1)], z=HM, h=0.5, style='barreaux')])             # balustrade sombre
OBJETS = [('boite', XL + 1.2, D - 3.2, 5.0, 3.0, HM - 0.6, 2.2), ('boite', W - 3.6, D - 3.6, 3.0, 2.8, HR - 0.6, 2.4),
          ('boite', XM + 2.0, 3.0, 1.2, 1.0, HR - 0.6, 0.8, 'blanc'),
          ('parabole', X(475), 1.2, HM - 0.6, 180), ('parabole', X(547), 1.0, HM - 0.6, 190), ('parabole', X(722), 1.0, HR - 0.6, 175)]

# ---- vraies fenêtres : chaque baie relevée sur l'élévation (px de la planche)
HEROS = 'd'
BRUN = (0.4, 0.25, 0.19); BEIGE = (0.72, 0.62, 0.45); GRIS = (0.68, 0.66, 0.62); SOMBRE = (0.36, 0.32, 0.29)
def fa(x0, y0, x1, y1, v=0.0, c=BRUN): return dict(u0=u(x0), u1=u(x1), z0=Zf(y1), z1=Zf(y0), etat='roulant' if v else 'vitre', volet=v, c_volet=c)
FA = [fa(104, 148, 218, 187), fa(218, 148, 331, 187),                                  # corps gauche : bandeaux de fenêtres
      fa(104, 239, 218, 276), fa(218, 239, 331, 276),
      fa(116, 330, 179, 362), fa(220, 330, 300, 362),
      fa(159, 424, 215, 455), fa(249, 414, 341, 476, 1.0, GRIS),                      # 1er : fenêtre + store gris
      fa(384, 126, 452, 164, 1.0), fa(480, 126, 542, 164, 1.0),                        # corps du milieu : volets bruns
      fa(384, 214, 452, 255, 1.0), fa(480, 214, 542, 255, 0.67, BEIGE),
      fa(384, 309, 452, 351, 1.0), fa(480, 309, 542, 351, 0.55),
      fa(564, 135, 630, 171, 1.0, SOMBRE), fa(676, 137, 713, 199),                      # corps de droite : dans les loggias
      fa(588, 227, 626, 258), fa(676, 219, 713, 285),
      fa(588, 315, 626, 352), fa(676, 317, 713, 383),
      fa(574, 412, 630, 452), fa(661, 412, 738, 454)]
FA = [o for o in FA]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, profondeur=0.2, cadre=(0.35, 0.24, 0.18), appui=False),
                  cote=dict(auto=True), arriere=dict(auto=True, zmin=1.0))
# côté droit et arrière : baies détectées (ouvertures.py), taches et petits restes écartés ; toutes vitrées (photo : vitres
# claires à petits bois, pas de volets roulants)
import json as _js, os as _os
_T = 'C:/dev/game/assets/bourgonne/textures/aizzaim/'
def _det(nom, L, Hh, wmin=0.8, hmin=0.8, wmax=2.2):
    f = _T + nom + '.ouv.json'
    if not _os.path.exists(f): return []
    r = []
    for o in _js.load(open(f)):
        w, h = (o['u1'] - o['u0']) * L, (o['v1'] - o['v0']) * Hh
        if wmin <= w <= wmax and h >= hmin:
            r.append(dict(u0=o['u0'] * L, u1=o['u1'] * L, z0=o['v0'] * Hh, z1=o['v1'] * Hh))
    return r
OUVERTURES['cote'] = dict(auto=False, ajouter=_det('cote', D, HR), cadre=(0.85, 0.85, 0.83))
OUVERTURES['arriere'] = dict(auto=False, ajouter=_det('arriere', W, HM), cadre=(0.85, 0.85, 0.83))
# arrière : relevé à la main sur la texture redressée (4 colonnes x 4 rangées + la baie haute du milieu)
_CR = [(4.5, 7.16), (9.99, 11.77), (15.08, 16.82), (17.9, 19.68)]
_RR = [(12.64, 14.68), (8.88, 10.83), (5.02, 7.07), (1.26, 3.42)]
OUVERTURES['arriere']['ajouter'] = [dict(u0=a, u1=b, z0=c, z1=d) for (c, d) in _RR for (a, b) in _CR] + [dict(u0=9.99, u1=11.77, z0=15.27, z1=17.0)]
OUVERTURES['cote']['ajouter'] = [o for o in OUVERTURES['cote']['ajouter'] if o['u0'] < 7.0]     # (la tache près du haut n'est pas une baie)
# (passe 2) loggias : sol, plafond et joues en enduit peint (kind 'f') au lieu de la photo étirée en profondeur
# (le fond de la loggia du 1er garde la photo)
RELIEFS['avant'] = [(r[0], r[1], r[2], r[3], r[4], 'f') if r[4] <= -0.99 and len(r) == 5 else r for r in RELIEFS['avant']]
COULEURS['tableau'] = (0.62, 0.6, 0.57)
