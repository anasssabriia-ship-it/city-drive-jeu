"""Clinique Badr : immeuble blanc de 6 niveaux, lames verticales bleues en saillie sur la façade, cylindre vitré bleu foncé
à l'angle avant droit au-dessus de deux balcons courbes, enseigne « CLINIQUE BADR » horizontale (bandeau en saillie) et
verticale (pilastre gauche), rotonde à anneaux sur le toit à gauche, hublot rond, porte à motif bleu
(planche assets/bourgonne/planches/clinique_badr.png). Mesures : élévation avant (vue en haut à droite, 25 px/m) ; côté
droit redressé sur la vue d'angle du bas ; côté gauche et arrière : élévation latérale (vue en bas à droite)."""
import math
S = 25.0
U = lambda px: (px - 912) / S
Zf = lambda py: (580 - py) / S
W = U(1238); H = Zf(44); D = 13.5; PP = 0.4                 # 13 m x 13,5 m x 21,4 m ; pilastre en saillie de 0,4 m
XP = U(970)                                                  # largeur du pilastre de l'enseigne verticale
TEXTURES = dict(avant=dict(rect=(912, 44, 1238, 580), l=W, h=H, px_m=40),
                droite=dict(quad=((928, 655), (1048, 700), (1048, 1052), (928, 1062)), l=D, h=H, px_m=36),
                gauche=dict(rect=(1135, 652, 1405, 1063), l=D + PP, h=H),
                mur=dict(rect=(1240, 860, 1265, 885), l=2.5, h=2.5),
                # arrière : sur aucune vue -> mur mitoyen propre (bande nue du côté gauche, répétée) + petites fenêtres
                arr=dict(rect=(1322, 662, 1338, 1052), l=W, h=H, u_noeuds=[(0, 0.0), (1, 0.1), (0, 0.1001), (1, 0.2), (0, 0.2001), (1, 0.3), (0, 0.3001), (1, 0.4), (0, 0.4001), (1, 0.5), (0, 0.5001), (1, 0.6), (0, 0.6001), (1, 0.7), (0, 0.7001), (1, 0.8), (0, 0.8001), (1, 0.9), (0, 0.9001), (1, 1.0)]))
RETOUCHES = [(1212, 652, 1270, 662, -60, 0), (1152, 662, 1166, 690, -16, 0)]   # vue latérale : coins de ciel
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             pil=dict(tex='avant', o=(0, -PP), d=(1, 0), l=W, z0=0, z1=H),
             droite=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(tex='arr', o=(W, D), d=(-1, 0), l=W, z0=0, z1=H),
             gauche=dict(o=(0, D), d=(0, -1), l=D + PP, z0=0, z1=H))
DR = 3.6; HR = 19.4                                          # volume arrière plus bas (élévation latérale : 3,6 m, 19,4 m)
import math as _m
RP = 1.1                                                     # angle avant gauche du pilastre arrondi (planche : fût rond)
_AP = [(RP - RP * _m.cos(_m.radians(t)), -PP + RP - RP * _m.sin(_m.radians(t))) for t in range(0, 91, 7)]
MURS = [dict(sol=_AP + [(XP, -PP), (XP, 0), (W, 0), (W, D - DR), (0, D - DR)], z0=0, z1=H,
             plans=['pil'] * (len(_AP) - 1) + ['pil', None, 'avant', 'droite', None, 'gauche'], toit=dict(z=H - 1.0)),
        dict(sol=[(0, D - DR), (W, D - DR), (W, D), (0, D)], z0=0, z1=HR, plans=[None, 'droite', 'arriere', 'gauche'],
             toit=dict(z=HR - 0.8))]

R = [(XP, Zf(420), W, Zf(385), 0.35),                       # bandeau de l'enseigne horizontale
     (U(976), Zf(482), U(1080), Zf(428), -0.8),             # loggia du 1er étage
     (U(1080), 0, U(1170), Zf(505), -0.25)]                 # porte à motif bleu
for (yt, yb) in ((100, 125), (172, 202), (250, 280), (327, 360)):
    for (a, b) in ((1008, 1047), (1110, 1147)): R.append((U(a), Zf(yb), U(b), Zf(yt), -0.15))
RELIEFS = dict(avant=R, gauche=[(0, 0, D + PP, Zf(500) - 0.2, -0.15)])
GARDE_CORPS = [dict(chemin=[(U(976) + 0.05, -0.05), (U(1080) - 0.05, -0.05)], z=Zf(482), h=0.9, style='tubes')]
# lames bleues (détectées sur l'élévation : x0, x1, y haut, y bas en px) + 4 lames devant le hublot
LAMES = [(983, 985, 161, 234), (987, 989, 235, 387), (997, 999, 236, 312), (1001, 1003, 90, 160), (1043, 1045, 312, 386),
         (1052, 1054, 86, 235), (1055, 1057, 86, 159), (1058, 1061, 235, 313), (1061, 1065, 312, 387), (1063, 1066, 86, 159),
         (1072, 1074, 159, 234), (1072, 1076, 311, 387), (1083, 1086, 158, 235), (1088, 1091, 234, 311), (1090, 1093, 85, 158),
         (1092, 1095, 311, 386), (1097, 1099, 158, 312), (1109, 1112, 85, 159), (1145, 1148, 85, 157), (1166, 1168, 312, 386),
         (1168, 1171, 158, 233), (1172, 1175, 235, 310),
         (1123, 1126, 420, 512), (1131, 1134, 420, 512), (1139, 1142, 420, 512), (1147, 1150, 420, 512)]
OBJETS = [('boite', 6.0, 8.5, 3.0, 3.0, H - 1.0, 2.0)]
COULEURS = dict(toit=(0.62, 0.62, 0.6), blanc=(0.86, 0.86, 0.84))


def EXTRA(k):
    np = k['np']; face = k['face']; fp = k['face_plan']; up = np.array([0, 0, 1.0])
    # lames verticales en saillie (0,35 m), photo projetée sur toutes les faces
    for (xa, xb, ya, yb) in LAMES:
        u0, u1 = U(xa) - 0.02, max(U(xb + 1) + 0.02, U(xa) + 0.12); z0, z1 = Zf(yb), Zf(ya); y1 = -0.35
        fp([(u0, y1, z0), (u1, y1, z0), (u1, y1, z1), (u0, y1, z1)], 'avant', np.array([0, -1.0, 0]))
        fp([(u0, 0, z0), (u0, y1, z0), (u0, y1, z1), (u0, 0, z1)], 'avant', np.array([-1.0, 0, 0]))
        fp([(u1, y1, z0), (u1, 0, z0), (u1, 0, z1), (u1, y1, z1)], 'avant', np.array([1.0, 0, 0]))
        fp([(u0, y1, z1), (u1, y1, z1), (u1, 0, z1), (u0, 0, z1)], 'avant', up)
        fp([(u0, 0, z0), (u1, 0, z0), (u1, y1, z0), (u0, y1, z0)], 'avant', -up)
    # cylindre vitré bleu + balcons courbes de l'angle avant droit (demi-cylindre portant l'élévation)
    rc = (W - U(1175)) / 2; xc = W - rc; za, zb = Zf(388), Zf(65)
    arc = [(xc - rc * math.cos(math.radians(a)), -rc * math.sin(math.radians(a))) for a in range(0, 181, 15)]
    for i in range(len(arc) - 1): k['facade'](arc[i], arc[i + 1], za, zb, 'avant')
    face([(*p, zb) for p in arc], 'avant' if False else 'beton', None, up); face([(*p, za) for p in arc], 'beton', None, -up)
    for (z, rail) in ((Zf(386), True), (Zf(312), True), (Zf(240), False)):
        k['dalle'](arc, z, 0.22, 0.3, 'avant', dict(h=0.95, style='tubes') if rail else None)
    # hublot : cadre rond en saillie
    cx, cz, r = U(1134), Zf(457), 0.66; n = 20
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p = lambda a, rr, y: (cx + rr * math.cos(a), y, cz + rr * math.sin(a))
        fp([p(a0, r, -0.12), p(a1, r, -0.12), p(a1, r + 0.14, -0.12), p(a0, r + 0.14, -0.12)], 'avant', np.array([0, -1.0, 0]))
        m = np.array([math.cos((a0 + a1) / 2), 0, math.sin((a0 + a1) / 2)])
        fp([p(a0, r + 0.14, -0.12), p(a1, r + 0.14, -0.12), p(a1, r + 0.14, 0), p(a0, r + 0.14, 0)], 'avant', m)
        fp([p(a1, r, -0.12), p(a0, r, -0.12), p(a0, r, 0), p(a1, r, 0)], 'avant', -m)
    # rotonde à anneaux sur le pilastre gauche
    # (2e passe) disque en surplomb à trois anneaux séparés par des gorges, sous-face plate, sur un fût plus étroit
    xr, yr = U(958.5), 1.0
    for (rr, z0, h, dessous) in ((1.3, H - 1.2, 0.5, False),                       # fût sous le disque
                                 (2.45, H - 0.7, 0.75, True), (2.33, H + 0.05, 0.12, False),   # anneau bas + gorge
                                 (2.42, H + 0.17, 0.45, True), (2.3, H + 0.62, 0.1, False),    # anneau milieu + gorge
                                 (2.36, H + 0.72, 0.3, True)):                                  # anneau haut (+ dessus)
        k['cylindre'](xr, yr, rr, z0, h, 'blanc', 28)
        if dessous:
            face([(xr + rr * math.cos(2 * math.pi * i / 28), yr + rr * math.sin(2 * math.pi * i / 28), z0) for i in range(28)],
                 'blanc', None, -up)

# ---------------------------------------------------------------- passe d'affinage : vraies fenêtres
HEROS = 'g'
_FA = [dict(u0=U(a), u1=U(b), z0=Zf(yb), z1=Zf(yt), etat='vitre', volet=0)
       for (yt, yb) in ((100, 125), (172, 202), (250, 280), (327, 360)) for (a, b) in ((1008, 1047), (1110, 1147))]
_FA.append(dict(u0=U(1050), u1=U(1062), z0=Zf(482), z1=Zf(428)))           # porte-fenêtre de la loggia
_AR = [dict(u0=u, u1=u + 0.8, z0=z, z1=z + 0.9, etat='vitre', volet=0) for u in (3.0, 9.0) for z in (5.6, 9.1, 12.6, 16.1)]
_c = dict(cadre=(0.15, 0.2, 0.32))
OUVERTURES = dict(avant=dict(_c, auto=False, ajouter=_FA), droite=dict(_c, zmin=3.8), gauche=dict(_c, zmin=3.8),
                  arriere=dict(_c, auto=False, ajouter=_AR))
