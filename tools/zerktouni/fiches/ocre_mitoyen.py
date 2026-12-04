"""Immeuble ocre mitoyen, 8 niveaux (rez-de-chaussée commercial en marbre brun + 7 étages), grand pignon brun aveugle,
petite maison blanche (2 grands niveaux) accolée à gauche, toit plat à rebord vert débordant
(planche assets/zerktouni/planches/ocre_mitoyen.png). Mesures en px de la planche (élévation avant : 20 px/m)."""
S = 20.0
X = lambda px: (px - 904) / S                 # u le long de la façade avant de la tour (bord gauche de la tour = 904 px)
Zf = lambda py: (601 - py) / S                # sol de l'élévation avant = 601 px
Mx = lambda px: (px - 812) / S                # u le long de la façade de la maison blanche (812 -> 904 px)
W = X(1367); H = Zf(27); D = 15.0             # tour : 23,15 x 15 m, 28,7 m sous le rebord vert
WM = (904 - 812) / S; HM = Zf(348)            # maison blanche : 4,6 m de large, 12,65 m de haut, même profondeur

# bande à gauche de la tour (x 904-919) : sous 357 px c'est encore la maison blanche sur l'élévation -> on recopie la bande
# d'angle des étages au-dessus, et le pilier de marbre à côté ; coins blancs du haut (corniche plus étroite) recopiés aussi
RETOUCHES = [(940, 27, 960, 50, -36, 0), (1320, 27, 1340, 50, 27, 0), (908, 50, 911, 357, -4, 0),
             (904, 230, 919, 357, 0, 127), (904, 474, 919, 484, 0, 5), (919, 489, 934, 601, -15, 0),
             ]
TEXTURES = dict(
    avant=dict(rect=(904, 27, 1367, 601), l=W, h=H),
    # côté droit et arrière : vue arrière (face gauche = côté droit, face droite = arrière)
    droite=dict(quad=((1138, 712), (1290, 674), (1290, 1043), (1138, 1016)), l=D, h=H),
    # arrière (vue arrière, face droite) : cage d'escalier plus haute contre l'angle, puis le mur à colonne de fenêtres
    # (très raccourci sur la vue -> murs nus élargis, fenêtres gardées étroites)
    arr_cage=dict(quad=((1290, 658), (1332, 668), (1332, 1035), (1290, 1043)), l=4.5, h=H + 2.6),
    droite_c=dict(quad=((1250, 662), (1290, 658), (1290, 1043), (1250, 1035)), l=3.8, h=H + 2.6),
    # mur arrière : trop raccourci sur la vue arrière (étiré = traînées) -> travée du même enduit à colonne de fenêtres
    # (vue arrière, côté gauche) répétée 3 fois, comme le mur à colonnes de fenêtres de la vue arrière
    arriere=dict(quad=((1171, 704), (1219, 692), (1219, 1030), (1171, 1022)), l=W - 4.5, h=H,
                 u_noeuds=[(0, 0), (1, 0.333), (0, 0.3335), (1, 0.666), (0, 0.6665), (1, 1)]),
    # pignon brun (vue trois-quarts), au-dessus de la maison blanche
    gauche=dict(quad=((39, 207), (380, 50), (380, 520), (39, 482)), l=D, h=H - HM),
    maison=dict(rect=(812, 348, 904, 601), l=WM, h=HM),
    # côté de la maison : la face à fenêtres de la vue trois-quarts, murs nus élargis (fenêtres non déformées)
    maison_g=dict(quad=((152, 535), (396, 630), (396, 1043), (152, 1060)), l=D, h=HM,
                  u_noeuds=[(0, 0), (0.13, 0.30), (0.50, 0.547), (0.65, 0.697), (0.84, 0.824), (1, 1)]),
    maison_arr=dict(quad=((36, 568), (148, 537), (148, 1060), (36, 1052)), l=WM, h=HM))
TEXTURES['mur'] = dict(rect=(1178, 104, 1197, 123), l=2.5, h=2.5)     # enduit ocre nu (édicule du toit)
TEXTURES['toit'] = dict(rect=(958, 686, 990, 712), l=4.0, h=4.0)      # toit plat (vue plongeante)

PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             droite=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(o=(W - 4.5, D), d=(-1, 0), l=W - 4.5, z0=0, z1=H),
             arr_cage=dict(o=(W, D + 0.8), d=(-1, 0), l=4.5, z0=0, z1=H + 2.6),
             droite_c=dict(o=(W, D - 3.0), d=(0, 1), l=3.8, z0=0, z1=H + 2.6),
             gauche=dict(o=(0, D), d=(0, -1), l=D, z0=HM, z1=H),
             maison=dict(o=(-WM, 0), d=(1, 0), l=WM, z0=0, z1=HM),
             maison_g=dict(o=(-WM, D), d=(0, -1), l=D, z0=0, z1=HM),
             maison_arr=dict(o=(0, D), d=(-1, 0), l=WM, z0=0, z1=HM))
MURS = [dict(sol=[(0, 0), (W, 0), (W, D - 3.0), (W - 4.5, D - 3.0), (W - 4.5, D), (0, D)], z0=0, z1=H,
             plans=['avant', 'droite', None, None, 'arriere', 'gauche'], toit=dict(z=H)),
        dict(sol=[(W - 4.5, D - 3.0), (W, D - 3.0), (W, D + 0.8), (W - 4.5, D + 0.8)], z0=0, z1=H + 2.6,   # cage d'escalier
             plans=[None, 'droite_c', 'arr_cage', None], toit=dict(z=H + 2.6)),
        dict(sol=[(-WM, 0), (0, 0), (0, D), (-WM, D)], z0=0, z1=HM,
             plans=['maison', None, 'maison_arr', 'maison_g'], toit=dict(z=HM))]

R = []
R.append((0, Zf(489), X(920), H, -0.25))                     # bandes d'angle en retrait (au-dessus du marbre)
R.append((X(1351), Zf(489), W, H, -0.25))
for (a, b) in ((943, 1090), (1116, 1181), (1208, 1343)):     # boutiques / entrée entre les piliers de marbre
    R.append((X(a), 0, X(b), Zf(523), -0.3))
    R.append((X(a + 2), Zf(514), X(b - 1), Zf(492), -0.15))   # bandeau vitré de la mezzanine
R.append((X(1028), Zf(478), X(1260), Zf(367), 0.35))          # avant-corps des 1er et 2e étages
YH = [65 + 60.3 * k for k in range(5)]; YF = [99.5 + 60.3 * k for k in range(5)]
LOGGIAS = []                                                  # (u0, u1, y plancher px, y haut px, profondeur, nu de façade)
for yh, yf in zip(YH, YF):
    LOGGIAS += [(953, 1090, yf, yh, -1.2, 0.0), (1261, 1338, yf, yh, -1.2, 0.0)]
    R.append((X(1114), Zf(yf + 1), X(1175), Zf(yh + 7), -0.15))   # fenêtres de la travée du milieu
    R.append((X(1200), Zf(yf + 1), X(1238), Zf(yh + 7), -0.15))
for (yf, yh) in ((403, 369), (463, 428)):                      # 1er et 2e étages
    R.append((X(952), Zf(yf - 1), X(1014), Zf(yh + 1), -0.15))
    R.append((X(1052), Zf(yf - 1), X(1090), Zf(yh + 1), -0.15))
    LOGGIAS += [(1112, 1240, yf, yh, -0.9, 0.35), (1262, 1338, yf, yh, -0.9, 0.0)]
for (a, b, yf, yh, p, nu) in LOGGIAS: R.append((X(a), Zf(yf), X(b), Zf(yh), p))
RM = [(0, Zf(357), WM, HM, 0.12), (0, 0, WM, Zf(578), 0.06),  # corniche et socle de la maison blanche
      (Mx(845), Zf(442), Mx(882), Zf(405), -0.15), (Mx(842), Zf(557), Mx(882), Zf(498), -0.15),
      (Mx(838), Zf(466), Mx(884), Zf(443), 0.5)]               # balconnet en caisson sous la fenêtre de l'étage
RELIEFS = dict(avant=R, maison=RM,
               maison_g=[(0, HM - 0.45, D, HM, 0.12), (0, 0, D, 0.45, 0.06), (4.7, 6.3, 8.0, 7.6, 0.5)],
               arriere=[(0, 0, W - 4.5, 1.6, 0.05)])
GARDE_CORPS = [dict(chemin=[(X(a) + 0.06, -nu - 0.06), (X(b) - 0.06, -nu - 0.06)], z=Zf(yf), h=0.55, style='tubes')
               for (a, b, yf, yh, p, nu) in LOGGIAS]
GARDE_CORPS.append(dict(chemin=[(-WM + Mx(840), -0.44), (-WM + Mx(882), -0.44)], z=Zf(443), h=0.42, style='barreaux'))
GARDE_CORPS.append(dict(chemin=[(-WM - 0.44, D - 4.75), (-WM - 0.44, D - 7.95)], z=7.6, h=0.42, style='barreaux'))
DALLES = [dict(chemin=[(X(932), 0), (X(1357), 0)], z=Zf(523), ep=0.25, saillie=0.9, plan='avant')]   # marquise
OBJETS = [('boite', 2.5, D - 4.6, 4.6, 4.0, H, 2.5)]          # édicule de la cage d'escalier (arrière gauche, vue plongeante)
COULEURS = dict(vert=(0.16, 0.25, 0.18), enduit=(0.74, 0.58, 0.4))


def EXTRA(k):
    """Rebord de toit vert débordant tout autour de la tour (dessous enduit)."""
    np = k['np']; face = k['face']; sol = [(0, 0), (W, 0), (W, D), (0, D)]
    O = k['decaler'](sol, 0.9); z0, z1 = H, H + 0.28; up = np.array([0, 0, 1.0])
    for i in range(4):
        a, b = np.array(sol[i], float), np.array(sol[(i + 1) % 4], float); A, B = O[i], O[(i + 1) % 4]
        nn = k['normale_ext'](a, b); n3 = np.array([nn[0], nn[1], 0.0])
        face([(*a, z1), (*b, z1), (*B, z1), (*A, z1)], 'vert', None, up)
        face([(*a, z0), (*b, z0), (*B, z0), (*A, z0)], 'beton', None, -up)
        face([(*A, z0), (*B, z0), (*B, z1), (*A, z1)], 'vert', None, n3)
        face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], 'vert', None, -n3)


HEROS = 'g'
# (passe d'affinage) vraies fenêtres : rez-de-chaussée commercial exclu ; pignon brun aveugle
TU = lambda px: px / 740 * W; TZ = lambda py: H * (1 - py / 918)          # px de la texture avant redressée -> m
AJ = []
for t in (64, 160, 256, 352, 448):                                       # loggias des 5 étages du haut (derrière les garde-corps)
    for (a_, b_) in ((84, 184), (202, 296), (578, 621), (627, 690)):
        AJ.append(dict(u0=TU(a_), u1=TU(b_), z0=TZ(t + 64), z1=TZ(t), etat='roulant', volet=0.22, c_volet=(0.74, 0.68, 0.58)))
for t in (550, 643):                                                     # loggias des 1er et 2e étages
    for (a_, b_) in ((340, 432), (476, 531), (578, 621), (627, 690)):
        AJ.append(dict(u0=TU(a_), u1=TU(b_), z0=TZ(t + 50), z1=TZ(t), etat='roulant', volet=0.25, c_volet=(0.74, 0.68, 0.58)))
for t in (160, 254):                                                     # deux fenêtres à volet fermé prises pour du vitrage
    AJ.append(dict(u0=TU(337), u1=TU(433), z0=TZ(t + 52), z1=TZ(t), etat='roulant', volet=0.9, c_volet=(0.5, 0.36, 0.26)))
AJ.append(dict(u0=TU(236), u1=TU(295), z0=TZ(600), z1=TZ(551), etat='roulant', volet=0.3, c_volet=(0.5, 0.36, 0.26)))
_LOG = AJ[:28]; AJ = AJ[28:]                                             # baies des loggias : fenêtres simples (triangles)
OUVERTURES = dict(avant=dict(zmin=Zf(489), exclure=[(TU(330), TZ(320), TU(440), TZ(150))] +
                             [(o['u0'], o['z0'], o['u1'], o['z1']) for o in _LOG], ajouter=AJ),
                  maison=dict(ajouter=[dict(u0=1.38, u1=3.47, z0=2.25, z1=5.2, etat='roulant', volet=0.45, c_volet=(0.4, 0.33, 0.27))]),
                  maison_g=dict(exclure=[(0, 5.5, D, 7.3)],
                                ajouter=[dict(u0=5.0, u1=6.7, z0=7.6, z1=9.9, etat='roulant', volet=0.6, c_volet=(0.4, 0.33, 0.27)),
                                         dict(u0=4.6, u1=8.2, z0=2.25, z1=5.2, etat='roulant', volet=0.3, c_volet=(0.4, 0.33, 0.27)),
                                         dict(u0=10.5, u1=12.2, z0=2.25, z1=5.2, etat='roulant', volet=0.3, c_volet=(0.4, 0.33, 0.27))]))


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


def _det(tex, l, h, zmin=1.0, umax=1e9):
    """Fenêtres détectées (ouvertures.py), morceaux d'une même baie fusionnés (volet / vitre détectés séparément)."""
    f = 'C:/dev/game/assets/zerktouni/textures/ocre_mitoyen/%s.ouv.json' % tex
    L = [dict(u0=o['u0'] * l, u1=o['u1'] * l, z0=o['v0'] * h, z1=o['v1'] * h, etat=o['etat'], volet=o['volet']) for o in _js.load(open(f))]
    L = [o for o in L if o['z0'] >= zmin and o['u1'] <= umax]; L.sort(key=lambda o: (o['u0'], o['z0'])); out = []
    for o in L:
        for q in out:
            if min(q['u1'], o['u1']) - max(q['u0'], o['u0']) > 0.5 * (o['u1'] - o['u0']) and o['z0'] - q['z1'] < 0.45 and q['z0'] - o['z1'] < 0.45:
                tot = max(q['z1'], o['z1']) - min(q['z0'], o['z0'])
                q.update(u0=min(q['u0'], o['u0']), u1=max(q['u1'], o['u1']), z0=min(q['z0'], o['z0']), z1=max(q['z1'], o['z1']),
                         etat='roulant', volet=min(1.0, (max(q['z1'], o['z1']) - min(q['z0'] if q['volet'] == 0 else 99, o['z0'] if o['volet'] == 0 else 99, max(q['z1'], o['z1']))) / tot) if False else 0.5)
                break
        else: out.append(o)
    return out


# côté droit, cage et arrière : fenêtres simples aux positions détectées (fusionnées), + celles que la détection a ratées
# relevé à la main sur les textures redressées (montage à 0,7625 : y px du montage, x px de la texture)
_RG = [(45, 90), (122, 172), (210, 258), (295, 340), (380, 425), (467, 520), (555, 605)]
def _col(l, wpx, x0, x1, rangs, v=0.45):
    return [dict(u0=x0 / wpx * l, u1=x1 / wpx * l, z0=H * (1 - y1 / 700), z1=H * (1 - y0 / 700), etat='roulant', volet=v) for (y0, y1) in rangs]
_DR = _col(D, 480, 147, 195, _RG) + _col(D, 480, 305, 343, _RG) + _col(D, 480, 63, 97, [(42, 82)])
_AR3 = _col(W - 4.5, 597, 55, 115, _RG) + _col(W - 4.5, 597, 253, 313, _RG) + _col(W - 4.5, 597, 450, 510, _RG)
simples('avant', _LOG); simples('droite', _DR); simples('arr_cage', _det('arr_cage', 4.5, H + 2.6))
simples('arriere', _AR3); simples('droite_c', _det('droite_c', 3.8, H + 2.6))
COULEURS['cadre'] = (0.86, 0.84, 0.8)
_EXTRA0 = EXTRA


def EXTRA(k):
    _EXTRA0(k); poser_simples(k)
