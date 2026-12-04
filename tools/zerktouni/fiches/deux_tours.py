"""Deux tours beiges accolées : tour gauche 12 niveaux (rez-de-chaussée à stores + 11 étages), angle gauche évidé à
balcons arrondis, colonne de loggias, bandeaux horizontaux, partie droite en retrait ; tour droite 8 niveaux, loggias à bouts
arrondis aux deux extrémités, rez-de-chaussée vitré sous bandeau, pignon droit aveugle
(planche assets/zerktouni/planches/deux_tours.png). Mesures en px de la planche (élévation avant : 12,7 px/m)."""
import math
S = 12.7
U = lambda px: (px - 882.7) / S
Zf = lambda py: (572.7 - py) / S
WL = U(1150); WT = U(1390.4)                  # tour gauche 21,05 m, tour droite jusqu'à 40 m
HL = Zf(65); HR = Zf(172); ZG = Zf(500)       # 40 m, 31,5 m ; dessus du rez-de-chaussée 5,7 m
D = 15.0
CW, ND = U(916.5), 1.5                        # angle gauche évidé (colonne de balcons arrondis)
XS, SB = U(1102), 2.0                         # partie droite de la tour gauche en retrait de 2 m

# silhouettes : les hauts de colonnes plus bas que le corps -> on recopie l'acrotère voisin
RETOUCHES = [(917, 65, 951, 74, -34, 0), (1054, 65, 1102, 70, 48, 0), (1225, 172, 1296, 186, -75, 0),
             (1305, 172, 1347, 176, 43, 0),
             (1170, 645, 1219, 656, -52, 0), (1230, 645, 1293, 665, 67, 0)]          # vue arrière : cage, redan
TEXTURES = dict(avant=dict(rect=(882.7, 65, 1390.4, 572.7), l=WT, h=HL, px_m=26),
                droite=dict(quad=((521, 722), (638, 814), (655, 1065), (521, 1075)), l=D, h=HR),   # pignon aveugle
                arr_d=dict(rect=(899, 763, 1118, 1070), l=WT - WL, h=HR),
                arr_g=dict(rect=(1118, 645, 1360, 1070), l=WL, h=HL),
                mur=dict(rect=(1250, 965, 1285, 1000), l=2.5, h=2.5))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=WT, z0=0, z1=HL),
             avant_sb=dict(tex='avant', o=(0, SB), d=(1, 0), l=WT, z0=0, z1=HL),
             avant_nd=dict(tex='avant', o=(0, ND), d=(1, 0), l=WT, z0=0, z1=HL),
             droite=dict(o=(WT, 0), d=(0, 1), l=D, z0=0, z1=HR),
             rt_gauche=dict(tex='droite', o=(WL, D), d=(0, -1), l=D, z0=0, z1=HR),
             lt_droite=dict(tex='droite', o=(WL, SB), d=(0, 1), l=D - SB, z0=0, z1=HL),
             gauche=dict(tex='droite', o=(0, D), d=(0, -1), l=D, z0=0, z1=HL),
             arr_d=dict(o=(WT, D), d=(-1, 0), l=WT - WL, z0=0, z1=HR),
             arr_g=dict(o=(WL, D), d=(-1, 0), l=WL, z0=0, z1=HL),
             redan=dict(tex='droite', o=(XS, 0), d=(0, 1), l=SB, z0=0, z1=HL),           # flanc du retrait
             encoche=dict(tex='droite', o=(CW, ND), d=(0, -1), l=ND, z0=0, z1=HL))      # flanc de l'angle évidé
MURS = [dict(sol=[(0, 0), (WL, 0), (WL, D), (0, D)], z0=0, z1=ZG, plans=['avant', None, 'arr_g', 'gauche'], toit=dict(z=ZG)),
        dict(sol=[(CW, 0), (XS, 0), (XS, SB), (WL, SB), (WL, D), (0, D), (0, ND), (CW, ND)], z0=ZG, z1=HL,
             plans=['avant', 'redan', 'avant_sb', 'lt_droite', 'arr_g', 'gauche', 'avant_nd', 'encoche'], toit=dict(z=HL - 0.9)),
        dict(sol=[(WL, 0), (WT, 0), (WT, D), (WL, D)], z0=0, z1=HR, plans=['avant', 'droite', 'arr_d', 'rt_gauche'],
             toit=dict(z=HR - 0.9))]

# rangées de fenêtres (haut, bas en px)
FL = [(95.8, 109.2), (130.4, 143.1), (166.2, 179.2), (202.7, 216.9), (240, 253.8), (277.7, 291.9), (315.8, 330.4),
      (352.3, 366.9), (390.8, 406.2), (429.2, 445.8), (477.3, 496.5)]                                   # tour gauche
LR = [(203.5, 230.4), (242, 271), (282, 309), (322.7, 349.6), (363, 392), (403.5, 436), (447.7, 482)]  # loggias tour droite
FR = [(205, 219), (246, 259), (286, 300), (326.5, 340), (367, 382), (409, 425), (453.5, 471)]         # fenêtres tour droite

R = []; RSB = []; GC = []
# ---- tour gauche : bandeaux en saillie, fenêtres en creux, colonne de loggias
R.append((U(916.5), Zf(95.8), U(1056.5), Zf(68), 0.3))
for k, (yt, yb) in enumerate(FL):
    nt = FL[k + 1][0] - 1 if k < 10 else 500
    R.append((U(916.5), Zf(nt), U(1056.5), Zf(yb), 0.3))                       # bandeau (allège)
    R.append((U(940.4), Zf(yb), U(975), Zf(yt), -0.3)); R.append((U(1007.7), Zf(yb), U(1040.4), Zf(yt), -0.3))
    RSB.append((U(1105.8), Zf(yb + 1), U(1140.4), Zf(yt - 1), -0.25))           # fenêtres de la partie en retrait
    if k < 10:
        R.append((U(1057.5), Zf(yb + 5), U(1100), Zf(yt - 8), -1.2))           # loggia
        GC.append(dict(chemin=[(U(1058) + 0.05, -0.06), (U(1100) - 0.05, -0.06)], z=Zf(yb + 5), h=1.0, style='tubes'))
    else:
        R.append((U(1059.6), Zf(yb), U(1088.5), Zf(yt), -0.3))
# ---- tour droite : loggias aux deux bouts, bandeaux et fenêtres au milieu
R.append((U(1221), Zf(204), U(1348), Zf(178), 0.3))
for k, ((lt, lb), (wt, wb)) in enumerate(zip(LR, FR)):
    nt = FR[k + 1][0] - 1 if k < 6 else 497
    R.append((U(1221), Zf(nt), U(1348), Zf(wb), 0.3))
    R.append((U(1226.9), Zf(wb), U(1271), Zf(wt), -0.3)); R.append((U(1292.3), Zf(wb), U(1334.6), Zf(wt), -0.3))
    for (a, b) in ((1157.7, 1221), (1348, 1382.7)):
        R.append((U(a), Zf(lb), U(b), Zf(lt), -1.4))
        GC.append(dict(chemin=[(U(a) + 0.05, -0.06), (U(b) - 0.05, -0.06)], z=Zf(lb), h=1.0, style='tubes'))
# ---- rez-de-chaussée
for (a, b) in ((896, 948), (965, 1042), (1054, 1088), (1102, 1140)):
    R.append((U(a), 0, U(b), Zf(528), -0.3))                                    # rideaux métalliques (tour gauche)
R.append((U(1150), Zf(521), WT, Zf(499.6), 0.25))                              # bandeau du rez-de-chaussée (tour droite)
for (a, b) in ((1153, 1236), (1248, 1281), (1288.5, 1333), (1346, 1388)):
    R.append((U(a), 0, U(b), Zf(521), -0.5))
RELIEFS = dict(avant=R, avant_sb=RSB, arr_g=[(0, 0, 4.3, HL, 1.0)])           # cage d'escalier à l'arrière
GARDE_CORPS = GC
AUVENTS = [dict(plan='avant', u0=U(a), u1=U(b), zh=Zf(507), zb=Zf(528.5), saillie=1.3)
           for (a, b) in ((888.5, 950), (951, 1049), (1050, 1089), (1090, 1142))]
OBJETS = [('cheminee', U(1009.6), 1.6, HL - 0.9, 0.9, 1.8), ('cheminee', U(1088.5), 1.6, HL - 0.9, 0.9, 1.8),
          ('boite', WL - 10.6, D - 4.2, 5.9, 3.6, HL - 0.9, 2.3), ('boite', WL - 4.3, D - 3.5, 4.3, 4.5, HL - 0.9, 1.4),
          ('boite', WT - 14.9, D - 4.6, 9.4, 4.0, HR - 0.9, 2.2), ('antenne', U(1335), 3.0, HR - 0.9, 3.8)]
COULEURS = dict(toit=(0.5, 0.47, 0.42), toile=(0.72, 0.6, 0.44))


def EXTRA(k):
    """Balcons arrondis de l'angle gauche évidé de la tour gauche (dalle courbe + garde-corps), un par étage."""
    np = k['np']; face = k['face']; fp = k['face_plan']; ne = k['normale_ext']; up = np.array([0, 0, 1.0])
    pl, pf, rc = 0.25, 0.6, 1.3
    cx, cy = -pl + rc, -pf + rc
    ch = [(-pl, ND)] + [(cx + rc * math.cos(math.radians(a)), cy + rc * math.sin(math.radians(a))) for a in [180 + 7.5 * i for i in range(13)]]
    ch += [(CW, -pf)]
    poly = ch + [(CW, ND)]
    for kk, (yt, yb) in enumerate(FL):
        if kk == 10:
            z = ZG
        else:
            z = Zf(yb + 5); ep = 0.35
            face([(*p, z) for p in poly][::-1], 'beton', None, up); face([(*p, z - ep) for p in poly], 'beton', None, -up)
            for i in range(len(ch) - 1):
                a, b = ch[i], ch[i + 1]; n = ne(a, b)
                fp([(*a, z - ep), (*b, z - ep), (*b, z), (*a, z)], 'avant', np.array([n[0], n[1], 0.0]))
            fp([(CW, -pf, z - ep), (CW, 0, z - ep), (CW, 0, z), (CW, -pf, z)], 'avant', np.array([1.0, 0, 0]))
            fp([(-pl, ND, z - ep), (0, ND, z - ep), (0, ND, z), (-pl, ND, z)], 'avant', np.array([0, 1.0, 0]))
        I = k['decaler'](ch, -0.06, ferme=False)                       # garde-corps courbe allégé : main courante, lisse, poteaux
        for i in range(len(I) - 1):
            k['boite_axe'](I[i], I[i + 1], z + 0.95, z + 1.0, 0.05); k['boite_axe'](I[i], I[i + 1], z + 0.48, z + 0.51, 0.025)
        for i in range(0, len(I), 3):
            q = np.array(I[i]); t = np.array(I[min(i + 1, len(I) - 1)]) - np.array(I[max(i - 1, 0)]); t = t / np.linalg.norm(t) * 0.02
            k['boite_axe'](q - t, q + t, z, z + 0.95, 0.04)

# ---------------------------------------------------------------- passe d'affinage : vraies fenêtres
HEROS = 'd'
_VC = [(0.45, 0.36, 0.3), (0.55, 0.46, 0.38), (0.4, 0.32, 0.27)]
def _f(a, b, yt, yb, k, volet=None):
    return dict(u0=U(a), u1=U(b), z0=Zf(yb), z1=Zf(yt), etat='roulant', volet=volet if volet is not None else (0.35, 0.7, 0.5, 0.9)[k % 4],
                c_volet=_VC[k % 3])
_AV = []; _SB = []
for k, (yt, yb) in enumerate(FL):                                # tour haute : 2 fenêtres en bandeau + loggia (porte-fenêtre)
    _AV += [_f(940.4, 975, yt, yb, k), _f(1007.7, 1040.4, yt, yb, k + 1)]
    _SB.append(_f(1105.8, 1140.4, yt + 1, yb - 1, k + 2))
    if k < 10: _AV.append(_f(1061, 1097, yt - 6, yb + 4, k + 3, 0.25))
    else: _AV.append(_f(1059.6, 1088.5, yt, yb, k))
for k, ((lt, lb), (wt, wb)) in enumerate(zip(LR, FR)):        # tour basse : fenêtres du milieu + baies des loggias
    _AV += [_f(1226.9, 1271, wt, wb, k), _f(1292.3, 1334.6, wt, wb, k + 1)]
    for (a, b) in ((1162, 1216), (1351, 1379)): _AV.append(_f(a, b, lt + 3, lb - 1, k + 2, 0.2))
_l = WT - WL; _ad = []
for yd in ((58, 98), (152, 195), (248, 292), (345, 390), (442, 487), (538, 582)):
    pt, pb = yd[0] / 0.753, yd[1] / 0.753
    _ad.append(dict(u0=558 / 605 * _l, u1=598 / 605 * _l, z0=HR * (1 - pb / 1009), z1=HR * (1 - pt / 1009), etat='roulant', volet=0.6,
                    c_volet=(0.42, 0.36, 0.3)))
# (2e passe) < 25 000 triangles : menuiseries complètes sur les fenêtres du milieu de la tour basse (vue principale),
# fenêtres simples (baie creusée + dormant + appui) partout ailleurs, aux mêmes positions relevées
_PLEIN = [o for o in _AV if U(1226) <= o['u0'] <= U(1335)]
_AVS = [o for o in _AV if not (U(1226) <= o['u0'] <= U(1335))]
OUVERTURES = dict(avant=dict(auto=False, ajouter=_PLEIN[:6]))                # 3 étages du haut de la tour basse : menuiseries complètes


# ---------------------------------------------------------------- (2e passe) fenêtres simples aux vraies positions
# Menuiseries complètes (OUVERTURES) sur la façade principale ; ailleurs, pour rester < 25 000 triangles : baie creusée
# (la photo de la vraie fenêtre au fond) + dormant (4 barres) + appui, aux MÊMES positions relevées sur la photo.
import json as _js, os as _os, glob as _gl


def etats_photo(cle, tex, l, z0, z1, lst):
    """Reprend l'état (vitré / volet roulant et sa hauteur) de la détection ouvertures.py la plus recouvrante."""
    f = _gl.glob('C:/dev/game/assets/*/textures/%s/%s.ouv.json' % (cle, tex))
    if not f: return lst
    det = [dict(o, u0=o['u0'] * l, u1=o['u1'] * l, z0=z0 + o['v0'] * (z1 - z0), z1=z0 + o['v1'] * (z1 - z0)) for o in _js.load(open(f[0]))]
    for w in lst:
        best, bo = 0.0, None
        for o in det:
            iu = min(w['u1'], o['u1']) - max(w['u0'], o['u0']); iz = min(w['z1'], o['z1']) - max(w['z0'], o['z0'])
            if iu > 0 and iz > 0 and iu * iz > best: best, bo = iu * iz, o
        if bo is not None and best > 0.3 * (w['u1'] - w['u0']) * (w['z1'] - w['z0']):
            w.update(etat=bo['etat'], volet=bo['volet'], c_volet=tuple(bo['c_volet']))
    return lst


SIMPLES = []      # (plan, dict(u0, z0, u1, z1), cadre (bool))


def simples(plan, lst, cadre=True, prof=0.18):
    base = 0.0
    for o in lst:
        uc, zc = (o['u0'] + o['u1']) / 2, (o['z0'] + o['z1']) / 2; base = 0.0
        for r in RELIEFS.get(plan, []):
            if r[0] <= uc <= r[2] and r[1] <= zc <= r[3]: base = r[4]
        RELIEFS.setdefault(plan, []).append((o['u0'], o['z0'], o['u1'], o['z1'], base - prof))
        SIMPLES.append((plan, o, base, cadre))


def poser_simples(k, mat='cadre'):
    np = k['np']; face = k['face']; up = np.array([0, 0, 1.0])
    for (pl, o, base, cadre) in SIMPLES:
        q = PLANS[pl]; O = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        P = lambda u, p, z: (*(O + d * u + n * p), z)
        u0, u1, z0, z1 = o['u0'], o['u1'], o['z0'], o['z1']; n3 = np.array([n[0], n[1], 0.0])
        a0, a1, pa = u0 - 0.07, u1 + 0.07, base + 0.1                                                  # appui (3 faces)
        face([P(a0, base, z0), P(a1, base, z0), P(a1, pa, z0), P(a0, pa, z0)], 'beton', None, up)
        face([P(a0, pa, z0 - 0.07), P(a1, pa, z0 - 0.07), P(a1, pa, z0), P(a0, pa, z0)], 'beton', None, n3)
        face([P(a0, base, z0 - 0.07), P(a1, base, z0 - 0.07), P(a1, pa, z0 - 0.07), P(a0, pa, z0 - 0.07)], 'beton', None, -up)
        if not cadre: continue
        p = base - 0.08; e = 0.065                                                                     # dormant (anneau de 4 faces)
        for (b0, c0, b1, c1) in ((u0, z0, u0 + e, z1), (u1 - e, z0, u1, z1), (u0 + e, z1 - e, u1 - e, z1), (u0 + e, z0, u1 - e, z0 + e)):
            face([P(b0, p, c0), P(b1, p, c0), P(b1, p, c1), P(b0, p, c1)], mat, None, n3)
        if u1 - u0 > 0.9:
            uc = (u0 + u1) / 2; face([P(uc - 0.03, p, z0 + e), P(uc + 0.03, p, z0 + e), P(uc + 0.03, p, z1 - e), P(uc - 0.03, p, z1 - e)], mat, None, n3)

def _detj(tex, l, h, zmin=1.0):
    f = 'C:/dev/game/assets/zerktouni/textures/deux_tours/%s.ouv.json' % tex
    return [dict(u0=o['u0'] * l, u1=o['u1'] * l, z0=o['v0'] * h, z1=o['v1'] * h, etat=o['etat'], volet=o['volet'])
            for o in _js.load(open(f)) if o['v0'] * h >= zmin]
simples('avant', _AVS + _PLEIN[6:]); simples('avant_sb', _SB)
simples('arr_d', _detj('arr_d', WT - WL, HR) + _ad); simples('arr_g', _detj('arr_g', WL, HL))
COULEURS['cadre'] = (0.84, 0.8, 0.72)
# bouts arrondis des loggias : congés en quart de cercle (rayon = profondeur) aux deux extrémités de chaque loggia
LOGG = [r for r in R if len(r) == 5 and r[4] <= -1.0]
_EXTRA0 = EXTRA


def EXTRA(k):
    _EXTRA0(k); poser_simples(k)
    np = k['np']; face = k['face']; fp = k['face_plan']; up = np.array([0, 0, 1.0]); n = 12
    for (a, z0, b, z1, pr) in LOGG:
        r = min(-pr, (b - a) / 2.2)
        for sg, u in ((1, a), (-1, b)):
            arc = [(u + sg * (r - r * math.cos(math.radians(90 * i / n))), r * math.sin(math.radians(90 * i / n))) for i in range(n + 1)]
            for i in range(n):
                p0, p1 = arc[i], arc[i + 1]; c = (u + sg * r, 0.0); m = ((p0[0] + p1[0]) / 2 - c[0], (p0[1] + p1[1]) / 2 - c[1])
                fp([(*p0, z0), (*p1, z0), (*p1, z1), (*p0, z1)], 'avant', -np.array([m[0], m[1], 0.0]))
            cap = arc + [(u, -pr)] if r >= -pr - 1e-6 else arc + [(u + sg * r, -pr), (u, -pr)]
            face([(*q, z1) for q in cap], 'beton', None, -up); face([(*q, z0) for q in cap], 'beton', None, up)
            if r < -pr - 1e-6:
                fp([(u + sg * r, r, z0), (u + sg * r, -pr, z0), (u + sg * r, -pr, z1), (u + sg * r, r, z1)], 'avant', np.array([-sg, 0, 0.0]))

