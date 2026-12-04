"""Immeuble d'angle R+4 beige usé (planche assets/bourgonne/planches/angle_bandeaux.png) : bandeaux bruns horizontaux en
saillie autour des groupes de fenêtres, volets bois à lames ouverts / fermés comme sur la photo, angle arrondi à gauche où
les bandeaux tournent sur le flanc gauche, étages en porte-à-faux de 1 m au-dessus du rez-de-chaussée sur ce flanc,
café au rez-de-chaussée (rideaux métalliques gris, porte vitrée, vitrine), linge peint sur la façade.
Repère : façade avant (élévation de face, 27 px/m) en y = 0 ; flanc gauche (x = 0, bandeaux) sur la vue arrière ;
flanc droit (x = W) sur la vue d'angle avant droit ; arrière sur la vue arrière."""
import math
S = 27.0; X = lambda px: (px - 940) / S; Zf = lambda py: (577 - py) / S
W = X(1400); D = 12.0; H = Zf(78); ZT = H - 0.9; Z1 = Zf(450); R = 0.5; PO = 1.0
# parasols, chaises, tables peints sur le rez-de-chaussée : on recopie les lames des rideaux / la porte au-dessus
RETOUCHES = [(945, 488, 1035, 518, 0, 30), (945, 488, 1035, 518, 0, 59), (1140, 488, 1252, 518, 0, 30),
             (1140, 488, 1252, 518, 0, 59), (1062, 500, 1138, 530, 0, 47), (1035, 488, 1060, 518, 0, 59),
             (1035, 488, 1060, 518, 0, 30), (1252, 540, 1265, 560, 0, 17),
             (1105, 470, 1140, 505, 0, 38), (1138, 470, 1185, 488, 0, 22),
             (588, 760, 640, 802, 0, -60), (640, 714, 806, 726, 0, -14)]   # ciel au-dessus de l'acrotère en gradins (vue arrière)
TEXTURES = dict(avant=dict(rect=(940, 78, 1400, 577), l=W, h=H, px_m=40),
                cote_g=dict(quad=((870, 656), (972, 745), (972, 970), (870, 960)), l=D - R, h=H - Z1, px_m=36),
                cote=dict(quad=((333, 657), (463, 754), (463, 1040), (333, 1043)), l=D, h=H, px_m=36),
                arriere=dict(quad=((588, 700), (869, 656), (869, 1035), (588, 1030)), l=W, h=H, px_m=36),
                mur=dict(rect=(1362, 258, 1394, 290), l=2.0, h=2.0))
ARC = [(R - R * math.cos(math.radians(90 * i / 12)), R - R * math.sin(math.radians(90 * i / 12))) for i in range(13)]   # (0,R)->(R,0)
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             cote_g=dict(o=(0, D), d=(0, -1), l=D - R, z0=Z1, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=H),
             rdc_g=dict(tex='mur', o=(PO, D), d=(0, -1), l=2.0, z0=0, z1=2.0))
SOL_H = [(R, 0), (W, 0), (W, D), (0, D)] + ARC[:-1]
MURS = [dict(sol=SOL_H, z0=Z1, z1=H, plans=['avant', 'cote', 'arriere', 'cote_g'] + ['avant'] * 12, toit=dict(z=ZT)),
        dict(sol=[(PO, 0.0), (W, 0), (W, D), (PO, D)], z0=0, z1=Z1, plans=['avant', 'cote', 'arriere', 'rdc_g'])]
HEROS = 'g'
COULEURS = dict(enduit=(0.28, 0.12, 0.07), beton=(0.6, 0.52, 0.42), toit=(0.4, 0.37, 0.33), toile=(0.35, 0.25, 0.55))
# ---- bandeaux bruns en saillie (y de la planche : dessus, dessous), groupe gauche (tourne l'angle) et groupe droit
BG = [(124, 128), (169, 173), (200, 204), (245, 249), (282, 286), (326, 330), (364, 368), (409, 413)]
BD = [(133, 137), (178, 182), (211, 215), (256, 260), (294, 298), (337, 341), (373, 377), (418, 422)]
CH_G = [(0, D - 0.15)] + ARC + [(X(1096), 0)]
DALLES = [dict(chemin=CH_G, z=Zf(a), ep=Zf(a) - Zf(b), saillie=0.14) for (a, b) in BG]
DALLES += [dict(chemin=[(X(1172), 0), (X(1356), 0)], z=Zf(a), ep=Zf(a) - Zf(b), saillie=0.14) for (a, b) in BD]
# dessous du porte-à-faux et rive du rez-de-chaussée (bandeau gris au-dessus des boutiques)
DALLES.append(dict(chemin=[(W, 0), (R + 0.01, 0)][::-1], z=Zf(450), ep=0.25, saillie=0.12, plan='avant'))
# montants verticaux des cadres du groupe droit
RELIEFS = dict(avant=[])
for (a, b), (c, d_) in zip(BD[0::2], BD[1::2]):
    for (x0, x1) in ((1172, 1176), (1352, 1356)): RELIEFS['avant'].append((X(x0), Zf(d_), X(x1), Zf(a), 0.14))
# rez-de-chaussée : rideaux, porte et vitrine en creux
for (x0, x1) in ((948, 1035), (1062, 1137), (1140, 1252), (1265, 1385)): RELIEFS['avant'].append((X(x0), 0, X(x1), Zf(488), -0.25))
# ---- fenêtres (px de la planche) : 'v' vitrée (volets ouverts restés peints sur le mur), 'f' volets bois fermés
BRUN = (0.36, 0.17, 0.1)
FEN = [('f', 942, 132, 967, 166), ('f', 1041, 132, 1091, 166), ('v', 955, 207, 970, 243), ('v', 1046, 207, 1090, 243),
       ('f', 942, 288, 969, 324), ('f', 1047, 288, 1092, 324), ('f', 942, 370, 967, 407), ('f', 1048, 370, 1071, 407),
       ('v', 1072, 370, 1092, 407),
       ('v', 1177, 140, 1220, 176), ('v', 1292, 140, 1335, 176), ('v', 1177, 214, 1222, 253), ('v', 1295, 214, 1340, 253),
       ('f', 1272, 214, 1294, 253), ('f', 1341, 214, 1360, 253), ('f', 1177, 298, 1199, 337), ('v', 1200, 298, 1227, 337),
       ('f', 1292, 298, 1317, 337), ('v', 1318, 298, 1335, 337), ('f', 1177, 378, 1200, 417), ('v', 1202, 378, 1225, 417),
       ('f', 1292, 378, 1347, 417)]
def _f(e, x0, y0, x1, y1):
    o = dict(u0=max(R + 0.08, X(x0)), u1=X(x1), z0=Zf(y1), z1=Zf(y0))
    if e == 'f': o.update(etat='volets', c_volet=BRUN)
    return o
OUVERTURES = dict(avant=dict(auto=False, ajouter=[_f(*w) for w in FEN], profondeur=0.2, cadre=(0.85, 0.85, 0.82)),
                  cote=dict(auto=False, ajouter=[]), arriere=dict(auto=False, ajouter=[]), cote_g=dict(auto=False, ajouter=[]))
# flancs / arrière : positions détectées (ouvertures.py), état corrigé d'après la couleur (bois brun = volets fermés)
import json as _js, os as _os
_T = 'C:/dev/game/assets/bourgonne/textures/angle_bandeaux/'
def _det(nom, L, Hh, z0=0.0, wmin=0.03):
    f = _T + nom + '.ouv.json'
    if not _os.path.exists(f): return []
    out = []
    for o in _js.load(open(f)):
        if o['u1'] - o['u0'] < wmin or (o['v1'] - o['v0']) * Hh < 0.7: continue
        c = o.get('c_volet', [0.5, 0.5, 0.5]) if o['etat'] == 'roulant' else o.get('c_vitre', [0.3, 0.3, 0.3])
        brun = c[0] > c[2] + 0.12 and sum(c) / 3 < 0.5 and o.get('volet', 0) > 0.6
        w = dict(u0=o['u0'] * L, u1=o['u1'] * L, z0=z0 + o['v0'] * Hh, z1=z0 + o['v1'] * Hh)
        if brun: w.update(etat='volets', c_volet=BRUN)
        out.append(w)
    return out
OUVERTURES['cote']['ajouter'] = _det('cote', D, H) + [dict(u0=89 / 432 * D, u1=177 / 432 * D, z0=(1 - 366 / 665) * H, z1=(1 - 283 / 665) * H),
                                                        dict(u0=89 / 432 * D, u1=177 / 432 * D, z0=(1 - 460 / 665) * H, z1=(1 - 394 / 665) * H)]
OUVERTURES['arriere']['ajouter'] = _det('arriere', W, H)
def _g(e, x0, y0, x1, y1):
    o = dict(u0=x0 / 388 * (D - R), u1=x1 / 388 * (D - R), z0=Z1 + (1 - y1 / 496) * (H - Z1), z1=Z1 + (1 - y0 / 496) * (H - Z1))
    if e == 'f': o.update(etat='volets', c_volet=BRUN)
    return o
OUVERTURES['cote_g']['ajouter'] = [_g(e, a, t, b, bo) for (t, bo, L_) in ((57, 100, 'fff'), (160, 205, 'fvf'), (268, 315, 'ffv'), (380, 430, 'vfv'))
                                   for (e, (a, b)) in zip(L_, ((72, 118), (176, 236), (281, 325)))]
OBJETS = [('antenne', 7.5, 3.0, ZT, 2.5), ('boite', 3.0, D - 4.0, 2.4, 2.4, ZT, 2.0)]

def EXTRA(k):
    np = k['np']; face = k['face']; ba = k['boite_axe']; cyl = k['cylindre']
    # plafond du porte-à-faux (sous les étages, côté flanc gauche)
    face([(0, D, Z1), (PO, D, Z1), (PO, 0, Z1), (R, 0, Z1)] + [(x, y, Z1) for (x, y) in ARC[1:-1][::-1]] + [(0, R, Z1)],
         'beton', None, np.array([0, 0, -1.0]))
    # deux parasols violets et quelques tables du café (simples)
    for (x, y) in ((X(990), -2.2), (X(1195), -2.2)):
        ba((x - 0.03, y), (x + 0.03, y), 0, 2.3, 0.06, 'metal')
        P = [(x + 1.5 * math.cos(2 * math.pi * i / 8), y + 1.5 * math.sin(2 * math.pi * i / 8)) for i in range(8)]
        for i in range(8):
            a, b = P[i], P[(i + 1) % 8]
            face([(x, y, 2.6), (*a, 2.25), (*b, 2.25)], 'toile', None, np.array([0, 0, 1.0]))
            face([(x, y, 2.58), (*a, 2.23), (*b, 2.23)], 'toile', None, np.array([0, 0, -1.0]))
        for (dx, dy) in ((-0.9, 0.3), (0.9, 0.3)):
            cyl(x + dx, y + dy, 0.35, 0.72, 0.04, 'metal'); ba((x + dx - 0.02, y + dy), (x + dx + 0.02, y + dy), 0, 0.72, 0.05, 'metal')
# volets bois FERMÉS des flancs et de l'arrière : modèle allégé (baie en creux, photo des volets au fond, tableau et appui),
# à leur vraie place, pour tenir sous 25 000 triangles (les volets à lames modélisés restent sur la façade avant)
VFERMES = {}
for pl in ('cote_g',):          # (flanc droit et arrière : volets bois modélisés complets)
    VFERMES[pl] = [o for o in OUVERTURES[pl]['ajouter'] if o.get('etat') == 'volets']
    OUVERTURES[pl]['ajouter'] = [o for o in OUVERTURES[pl]['ajouter'] if o.get('etat') != 'volets']
    RELIEFS.setdefault(pl, []).extend([(o['u0'], o['z0'], o['u1'], o['z1'], -0.14) for o in VFERMES[pl]])
_EX0 = EXTRA
def EXTRA(k):
    _EX0(k); np = k['np']; ba = k['boite_axe']
    for pl, L_ in VFERMES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for w in L_:
            P = lambda u, t: o + d * u + n * t
            ba(P(w['u0'] - 0.05, 0.04), P(w['u1'] + 0.05, 0.04), w['z0'] - 0.06, w['z0'], 0.12, 'beton')
            m = (w['u0'] + w['u1']) / 2; ba(P(m - 0.015, -0.12), P(m + 0.015, -0.12), w['z0'], w['z1'], 0.03, 'enduit')

# rez-de-chaussée en retrait du flanc gauche (sous le porte-à-faux) : 3 fenêtres hautes vues sur la vue principale
OUVERTURES['rdc_g'] = dict(auto=False, ajouter=[dict(u0=D - y - 0.3, u1=D - y + 0.3, z0=0.9, z1=3.0) for y in (1.4, 2.6, 3.8)])
# chaises simples (assise, dossier, 2 pieds en cadre) autour des 4 tables du café
_EX1 = EXTRA
def EXTRA(k):
    _EX1(k); ba = k['boite_axe']; COUL = k['COUL']; COUL.setdefault('chaise', (0.45, 0.36, 0.26))
    for (x, y) in ((X(990), -2.2), (X(1195), -2.2)):
        for (dx, dy) in ((-0.9, 0.3), (0.9, 0.3)):
            tx, ty = x + dx, y + dy
            for a in (0, 90, 180, 270):
                r = math.radians(a); cx, cy = tx + 0.55 * math.cos(r), ty + 0.55 * math.sin(r); ex, ey = math.cos(r), math.sin(r)
                px, py = -ey * 0.2, ex * 0.2
                ba((cx - px, cy - py), (cx + px, cy + py), 0.42, 0.46, 0.4, 'chaise')                       # assise
                ba((cx + ex * 0.2 - px, cy + ey * 0.2 - py), (cx + ex * 0.2 + px, cy + ey * 0.2 + py), 0.46, 0.85, 0.04, 'chaise')   # dossier
                for s in (-1, 1):
                    ba((cx - ex * 0.18 + s * px * 0.9, cy - ey * 0.18 + s * py * 0.9), (cx + ex * 0.18 + s * px * 0.9, cy + ey * 0.18 + s * py * 0.9),
                       0.0, 0.42, 0.03, 'metal')
