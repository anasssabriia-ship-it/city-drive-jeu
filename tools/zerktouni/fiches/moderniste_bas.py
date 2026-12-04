"""Immeuble moderniste bas d'angle (planche assets/bourgonne/planches/moderniste_bas.png) : R+1, plan coté 19,8 x 8,6 m,
angle arrondi (sud-est) avec fenêtre d'angle en pavés de verre, bandeaux horizontaux filants, grande dalle-auvent au-dessus
du rez-de-chaussée qui tourne l'angle, fenêtres en bande à stores bruns inclinés, haut acrotère écaillé.
Rez-de-chaussée à angle droit (vitrine d'angle), un peu en retrait sur la rue est.
Façade avant : élévation de face (34,5 px/m) ; est : vue trois-quarts sud-est (quad) ; ouest : vue sud-ouest (quad) ;
nord : vue arrière (quad)."""
import math
S = 34.5; X = lambda px: (px - 43) / S; Zf = lambda py: (456 - py) / S
W = 19.8; D = 8.6; H = Zf(113); R = 1.4; WG = X(712); ZG = Zf(338); ZT = H - 1.0
HEROS = 'd'
TEXTURES = dict(avant=dict(rect=(43, 113, 727, 456), l=W, h=H),
                cote=dict(quad=((1265, 92), (1420, 236), (1420, 421), (1265, 458)), l=D, h=H),
                ouest=dict(quad=((47, 622), (222, 546), (222, 800), (47, 794)), l=D, h=H),
                nord=dict(quad=((795, 588), (1300, 550), (1300, 802), (795, 800)), l=W, h=H),
                mur=dict(rect=(520, 118, 660, 172), l=4.0, h=1.6))          # enduit écaillé (acrotère de la façade)
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             cote_r=dict(tex='cote', o=(WG, 0), d=(0, 1), l=D, z0=0, z1=H),
             ouest=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H),
             nord=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=H))
ARC = [(W - R + R * math.sin(math.radians(90 * i / 14)), R - R * math.cos(math.radians(90 * i / 14))) for i in range(15)]
HAUT = [(0, 0)] + ARC + [(W, D), (0, D)]
MURS = [dict(sol=[(0, 0), (WG, 0), (WG, D), (0, D)], z0=0, z1=ZG, plans=['avant', 'cote_r', 'nord', 'ouest']),
        dict(sol=HAUT, z0=ZG, z1=H, plans=['avant'] * (len(ARC)) + ['cote', 'nord', 'ouest'], toit=dict(z=ZT))]
FRONT_ARC = [(0, 0)] + ARC
EST = [(W, R), (W, D)]
DALLES = [dict(chemin=FRONT_ARC, z=Zf(322), ep=Zf(322) - Zf(338), saillie=0.65, plan='avant'),
          dict(chemin=EST, z=Zf(322), ep=Zf(322) - Zf(338), saillie=0.65, plan='cote'),
          dict(chemin=FRONT_ARC, z=Zf(284), ep=0.25, saillie=0.18, plan='avant'),
          dict(chemin=EST, z=Zf(284), ep=0.25, saillie=0.18, plan='cote'),
          dict(chemin=[(0, 0), (X(566), 0)], z=Zf(222), ep=0.18, saillie=0.15, plan='avant'),
          dict(chemin=[(0, 0), (X(566), 0)], z=Zf(198), ep=0.15, saillie=0.12, plan='avant'),
          dict(chemin=EST, z=Zf(198), ep=0.15, saillie=0.12, plan='cote')]
BRUN = (0.27, 0.17, 0.12)
AUVENTS = [dict(plan='avant', u0=X(a), u1=X(b), zh=Zf(228), zb=Zf(264), saillie=0.45, joue=0.04) for (a, b) in ((112, 198), (266, 353), (414, 504))]
COULEURS = dict(toit=(0.55, 0.52, 0.47), toile=BRUN, verre=(0.2, 0.26, 0.26))
OBJETS = [('boite', 15.0, D - 2.6, 2.2, 2.0, ZT, 2.2), ('cheminee', 2.0, 0.5, ZT, 0.6, 1.25, ), ('cheminee', 9.5, 0.6, ZT, 0.5, 1.2)]

def fa(x0, y0, x1, y1, et='vitre', v=0.0): return dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0), etat=et, volet=v, c_volet=BRUN)
FA = [fa(111, 355, 217, 455, 'roulant', 1.0), fa(412, 347, 507, 452, 'roulant', 1.0),
      fa(114, 228, 196, 284), fa(268, 228, 351, 284), fa(416, 228, 502, 284),
      ]
# fenêtre d'angle en pavés de verre : panneau de pavés (photo) légèrement en creux, pas une menuiserie à petits bois
RELIEFS = dict(avant=[(X(566), Zf(284), X(700) , Zf(192), -0.08)])
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, profondeur=0.2, cadre=(0.25, 0.17, 0.12), appui=False))

def EXTRA(k):
    np = k['np']; face = k['face']
    face([(WG, 0, ZG), (W, 0, ZG), (W, D, ZG), (WG, D, ZG)], 'beton', None, np.array([0, 0, -1.0]))   # dessous du retrait est

# ---- faces est / ouest / nord : baies relevées sur les textures redressées (32 px/m)
def fm(u0, u1, z0, z1, et='vitre', v=0.0): return dict(u0=u0, u1=u1, z0=z0, z1=z1, etat=et, volet=v, c_volet=BRUN)
FE = [fm(a, b, 5.75, 7.25) for (a, b) in ((3.13, 3.83), (4.69, 5.08), (5.98, 6.41), (7.06, 7.47), (7.86, 8.25))]
FER = [fm(0.2, 2.3, 0.25, 3.3), fm(3.63, 4.92, 0.25, 3.3), fm(5.83, 6.8, 0.25, 3.3), fm(7.45, 8.1, 0.25, 3.3)]
FO = [fm(a, b, 5.64, 6.47) for (a, b) in ((0.66, 1.36), (2.22, 2.92), (4.0, 4.92))]
FN = [fm(a, b, 5.15, 6.03) for (a, b) in ((5.56, 7.75), (9.88, 12.38), (14.78, 17.72))]
CAD = dict(profondeur=0.2, cadre=(0.25, 0.17, 0.12), appui=False, auto=False)
OUVERTURES.update(cote=dict(ajouter=FE, **CAD), cote_r=dict(ajouter=FER, **CAD), ouest=dict(ajouter=FO, **CAD), nord=dict(ajouter=FN, **CAD))
AUVENTS += [dict(plan='cote', u0=a - 0.05, u1=b + 0.05, zh=7.3, zb=6.75, saillie=0.35, joue=0.04) for (a, b) in ((3.13, 3.83), (4.69, 5.08), (5.98, 6.41), (7.06, 7.47), (7.86, 8.25))]
DALLES += [dict(chemin=[(0, D), (0, D - 5.5)], z=6.75, ep=0.1, saillie=0.12, plan='ouest'),
           dict(chemin=[(W, D), (0, D)], z=7.0, ep=0.12, saillie=0.1, plan='nord')]

# ---- passe d'affinage (2026-11-27)
# vitrines du rez-de-chaussée : baie creusée, la PHOTO du vitrage (reflets, portes) au fond, dormant et montants bruns
# modélisés aux positions de la photo (au lieu d'un verre uni)
FER = [o for o in FER if o['u0'] > 1.0]
OUVERTURES['cote_r']['ajouter'] = [o for o in OUVERTURES['cote_r']['ajouter'] if o['u0'] <= 1.0 or o['z0'] > 3.0]
VITRINES = dict(avant=[(X(260), Zf(452), X(412), Zf(347), [X(312), X(350), X(387)], []),
                       (X(642), Zf(445), X(710), Zf(333), [X(676)], [Zf(400)])],
                cote_r=[(0.2, 0.25, 2.3, 3.3, [1.25], [2.4]), (3.63, 0.25, 4.92, 3.3, [4.27], []), (5.83, 0.25, 6.8, 3.3, [6.3], []),
                        (7.45, 0.25, 8.1, 3.3, [], [])])
OUVERTURES['cote_r']['ajouter'] = []
for pl, L in VITRINES.items(): RELIEFS.setdefault(pl, []).extend([(a, b, c, d, -0.22) for (a, b, c, d, _, __) in L])
COULEURS['cadre'] = (0.24, 0.16, 0.11)
# rehaussement de l'acrotère au coin sud-ouest (vue sud-ouest)
PLANS.update(m_av=dict(tex='mur', o=(0, 0), d=(1, 0), l=4.0, z0=H - 0.9, z1=H + 0.7), m_o=dict(tex='mur', o=(0, 2.4), d=(0, -1), l=4.0, z0=H - 0.9, z1=H + 0.7))
MURS.append(dict(sol=[(0, 0), (0.35, 0), (0.35, 2.4), (0, 2.4)], z0=H, z1=H + 0.7, plans=['m_av', 'm_o', 'm_o', 'm_o'], toit=dict(z=H + 0.7, acrotere=False, mat='beton')))
_EXTRA0 = EXTRA
def EXTRA(k):
    _EXTRA0(k); np = k['np']; ba = k['boite_axe']
    for pl, L in VITRINES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        P = lambda u, t=0.17: o + d * u - n * t
        for (u0, z0, u1, z1, mv, mh) in L:
            ba(P(u0 + 0.03), P(u1 - 0.03), z1 - 0.07, z1, 0.08, 'cadre'); ba(P(u0 + 0.03), P(u1 - 0.03), z0, z0 + 0.07, 0.08, 'cadre')
            for u in [u0 + 0.035, u1 - 0.035] + list(mv): ba(P(u - 0.035), P(u + 0.035), z0, z1, 0.08, 'cadre')
            for z in mh: ba(P(u0 + 0.03), P(u1 - 0.03), z - 0.035, z + 0.035, 0.08, 'cadre')
