"""Immeuble blanc à loggias rouge-rosé et pylône télécom (planche assets/bourgonne/planches/blanc_antenne.png) :
rez-de-chaussée commercial vitré (piliers de granit) + 7 étages ; façade avant à loggias en creux (fond rouge-rosé, dalles
blanches filantes, garde-corps à lisses), pan coupé à gauche dont les loggias tournent l'angle, travée blanche à fenêtres en
bande entre deux pilastres roses ; flanc est blanc à 3 colonnes de fenêtres, stores beiges au rez-de-chaussée ; aile
arrière plus basse (6 niveaux, fenêtres à volets roulants) à l'est, mur aveugle haut derrière ; pylône télécom sur le toit.
Façade : vue en haut à gauche (presque de face, 17,1 px/m) ; est : vue en haut à droite (quad) ; ouest : vue en bas à
gauche (quad) ; arrière : vue en bas à droite (presque de face)."""
import math
S = 17.1; X = lambda px: (px - 130) / S; Zf = lambda py: (567 - py) / S
W = X(513); H = Zf(108); C = X(181); DF = 12.0; ZG = Zf(500); ZT = H - 0.7
LA = 14.5; DA = 9.0; H2 = 22.5; XA = W - LA                  # aile arrière (est)
L45 = C * math.sqrt(2)
HEROS = 'd'
TEXTURES = dict(avant=dict(rect=(130, 108, 513, 567), l=W, h=H),
                pan=dict(rect=(130, 108, 181, 567), l=L45, h=H),
                cote=dict(quad=((1145, 82), (1308, 105), (1308, 572), (1145, 578)), l=DF, h=H),
                ouest=dict(quad=((135, 834), (258, 716), (258, 1050), (135, 1058)), l=DF - C, h=H),
                nord_aile=dict(rect=(853, 722, 1090, 1062), l=LA, h=H2),
                nord_b=dict(rect=(1090, 685, 1220, 1062), l=XA, h=H),
                mur=dict(rect=(1110, 740, 1200, 980), l=5.0, h=13.0))
def tuile(o, d, z0=0.0): return dict(tex='mur', o=o, d=d, l=5.0, z0=z0, z1=z0 + 13.0)
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             pan=dict(o=(0, C), d=(1, -1), l=L45, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=DF, z0=0, z1=H),
             ouest=dict(o=(0, DF), d=(0, -1), l=DF - C, z0=0, z1=H),
             nord_b=dict(o=(XA, DF), d=(-1, 0), l=XA, z0=0, z1=H),
             nord_aile=dict(o=(W, DF + DA), d=(-1, 0), l=LA, z0=0, z1=H2),
             m_n=tuile((W, DF), (-1, 0), H2), m_e=tuile((W, DF), (0, 1)), m_w=tuile((XA, DF + DA), (0, -1)))
MURS = [dict(sol=[(C, 0), (W, 0), (W, DF), (XA, DF), (0, DF), (0, C)], z0=0, z1=H2, plans=['avant', 'cote', None, 'nord_b', 'ouest', 'pan']),
        dict(sol=[(C, 0), (W, 0), (W, DF), (XA, DF), (0, DF), (0, C)], z0=H2, z1=H, plans=['avant', 'cote', 'm_n', 'nord_b', 'ouest', 'pan'],
             toit=dict(z=ZT)),
        dict(sol=[(XA, DF), (W, DF), (W, DF + DA), (XA, DF + DA)], z0=0, z1=H2, plans=[None, 'm_e', 'nord_aile', 'm_w'], toit=dict(z=H2 - 0.6))]
COULEURS = dict(toit=(0.62, 0.6, 0.58), metal=(0.35, 0.36, 0.37), toile=(0.78, 0.7, 0.58))
# loggias en creux entre les dalles blanches (px de la planche)
LOG = [(143, 194), (211, 246), (263, 303), (320, 354), (371, 409), (426, 466)]
BAIES_L = [(181, 256), (348, 422), (427, 510)]
P = 1.4
RA = [(X(256), ZG, X(264), Zf(143), 0.12), (X(340), ZG, X(348), Zf(143), 0.12)]          # pilastres roses
for (yt, yb) in LOG:
    for (a, b) in BAIES_L: RA.append((max(C, X(a)), Zf(yb), X(b), Zf(yt), -P))
RA.append((0, 0, W, ZG - 0.55, -0.35))                                                     # vitrines du rez-de-chaussée en retrait
for px in (147, 197, 260, 344, 430, 510): RA.append((X(px - 5), 0, X(px + 5), ZG - 0.55, 0.0))   # piliers de granit
RP = [(0.2, Zf(yb), L45 - 0.2, Zf(yt), -P) for (yt, yb) in LOG] + [(0, 0, L45, ZG - 0.55, -0.35)]
RELIEFS = dict(avant=RA, pan=RP)
n45 = (-1 / math.sqrt(2), -1 / math.sqrt(2))
GARDE_CORPS = []
for (yt, yb) in LOG:
    z = Zf(yb)
    GARDE_CORPS.append(dict(chemin=[(0.05 + n45[0] * 0.04, C - 0.05 + n45[1] * 0.04), (C - 0.05 + n45[0] * 0.04, 0.05 + n45[1] * 0.04), (X(256) - 0.05, -0.04)], z=z, h=1.0))
    for (a, b) in BAIES_L[1:]: GARDE_CORPS.append(dict(chemin=[(X(a) + 0.05, -0.04), (X(b) - 0.05, -0.04)], z=z, h=1.0))
OBJETS = [('boite', 6.0, 4.0, 2.4, 2.0, ZT, 2.2), ('boite', 13.0, 8.0, 1.6, 1.2, ZT, 1.0, 'blanc'),
          ('boite', XA + 2.0, DF + 4.0, 1.4, 1.2, H2 - 0.6, 1.0, 'blanc'), ('boite', XA + 6.0, DF + 3.5, 2.0, 1.4, H2 - 0.6, 1.1, 'blanc'),
          ('parabole', 2.0, 0.9, Zf(300), 160), ('parabole', 14.0, 0.9, Zf(470), 180), ('parabole', 2.5, 0.9, Zf(240), 200)]
PX, PY = 18.8, 5.0                                         # pylône télécom

def EXTRA(k):
    np = k['np']; ba = k['boite_axe']
    z0 = ZT; hp = 5.6; r0, r1 = 0.75, 0.3
    pied = lambda t, r: [(PX + r * math.cos(math.radians(90 + 120 * i + t)), PY + r * math.sin(math.radians(90 + 120 * i + t))) for i in range(3)]
    B, T = pied(0, r0), pied(0, r1)
    for i in range(3):                                     # 3 montants (en segments, de la base au sommet)
        for s in range(4):
            f0, f1 = s / 4, (s + 1) / 4
            a = np.array(B[i]) * (1 - f0) + np.array(T[i]) * f0; b = np.array(B[i]) * (1 - f1) + np.array(T[i]) * f1
            ba(a - [0.03, 0], a + [0.03, 0], z0 + hp * f0, z0 + hp * f1, 0.06, 'metal')
    for f in (0.0, 0.25, 0.5, 0.75, 1.0):                  # ceintures
        Rg = [np.array(B[i]) * (1 - f) + np.array(T[i]) * f for i in range(3)]
        for i in range(3): ba(Rg[i], Rg[(i + 1) % 3], z0 + hp * f - 0.03, z0 + hp * f + 0.03, 0.04, 'metal')
    ba((PX - 0.04, PY), (PX + 0.04, PY), z0 + hp, z0 + hp + 1.9, 0.08, 'metal')     # mât
    for i, ang in enumerate((90, 210, 330)):              # panneaux d'antenne + petites antennes
        a = math.radians(ang); c = np.array([PX + 0.45 * math.cos(a), PY + 0.45 * math.sin(a)]); t = np.array([-math.sin(a), math.cos(a)]) * 0.13
        ba(c - t, c + t, z0 + hp + 0.4, z0 + hp + 1.75, 0.1, 'blanc')
        ba(np.array([PX, PY]), c, z0 + hp + 0.9, z0 + hp + 0.95, 0.04, 'metal')
    face = k['face']
    for (cx, cy) in ((PX - 3.0, PY - 3.0), (PX + 3.0, PY - 2.5), (PX, PY + 4.0)):     # haubans (rubans fins inclinés)
        A = np.array([PX, PY, z0 + hp * 0.75]); Bp = np.array([cx, cy, z0]); e = Bp[:2] - A[:2]; t = np.array([-e[1], e[0]]) / np.linalg.norm(e) * 0.015
        for sg in (1, -1):
            pts = [(*(A[:2] - t), A[2]), (*(A[:2] + t), A[2]), (*(Bp[:2] + t), Bp[2]), (*(Bp[:2] - t), Bp[2])]
            nn = np.cross(np.array(pts[1]) - np.array(pts[0]), np.array(pts[2]) - np.array(pts[0])) * sg
            face(pts, 'metal', None, nn)

# ---- vraies fenêtres
BEIGE = (0.72, 0.66, 0.55); GRIS = (0.3, 0.3, 0.32)
def fa(x0, y0, x1, y1, et='vitre', v=0.0): return dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0), etat=et, volet=v, c_volet=BEIGE)
RB = [(157, 178), (217, 237), (273, 294), (330, 350), (386, 406), (443, 464)]
FA = [fa(268, a, 338, b) for (a, b) in RB]                                           # fenêtres en bande de la travée blanche
# (affinage) portes-fenêtres au fond des loggias : la photo reste visible (baie creusée de 0,12 m dans le fond de loggia,
# dormant blanc modélisé autour, pas de vitrage uni par-dessus)
PF = [(X(a), Zf(yb - 1), X(b), Zf(yt + 6)) for (yt, yb) in LOG for (a, b) in ((205, 252), (372, 420), (445, 492))]
for (a, b) in ((150, 192), (202, 255), (265, 340), (350, 425), (435, 505)): FA.append(fa(a, 507, b, 560))   # vitrines
pc = lambda x: x / 32.0; zc = lambda y: H * (1 - y / 858)
FC = []
for (a, b, v, rows) in ((123, 158, 0.3, [(97, 145), (202, 248), (305, 352), (410, 455), (515, 560), (620, 660)]),
                        (215, 265, 0.5, [(105, 155), (210, 255), (312, 360), (415, 462), (518, 563), (622, 665)]),
                        (292, 340, 0.55, [(128, 178), (230, 280), (330, 375), (428, 472), (532, 575), (630, 670)])):
    FC += [dict(u0=pc(a), u1=pc(b), z0=zc(y1), z1=zc(y0), etat='roulant', volet=v, c_volet=BEIGE) for (y0, y1) in rows]
FC += [dict(u0=pc(a), u1=pc(b), z0=zc(845), z1=zc(780)) for (a, b) in ((55, 135), (170, 250), (265, 335))]
AUVENTS = [dict(plan='cote', u0=pc(45), u1=pc(233), zh=zc(722), zb=zc(770), saillie=1.3, joue=0.2),
           dict(plan='cote', u0=pc(237), u1=pc(380), zh=zc(722), zb=zc(770), saillie=1.3, joue=0.2)]
# flanc ouest (texture 288 px pour DF - C) : rangées un peu penchées sur la photo -> suivies colonne par colonne
FO = []
for (x, w) in ((5, 12), (28, 12), (50, 12), (73, 12), (96, 12), (121, 15), (153, 18), (194, 19), (238, 23)):
    for r in range(5):
        yt = 15 + 0.236 * x + 136 * r; FO.append(dict(u0=pc(x), u1=pc(x + w), z0=zc(yt + 70), z1=zc(yt)))
# arrière de l'aile (texture 464 x 614, 32 px/m) : détection + colonne gauche et porte
import json as _js, os as _os
_f = 'C:/dev/game/assets/bourgonne/textures/blanc_antenne/nord_aile.ouv.json'
za = lambda y: H2 * (1 - y / 614)
FN = [dict(u0=pc(75), u1=pc(103), z0=za(y1), z1=za(y0)) for (y0, y1) in ((57, 98), (153, 197), (249, 293), (344, 388), (442, 480))]
FN.append(dict(u0=pc(397), u1=pc(441), z0=0.06, z1=za(540), etat='volets', c_volet=(0.3, 0.3, 0.3)))
FMW = [dict(u0=u, u1=u + 0.9, z0=z, z1=z + 1.3) for u in (2.0, 5.5) for z in (4.8, 7.8, 10.8, 13.8, 16.8)]
CAD = dict(cadre=(0.82, 0.82, 0.8), appui=True, profondeur=0.18)
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA, **CAD), cote=dict(auto=False, ajouter=FC, **CAD),
                  ouest=dict(auto=False, ajouter=FO, **CAD), nord_aile=dict(auto=True, ajouter=FN, **CAD),
                  nord_b=dict(auto=True, **CAD), m_e=dict(auto=False, ajouter=FMW, **CAD), m_w=dict(auto=False, ajouter=FMW, **CAD))

# budget < 25 000 triangles : menuiseries complètes sur l'avant et le flanc est ; ailleurs fenêtres « légères » AUX VRAIES
# POSITIONS : baie creusée de 0,2 m (photo de la fenêtre et de son volet au fond), appui ; vitre sombre sur les murs sans photo
if _os.path.exists(_f):
    FN += [dict(u0=o['u0'] * LA, u1=o['u1'] * LA, z0=o['v0'] * H2, z1=o['v1'] * H2) for o in _js.load(open(_f))]
_fb = 'C:/dev/game/assets/bourgonne/textures/blanc_antenne/nord_b.ouv.json'
FNB = [dict(u0=o['u0'] * XA, u1=o['u1'] * XA, z0=o['v0'] * H, z1=o['v1'] * H) for o in _js.load(open(_fb))] if _os.path.exists(_fb) else []
LEGERES = dict(ouest=FO, nord_aile=FN, nord_b=FNB, m_e=FMW, m_w=FMW)
for _p in LEGERES: OUVERTURES.pop(_p, None)
for _p, _L in LEGERES.items(): RELIEFS.setdefault(_p, []).extend([(o['u0'], o['z0'], o['u1'], o['z1'], -0.2) for o in _L])
_EXTRA0 = EXTRA
def EXTRA(k):
    _EXTRA0(k); np = k['np']; ba = k['boite_axe']; face = k['face']
    for pl, L_ in LEGERES.items():
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        for w in L_:
            ba(o + d * (w['u0'] - 0.05) + n * 0.05, o + d * (w['u1'] + 0.05) + n * 0.05, w['z0'] - 0.06, w['z0'], 0.12, 'beton')
            if pl.startswith('m_'):
                A = o + d * w['u0'] - n * 0.19; B = o + d * w['u1'] - n * 0.19
                face([(*A, w['z0']), (*B, w['z0']), (*B, w['z1']), (*A, w['z1'])], 'verre', None, np.array([n[0], n[1], 0]))

# ---- passe d'affinage (2026-11-27)
RELIEFS['avant'] += [(a, b, c, d, -P - 0.12) for (a, b, c, d) in PF]
# aile arrière revue d'après la vue arrière : presque aussi haute que le corps avant (rapport 0,9 sur la vue), pilastre en
# saillie à l'angle est (du 1er étage au toit), groupes de climatisation et édicule sur le toit
OBJETS += [('boite', W - 1.6, DF + DA, 1.6, 0.45, 3.5, H2 - 3.5), ('boite', XA + 1.5, DF + 3.0, 1.6, 1.4, H2 - 0.6, 1.1, 'blanc'),
           ('boite', XA + 5.0, DF + 2.5, 2.4, 1.6, H2 - 0.6, 1.2, 'blanc'), ('boite', XA + 9.5, DF + 2.0, 3.0, 3.0, H2 - 0.6, 2.4),
           ('boite', W - 6.0, 3.0, 2.2, 1.6, ZT, 1.2, 'blanc')]
_EXTRA1 = EXTRA
def EXTRA(k):
    _EXTRA1(k); np = k['np']; ba = k['boite_axe']
    for (u0, z0, u1, z1) in PF:                         # dormants blancs des portes-fenêtres (au fond des loggias)
        y = P + 0.06
        ba((u0, y), (u1, y), z1 - 0.06, z1, 0.08, 'blanc'); ba((u0, y), (u1, y), z0, z0 + 0.05, 0.08, 'blanc')
        for u in (u0 + 0.03, (u0 + u1) / 2, u1 - 0.03): ba((u - 0.03, y), (u + 0.03, y), z0, z1, 0.08, 'blanc')

# fond blanc (ciel) au-dessus du pan coupé, sur la vue de face : comblé par le bandeau d'attique voisin
RETOUCHES = [(181, 108, 232, 143, -51, 0)]
