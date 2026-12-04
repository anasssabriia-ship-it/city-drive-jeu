"""Tour blanche Art déco à oriels arrondis (planche assets/bourgonne/planches/tour_ronde_blanche.png) : R+7 + attique,
grand angle avant gauche arrondi, façade en trois oriels à bouts arrondis (angle, oriel du milieu, oriel de droite) qui
partent au-dessus du rez-de-chaussée en pierre ; pile de balcons arrondis au centre (garde-corps noirs) ; fenêtres cintrées
au 7e ; attique à bandeaux vitrés sous une grande corniche-casquette arrondie ; flanc gauche à deux piles de balcons
arrondis ; flanc droit / arrière : grand mur enduit à colonnes de fenêtres.
Élévation de face (20 px/m) ; flanc droit : « Side / rear view » (rect) ; flanc gauche : redressé (quad) sur la vue
trois-quarts avant ; arrière (aucune vue) : mur aveugle de la planche + petites fenêtres légères."""
import math
S = 20.0; X = lambda px: (px - 290) / S; Zf = lambda py: (580 - py) / S
W = X(618); H = Zf(28); D = 24.0; ZT = H - 0.8; ZO = Zf(509)        # bas des oriels (dessus du rez-de-chaussée)
P = 0.5; R1 = 2.6                                                      # saillie des oriels ; rayon de l'angle
XA0, XA1, XB0 = X(389), X(466), X(537)                                 # oriel du milieu, oriel de droite
RETOUCHES = [(306, 110, 321, 505, -16, 0)]                            # balcons du flanc gauche vus de profil sur l'angle -> mur
TEXTURES = dict(avant=dict(rect=(290, 28, 618, 580), l=W, h=H),
                cote=dict(rect=(815, 692, 1164, 1044), l=D, h=H),
                cote_g=dict(quad=((771, 192), (899, 72), (899, 582), (771, 588)), l=D, h=H),
                mur=dict(rect=(860, 880, 905, 925), l=2.5, h=2.5))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             avF=dict(tex='avant', o=(0, -P), d=(1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H),
             arriere=dict(tex='mur', o=(W, D), d=(-1, 0), l=2.5, z0=0, z1=2.5))
def arc(cx, cy, r, a0, a1, n=14): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
# contour des étages (oriels) : angle arrondi, oriel d'angle, oriel du milieu, creux des balcons, oriel de droite
FRONT = (arc(R1, R1 - P, R1, 180, 270, 16) + arc(XA0 - P, 0, P, 270, 360, 12) +
         arc(XA0 + P, 0, P, 180, 270, 12) + arc(XA1 - P, 0, P, 270, 360, 12) +
         arc(XB0 + P, 0, P, 180, 270, 12) + arc(W - P, 0, P, 270, 360, 12))
def _dedoub(L):
    o = [L[0]]
    for p in L[1:]:
        if math.hypot(p[0] - o[-1][0], p[1] - o[-1][1]) > 1e-4: o.append(p)
    return o
SOL_H = _dedoub(FRONT + [(W, D), (0, D)])
def _plan(a, b):
    if abs(a[0] - W) < 1e-6 and abs(b[0] - W) < 1e-6: return 'cote'
    if abs(a[1] - D) < 1e-6 and abs(b[1] - D) < 1e-6: return 'arriere'
    if abs(a[0]) < 1e-6 and abs(b[0]) < 1e-6: return 'cote_g'
    if abs(a[1] + P) < 1e-4 and abs(b[1] + P) < 1e-4: return 'avF'
    return 'avant'
PL_H = [_plan(SOL_H[i], SOL_H[(i + 1) % len(SOL_H)]) for i in range(len(SOL_H))]
ARC0 = arc(R1, R1, R1, 180, 270, 16)
SOL_B = ARC0 + [(W, 0), (W, D), (0, D)]
PL_B = [_plan(SOL_B[i], SOL_B[(i + 1) % len(SOL_B)]) for i in range(len(SOL_B))]
MURS = [dict(sol=SOL_B, z0=0, z1=ZO, plans=PL_B),
        dict(sol=SOL_H, z0=ZO, z1=H, plans=PL_H, toit=dict(z=ZT))]
COULEURS = dict(metal=(0.06, 0.06, 0.07), toit=(0.6, 0.58, 0.55))
# rez-de-chaussée : grilles, portes, vitrine en creux
RA = [(X(a), Zf(578), X(b), Zf(515), -0.3) for (a, b) in ((342, 401), (427, 466), (489, 524), (547, 610))]
RELIEFS = dict(avant=RA)
# corniche-casquette (bandeau saillant sous l'acrotère) et bandeau au-dessus du rez-de-chaussée
DALLES = [dict(chemin=FRONT, z=Zf(64), ep=0.35, saillie=0.45, plan='avant'),
          dict(chemin=ARC0 + [(W, 0)], z=ZO + 0.05, ep=0.3, saillie=0.12, plan='avant')]
# balcons arrondis : centre de la façade (7 niveaux) et deux piles sur le flanc gauche
ZBC = [Zf(y) for y in (122.6, 188.4, 246.3, 308.4, 368.4, 429.5, 489.5)]
BAL = [((X(474), 0), (1, 0), X(538) - X(474), 1.3, z) for z in ZBC]
for (y0, y1) in ((19.6, 10.2), (5.6, 1.0)):                              # flanc gauche : longs balcons + pile près de l'avant
    BAL += [((0, y0), (0, -1), y0 - y1, 1.3, H * (1 - y / 883)) for y in (78, 188, 296, 403, 512, 618, 722)]   # (calés sur les dalles de la photo du flanc : plus de doubles garde-corps)
def EXTRA(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']; up = np.array([0, 0, 1.0])
    for (A, e, L, s, z) in BAL:
        A = np.array(A, float); e = np.array(e, float); n = np.array([e[1], -e[0]]); r = min(0.6, s - 0.05)
        Pp = lambda t, d: A + e * t + n * d
        C = ([Pp(0, 0)] + [Pp(r - r * math.cos(math.radians(9 * i)), (s - r) + r * math.sin(math.radians(9 * i))) for i in range(11)] +
             [Pp(L - r + r * math.sin(math.radians(9 * i)), (s - r) + r * math.cos(math.radians(9 * i))) for i in range(11)] + [Pp(L, 0)])
        pl = 'avant' if e[0] > 0.5 else 'cote_g'; ep = 0.35
        face([(*p, z) for p in C], 'beton', None, up); face([(*p, z - ep) for p in C], 'beton', None, -up)
        for a, b in zip(C, C[1:]):
            m = (a + b) / 2 - (A + e * L / 2); face_plan([(*a, z - ep), (*b, z - ep), (*b, z), (*a, z)], pl, np.array([m[0], m[1], 0]))
        I = [p - n * 0.06 * (1 if i not in (0, len(C) - 1) else 0) for i, p in enumerate(C)][1:-1]; I = I[::4] + ([I[-1]] if (len(I) - 1) % 4 else [])   # (garde-corps : arcs à 5 points, budget)
        k['garde_corps']([tuple(p) for p in I], z, 0.95, 'barreaux' if pl == 'avant' else 'tubes')
    # dessous des oriels (au-dessus du rez-de-chaussée)
    zs = [i for i, p in enumerate(FRONT) if abs(p[1]) < 1e-6]          # points du contour sur la ligne y = 0
    i0 = zs[0]
    face([(p[0], p[1], ZO) for p in FRONT[:i0 + 1]] + [(p[0], p[1], ZO) for p in ARC0[::-1]], 'beton', None, -up)   # oriel d'angle
    groupes = []; cur = []
    for p in FRONT[i0:]:
        cur.append(p)
        if abs(p[1]) < 1e-6 and len(cur) > 2: groupes.append(cur); cur = [p]
        elif abs(p[1]) < 1e-6: cur = [p]
    for g in groupes: face([(p[0], p[1], ZO) for p in g], 'beton', None, -up)
    # arrière (aucune vue) : deux colonnes de petites fenêtres légères
    for x0 in (4.0, W - 5.0):
        for z in [Zf(y) for y in (487, 428, 367, 307, 246, 187)]:
            A_, B_ = (x0, D + 0.01), (x0 + 0.9, D + 0.01)
            face([(B_[0], D - 0.2, z), (A_[0], D - 0.2, z), (A_[0], D - 0.2, z + 1.3), (B_[0], D - 0.2, z + 1.3)], 'verre', None, np.array([0, 1, 0.0]))
            k['boite_axe']((x0 - 0.05, D + 0.05), (x0 + 0.95, D + 0.05), z - 0.06, z, 0.12, 'beton')
_us = lambda px: (px - 815) / 349 * D                      # abscisse sur le flanc droit (vue « side / rear »)
OBJETS = [('cheminee', W - 2.2, _us(993), ZT, 0.7, 2.6), ('boite', W - 4.6, _us(1060), 3.4, _us(1100) - _us(1060), ZT, 3.0),
          ('boite', W - 3.6, _us(1072), 1.0, 0.9, ZT + 3.0, 0.7), ('boite', W - 2.6, _us(1022), 1.4, 1.2, ZT, 1.0),
          ('cheminee', W - 3.4, _us(1003), ZT, 0.5, 2.2), ('antenne', 6.0, 14.0, ZT, 3.0)]

# ---- vraies fenêtres (élévation de face, px de la planche)
HEROS = 'g'
RG = [(146, 186), (210.5, 246), (274, 308), (334, 367), (393.7, 428), (452.6, 487)]          # 7e (cintrées) .. 1er
COL_F = [(350, 376), (397, 416), (442, 463), (547, 566), (587, 608)]                          # sur les oriels
fw = lambda a, b, y0, y1: dict(u0=X(a), u1=X(b), z0=Zf(y1), z1=Zf(y0))
FF = [fw(a, b, y0, y1) for (y0, y1) in RG for (a, b) in COL_F]
FF += [fw(345, 387, 72.6, 109.5), fw(392, 460, 72.6, 109.5), fw(542, 610, 72.6, 109.5)]      # attique : bandeaux vitrés
FC = [fw(489, 524, y0 - 3, y1 + 2) for (y0, y1) in RG] + [fw(487, 521, 72.6, 122)]           # portes-fenêtres des balcons
OUVERTURES = dict(avF=dict(auto=False, ajouter=FF, profondeur=0.25, appui=True, cadre=(0.08, 0.09, 0.1)),
                  avant=dict(auto=False, ajouter=FC, profondeur=0.25, appui=False, cadre=(0.08, 0.09, 0.1)),
                  cote=dict(auto=True, zmin=4.0, cadre=(0.08, 0.09, 0.1)),
                  cote_g=dict(auto=True, zmin=4.0, cadre=(0.08, 0.09, 0.1)))

# flancs : baies relevées à la main sur les textures redressées (768 x 883 px)
_u = lambda x: x / 768 * D; _z = lambda y: (1 - y / 883) * H
def _f(a, b, y0, y1): return dict(u0=_u(a), u1=_u(b), z0=_z(y1), z1=_z(y0))
_RA = [(75, 140), (195, 268), (313, 383), (428, 503), (543, 620), (660, 738)]
_RB = [(110, 155), (220, 282), (333, 393), (447, 512), (558, 620), (673, 735)]
FD = [_f(a, b, *r) for r in _RA for (a, b) in ((277, 293), (325, 377))]
FD += [_f(a, b, *r) for r in _RB for (a, b) in ((562, 597), (642, 660)) if not (a == 562 and r == _RB[-1])]
FD += [_f(530, 552, 0, 40), _f(578, 600, 5, 50), _f(622, 650, 12, 62)] + [_f(500, 518, *r) for r in _RB[:-1]] + [_f(550, 577, 673, 733)]
FD += [_f(197, 240, 803, 880), _f(295, 350, 800, 870), _f(405, 460, 800, 870), _f(645, 702, 800, 880)]
FGc = [_f(502, 557, *r) for r in ((15, 70), (120, 180), (228, 293), (338, 403), (445, 508), (550, 615), (662, 722))]
FGc += [_f(90, 134, *r) for r in ((120, 180), (228, 293), (335, 400), (445, 505), (548, 615), (650, 715))]
FGc += [_f(a, b, *r) for r in ((25, 75), (130, 185), (235, 290), (345, 400), (455, 510), (560, 615), (665, 720))
        for (a, b) in ((202, 232), (287, 322), (392, 432), (630, 670))]
OUVERTURES['cote'] = dict(auto=False, ajouter=FD, profondeur=0.25, cadre=(0.08, 0.09, 0.1))
OUVERTURES['cote_g'] = dict(auto=False, ajouter=FGc, profondeur=0.25, cadre=(0.08, 0.09, 0.1), appui=False)

# budget (< 25 000 triangles) : menuiseries complètes sur la façade ; flancs en fenêtres légères aux mêmes positions
# (baie en creux de 22 cm, vitre sombre, appui, montant central)
LEG = dict(cote=OUVERTURES.pop('cote')['ajouter'], cote_g=OUVERTURES.pop('cote_g')['ajouter'])
for _pl, _L in LEG.items(): RELIEFS.setdefault(_pl, []).extend([(o['u0'], o['z0'], o['u1'], o['z1'], -0.22) for o in _L])
_EXTRA0 = EXTRA
def EXTRA(k):
    _EXTRA0(k); np = k['np']; face = k['face']; ba = k['boite_axe']
    for pl, L_ in LEG.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for w in L_:
            A = o + d * w['u0'] - n * 0.2; B = o + d * w['u1'] - n * 0.2
            face([(*A, w['z0']), (*B, w['z0']), (*B, w['z1']), (*A, w['z1'])], 'verre', None, np.array([n[0], n[1], 0]))
            ba(o + d * (w['u0'] - 0.05) + n * 0.05, o + d * (w['u1'] + 0.05) + n * 0.05, w['z0'] - 0.06, w['z0'], 0.14, 'beton')
            cm = o + d * ((w['u0'] + w['u1']) / 2) - n * 0.17
            ba(cm - d * 0.025, cm + d * 0.025, w['z0'], w['z1'], 0.05, 'metal')

RELIEFS['arriere'] = [(W - (x0 + 0.9), Zf(y), W - x0, Zf(y) + 1.3, -0.22) for x0 in (4.0, W - 5.0) for y in (487, 428, 367, 307, 246, 187)]

# (passe 2) fenêtres CINTRÉES du 7e (élévation) : rectangle jusqu'à la naissance de l'arc, puis imposte en demi-cercle
# (12 segments) vitrée avec son cadre noir, posée au nu de l'oriel
CINTRES = []
for o in OUVERTURES['avF']['ajouter']:
    if abs(o['z1'] - Zf(146)) < 0.01:
        r = (o['u1'] - o['u0']) / 2; o['z1'] -= r; CINTRES.append((o['u0'], o['u1'], o['z1'], r))
_EXTRA2 = EXTRA
def EXTRA(k):
    _EXTRA2(k); np = k['np']; face = k['face']
    for (u0, u1, zs, r) in CINTRES:
        c = (u0 + u1) / 2; y = -P - 0.012
        pts = [(c + r * math.cos(math.radians(180 * i / 12)), zs + r * math.sin(math.radians(180 * i / 12))) for i in range(13)]
        pi = [(c + (r - 0.07) * math.cos(math.radians(180 * i / 12)), zs + (r - 0.07) * math.sin(math.radians(180 * i / 12))) for i in range(13)]
        for a, b in zip(pi, pi[1:]): face([(c, y, zs), (b[0], y, b[1]), (a[0], y, a[1])], 'verre', None, np.array([0, -1, 0.0]))
        for (a, b), (ai, bi) in zip(zip(pts, pts[1:]), zip(pi, pi[1:])):
            face([(a[0], y - 0.003, a[1]), (b[0], y - 0.003, b[1]), (bi[0], y - 0.003, bi[1]), (ai[0], y - 0.003, ai[1])], 'cadre_noir', None, np.array([0, -1, 0.0]))
        face([(u0, y - 0.003, zs - 0.03), (u1, y - 0.003, zs - 0.03), (u1, y - 0.003, zs + 0.03), (u0, y - 0.003, zs + 0.03)], 'cadre_noir', None, np.array([0, -1, 0.0]))
COULEURS['cadre_noir'] = (0.06, 0.07, 0.08)
