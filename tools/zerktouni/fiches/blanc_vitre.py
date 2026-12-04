"""Immeuble blanc à mur-rideau (planche assets/bourgonne/planches/blanc_vitre.png) : rez-de-chaussée en pierre sombre
vitré + 7 étages, peau blanche à fenêtres en bande (moitié gauche de la façade), mur-rideau vitré sur toute la hauteur des
étages (moitié droite, meneaux modélisés), loggia en attique au-dessus du mur-rideau (cadre sombre qui déborde l'angle,
claustra de lames) ; flanc droit à 7 travées de fenêtres, stores noirs inclinés aux étages 4 à 6 ; flanc gauche à 4-5
travées. Élévation de face : vue en haut à gauche (20,5 px/m) ; flanc droit : vue trois-quarts droite (quad) ; flanc
gauche : vue trois-quarts gauche (quad) ; arrière : aucune vue -> mur aveugle (texture de mur) et petites fenêtres."""
import math
S = 20.5; X = lambda px: (px - 193) / S; Zf = lambda py: (539 - py) / S
W = X(502); H = Zf(15); D = 15.0; ZG = Zf(476); ZT = H - 0.6
HEROS = 'd'
TEXTURES = dict(avant=dict(rect=(193, 15, 502, 539), l=W, h=H),
                cote=dict(quad=((1104, 42), (1265, 165), (1265, 528), (1104, 533)), l=D, h=H,
                          u_noeuds=[(0, 0), (0.208, 0.208), (0.365, 0.333), (0.521, 0.457), (0.646, 0.581), (0.76, 0.706), (0.854, 0.83), (0.954, 0.954), (1, 1)]),
                gauche=dict(quad=((172, 705), (345, 598), (345, 1045), (172, 1040)), l=D, h=H),
                mur=dict(rect=(340, 130, 380, 330), l=2.5, h=10.0),
                pierre=dict(rect=(200, 477, 490, 489), l=6.0, h=0.6))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             gauche=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H),
             arriere=dict(tex='mur', o=(W, D), d=(-1, 0), l=2.5, z0=ZG, z1=ZG + 10.0),
             arr_rdc=dict(tex='pierre', o=(W, D), d=(-1, 0), l=6.0, z0=0, z1=0.6))
SOL = [(0, 0), (W, 0), (W, D), (0, D)]
MURS = [dict(sol=SOL, z0=0, z1=ZG, plans=['avant', 'cote', 'arr_rdc', 'gauche']),
        dict(sol=SOL, z0=ZG, z1=H, plans=['avant', 'cote', 'arriere', 'gauche'], toit=dict(z=ZT))]
COULEURS = dict(metal=(0.1, 0.11, 0.13), toit=(0.6, 0.6, 0.6), verre=(0.12, 0.18, 0.26))
# mur-rideau : creux de 0,2 m (photo du verre au fond), meneaux et traverses modélisés
CRx = [386.6, 408.7, 429.7, 450.8, 471.8, 495.5]
CRy = [104, 150, 176, 213, 239, 276, 302, 334, 365, 378, 410, 442, 474]
LX0, LX1, LZ0, LZ1 = X(357), X(509), Zf(89), Zf(44)          # loggia en attique (cadre sombre)
AVR = 0.3                                                   # (affinage) moitié droite en avancée de 0,3 m sur la moitié gauche
RELIEFS = dict(avant=[(X(332), ZG, W, H, AVR), (X(CRx[0]), Zf(CRy[-1]), W, Zf(CRy[0]), AVR - 0.2),
                      (LX0 + 0.25, LZ0 + 0.25, W, LZ1 - 0.25, AVR - 1.3)])
GARDE_CORPS = [dict(chemin=[(LX0 + 0.25, -0.42), (W + 0.12, -0.42)], z=LZ0 + 0.25, h=1.0, style='barreaux')]
OBJETS = [('boite', 3.0, 6.0, 3.0, 3.5, ZT, 2.6), ('boite', 9.5, 9.0, 2.5, 2.0, ZT, 1.2, 'beton')]

def EXTRA(k):
    np = k['np']; ba = k['boite_axe']; face = k['face']
    z0, z1 = Zf(CRy[-1]), Zf(CRy[0])
    for px in CRx:
        x = min(W - 0.05, X(px)); ba((x, 0.03 - AVR), (x, 0.2 - AVR), z0, z1, 0.09, 'metal')
    for py in CRy:
        z = Zf(py); ba((X(CRx[0]), 0.1 - AVR), (W - 0.02, 0.1 - AVR), z - 0.045, z + 0.045, 0.2, 'metal')
    # cadre de la loggia en attique : il déborde de 0,3 m en avant et de 0,35 m sur l'angle
    e = 0.25
    ba((LX0, -0.15 - AVR), (W + 0.35, -0.15 - AVR), LZ1 - e, LZ1, 0.3, 'metal'); ba((LX0, -0.15 - AVR), (W + 0.35, -0.15 - AVR), LZ0, LZ0 + e, 0.3, 'metal')
    ba((LX0 + e / 2, -0.3 - AVR), (LX0 + e / 2, -AVR), LZ0, LZ1, e, 'metal')
    ba((W + 0.22, -0.3 - AVR), (W + 0.22, 1.6), LZ0, LZ1, e, 'metal')                       # joue sur l'angle
    ba((W + 0.12, -AVR), (W + 0.12, 1.6), LZ1 - e, LZ1, 0.25, 'metal'); ba((W + 0.12, -AVR), (W + 0.12, 1.6), LZ0, LZ0 + e, 0.25, 'metal')
    # couvertine sombre de l'acrotère
    for (a, b) in (((0, 0), (X(332), 0)), ((X(332), -AVR), (W, -AVR)), (SOL[1], SOL[2]), (SOL[2], SOL[3]), (SOL[3], SOL[0])):
        ba(a, b, H - 0.15, H + 0.02, 0.3, 'metal')
    ba((X(332), -AVR), (X(332), 0), H - 0.15, H + 0.02, 0.3, 'metal'); ba((W, -AVR), (W, 0), H - 0.15, H + 0.02, 0.3, 'metal')

# ---- fenêtres (px de la planche, élévation de face)
NOIR = (0.12, 0.13, 0.15)
def fa(x0, y0, x1, y1, et='vitre', v=0.0): return dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0), etat=et, volet=v)
RANGS = [(58.4, 90), (120.5, 151), (181, 211.6), (240, 271.6), (301, 332.6), (361.6, 393), (423, 455.8)]
FA = [fa(222, a, 332, b) for (a, b) in RANGS]
FA += [fa(a, 491, b, 536) for (a, b) in ((222, 272), (282, 332), (356, 374), (398, 432), (451, 493))]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, profondeur=0.15, cadre=NOIR, appui=False),
                  cote=dict(auto=True, cadre=NOIR, appui=False, profondeur=0.15),
                  gauche=dict(auto=True, cadre=NOIR, appui=False, profondeur=0.15))

# ---- flancs (textures redressées, 480 x 817 px pour 15 x H m) : toutes les baies sont vitrées (pas de volets roulants)
import json as _js, os as _os
pu = lambda x: x / 480 * D; pz = lambda y: H * (1 - y / 817)
COLS = [83, 151, 207, 266, 325, 388, 447]
RC = [(30, 100), (140, 205), (245, 307), (348, 411), (449, 513), (550, 611), (646, 701)]
FC = [dict(u0=pu(c), u1=pu(c + 29), z0=pz(b), z1=pz(a)) for (a, b) in RC for c in COLS if not (c == 447 and a < 300)]
FC += [dict(u0=pu(452), u1=pu(470), z0=pz(b), z1=pz(a)) for (a, b) in RC[:3]]
FC += [dict(u0=pu(a), u1=pu(b), z0=pz(813), z1=pz(738)) for (a, b) in ((35, 112), (150, 172), (207, 230), (265, 288), (325, 350), (390, 413), (448, 468))]
AUVENTS = [dict(plan='cote', u0=pu(c) - 0.08, u1=pu(c + 29) + 0.08, zh=pz(a) + 0.05, zb=pz(a) - 0.75, saillie=0.45, joue=0.03) for (a, b) in RC[3:6] for c in COLS]
_f = 'C:/dev/game/assets/bourgonne/textures/blanc_vitre/gauche.ouv.json'
FG = [dict(u0=o['u0'] * D, u1=o['u1'] * D, z0=o['v0'] * H, z1=o['v1'] * H) for o in _js.load(open(_f))] if _os.path.exists(_f) else []
FG += [dict(u0=pu(a), u1=pu(b), z0=pz(813), z1=pz(756)) for (a, b) in ((35, 52), (75, 108), (125, 163), (180, 218), (238, 276), (355, 416))]
# arrière (aucune vue) : quelques petites fenêtres sur mur aveugle
FR = [dict(u0=u, u1=u + 0.9, z0=z, z1=z + 1.3) for u in (2.5, 6.5, 11.0) for z in [ZG + 1.0 + 3.0 * i for i in range(7)]]
OUVERTURES.update(cote=dict(auto=False, ajouter=FC, cadre=NOIR, appui=False, profondeur=0.15),
                  gauche=dict(auto=False, ajouter=FG, cadre=NOIR, appui=False, profondeur=0.15),
                  )
# (affinage) arrière (aucune vue) : fenêtres comme les flancs (mêmes étages, même pas de travées), légères : baie creusée,
# vitre sombre, montant, appui ; trois vitrages au rez-de-chaussée en pierre
SIMPLES = dict(arriere=[(1.0 + 1.95 * i, pz(b), 1.0 + 1.95 * i + 0.95, pz(a)) for i in range(7) for (a, b) in RC],
               arr_rdc=[(a, 0.25, b, 2.4) for (a, b) in ((1.5, 3.5), (6.0, 9.0), (11.5, 13.5))])
for _p, _L in SIMPLES.items(): RELIEFS.setdefault(_p, []).extend([(a, b, c, d, -0.18) for (a, b, c, d) in _L])
_EXTRA0 = EXTRA
def EXTRA(k):
    _EXTRA0(k); np = k['np']; face = k['face']; ba = k['boite_axe']
    for pl, L_ in SIMPLES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for (u0, z0, u1, z1) in L_:
            A = o + d * u0 - n * 0.17; B_ = o + d * u1 - n * 0.17
            face([(*A, z0), (*B_, z0), (*B_, z1), (*A, z1)], 'verre', None, np.array([n[0], n[1], 0]))
            c = o + d * ((u0 + u1) / 2) - n * 0.14; ba(c - d * 0.025, c + d * 0.025, z0, z1, 0.05, 'metal')
            ba(o + d * (u0 - 0.04) + n * 0.04, o + d * (u1 + 0.04) + n * 0.04, z0 - 0.05, z0, 0.1, 'metal')
COULEURS['toile'] = (0.08, 0.09, 0.1)
