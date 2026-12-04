"""Immeuble « bandes granit » (planche assets/bourgonne/planches/bandes_granit.png) : rez-de-chaussée commercial en granit
poli (vitrines, porte d'entrée à grille, rideau métallique) + 7 étages d'enduit crème, colonne gauche en enduit brun
gris texturé, bandes grises peintes, travée droite à balcons gris en saillie (dalles + garde-corps pleins à lames).
Données de la planche : façade ~13,5 m, profondeur 22-24 m, hauteur 30-32 m -> façade 13,5 m, H 30 m, profondeur 22 m.
Élévation de face (en haut à gauche) : 22,6 px/m en largeur, 21,2 px/m en hauteur. Flancs : murs mitoyens gris à bandes
(vues trois-quarts gauche / droite). Arrière : élévation arrière (cour) : colonne centrale de loggias en retrait,
petites fenêtres, édicules sur le toit."""
import math
SX = 305 / 13.5; SZ = (667 - 30) / 30.0
X = lambda px: (px - 52) / SX; Zf = lambda py: (667 - py) / SZ
W = 13.5; H = 30.0; D = 22.0; ZT = H - 1.0
DG = 10.0; DH = 1.3; XG = 4.4                  # gradin en haut à l'arrière du flanc gauche (vue trois-quarts gauche)
# arrière (élévation arrière : 254 px pour 13,5 m, 20,07 px/m en hauteur, sol y = 668)
SR = (668 - 66) / H; HR = (668 - 34) / SR
UR = lambda px: (px - 1162) / 254 * W; ZR = lambda py: (668 - py) / SR
TEXTURES = dict(avant=dict(rect=(52, 30, 357, 667), l=W, h=H),
                cote=dict(quad=((690, 24), (752, 168), (752, 655), (690, 668)), l=D, h=H, px_m=20),
                cote_g=dict(quad=((816, 84), (846, 26), (846, 668), (816, 662)), l=DG, h=H, px_m=20),          # partie avant du flanc gauche
                cote_g2=dict(quad=((783, 178), (816, 110), (816, 662), (783, 655)), l=D - DG, h=H - DH, px_m=20),   # partie arrière, plus basse
                arriere=dict(rect=(1162, 34, 1418, 668), l=W, h=HR),
                mur=dict(rect=(1180, 600, 1230, 650), l=2.5, h=2.5),
                )                                  # toit : couleur unie gris clair (COULEURS), les vues ne montrent pas sa dalle
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=HR),
             cote_g=dict(o=(0, DG), d=(0, -1), l=DG, z0=0, z1=H),
             cote_g2=dict(o=(0, D), d=(0, -1), l=D - DG, z0=0, z1=H - DH),
             gradin=dict(tex='mur', o=(0, DG), d=(1, 0), l=2.5, z0=0, z1=2.5))
MURS = [dict(sol=[(0, 0), (W, 0), (W, DG), (XG, DG), (0, DG)], z0=0, z1=H, plans=['avant', 'cote', None, 'gradin', 'cote_g'], toit=dict(z=ZT)),
        dict(sol=[(XG, DG), (W, DG), (W, D), (XG, D)], z0=0, z1=H, plans=[None, 'cote', 'arriere', None], toit=dict(z=ZT)),
        dict(sol=[(0, DG), (XG, DG), (XG, D), (0, D)], z0=0, z1=H - DH, plans=[None, None, 'arriere', 'cote_g2'], toit=dict(z=ZT - DH))]
COULEURS = dict(lame=(0.22, 0.22, 0.23), panneau=(0.36, 0.36, 0.37), beton=(0.47, 0.47, 0.47), gris=(0.6, 0.6, 0.6), toit=(0.62, 0.6, 0.57))
# ---- façade avant
RA = [(X(56), Zf(575), X(110), H, 0.12)]                               # colonne brune en légère saillie
RA += [(X(73), 0, X(111), Zf(598), -0.3), (X(128), 0, X(180), Zf(598), -0.3),     # vitrines
       (X(211), 0, X(246), Zf(596), -0.4), (X(271), 0, X(340), Zf(601), -0.25)]   # entrée à grille, rideau métallique
# ---- arrière : colonne centrale de loggias en retrait, loggias creusées
U0, U1 = UR(1247), UR(1307)
RR = [(U0, ZR(588), U1, ZR(78) + 3, -0.8)]
for k in range(8):
    t = 120 + 60.2 * k
    RR.append((U0 + 0.05, ZR(t + 31), U1 - 0.05, ZR(t), -2.0))
RELIEFS = dict(avant=RA, arriere=RR)
# ---- balcons gris en saillie de la travée droite : dalle (bande pleine grise, photo) + garde-corps à lames modélisé
RT = [97, 169, 241, 314, 385, 457, 531]                                # haut des garde-corps (px)
XB0 = X(268); SB = 1.3
BAL = [(Zf(r + 34), Zf(r + 16), Zf(r)) for r in RT]                     # (dessous dalle, dessus bande pleine, haut garde-corps)
DALLES = [dict(chemin=[(XB0, 0), (W, 0)], z=zh, ep=zh - zb, saillie=SB, plan='avant') for (zb, zh, zg) in BAL]
OBJETS = [('boite', W - UR(1238), D - 3.0, UR(1238) - UR(1170), 2.6, ZT, ZR(43) - ZT),
          ('boite', W - UR(1340), D - 2.6, UR(1340) - UR(1310), 2.2, ZT, ZR(34) - ZT),
          ('antenne', 5.0, 8.0, ZT, 3.0), ('cylindre', 9.0, 12.0, 0.6, ZT, 1.4, 'gris')]

def EXTRA(k):
    np = k['np']; ba = k['boite_axe']
    for (zb, zh, zg) in BAL:
        a, b = XB0 + 0.04, W - 0.04; y = -SB + 0.05; hg = zg - zh
        C = [(a, 0.0), (a, y), (b, y), (b, 0.0)]
        for f in (0.1, 0.42, 0.74):                                     # 3 lames horizontales sur 3 côtés
            for p, q in zip(C, C[1:]): ba(p, q, zh + hg * f, zh + hg * f + hg * 0.2, 0.09, 'lame')
        for p, q in zip(C, C[1:]):                                      # panneau plein derrière les lames
            m = (np.array(p) + np.array(q)) / 2; c = np.array([(a + b) / 2, y / 2]); dd = (m - c) / max(1e-6, np.linalg.norm(m - c))
            P2 = [np.array(p) - dd * 0.03, np.array(q) - dd * 0.03]
            for sg in (1, -1): k['face']([(*P2[0], zh), (*P2[1], zh), (*P2[1], zg), (*P2[0], zg)], 'panneau', None, np.array([dd[0] * sg, dd[1] * sg, 0]))
        for p, q in zip(C, C[1:]): ba(p, q, zg - 0.06, zg, 0.08, 'lame')     # lisse haute
        for x in np.linspace(a, b, 4): ba((x - 0.04, y), (x + 0.04, y), zh, zg, 0.08, 'lame')   # poteaux
        for yy in (y / 2,): ba((a, yy - 0.04), (a, yy + 0.04), zh, zg, 0.08, 'lame'); ba((b, yy - 0.04), (b, yy + 0.04), zh, zg, 0.08, 'lame')

# ---- vraies fenêtres : chaque baie relevée à la grille sur l'élévation (px de la planche)
import json as _js, os as _os
def fa(x0, y0, x1, y1, **kw): o = dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0)); o.update(kw); return o
HB = [81, 151, 222, 294, 363, 436, 506]                                 # colonne brune
HC = [78, 149, 220, 291, 364, 435, 506]                                 # fenêtre crème gauche
HD = [72, 146, 220, 290, 361, 433, 503]                                 # fenêtre crème droite
FAV = [fa(67, t, 111, t + 29) for t in HB] + [fa(129, t, 180, t + 32) for t in HC] + [fa(203, t, 251, t + 35) for t in HD]
FAV += [dict(u0=X(286), u1=X(332), z0=zh + 0.02, z1=Zf(r - 5)) for (zb, zh, zg), r in zip(BAL, RT)]   # portes-fenêtres des balcons
# arrière : petites fenêtres des ailes (détection automatique, gardée telle quelle pour la position ; ce sont des vitres
# à cadre blanc, pas des volets) + porte et fenêtre au fond de chaque loggia
_T = 'C:/dev/game/assets/bourgonne/textures/bandes_granit/'
def _auto(nom, L, Hh):
    f = _T + nom + '.ouv.json'
    if not _os.path.exists(f): return []
    return [dict(u0=o['u0'] * L, u1=o['u1'] * L, z0=o['v0'] * Hh, z1=o['v1'] * Hh) for o in _js.load(open(f))]
FAR = [o for o in _auto('arriere', W, HR) if o['z1'] < ZR(60) and not (U0 - 0.3 < (o['u0'] + o['u1']) / 2 < U1 + 0.3)]
for k in range(8):
    t = 120 + 60.2 * k
    FAR += [dict(u0=UR(1257), u1=UR(1280), z0=ZR(t + 30), z1=ZR(t + 7)), dict(u0=UR(1288), u1=UR(1305), z0=ZR(t + 30), z1=ZR(t + 7))]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FAV, profondeur=0.25),
                  arriere=dict(auto=False, ajouter=FAR, profondeur=0.2))
