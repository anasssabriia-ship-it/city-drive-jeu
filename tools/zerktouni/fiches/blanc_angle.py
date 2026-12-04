"""Immeuble blanc d'angle, 3 niveaux sur soubassement dégradé à soupiraux : oriel vitré arrondi sur la façade avant,
encadrements de fenêtres en saillie (casquettes, appuis), côté droit avec retrait garni de grands balcons courbes en béton,
petits balcons arrondis au-dessus de la porte d'entrée en fer forgé (planche assets/zerktouni/planches/blanc_angle.png).
Façade avant : élévation (27,7 px/m) ; côté droit : vue trois-quarts, découpée en plans (corps d'angle, fond du retrait,
retour, corps arrière, petit redan), positions converties par l'inverse de l'interpolation bilinéaire de prep (QUAD)."""
import math
S = 27.7
X = lambda px: (px - 40) / S
Zf = lambda py: (1067 - py) / S
W = X(502); H = Zf(768)                      # 16,7 m x 10,8 m
D1, RR = 3.5, 3.0; D2 = D1 + 2.8; D3 = D2 + 6.3; SR = 0.5; D = D3 + 1.4
ZS = Zf(1015)                                 # dessus du soubassement (1,9 m)

TEXTURES = dict(
    avant=dict(rect=(40, 768, 502, 1067), l=W, h=H),
    b1=dict(quad=((651, 13), (812, 91), (812, 697), (651, 720)), l=D1, h=H, px_m=56),   # corps d'angle (côté droit)
    b2=dict(quad=((814, 100), (936, 156), (936, 694), (814, 696)), l=D2 - D1, h=H, px_m=56),   # fond du retrait
    ret=dict(quad=((938, 156), (1038, 124), (1038, 695), (938, 694)), l=RR, h=H, px_m=56),     # retour du retrait
    b4=dict(quad=((1040, 124), (1255, 266), (1255, 668), (1040, 693)), l=D3 - D2, h=H, px_m=56),
    b5=dict(quad=((1258, 310), (1289, 322), (1289, 660), (1258, 667)), l=D - D3, h=H, px_m=56),
    # arrière : aveugle à cordons sur la vue arrière (face gauche, à l'ombre) ; gardé tel quel (fidèle à la référence)
    arriere=dict(quad=((1032, 798), (1166, 760), (1166, 1064), (1032, 1062)), l=W - SR, h=H),
    gauche=dict(quad=((1168, 780), (1430, 870), (1430, 1048), (1168, 1066)), l=D, h=H),
    balcon=dict(rect=(612, 928, 688, 960), l=4.0, h=1.4, px_m=64),     # garde-corps plein des balcons (vue d'angle du bas)
    mur=dict(rect=(414, 850, 446, 879), l=2.5, h=2.5))
# plantes en pot dans les balcons : petite plante du balcon haut (recopiée à gauche), grande plante du balcon bas et
# plante du petit balcon (recopiées un étage plus haut)
RETOUCHES = [(940, 222, 975, 252, 35, 0), (900, 168, 1010, 238, 0, 160), (1135, 256, 1190, 301, 0, 139)]
# balcons peints sur le fond du retrait et sur le corps arrière : remplacés par du mur nu (pris sur le corps d'angle),
# les balcons sont modélisés devant
for _x in (820, 888, 956):
    for _y in (232, 270, 397, 425): RETOUCHES.append((742, 285, 810, 345, _x - 742, _y - 285))
for _y in (299, 308, 439): RETOUCHES.append((742, 285, 800, 345, 1117 - 742, _y - 285))
for _x in (898, 956):                                             # rebords restants des balcons peints
    for _y in (218, 385): RETOUCHES.append((742, 285, 810, 345, _x - 742, _y - 285))
RETOUCHES.append((742, 285, 778, 345, 820 - 742, 385 - 285))

PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             b1=dict(o=(W, 0), d=(0, 1), l=D1, z0=0, z1=H),
             b2=dict(o=(W - RR, D1), d=(0, 1), l=D2 - D1, z0=0, z1=H),
             ret=dict(o=(W - RR, D2), d=(1, 0), l=RR, z0=0, z1=H),
             b4=dict(o=(W, D2), d=(0, 1), l=D3 - D2, z0=0, z1=H),
             b5=dict(o=(W - SR, D3), d=(0, 1), l=D - D3, z0=0, z1=H),
             arriere=dict(o=(W - SR, D), d=(-1, 0), l=W - SR, z0=0, z1=H),
             gauche=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H))
SOL = [(0, 0), (W, 0), (W, D1), (W - RR, D1), (W - RR, D2), (W, D2), (W, D3), (W - SR, D3), (W - SR, D), (0, D)]
MURS = [dict(sol=SOL, z0=0, z1=H, plans=['avant', 'b1', None, 'b2', 'ret', 'b4', None, 'b5', 'arriere', 'gauche'],
             toit=dict(z=H - 0.35))]


def _inv(q, px, py):
    """Inverse de l'interpolation bilinéaire du QUAD de prep : pixel de la planche -> (s, t) dans [0, 1]."""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = q
    s = t = 0.5
    for _ in range(40):
        x = (1 - s) * (1 - t) * ax + s * (1 - t) * bx + s * t * cx + (1 - s) * t * dx
        y = (1 - s) * (1 - t) * ay + s * (1 - t) * by + s * t * cy + (1 - s) * t * dy
        xs = (1 - t) * (bx - ax) + t * (cx - dx); ys = (1 - t) * (by - ay) + t * (cy - dy)
        xt = (1 - s) * (dx - ax) + s * (cx - bx); yt = (1 - s) * (dy - ay) + s * (cy - by)
        det = xs * yt - xt * ys; ex, ey = px - x, py - y
        s += (ex * yt - xt * ey) / det; t += (xs * ey - ex * ys) / det
    return s, t


def P(nom, px, py):
    s, t = _inv(TEXTURES[nom]['quad'], px, py); q = PLANS[nom]
    return s * q['l'], q['z1'] - t * (q['z1'] - q['z0'])


def rq(nom, x0, y0, x1, y1, p):
    """Rectangle (px de la vue trois-quarts) -> relief (u0, z0, u1, z1, p) dans le plan nom."""
    ua, za = P(nom, x0, y1); ub, zb = P(nom, x1, y0)
    return (min(ua, ub), min(za, zb), max(ua, ub), max(za, zb), p)


def fenetre(R, rect, X_, Z_, cad=0.07, verre=-0.12, casquette=0.22, appui=0.12):
    """Encadrement en saillie + vitre en creux + casquette + appui ; rect = cadre (x0, y0, x1, y1) en px."""
    x0, y0, x1, y1 = rect
    R.append((X_(x0), Z_(y1), X_(x1), Z_(y0), cad))
    R.append((X_(x0 + 3), Z_(y1 - 3), X_(x1 - 3), Z_(y0 + 2.5), verre))
    R.append((X_(x0 - 5), Z_(y0), X_(x1 + 3), Z_(y0 - 5.5), casquette))
    R.append((X_(x0 - 3), Z_(y1 + 3.5), X_(x1 + 1), Z_(y1), appui))


# ---------------------------------------------------------------- façade avant (élévation)
RA = [(0, Zf(1017.5), W, Zf(1013), 0.1),                          # larmier du soubassement
      (0, Zf(848.5), W, Zf(845.5), 0.05), (0, Zf(953.5), W, Zf(950.5), 0.05),   # cordons
      (0, Zf(773), W, H, 0.25)]                                   # corniche
for (fx0, fx1) in ((55.7, 80), (114.6, 136.5), (154, 176), (352, 373), (389.6, 410), (461, 487)):
    for (fy0, fy1) in ((801, 845), (881, 926), (967, 1012)):
        fenetre(RA, (fx0, fy0, fx1, fy1), X, Zf)
RA += [(X(195), Zf(1003), X(331), Zf(965), 0.07), (X(198), Zf(1000), X(328), Zf(968), -0.12),
       (X(193), Zf(1006.5), X(333), Zf(1003), 0.12)]              # grande baie du rez-de-chaussée sous l'oriel

# ---------------------------------------------------------------- côté droit (vue trois-quarts)
def bandes(nom):
    l = PLANS[nom]['l']
    return [(0, ZS - 0.07, l, ZS + 0.06, 0.1), (0, H - 0.3, l, H, 0.25)]


def fen_q(R, nom, x0, x1, y0, y1, yc):
    """Fenêtre de la vue trois-quarts : cadre x0..x1, y0..y1 ; casquette yc..y0 (px)."""
    R.append(rq(nom, x0, y0, x1, y1, 0.07)); R.append(rq(nom, x0 + 4, y0 + 4, x1 - 4, y1 - 3, -0.12))
    R.append(rq(nom, x0 - 6, yc, x1 + 6, y0, 0.22)); R.append(rq(nom, x0 - 3, y1, x1 + 2, y1 + 5, 0.12))


RB1 = bandes('b1')
for (y0, y1, yc) in ((105, 198, 82), (278, 376, 258), (468, 576, 452)):
    fen_q(RB1, 'b1', 669, 714, y0, y1, yc)
RB2 = bandes('b2')
for (y0, y1, yc) in ((176, 226, 168), (330, 395, 322), (487, 580, 478)):
    fen_q(RB2, 'b2', 856, 898, y0, y1, yc)
RB4 = bandes('b4')
for (x0, x1, rangs) in ((1068, 1095, ((213, 284, 200), (350, 434, 340), (500, 586, 490))),
                        (1121, 1145, ((244, 297, 236),)),
                        (1176, 1202, ((268, 331, 259), (386, 455, 377))),
                        (1216, 1240, ((292, 350, 284), (405, 468, 396), (526, 592, 517)))):
    for (y0, y1, yc) in rangs: fen_q(RB4, 'b4', x0, x1, y0, y1, yc)
RB4.append(rq('b4', 1131, 512, 1155, 586, 0.07)); RB4.append(rq('b4', 1135, 516, 1151, 584, -0.12))
RB4.append(rq('b4', 1170, 512, 1214, 668, 0.12))                 # encadrement de la porte d'entrée
RB4.append(rq('b4', 1179, 536, 1207, 668, -0.3))                 # porte en fer forgé en retrait
RELIEFS = dict(avant=RA, b1=RB1, b2=RB2, ret=bandes('ret'), b4=RB4, b5=bandes('b5'),
               arriere=bandes('arriere'), gauche=bandes('gauche'))

U2 = P('b4', 1137, 420)[0]                                        # axe des petits balcons (fenêtres de la 2e travée)


def EXTRA(k):
    np = k['np']; face = k['face']; up = np.array([0, 0, 1.0]); dec = k['decaler']; ne = k['normale_ext']

    def n3(a, b):
        n = ne(a, b); return np.array([n[0], n[1], 0.0])

    def balcon(chemin, plancher, zf, ep=0.45, hp=0.95, e=0.15):
        """Balcon à garde-corps plein : chemin = bord extérieur (ouvert, extérieur à droite), plancher = contour du sol."""
        face([(*p, zf) for p in plancher], 'beton', None, up)
        face([(*p, zf - ep) for p in plancher], 'beton', None, -up)
        C = [np.array(p, float) for p in chemin]; I = dec(chemin, -e, ferme=False)
        L = [0.0]
        for i in range(len(C) - 1): L.append(L[-1] + float(np.linalg.norm(C[i + 1] - C[i])))
        for i in range(len(C) - 1):
            a, b = C[i], C[i + 1]; ua, ub = L[i] / L[-1], L[i + 1] / L[-1]
            face([(*a, zf - ep), (*b, zf - ep), (*b, zf + hp), (*a, zf + hp)], 'balcon',
                 [(ua, 0), (ub, 0), (ub, 1), (ua, 1)], n3(a, b))
            ia, ib = I[i], I[i + 1]
            face([(*ia, zf), (*ib, zf), (*ib, zf + hp), (*ia, zf + hp)], 'mur', None, -n3(a, b))
            face([(*a, zf + hp), (*b, zf + hp), (*ib, zf + hp), (*ia, zf + hp)], 'mur', None, up)
        for (a, ia, s) in ((C[0], I[0], -1), (C[-1], I[-1], 1)):
            t = (C[1] - C[0]) if s < 0 else (C[-1] - C[-2]); t = t / np.linalg.norm(t) * s
            face([(*a, zf), (*ia, zf), (*ia, zf + hp), (*a, zf + hp)], 'mur', None, np.array([t[0], t[1], 0.0]))

    # grands balcons courbes qui remplissent le retrait (quart d'ellipse du corps d'angle au retour)
    b = 1.3                                   # devant droit, bout arrondi contre le retour (rayon = saillie)
    ell = [(W + b, D1)] + [(W + b * math.cos(math.radians(a)), D2 - b + b * math.sin(math.radians(a))) for a in range(0, 91, 15)]
    for zf in (4.78, 8.0):                    # dessus des garde-corps = appuis des fenêtres du fond du retrait
        balcon([(W, D1)] + ell, [(W - RR, D1)] + ell + [(W - RR, D2)], zf, ep=0.5, hp=0.9)
    # petits balcons arrondis du corps arrière (au-dessus de l'entrée, paliers d'escalier)
    yc = D2 + U2; ry, rx = 1.1, 0.9
    dem = [(W + rx * math.cos(math.radians(a)), yc + ry * math.sin(math.radians(a))) for a in range(-90, 91, 15)]
    for (zf, ep) in ((4.43, 0.45), (7.47, 0.6)):
        balcon(dem, dem, zf, ep=ep, hp=0.9)

    # oriel vitré arrondi de la façade avant (2e et 3e niveaux)
    xa, xb, Po, Ro = X(182.5), X(341.4), 0.9, 0.45
    ch = [(xa, 0.0)]
    ch += [(xa + Ro + Ro * math.cos(math.radians(a)), -(Po - Ro) + Ro * math.sin(math.radians(a))) for a in range(180, 271, 15)]
    ch += [(xb - Ro + Ro * math.cos(math.radians(a)), -(Po - Ro) + Ro * math.sin(math.radians(a))) for a in range(270, 361, 15)]
    ch += [(xb, 0.0)]
    z0, z1 = Zf(949), Zf(799)
    for i in range(len(ch) - 1): k['facade'](ch[i], ch[i + 1], z0, z1, 'avant')
    k['dalle'](ch, Zf(794), Zf(799) - Zf(794), 0.1, 'avant')
    face([(*p, Zf(794)) for p in ch], 'beton', None, up)
    k['dalle'](ch, Zf(949), Zf(949) - Zf(955), 0.08, 'avant')
    face([(*p, Zf(955)) for p in ch], 'beton', None, -up)
COULEURS = dict(toit=(0.44, 0.42, 0.39))      # pas de vue du toit sur la planche : toit plat gris

# ---------------------------------------------------------------- passe d'affinage (vraies fenêtres, côté gauche en gradins)
HEROS = 'd'
# côté gauche (vue arrière, face droite) : cage d'escalier plus haute contre l'angle arrière, corps en saillie, retrait
RELIEFS['gauche'] = bandes('gauche') + [(0, 0, 3.5, H, 0.6), (3.5, 0, 9.3, H, 0.3), (10.0, 0, 12.6, H, 0.3)]
OBJETS = [('boite', -0.6, D - 3.5, 3.0, 3.5, H - 0.35, 1.25)]
DETECTION = {'gauche': dict(seuil=0.8, wmin=0.22, hmin=0.45)}
# fenêtres à petits bois : relevées à la main (cadres mesurés plus haut), vitre derrière le dormant beige
for _k in list(RELIEFS):                                          # les vitres peintes en creux deviennent de vraies baies
    RELIEFS[_k] = [r for r in RELIEFS[_k] if not (len(r) == 5 and abs(r[4] + 0.12) < 1e-6)]
_BEIGE = (0.78, 0.7, 0.55)
_AV = []
for (fx0, fx1) in ((55.7, 80), (114.6, 136.5), (154, 176), (352, 373), (389.6, 410), (461, 487)):
    for (fy0, fy1) in ((801, 845), (881, 926), (967, 1012)):
        _AV.append(dict(u0=X(fx0 + 3), u1=X(fx1 - 3), z0=Zf(fy1 - 3), z1=Zf(fy0 + 2.5)))
_AV.append(dict(u0=X(198), u1=X(328), z0=Zf(1000), z1=Zf(968)))
def _q(nom, x0, x1, y0, y1):
    u0, z0, u1, z1, _ = rq(nom, x0 + 4, y0 + 4, x1 - 4, y1 - 3, 0); return dict(u0=u0, u1=u1, z0=z0, z1=z1)
_B1 = [_q('b1', 669, 714, y0, y1) for (y0, y1) in ((105, 198), (278, 376), (468, 576))]
_B2 = [_q('b2', 856, 898, y0, y1) for (y0, y1) in ((176, 226), (330, 395), (487, 580))]
_B4 = [_q('b4', x0, x1, y0, y1) for (x0, x1, rangs) in (
        (1068, 1095, ((213, 284), (350, 434), (500, 586))), (1121, 1145, ((244, 297),)),
        (1176, 1202, ((268, 331), (386, 455))), (1216, 1240, ((292, 350), (405, 468), (526, 592)))) for (y0, y1) in rangs]
_B4.append(_q('b4', 1131, 1155, 512, 586))
_c = dict(auto=False, cadre=_BEIGE, profondeur=0.22)
OUVERTURES = dict(avant=dict(_c, ajouter=_AV), b1=dict(_c, ajouter=_B1), b2=dict(_c, ajouter=_B2), b4=dict(_c, ajouter=_B4),
                  gauche=dict(zmin=ZS + 0.2, cadre=_BEIGE, profondeur=0.22, exclure=[(3.4, 0, 4.5, 8.0)],
                              ajouter=[dict(u0=2.97, u1=3.27, z0=9.2, z1=10.15), dict(u0=2.97, u1=3.27, z0=2.75, z1=3.7)]))
