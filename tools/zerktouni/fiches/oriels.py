"""Immeuble beige de 9 niveaux : rez-de-chaussée en marbre brun à vitrines, façade centrale à cadres en relief autour des
fenêtres (gros cadres aux 2 étages sous l'attique), attique en retrait sous une pergola sur poteaux, oriel vitré en saillie
sur l'angle avant droit, côté gauche à colonnes d'oriels (planche assets/bourgonne/planches/oriels.png).
Mesures : élévation avant (vue en haut à droite, 19,4 px/m), élévation latérale droite (vue en bas à droite), côté gauche
redressé sur la vue trois-quarts."""
S = 19.4
U = lambda px: (px - 1040) / S
Zf = lambda py: (567 - py) / S
W = U(1318); WC = U(1265); H = Zf(25); ZG = Zf(495); PO = 1.0; D = 15.0
RETOUCHES = [(1265, 36, 1318, 47, 0, -11)]                   # au-dessus de l'oriel (ciel) : haut de l'oriel recopié
TEXTURES = dict(avant=dict(rect=(1040, 25, 1318, 567), l=W, h=H, px_m=36),
                droite=dict(rect=(1172, 650, 1400, 1045), l=D + PO, h=H),
                gauche=dict(quad=((98, 200), (268, 100), (268, 1058), (98, 1045)), l=D, h=H, px_m=40),
                mur=dict(rect=(1330, 760, 1360, 790), l=2.5, h=2.5),
                # arrière : n'apparaît sur aucune vue -> mur mitoyen propre (bande nue du côté droit, répétée), petites fenêtres
                arr=dict(rect=(1322, 650, 1338, 1045), l=W, h=H, u_noeuds=[(0, 0.0), (1, 0.125), (0, 0.1251), (1, 0.25), (0, 0.2501), (1, 0.375), (0, 0.3751), (1, 0.5), (0, 0.5001), (1, 0.625), (0, 0.6251), (1, 0.75), (0, 0.7501), (1, 0.875), (0, 0.8751), (1, 1.0)]))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             oriel=dict(tex='avant', o=(0, -PO), d=(1, 0), l=W, z0=0, z1=H),
             droite=dict(o=(W, -PO), d=(0, 1), l=D + PO, z0=0, z1=H),
             arriere=dict(tex='arr', o=(W, D), d=(-1, 0), l=W, z0=0, z1=H),
             gauche=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H))
MURS = [dict(sol=[(0, 0), (W, 0), (W, D), (0, D)], z0=0, z1=H, plans=['avant', 'droite', 'arriere', 'gauche'],
             toit=dict(z=H - 0.8)),
        dict(sol=[(WC, -PO), (W, -PO), (W, 0), (WC, 0)], z0=ZG, z1=H, plans=['oriel', 'droite', None, None], toit=dict(z=H))]

# mesures en mètres sur la texture avant redressée (u depuis le bord gauche de la façade centrale, z depuis le sol)
FU = [(1.1, 3.1), (4.6, 6.7), (8.0, 10.1)]                     # trois travées de fenêtres
FZ = [(21.0, 22.3), (17.9, 19.2), (14.6, 15.8), (11.5, 12.7), (8.5, 9.7), (5.4, 6.6)]
R = []
for (a, b) in ((0.5, 3.1), (4.2, 6.9), (7.4, 10.0), (12.3, 14.2)): R.append((a, 0, b, ZG - 0.25, -0.35))   # vitrines
R.append((0, ZG - 0.25, W, ZG, 0.15))                                                                   # bandeau
for (a, b) in ((0.9, 3.4), (4.4, 6.9), (7.8, 10.3)): R.append((a, ZG + 0.3, b, 16.4, 0.2))   # cadres verticaux
R += [(0.5, 16.4, 3.6, 23.6, 0.5), (3.7, 19.8, 7.0, 23.6, 0.3), (7.0, 16.4, 10.4, 23.6, 0.5)]   # gros cadres
for (zb, zh) in FZ:
    for (a, b) in FU: R.append((a, zb, b, zh, -0.15))
R.append((0, 24.0, WC, 26.8, -1.3))                           # attique en retrait sous la pergola
POT = (0.35, 3.8, 7.15, 10.45)
for p in POT: R.append((p - 0.2, 24.0, p + 0.2, 26.8, 0.0))  # poteaux
R.append((0, 26.8, WC, H, 0.3))                               # poutre avant de la pergola
RELIEFS = dict(avant=R,
               gauche=[(4.3, ZG, 5.0, H - 0.6, 0.6), (7.7, ZG, 8.2, H - 0.6, 0.45), (0, 0, D, ZG - 0.2, -0.3)],
               droite=[(PO + 0.2, 0, D + PO - 0.2, ZG - 0.3, -0.25)], arriere=[(0.2, 0, W - 0.2, ZG - 0.3, -0.25)])
OBJETS = [('boite', 6.0, 6.6, 3.0, 2.8, H - 0.8, 2.2), ('antenne', 9.5, 10.0, H - 0.8, 3.0)]
COULEURS = dict(toit=(0.5, 0.47, 0.42))


def EXTRA(k):
    """Pergola : poutres transversales du mur de l'attique à la poutre avant."""
    for p in POT:
        k['boite_axe']((p, 1.3), (p, -0.3), H - 0.55, H - 0.15, 0.22, 'beton')

# ---------------------------------------------------------------- passe d'affinage : vraies fenêtres
HEROS = 'g'
_F = [dict(u0=a, u1=b, z0=zb, z1=zh, etat='roulant', volet=v, c_volet=(0.8, 0.76, 0.7))
      for (zb, zh) in FZ for (a, b), v in zip(FU, (0.5, 0.3, 0.7))]
_ARR = [dict(u0=u, u1=u + 0.9, z0=(1045 - y - 15) / 14.14, z1=(1045 - y) / 14.14, etat='roulant', volet=0.4, c_volet=(0.8, 0.76, 0.7))
        for u in (3.0, 10.5) for y in (680, 727, 772, 818, 862, 908, 953)]
OUVERTURES = dict(avant=dict(auto=False, ajouter=_F), droite=dict(zmin=ZG + 0.3), gauche=dict(zmin=ZG + 0.3, exclude_=0, exclure=[(6.4, 0, 8.4, H)]),
                  arriere=dict(auto=False, ajouter=_ARR))

# ---------------------------------------------------------------- 2e passe : oriels en vrai volume
import math as _m
# oriel vitré de l'angle avant droit : baies creusées étage par étage sur la face avant ET le retour (angle vitré, poteau
# d'angle mince), allèges pleines entre les étages, garde-corps aux étages qui en ont (mesures sur la texture avant)
_NIV = [(23.2, 25.9, True), (20.2, 22.7, True), (17.0, 19.8, True), (13.9, 16.6, False), (10.8, 13.6, False),
        (7.7, 10.4, True), (4.4, 7.3, True)]
RELIEFS.setdefault('oriel', [])
for (zb, zh, gc) in _NIV:
    RELIEFS['oriel'].append((WC + 0.12, zb, W - 0.1, zh, -0.4))
    RELIEFS['droite'].append((0.1, zb, PO - 0.08, zh, -0.4))
GARDE_CORPS = [dict(chemin=[(WC + 0.15, -PO + 0.05), (W - 0.05, -PO + 0.05), (W - 0.05, -0.1)], z=zb, h=1.0, style='tubes')
               for (zb, zh, gc) in _NIV if gc]
# côté gauche : oriel arrondi (vitré, allèges courbes) près de l'angle arrière, loggias à garde-corps près de l'angle avant
_c, _hw, _pr = D - 2.45, 1.85, 1.1
_ARC = [(-_pr * _m.cos(_m.radians(t)), _c + _hw * _m.sin(_m.radians(t))) for t in range(-90, 91, 12)]
MURS.append(dict(sol=_ARC[::-1] if False else [(0.0, _c + _hw)] + _ARC[::-1][1:-1] + [(0.0, _c - _hw)], z0=ZG, z1=H - 1.4,
                 plans=['gauche'] * (len(_ARC) - 1) + [None], toit=dict(z=H - 1.4)))
_NG = [(23.6, 26.0), (20.6, 23.0), (17.4, 20.0), (14.2, 16.9), (11.0, 13.8), (7.9, 10.6), (4.6, 7.5)]
for (zb, zh) in _NG:
    RELIEFS['gauche'].append((11.6, zb, D - 0.15, zh, -1.0))                    # loggias de l'angle avant gauche
    GARDE_CORPS.append(dict(chemin=[(-0.05, D - 11.65), (-0.05, 0.2)], z=zb, h=1.0, style='tubes'))
