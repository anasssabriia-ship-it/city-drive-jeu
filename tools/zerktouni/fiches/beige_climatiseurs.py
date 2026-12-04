"""Immeuble beige à bandeaux et climatiseurs (planche assets/bourgonne/planches/beige_climatiseurs.png) : R+mezzanine+7,
barre principale à bandeaux horizontaux filants (fenêtres en bandes, climatiseurs), aile gauche en retrait coiffée d'une
pergola, pile de balcons ARRONDIS dans l'angle rentrant entre l'aile et la barre ; socle de boutiques à rideaux
métalliques, mezzanine vitrée, porte d'entrée cintrée. Arrière : avancées verticales, annexe plus basse à droite.
Mesures : « vue de face » (en haut à droite, 11 px/m) ; côté gauche : « vue latérale » ; arrière : « vue arrière »."""
import math
S = 11.0; X = lambda px: (px - 1032) / S; Zf = lambda py: (343 - py) / S
W = X(1413); H = Zf(21); D = 15.0; E = 2.2                 # largeur, hauteur, profondeur, retrait de l'aile gauche
XA = X(1131)                                                # 9,0 m : bout droit de l'aile (début de la barre)
ZB = Zf(267); HA = H - 1.0; ZA = 25.7                       # dessus de la mezzanine, haut de l'aile, haut de l'annexe arrière
WA, DA = 5.4, 5.0                                           # annexe arrière (côté droit)
HEROS = 'g'
TEXTURES = dict(avant=dict(rect=(1131, 21, 1413, 343), l=W - XA, h=H),
                aile=dict(quad=((1032, 92), (1131, 62), (1131, 262), (1032, 272)), l=XA, h=HA - ZB),
                socle_g=dict(rect=(1037, 267, 1131, 343), l=XA, h=ZB),
                cote=dict(rect=(1141, 401, 1309, 726), l=D - E, h=H),
                droite=dict(quad=((737, 770), (818, 830), (818, 1052), (737, 1055)), l=D, h=H),
                arriere=dict(rect=(1013, 797, 1378, 1057), l=W, h=H),
                mur=dict(rect=(1150, 590, 1190, 630), l=2.5, h=2.5))
def tuile(o, d): return dict(tex='mur', o=o, d=d, l=4.0, z0=0, z1=4.0)
PLANS = dict(avant=dict(o=(XA, 0), d=(1, 0), l=W - XA, z0=0, z1=H),
             aile=dict(o=(0, E), d=(1, 0), l=XA, z0=ZB, z1=HA),
             socle_g=dict(o=(0, E), d=(1, 0), l=XA, z0=0, z1=ZB),
             cote=dict(o=(0, D), d=(0, -1), l=D - E, z0=0, z1=H),
             cote_d=dict(tex='droite', o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=H),
             r_ret=tuile((XA, E), (0, -1)), m_a=tuile((W, D - DA), (-1, 0)), m_b=tuile((W - WA, D - DA), (0, 1)))
SOCLE = [(0, E), (XA, E), (XA, 0), (W, 0), (W, D - DA), (W - WA, D - DA), (W - WA, D), (0, D)]
MURS = [dict(sol=SOCLE, z0=0, z1=ZB, plans=['socle_g', 'r_ret', 'avant', 'cote_d', 'm_a', 'm_b', 'arriere', 'cote']),
        dict(sol=[(XA, 0), (W, 0), (W, D - DA), (W - WA, D - DA), (W - WA, D), (XA, D)], z0=ZB, z1=H,
             plans=['avant', 'cote_d', 'm_a', 'm_b', 'arriere', None], toit=dict(z=H - 0.6)),
        dict(sol=[(0, E), (XA, E), (XA, D), (0, D)], z0=ZB, z1=HA, plans=['aile', 'r_ret', 'arriere', 'cote'], toit=dict(z=HA - 0.4)),
        dict(sol=[(W - WA, D - DA), (W, D - DA), (W, D), (W - WA, D)], z0=0, z1=ZA, plans=[None, 'cote_d', 'arriere', None],
             toit=dict(z=ZA - 0.5))]
# bandes de fenêtres de la barre en creux entre les bandeaux filants ; socle en retrait sous la barre ; rideaux en creux
U = lambda px: (px - 1131) / S
RA = [(0, 0, W - XA, ZB, -0.4)]
TU = lambda tx: tx / 820 * (W - XA); TZ = lambda ty: (1 - ty / 936) * H        # px de la texture 'avant' -> m
for (x0, x1, y0, y1) in ((20, 338, 40, 80), (348, 795, 54, 104), (20, 338, 110, 150), (348, 795, 114, 170), (20, 338, 172, 230),
                         (348, 795, 192, 251), (20, 795, 275, 326), (20, 795, 372, 426), (20, 795, 487, 541), (20, 795, 602, 663)):
    RA.append((TU(x0), TZ(y1), TU(x1), TZ(y0), -0.22))
RIDEAUX = [(1128, 1156), (1166, 1178), (1184, 1212), (1222, 1248), (1260, 1291), (1303, 1355), (1366, 1403)]
for (a, b) in RIDEAUX: RA.append((U(max(a, 1132)), 0, U(b), Zf(305), -0.65))
RG = [(X(a), 0, X(b), Zf(305), -0.25) for (a, b) in ((1041, 1060), (1064, 1089), (1098, 1116))]
RR = [(5.4, 0, 11.0, H, 0.5), (11.0, 0, 15.85, H, 0.2), (16.4, 0, 21.5, H, 0.5), (26.8, 0, 30.1, H, 0.8)]
RELIEFS = dict(avant=RA, socle_g=RG, arriere=RR)
# climatiseurs de la façade (relevés sur la vue de face) : boîtes blanches posées devant leur image
CLIMS = [(1183, 187), (1183, 196), (1227, 201), (1257, 193), (1290, 195), (1315, 201), (1370, 196), (1183, 234), (1289, 236),
         (1288, 126), (1214, 66)]
OBJETS = [('clim', 'avant', U(x), Zf(y) - 0.28) for (x, y) in CLIMS]
OBJETS += [('boite', 20.0, 8.0, 4.0, 3.5, H - 0.6, 2.6), ('boite', 13.0, 10.0, 2.5, 2.5, H - 0.6, 1.8),
           ('cylindre', 27.0, 11.5, 0.6, H - 0.6, 1.3, 'blanc'), ('parabole', 16.0, 5.0, H - 0.6, 190)]
COULEURS = dict(toit=(0.62, 0.58, 0.52))

# balcons arrondis empilés dans l'angle rentrant (aile / barre) : dalle en D (arc de 14 segments), allège pleine, lisse
BX0, BX1, BY, RB = 7.0, XA, 0.2, 1.0
ZBAL = [ZB + 0.5 + k * (HA - 1.6 - ZB - 0.5) / 7 for k in range(8)]
def _contour(s=0.0):
    cx, cy = BX0 + RB, BY + RB
    arc = [(cx - (RB - s) * math.cos(math.radians(90 * j / 12)), cy - (RB - s) * math.sin(math.radians(90 * j / 12))) for j in range(13)]
    return [(BX0 + s, E)] + arc + [(BX1, BY + s)]
def _ruban(k, C, za, zb, mat, n_sgn=1):
    np = k['np']
    for (a, b) in zip(C, C[1:]):
        e = np.array(b) - np.array(a); n = np.array([e[1], -e[0], 0.0]) * n_sgn
        k['face']([(*a, za), (*b, za), (*b, zb), (*a, zb)], mat, None, n)
def _balcons(k):
    np = k['np']; face = k['face']; ba = k['boite_axe']; up = np.array([0, 0, 1.0])
    C = _contour(); C2 = _contour(0.12)
    for z in ZBAL:
        poly = C + [(BX1, E)]
        face([(x, y, z) for (x, y) in poly], 'beton', None, up); face([(x, y, z - 0.18) for (x, y) in poly], 'beton', None, -up)
        _ruban(k, C, z - 0.18, z + 0.55, 'enduit')
        for (a, b, c, d) in zip(C, C[1:], C2[1:], C2):        # chaperon de l'allège
            face([(*a, z + 0.55), (*b, z + 0.55), (*c, z + 0.55), (*d, z + 0.55)], 'beton', None, up)
        _ruban(k, C, z + 0.97, z + 1.04, 'metal')   # main courante

def _pergola(k):
    ba = k['boite_axe']; zp = HA + 1.6
    for x in (0.55, 2.75, 4.95, 7.15): ba((x, E - 1.0), (x, E + 5.0), zp - 0.35, zp, 0.3, 'beton')
    for y in (E + 0.3, E + 4.5): ba((0.2, y), (XA - 0.2, y), zp - 0.6, zp - 0.3, 0.3, 'beton')
    for x in (0.4, XA - 0.5):
        for y in (E + 0.3, E + 4.5): ba((x - 0.12, y), (x + 0.12, y), HA - 0.4, zp - 0.6, 0.24, 'beton')

# ---- vraies fenêtres relevées sur les textures redressées (px de la texture ; u = x / largeur * l, z = z0 + (1 - y / hauteur) * h)
# état 'roulant_s' = vitrage + volet roulant d'une seule pièce à la hauteur de la photo (EXTRA), pour tenir sous 25 000 triangles
import json as _js, os as _os
_T = 'C:/dev/game/assets/bourgonne/textures/beige_climatiseurs/'
CV = (0.66, 0.64, 0.6)
def _px(TW, TH, L, z0, h):
    def f(x0, y0, x1, y1, v=0.0):
        o = dict(u0=x0 / TW * L, u1=x1 / TW * L, z0=z0 + (1 - y1 / TH) * h, z1=z0 + (1 - y0 / TH) * h)
        if v >= 0.12: o.update(etat='roulant_s', volet=v)
        return o
    return f
def _auto(tex, TW, TH, L, z0, h, excl=(), zmin=-1e9):
    f = _T + tex + '.ouv.json'
    if not _os.path.exists(f): return []
    fz = _px(TW, TH, L, z0, h); r = []
    for o in _js.load(open(f)):
        x0, x1, y0, y1 = o['u0'] * TW, o['u1'] * TW, (1 - o['v1']) * TH, (1 - o['v0']) * TH; xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
        if any(a <= xc <= b and c <= yc <= d for (a, c, b, d) in excl): continue
        w = fz(x0, y0, x1, y1, o.get('volet', 0) if o.get('etat') == 'roulant' else 0)
        if (w['z0'] + w['z1']) / 2 >= zmin: r.append(w)
    return r
def _volets(k):
    np = k['np']; ba = k['boite_axe']
    for pl, cfg in OUVERTURES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for w in cfg.get('ajouter', []):
            if w.get('etat') != 'roulant_s': continue
            uc, zc = (w['u0'] + w['u1']) / 2, (w['z0'] + w['z1']) / 2; base = 0.0
            for r_ in RELIEFS.get(pl, []):
                if len(r_) < 6 and r_[0] <= uc <= r_[2] and r_[1] <= zc <= r_[3]: base = r_[4]
            t = base - 0.08; zb = w['z1'] - w['volet'] * (w['z1'] - w['z0'])
            A = o + d * (w['u0'] + 0.04) + n * t; B_ = o + d * (w['u1'] - 0.04) + n * t      # tablier : une seule face devant la vitre
            k['face']([(*A, zb), (*B_, zb), (*B_, w['z1']), (*A, w['z1'])], 'volet', None, np.array([n[0], n[1], 0.0]))
COULEURS['volet'] = CV
fa = _px(820, 936, W - XA, 0, H)
RANGS_A = [  # (y haut, y bas, [(x0, x1, part de volet), ...]) : partie gauche (x < 345) puis partie droite
    (48, 72, [(30, 80, 1.0), (100, 160, 1.0), (172, 228, 1.0), (253, 325, 1.0)]), (62, 96, [(362, 438, 0.3), (470, 540, 0.3), (572, 640, 0.3), (682, 782, 0.3)]),
    (118, 142, [(30, 137, 1.0), (172, 228, 1.0), (268, 325, 1.0)]), (122, 162, [(362, 437, 1.0), (470, 540, 1.0), (572, 640, 1.0), (682, 780, 0.7)]),
    (180, 222, [(28, 133, 0), (172, 227, 0), (270, 325, 0)]), (200, 243, [(365, 440, 0.6), (470, 542, 0.6), (572, 642, 0.6), (682, 785, 0.6)]),
    (283, 318, [(28, 133, 0.4), (172, 228, 0), (270, 325, 0.3), (365, 430, 0), (473, 528, 0), (572, 628, 0), (688, 782, 0)]),
    (380, 418, [(28, 135, 1.0), (170, 228, 0.5), (270, 330, 0.9), (365, 430, 0.7), (477, 540, 1.0), (572, 628, 0.4), (690, 776, 0.2)]),
    (495, 533, [(28, 135, 0.4), (172, 228, 0), (270, 330, 0), (380, 438, 0), (477, 530, 0), (570, 628, 0), (690, 778, 0)]),
    (610, 655, [(28, 135, 0), (172, 228, 0), (270, 330, 0), (378, 438, 0), (478, 530, 0), (570, 630, 0), (692, 778, 0)]),
    (728, 788, [(12, 75, 0), (105, 136, 0), (170, 237, 0), (268, 336, 0), (368, 472, 0), (502, 648, 0), (683, 783, 0)])]
FA = [fa(x0, y0, x1, y1, v) for (y0, y1, L_) in RANGS_A for (x0, x1, v) in L_]
fg = _px(288, 683, XA, ZB, HA - ZB)
FG = [fg(*r) for r in ((12, 65, 55, 112, 0.3), (85, 65, 118, 112, 0.3), (138, 45, 172, 90, 0.3), (22, 168, 57, 215, 0.3), (82, 168, 115, 215, 0.3),
                        (137, 153, 178, 203), (22, 270, 57, 320, 0.3), (80, 268, 115, 320), (140, 268, 178, 320), (22, 375, 55, 420, 0.9),
                        (80, 375, 113, 420, 0.5), (137, 375, 177, 420, 0.9), (20, 490, 53, 548, 0.2), (78, 490, 112, 548, 0.2),
                        (137, 490, 175, 548, 0.2), (18, 602, 52, 660), (77, 602, 112, 660), (137, 602, 175, 660, 0.2))]
EXR = [(685, 0, 728, 165), (685, 196, 728, 395), (685, 432, 728, 760), (140, 160, 180, 200), (140, 700, 180, 760), (735, 30, 820, 90),
       (1070, 50, 1108, 140), (365, 520, 392, 552), (340, 200, 390, 260)]
FR = _auto('arriere', 1108, 936, W, 0, H, EXR, 1.0)
FC = _auto('cote', 409, 936, D - E, 0, H, [(110, 170, 165, 700)], 6.5)
fdr = _px(480, 936, D, 0, H)
FCD = [fdr(272, a, 342, b, v) for (a, b, v) in ((30, 85, 0.3), (130, 187, 0.3), (253, 318, 0), (380, 443, 0.3), (505, 568, 0.4), (632, 697, 0.3), (753, 805, 0))]
SEC = dict(profondeur=0.2, appui=False, cadre=(0.85, 0.85, 0.83))
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, profondeur=0.2, appui=False, cadre=(0.85, 0.85, 0.83)),
                  aile=dict(auto=False, ajouter=FG, profondeur=0.25, appui=False, cadre=(0.85, 0.85, 0.83)),
                  cote=dict(auto=False, ajouter=FC, **SEC), cote_d=dict(auto=False, ajouter=FCD, **SEC), arriere=dict(auto=False, ajouter=FR, **SEC))
def EXTRA(k):
    _balcons(k); _pergola(k); _volets(k)
