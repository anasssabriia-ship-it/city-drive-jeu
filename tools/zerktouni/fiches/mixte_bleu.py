"""Immeuble mixte bleu et beige (planche assets/bourgonne/planches/mixte_bleu.png) : R+3 + édicule, plan coté de la planche
12,6 x 14,2 m. Partie gauche beige en retrait (fenêtres à grilles galbées, petits balcons à garde-corps courbes, corniches
fines) ; partie droite bleue en ENCORBELLEMENT sur le rez-de-chaussée, angle gauche ARRONDI (arc de 14 segments), angle
droit arrondi, bandeaux arrondis filants qui tournent les angles et continuent sur le flanc droit ; loggias à grilles en
moucharabieh (photo sur un plan en retrait) ; rez-de-chaussée en travertin à rideaux métalliques et porte en fer forgé.
Mesures : élévation frontale (centre, 36 px/m) ; flanc droit : vue trois-quarts droite ; flanc gauche : vue trois-quarts
gauche ; arrière : vue côté / arrière (mur mitoyen à petites fenêtres)."""
import math
S = 36.0; X = lambda px: (px - 487) / S; Zf = lambda py: (681 - py) / S
W = X(939); D = 14.2; XB = X(657); E = 1.0; R = 1.0; R2 = 0.8
HB = Zf(110); HBL = Zf(137); ZB = Zf(557)
HEROS = 'g'
TEXTURES = dict(socle=dict(rect=(487, 557, 939, 681), l=W, h=ZB),
                beige=dict(rect=(487, 110, 657, 557), l=XB, h=HB - ZB),
                bleu=dict(rect=(657, 137, 939, 557), l=W - XB, h=HBL - ZB),
                droite=dict(quad=((1300, 177), (1422, 252), (1422, 668), (1300, 676)), l=D, h=HBL),
                gauche=dict(quad=((40, 128), (113, 97), (113, 680), (40, 683)), l=D, h=HB),
                arriere=dict(quad=((92, 806), (329, 826), (329, 1025), (92, 1039)), l=W, h=HB),
                mur=dict(rect=(120, 900, 170, 950), l=2.5, h=2.5))
PLANS = dict(socle=dict(o=(0, E), d=(1, 0), l=W, z0=0, z1=ZB),
             beige=dict(o=(0, E), d=(1, 0), l=XB, z0=ZB, z1=HB),
             bleu=dict(o=(XB, 0), d=(1, 0), l=W - XB, z0=ZB, z1=HBL),
             droite=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=HBL),
             gauche=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=HB),
             arriere=dict(o=(W, D), d=(-1, 0), l=W, z0=0, z1=HB))
A1 = [(XB + R - R * math.cos(math.radians(90 * j / 14)), E - R * math.sin(math.radians(90 * j / 14))) for j in range(15)]       # angle gauche
A2 = [(W - R2 + R2 * math.sin(math.radians(90 * j / 12)), R2 - R2 * math.cos(math.radians(90 * j / 12))) for j in range(13)]   # angle droit
SB = A1 + A2 + [(W, D), (XB, D)]
MURS = [dict(sol=[(0, E), (W, E), (W, D), (0, D)], z0=0, z1=ZB, plans=['socle', 'droite', 'arriere', 'gauche']),
        dict(sol=[(0, E), (XB, E), (XB, D), (0, D)], z0=ZB, z1=HB, plans=['beige', None, 'arriere', 'gauche'], toit=dict(z=HB - 0.7)),
]
# volume bleu découpé en tranches : aux étages des loggias, l'angle arrondi est creusé (arc intérieur de rayon R - P, 14
# segments) pour que la grille en moucharabieh suive l'arrondi en retrait de P ; ailleurs, arc plein
P = 0.3; XG = X(768)
AI = [(XB + R - (R - P) * math.cos(math.radians(90 * j / 14)), E - (R - P) * math.sin(math.radians(90 * j / 14))) for j in range(15)]
SL = [(XB, E)] + AI + [(XG, P), (XG, 0)] + A2 + [(W, D), (XB, D)]
PL = [None] + ['bleu'] * (len(AI) + 1) + ['bleu'] * len(A2) + ['droite', 'arriere', None]
LOG = [(189, 268), (309, 387), (431, 509)]
ZS = sorted([ZB, HBL] + [Zf(a) for (a, b) in LOG] + [Zf(b) for (a, b) in LOG])
for (za, zb) in zip(ZS, ZS[1:]):
    loggia = any(abs(za - Zf(b)) < 1e-6 for (a, b) in LOG)
    MURS.append(dict(sol=SL if loggia else SB, z0=za, z1=zb, toit=dict(z=HBL - 0.6) if zb == HBL else None,
                     plans=PL if loggia else ['bleu'] * (len(A1) + len(A2) - 1) + ['droite', 'arriere', None]))
# loggias à moucharabieh en retrait ; rideaux et porte du rez-de-chaussée en creux
RELIEFS = dict(               socle=[(X(a), 0, X(b), Zf(583), -0.25) for (a, b) in ((517, 603), (707, 796), (821, 907))] + [(X(634), 0, X(678), Zf(575), -0.3)])
COULEURS = dict(blanc=(0.86, 0.85, 0.82), enduit=(0.74, 0.81, 0.88), tableau=(0.8, 0.82, 0.83), beton=(0.8, 0.83, 0.86), toit=(0.6, 0.58, 0.55))
# bandeaux arrondis du volume bleu (tournent les deux angles, continuent sur le flanc droit)
CH = A1 + A2 + [(W, D - 0.2)]
BANDES = ((Zf(555), Zf(515)), (Zf(430), Zf(395)), (Zf(302), Zf(268)), (HBL - 0.95, HBL))
DALLES = []
# corniches fines de la partie beige ; petits balcons à garde-corps
DALLES += [dict(chemin=[(-0.01, E), (XB, E)], z=Zf(y), ep=0.14, saillie=0.18, plan='beige') for y in (150, 274, 409, 541)]
DALLES += [dict(chemin=[(X(615), E), (XB, E)], z=Zf(y), ep=0.2, saillie=0.75, plan='beige', gc=dict(h=0.9)) for y in (250, 370, 505)]
GARDE_CORPS = [dict(chemin=[(XB + 0.4, 0.4), (W - 0.4, 0.4), (W - 0.4, 6.0)], z=HBL, h=0.8)]
OBJETS = [('boite', X(809), 6.0, X(918) - X(809), 7.0, HBL - 0.6, 2.6, 'blanc'), ('cheminee', 4.0, E + 0.4, HB - 0.7, 0.6, 1.4),
          ('boite', 0.6, 8.0, 2.5, 3.0, HB - 0.7, 2.2, 'blanc'), ('parabole', 2.0, 5.0, HB - 0.7, 200), ('clim', 'droite', 3.0, HBL + 0.2)]

def EXTRA(k):
    np = k['np']                                       # sous-face de l'encorbellement bleu (un seul polygone convexe)
    k['face']([(x, y, ZB) for (x, y) in A1 + A2 + [(W, E)]], 'beton', None, np.array([0, 0, -1.0]))
    face = k['face']; up = np.array([0, 0, 1.0])
    # bandeaux arrondis : tranche avec la PHOTO (projection de face sur 'bleu', bornée ; flanc droit : photo 'droite')
    Q = k['decaler'](CH, 0.26, ferme=False); L = W - XB; Hb = HBL - ZB
    uvb = lambda x, z: (min(0.995, max(0.005, (x - XB) / L)), (z - ZB) / Hb)
    for (zb, zt) in BANDES:
        for i in range(len(CH) - 1):
            a, b, c, d = CH[i], CH[i + 1], Q[i + 1], Q[i]
            face([(*a, zt), (*b, zt), (*c, zt), (*d, zt)], 'beton', None, up)
            face([(*a, zb), (*b, zb), (*c, zb), (*d, zb)], 'beton', None, -up)
            e = np.array(c) - np.array(d); n = np.array([e[1], -e[0], 0.0]); pts = [(*d, zb), (*c, zb), (*c, zt), (*d, zt)]
            if abs(n[0]) > 0.9 * np.linalg.norm(n) and d[0] > W - 0.1: k['face_plan'](pts, 'droite', n)
            else: face(pts, 'bleu', [uvb(p[0], p[2]) for p in pts], n)
        for (a, d, sg) in ((CH[0], Q[0], -1), (CH[-1], Q[-1], 1)):
            face([(*a, zb), (*d, zb), (*d, zt), (*a, zt)], 'beton', None, np.array([0, sg, 0.0]) if sg > 0 else np.array([-1.0, 0, 0]))
    # dessus / dessous des creux des loggias (entre l'arc plein et l'arc intérieur)
    for (a_, b_) in LOG:
        for (z, nz) in ((Zf(b_), up), (Zf(a_), -up)):
            for i in range(len(A1) - 1):
                face([(*A1[i], z), (*A1[i + 1], z), (*AI[i + 1], z), (*AI[i], z)], 'beton', None, nz)
            face([(A1[-1][0], 0, z), (XG, 0, z), (XG, P, z), (A1[-1][0], P, z)], 'beton', None, nz)

# ---- vraies fenêtres (relevées sur l'élévation, px de la planche)
def fb(x0, y0, x1, y1): return dict(u0=X(x0) - XB, u1=X(x1) - XB, z0=Zf(y1), z1=Zf(y0))
def fg(x0, y0, x1, y1): return dict(u0=X(x0), u1=X(x1), z0=Zf(y1), z1=Zf(y0))
FBL = [fb(a, y0, b, y1) for (a, b) in ((809, 835), (887, 914)) for (y0, y1) in ((213, 278), (331, 389), (449, 508))]
FBE = [fg(542, y0, 596, y1) for (y0, y1) in ((172, 239), (298, 363), (431, 498))]
FPF = [fg(631, y0, 649, y1) for (y0, y1) in ((194, 250), (313, 370), (441, 505))]
def _px(TW, TH, L, h):
    return lambda x0, y0, x1, y1: dict(u0=x0 / TW * L, u1=x1 / TW * L, z0=(1 - y1 / TH) * h, z1=(1 - y0 / TH) * h)
fd = _px(454, 483, D, HBL); fr = _px(401, 507, W, HB)
FD = [fd(a, y0, b, y1) for (a, b) in ((128, 196), (300, 356)) for (y0, y1) in ((58, 112), (165, 222), (278, 332))]
FR = [fr(212, y0, 254, y1) for (y0, y1) in ((60, 110), (177, 226), (295, 345), (418, 467))] +      [fr(270, y0, 285, y1) for (y0, y1) in ((72, 100), (183, 212), (302, 330), (422, 450))]
OUVERTURES = dict(bleu=dict(auto=False, ajouter=FBL, profondeur=0.22, cadre=(0.9, 0.9, 0.9)),
                  beige=dict(auto=False, ajouter=FBE + FPF, profondeur=0.25, cadre=(0.55, 0.5, 0.42), barreaux=True),
                  droite=dict(auto=False, ajouter=FD, profondeur=0.22, cadre=(0.9, 0.9, 0.9)),
                  arriere=dict(auto=False, ajouter=FR, profondeur=0.2, cadre=(0.5, 0.5, 0.48), barreaux=True, appui=False))

