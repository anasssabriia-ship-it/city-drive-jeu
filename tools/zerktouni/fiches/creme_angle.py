"""Immeuble crème d'angle de 7 niveaux : balcons arrondis à garde-corps verts qui tournent les deux angles avant, piles
de balcons le long du flanc droit, rez-de-chaussée en granit noir à rideaux verts, corps arrière un peu plus bas,
corniche débordante (planche assets/bourgonne/planches/creme_angle.png).
Textures : façade avant = grande vue (face de droite, redressée) ; flanc gauche = petite élévation en bas à droite ;
flanc droit = vue du milieu à droite (redressée) ; arrière = flanc gauche répété."""
import math
H = 22.5; HR = 4.8; W = 15.5; D = 21.5; DA = 12.2          # hauteur, rez-de-chaussée, façade, profondeur, corps avant
TEXTURES = dict(avant=dict(quad=((338, 30), (742, 88), (742, 1056), (338, 1058)), l=W, h=H, px_m=36),
                cote_g=dict(rect=(1020, 745, 1325, 1068), l=D, h=H, px_m=36),
                cote=dict(quad=((1188, 400), (1366, 515), (1366, 686), (1188, 702)), l=D, h=H, px_m=36),
                mur=dict(rect=(1040, 800, 1060, 860), l=1.5, h=4.0))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H),
             arriere=dict(tex='cote_g', o=(W, D), d=(-1, 0), l=D, z0=0, z1=H))
COULEURS = dict(metal=(0.035, 0.07, 0.05))
MURS = [dict(sol=[(0, 0), (W, 0), (W, DA), (0, DA)], z0=0, z1=H, plans=['avant', 'cote', None, 'cote_g'], toit=dict(z=H - 0.8)),
        dict(sol=[(0, DA), (W, DA), (W, D), (0, D)], z0=0, z1=H - 0.8, plans=[None, 'cote', 'arriere', 'cote_g'],
             toit=dict(z=H - 1.6))]
DALLES = [dict(chemin=[(0, DA), (0, 0), (W, 0), (W, DA)], z=H, ep=0.35, saillie=0.45, plan='avant')]
# piles de balcons arrondis qui tournent les deux angles avant (niveaux mesurés sur la façade avant redressée : 810 px = H)
za = lambda yt: H * (1 - yt / 810.0)
# chemins le long des murs (sens trigo), coin arrondi de rayon 1 m : angle avant gauche G, angle avant droit Dr
G = [(0, 2.5), (0, 1.0)] + [(1.0 - math.cos(math.pi / 2 * i / 6), 1.0 - math.sin(math.pi / 2 * i / 6)) for i in range(1, 6)] + [(1.0, 0), (2.0, 0)]
Dr = [(W - 1.2, 0), (W - 1.0, 0)] + [(W - 1.0 + math.sin(math.pi / 2 * i / 6), 1.0 - math.cos(math.pi / 2 * i / 6)) for i in range(1, 6)] + [(W, 1.0), (W, 2.6)]
# (2e passe : balcons construits en EXTRA, contours arrondis de 14 segments, voir plus bas)
OBJETS = [('boite', 4.0, 5.0, 3.0, 2.5, H - 0.8, 1.6), ('boite', 9.0, 14.0, 2.0, 2.0, H - 1.6, 1.2)]
# ------------------------------------------------------------------ passe d'affinage 2026-11-26
# arrière (jamais montré) : mur aveugle propre (mur nu de la planche) + petites fenêtres modélisées
TEXTURES['aveugle'] = dict(rect=(1040, 780, 1100, 900), l=6.0, h=10.0)
# (correction) arrière = vue arrière de la planche (en bas à droite), sans la pile de balcons : mur crème à rangées
# régulières, soubassement en granit noir ; 14,06 px/m, sol y 1062, mur arrière (H - 0,8) jusqu'à y 757
TEXTURES['arriere'] = dict(rect=(1100, 757, 1325, 1062), l=W, h=H - 0.8, px_m=36)
PLANS['arriere'] = dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=H - 0.8)
_ua = lambda px: (px - 1100) / 225.0 * W; _za = lambda py: (1062 - py) / 305.0 * (H - 0.8)
RELIEFS = {}
OUVERTURES = {}
RELIEFS.setdefault('arriere', [])
for (x0, x1, rangs) in [(1141, 1157, [(782, 793), (815, 832), (856, 873), (896, 914), (937, 955)]),
                        (1185, 1212, [(779, 798), (820, 840), (861, 881), (902, 922), (944, 963)]),
                        (1310, 1321, [(775, 795), (817, 837), (858, 880), (900, 921), (942, 962)])]:
    for (h, b) in rangs: RELIEFS['arriere'].append((_ua(x0), _za(b), _ua(x1), _za(h), -0.22, 'f'))   # baies aux vraies positions
# flancs (57 baies) : fenêtres simplifiées AUX VRAIES POSITIONS détectées (baies creusées, tableaux peints)
import json as _js, os as _os
for _p in ('cote', 'cote_g'):
    _f = 'C:/dev/game/assets/bourgonne/textures/creme_angle/%s.ouv.json' % _p
    for d_ in (_js.load(open(_f)) if _os.path.exists(_f) else []):
        if d_['v0'] * H > HR + 0.3: RELIEFS.setdefault(_p, []).append((d_['u0'] * D, d_['v0'] * H, d_['u1'] * D, d_['v1'] * H, -0.22, 'f'))
HEROS = 'd'
# façade avant : la détection ne trouve rien (enduit crème peu contrasté) -> fenêtres mesurées sur avant.jpg (558 x 810 px)
_u = lambda px: px / 558.0 * W
_V = [(80, 122, 0.85, 0.0), (190, 233, 0.0, 0.0), (300, 345, 0.0, 0.0), (410, 455, 0.9, 0.35), (520, 565, 0.0, 0.0)]
OUVERTURES['avant'] = dict(auto=False, ajouter=[dict(u0=_u(a), z0=za(b), u1=_u(c), z1=za(h), etat='roulant' if v > 0 else 'vitre',
                                                     volet=v, c_volet=(0.72, 0.66, 0.56))
                                                for (h, b, vg, vd) in _V for (a, c, v) in ((114, 254, vg), (361, 491, vd))])
COULEURS['fer'] = (0.05, 0.13, 0.09)                     # garde-corps vert foncé (non métallique)


def EXTRA(k):
    """Balcons arrondis : dalle (dessus, dessous, nez texturé), garde-corps vert à barreaux espacés."""
    np = k['np']; f = k['face']; fp = k['face_plan']; ba = k['boite_axe']
    def balcon(C, pl, zt, ep, h=1.0, mur_fin=1):
        f([(*p, zt) for p in C][::-1], 'beton', None, np.array([0, 0, 1.0])); f([(*p, zt - ep) for p in C], 'beton', None, np.array([0, 0, -1.0]))
        cx, cy = np.mean([p[0] for p in C]), np.mean([p[1] for p in C])
        for i in range(len(C) - 1 - mur_fin):
            a, c = np.array(C[i]), np.array(C[i + 1]); e = c - a; nn = np.array([e[1], -e[0], 0.0])
            if np.dot(nn[:2], (a + c) / 2 - np.array([cx, cy])) < 0: nn = -nn
            fp([(*a, zt - ep), (*c, zt - ep), (*c, zt), (*a, zt)], pl, nn)
        # garde-corps : main courante + lisse basse + barreaux tous les 0,3 m, en retrait de 6 cm du nez
        Q = [np.array(p) + (np.array([cx, cy]) - np.array(p)) / max(1e-6, np.linalg.norm(np.array([cx, cy]) - np.array(p))) * 0.06 for p in C]
        for i in range(0, len(Q) - 1 - mur_fin):
            ba(Q[i], Q[i + 1], zt + h - 0.05, zt + h, 0.05, 'fer'); ba(Q[i], Q[i + 1], zt + 0.08, zt + 0.12, 0.03, 'fer')
            L = float(np.linalg.norm(Q[i + 1] - Q[i])); m = max(1, int(L / 0.3))
            for t in range(m):
                q = Q[i] + (Q[i + 1] - Q[i]) * t / m; ba(q - np.array([0.012, 0]), q + np.array([0.012, 0]), zt, zt + h, 0.024, 'fer')
    n = 14
    for yt in (50, 160, 270, 380, 492, 603):
        zt = za(yt)
        # angle avant gauche (x = 0, y = 0) : extérieur vers -x et -y
        CG = [(0, 2.3)] + [(-1.25 * math.cos(math.pi / 2 * i / n), -1.25 * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)] + [(2.3, -1.25), (2.3, 0)]
        CG = [(0, 2.3), (-1.25, 2.3)] + CG[1:] + [(0, 0)]            # balcon d'angle avant gauche
        balcon(CG, 'avant', zt, 0.5)
        CD = [(W - 2.3, 0), (W - 2.3, -1.25)] + [(W + 1.25 * math.sin(math.pi / 2 * i / n), -1.25 * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)] + [(W + 1.25, 2.4), (W, 2.4), (W, 0)]   # angle avant droit
        balcon(CD, 'avant', zt, 0.5)
    # piles du flanc droit (texture cote.jpg, 774 px = D) : balcons à nez arrondi (demi-ellipse aplatie)
    for (u0, u1) in [(165, 310), (410, 520), (590, 685)]:
        y0, y1 = u0 / 774 * D, u1 / 774 * D; yc, ay = (y0 + y1) / 2, (y1 - y0) / 2
        C = [(W + 1.1 * math.sin(math.pi * i / n) ** 0.5, yc - ay * math.cos(math.pi * i / n)) for i in range(n + 1)]
        for yt in (77, 200, 323, 452, 580): balcon(C, 'cote', za(yt), 0.45, mur_fin=0)
