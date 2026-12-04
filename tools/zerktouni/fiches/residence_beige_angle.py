"""Grande résidence beige (planche assets/bourgonne/planches/residence_beige_angle.png) : barre de 57 m sur rue, R+6 sur
rez-de-chaussée commercial (rideaux métalliques entre piliers) ; à gauche une tour d'angle pleine à deux colonnes de
fenêtres (climatiseurs), puis le corps principal à loggias superposées (dalles et allèges filantes, allèges en terre cuite
au milieu), à droite un corps plus bas à balcons ; flanc gauche à colonne de fenêtres et pile de balcons près de l'avant ;
arrière à redans (colonnes de balcons en creux).
Façade : « Vue de face (façade principale) » (8,27 px/m, basse définition) ; flanc gauche : « Vue latérale » ; flanc droit :
redressé (quad) sur la « Vue trois-quarts droit » ; arrière : « Vue arrière (approximative) »."""
S = 8.27; X = lambda px: (px - 181) / S; Zf = lambda py: (826 - py) / S
W = X(650); D = 18.0
XT, XR = X(250), X(595)                               # tour d'angle | corps principal | corps bas de droite
HT_, HM, HR = Zf(619), Zf(614), Zf(634.5)
ZR = Zf(783)                                          # dessus du rez-de-chaussée
TEXTURES = dict(avant=dict(rect=(181, 612, 650, 826), l=W, h=Zf(612), px_m=26),
                cote_g=dict(rect=(619, 884, 742, 1056), l=D, h=HM, px_m=26),
                cote=dict(quad=((384, 876), (440, 902), (440, 1052), (384, 1053)), l=D, h=HR, px_m=20),
                arriere=dict(rect=(931, 880, 1370, 1056), l=W, h=HM, px_m=22),
                mur=dict(rect=(680, 1020, 715, 1045), l=2.5, h=2.0))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=Zf(612)),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=HM),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=HR),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=HM))
MURS = [dict(sol=[(0, 0), (XT, 0), (XT, D), (0, D)], z0=0, z1=HT_, plans=['avant', None, 'arriere', 'cote_g'], toit=dict(z=HT_ - 0.6)),
        dict(sol=[(XT, 0), (XR, 0), (XR, D), (XT, D)], z0=0, z1=HM, plans=['avant', None, 'arriere', None], toit=dict(z=HM - 0.6)),
        dict(sol=[(XR, 0), (W, 0), (W, D), (XR, D)], z0=0, z1=HR, plans=['avant', 'cote', 'arriere', None], toit=dict(z=HR - 0.6))]
COULEURS = dict(toit=(0.62, 0.58, 0.52))
# loggias du corps principal et du corps de droite : (gauche, droite) en px ; rangées (haut, bas) en px
BAIES = [(250, 298.3), (301.7, 348.3), (351.7, 406.9), (410.3, 443.1), (446.6, 487.9), (491.4, 548.3), (551.7, 575.9),
         (579.3, 594.8), (598, 624), (626, 649)]
RANGS = [(631, 648.3), (655, 672.4), (679.3, 696.6), (703.4, 720.7), (729.3, 746.6), (753.4, 770.7)]
RA = [(0, 0, W, Zf(790), -0.3),                                    # rez-de-chaussée (rideaux, vitrines) en retrait
      (0, ZR, XT, HT_, 0.5)]                                        # tour d'angle en saillie
for (yt, yb) in RANGS:
    for (a, b) in BAIES: RA.append((X(a) + 0.12, Zf(yb), X(b) - 0.12, Zf(yt), -1.3))
RELIEFS = dict(avant=RA)
# arrière : colonnes de balcons en creux (redans de la vue arrière)
ua = lambda px: (px - 931) / (1370 - 931) * W
RELIEFS['arriere'] = [(ua(1044), Zf(783), ua(1139), HM - 0.8, -1.5), (ua(1238), Zf(783), ua(1330), HM - 0.8, -1.5)]
GARDE_CORPS = [dict(chemin=[(X(a) + 0.14, -0.05), (X(b) - 0.14, -0.05)], z=Zf(yb), h=1.0, style='tubes') for (yt, yb) in RANGS for (a, b) in BAIES]
# pile de balcons du flanc gauche près de l'avant (vue latérale + vue de face)
ZBG = [Zf(yb) for (yt, yb) in RANGS]
DALLES = [dict(chemin=[(0, 3.6), (0, 0.2)], z=z, ep=0.25, saillie=2.0, plan='cote_g', gc=dict(h=1.0)) for z in ZBG]
OBJETS = [('boite', 3.0, 6.0, 4.0, 4.0, HT_ - 0.6, 2.6), ('boite', X(440), 8.0, 5.0, 4.0, HM - 0.6, 2.4),
          ('boite', X(540), 9.0, 4.0, 3.5, HM - 0.6, 2.2), ('antenne', X(330), 7.0, HM - 0.6, 3.0),
          ('parabole', X(380), 4.0, HM - 0.6, 180), ('parabole', X(500), 4.0, HM - 0.6, 170)]
OBJETS += [('clim', 'avant', X(a), Zf(y)) for (a, y) in ((228, 647), (228, 671), (228, 696), (228, 720))]

# ---- fenêtres
HEROS = 'g'
fw = lambda a, b, y0, y1: dict(u0=X(a), u1=X(b), z0=Zf(y1), z1=Zf(y0))
RT = [(639, 648), (663, 673), (688, 697), (712, 721), (737, 746.6), (762, 771)]
FA = [fw(a, b, *r) for r in RT for (a, b) in ((190.7, 206.2), (229.3, 241.4))]                       # tour d'angle
for (yt, yb) in RANGS:                                                                                 # portes-fenêtres des loggias
    for (a, b) in BAIES:
        w = X(b) - X(a); FA.append(dict(u0=X(a) + 0.12 + 0.12 * w, u1=X(b) - 0.12 - 0.12 * w, z0=Zf(yb), z1=Zf(yt) - 0.2))
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, profondeur=0.2, appui=False, cadre=(0.88, 0.87, 0.84)))
# flancs et arrière : baies détectées (ouvertures.py) sur les vraies vues, restes trop petits écartés ; fenêtres légères aux
# mêmes positions (baie en creux, vitre sombre, appui, montant) pour tenir sous 25 000 triangles
import json as _js, os as _os
_T = 'C:/dev/game/assets/bourgonne/textures/residence_beige_angle/'
def _det(nom, L, Hh, wmin=0.7, hmin=0.7):
    f = _T + nom + '.ouv.json'
    if not _os.path.exists(f): return []
    return [dict(u0=o['u0'] * L, u1=o['u1'] * L, z0=o['v0'] * Hh, z1=o['v1'] * Hh, volet=o['volet'] if o['etat'] == 'roulant' else 0)
            for o in _js.load(open(f)) if (o['u1'] - o['u0']) * L >= wmin and (o['v1'] - o['v0']) * Hh >= hmin]
LEG = dict(cote_g=_det('cote_g', D, HM), cote=_det('cote', D, HR), arriere=_det('arriere', W, HM))
def _base(pl, u, z):
    p = 0.0
    for r in RELIEFS.get(pl, []):
        if r[0] <= u <= r[2] and r[1] <= z <= r[3]: p = r[4]
    return p
for _pl, _L in LEG.items():
    for o in _L: o['base'] = _base(_pl, (o['u0'] + o['u1']) / 2, (o['z0'] + o['z1']) / 2)
    RELIEFS.setdefault(_pl, []).extend([(o['u0'], o['z0'], o['u1'], o['z1'], o['base'] - 0.22) for o in _L])
COULEURS['volet_clair'] = (0.8, 0.78, 0.74)
def EXTRA(k):
    np = k['np']; face = k['face']; ba = k['boite_axe']
    for pl, L_ in LEG.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for w in L_:
            b0 = w['base']; A = o + d * w['u0'] + n * (b0 - 0.2); B = o + d * w['u1'] + n * (b0 - 0.2)
            face([(*A, w['z0']), (*B, w['z0']), (*B, w['z1']), (*A, w['z1'])], 'verre', None, np.array([n[0], n[1], 0]))
            if w['volet'] > 0.1:
                zv = w['z1'] - min(1, w['volet']) * (w['z1'] - w['z0']); A2 = A + n * 0.03; B2 = B + n * 0.03
                face([(*A2, zv), (*B2, zv), (*B2, w['z1']), (*A2, w['z1'])], 'volet_clair', None, np.array([n[0], n[1], 0]))
            # appui : dessus + nez (2 quads, budget)
            A0 = o + d * (w['u0'] - 0.05) + n * b0; B0 = o + d * (w['u1'] + 0.05) + n * b0; A1 = A0 + n * 0.1; B1 = B0 + n * 0.1
            face([(*A0, w['z0']), (*B0, w['z0']), (*B1, w['z0']), (*A1, w['z0'])], 'beton', None, np.array([0, 0, 1.0]))
            face([(*A1, w['z0'] - 0.06), (*B1, w['z0'] - 0.06), (*B1, w['z0']), (*A1, w['z0'])], 'beton', None, np.array([n[0], n[1], 0]))
# (tour 2) portes-fenêtres relevées sur la texture redressée 'avant' (1474 x 672 px) : une ou deux baies par loggia,
# corps bas de droite sans le 6e étage
_ux = lambda x: x / 1474 * W; _zy = lambda y: (1 - y / 672) * Zf(612)
_RW = [(65, 112), (140, 190), (218, 265), (295, 340), (375, 420), (452, 500)]
_CW = [(248, 345), (378, 450), (475, 505), (555, 610), (625, 685), (735, 808), (862, 945), (1000, 1055), (1065, 1128),
       (1168, 1228), (1262, 1292)]
FA = [fw(a, b, *r) for r in RT for (a, b) in ((190.7, 206.2), (229.3, 241.4))]
FA += [dict(u0=_ux(a), u1=_ux(b), z0=_zy(y1), z1=_zy(y0)) for (y0, y1) in _RW for (a, b) in _CW]
FA += [dict(u0=_ux(a), u1=_ux(b), z0=_zy(y1), z1=_zy(y0)) for (y0, y1) in _RW[1:] for (a, b) in ((1330, 1378), (1410, 1460))]
OUVERTURES['avant']['ajouter'] = FA
RELIEFS['avant'] = [r for r in RELIEFS['avant'] if not (r[0] > X(597) and r[1] > Zf(649))]    # pas de loggia au 6e à droite
GARDE_CORPS = []          # (les garde-corps sont sur la photo des allèges filantes, au nu de la façade)
# (tour 3) allèges / nez de dalle filants en saillie devant les loggias (balcons profonds de la vue principale) ;
# la baie du 4e à l'extrême droite n'existe pas (mur plein sur la photo)
_NEZ = [(RANGS[i][1], RANGS[i + 1][0]) for i in range(len(RANGS) - 1)] + [(RANGS[-1][1], 783)]
RELIEFS['avant'] += [(XT, Zf(b), XR, Zf(a), 0.8) for (a, b) in _NEZ]
FA[:] = [o for o in FA if not (o['u0'] > _ux(1400) and abs(o['z1'] - _zy(218)) < 0.05)]
OUVERTURES['avant']['ajouter'] = FA

# (passe 2, 2026-11-27) bout droit ARRONDI (vue principale : les balcons du corps bas tournent l'angle) : angle du mur en
# arc de 14 segments, balcons filants du corps bas en dalles qui suivent l'arc ; garde-corps 3D économes (main courante,
# lisse basse, poteaux aux bouts) au bord des nez de dalle des loggias
import math as _m
RE = 1.2
_ARC = [(W - RE + RE * _m.cos(_m.radians(270 + 90 * i / 14)), RE + RE * _m.sin(_m.radians(270 + 90 * i / 14))) for i in range(15)]
MURS[2] = dict(sol=[(XR, 0)] + _ARC + [(W, D), (XR, D)], z0=0, z1=HR,
               plans=['avant'] * 15 + ['cote', 'arriere', None], toit=dict(z=HR - 0.6))
for o in OUVERTURES['avant']['ajouter']:
    if o['u1'] > W - RE - 0.1: o['u1'] = W - RE - 0.1          # (la dernière baie s'arrête où l'angle tourne)
_CHB = [(XR, 0)] + _ARC + [(W, RE + 2.0)]
DALLES = list(DALLES) + [dict(chemin=_CHB, z=Zf(a), ep=Zf(a) - Zf(b), saillie=0.8, plan='avant') for (a, b) in _NEZ if Zf(a) <= HR - 0.5]
def _rail(k, P, z, h=1.0):
    ba = k['boite_axe']
    for a, b in zip(P, P[1:]):
        ba(a, b, z + h - 0.05, z + h, 0.05, 'metal'); ba(a, b, z + 0.08, z + 0.12, 0.03, 'metal')
    for p in (P[0], P[-1]): ba((p[0] - 0.02, p[1]), (p[0] + 0.02, p[1]), z, z + h, 0.04, 'metal')
_EXTRA1 = EXTRA
def EXTRA(k):
    _EXTRA1(k)
    for (yt, yb) in RANGS:
        for (a, b) in BAIES:
            if X(a) >= XR - 0.01 and Zf(yt) > HR - 0.5: continue
            y = -0.85 if X(a) >= XR - 0.01 else -0.75
            _rail(k, [(X(a) + 0.05, y), (min(X(b) - 0.05, W - RE), y)], Zf(yb))
    # garde-corps qui suit l'arc du bout droit (corps bas)
    import numpy as np
    R2 = RE + 0.75
    arc2 = [(W - RE + R2 * _m.cos(_m.radians(270 + 90 * i / 4)), RE + R2 * _m.sin(_m.radians(270 + 90 * i / 4))) for i in range(5)]
    for (yt, yb) in RANGS[1:]:
        _rail(k, arc2 + [(W + 0.75, RE + 1.9)], Zf(yb))
COULEURS['metal'] = (0.3, 0.32, 0.34)
