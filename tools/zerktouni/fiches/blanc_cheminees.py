"""Longue barre blanche de 3 niveaux, souches de cheminées sur l'acrotère, petits balcons à barreaux, un grand balcon
filant à garde-corps plein (avec un refend), volets verts (planche assets/zerktouni/planches/blanc_cheminees.png).
Mesures en px de la planche : élévation avant (en bas à gauche, 30 px/m), côté droit pris sur la vue trois-quarts,
côté gauche sur la « vue de côté » (en haut à droite) ; arrière (absent de la planche) : mur nu de la planche + fenêtres
modélisées alignées sur celles de la façade. Fenêtres : menuiseries modélisées (OUVERTURES), mesurées sur la planche."""
import math
S = 30.0; X = lambda px: (px - 58.5) / S; Zf = lambda py: (1057 - py) / S
W = X(871); D = 12.0; H = Zf(729); ZT = 10.45
# ombre bleutée sous le grand balcon, joue du balcon et ombre du refend peintes sur le mur : on recopie du mur nu
RETOUCHES = [(465, 939, 560, 956, -378, 0), (465, 939, 560, 956, -283, 0), (465, 939, 560, 956, -188, 0),
             (465, 939, 506, 956, -93, 0), (470, 905, 495, 939, -82, 0), (141, 846, 179, 905, 80, 0)]
TEXTURES = dict(avant=dict(rect=(58, 729, 871, 1057), l=W, h=H),
                cote=dict(quad=((950, 63), (1103, 252), (1103, 600), (950, 653)), l=D, h=H),
                cote_g=dict(quad=((1170, 225), (1349, 145), (1349, 577), (1170, 577)), l=D, h=H),
                mur=dict(rect=(470, 745, 512, 775), l=2.5, h=2.5))
PLANS = dict(avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=H),
             cote=dict(o=(W, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(tex='mur', o=(W, D), d=(-1, 0), l=2.5, z0=0, z1=2.5),
             cote_g=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H))
SOL = [(0, 0), (W, 0), (W, D), (0, D)]
MURS = [dict(sol=SOL, z0=0, z1=H, plans=['avant', 'cote', 'arriere', 'cote_g'], toit=dict(z=ZT))]

# fenêtres : vraies menuiseries (dans l'encadrement en pierre) ; portes et soupiraux en creux
COLS = dict(c1=(101, 138), c2=(184, 218), c3=(260, 294), c4=(340, 374), c5=(421, 463), c6=(518, 555),
            c7=(602, 644), c8=(691, 733), c9=(791, 840))
R = []; FA = []
def creux(x0, y0, x1, y1, p=-0.15): R.append((X(x0 + 3), Zf(y1), X(x1 - 3), Zf(y0), p))
def fen(x0, y0, x1, y1, **kw): d_ = dict(u0=X(x0 + 3), z0=Zf(y1), u1=X(x1 - 3), z1=Zf(y0)); d_.update(kw); FA.append(d_)
for c, (a, b) in COLS.items():
    if c == 'c9': fen(a, 778, b, 840, etat='volets', c_volet=(0.22, 0.62, 0.45))      # volets verts
    else: fen(a, 778, b, 840 if c in ('c1', 'c2', 'c3', 'c4', 'c6') else 819)           # 2e étage (portes-fenêtres à balconnet)
    fen(a, 867, b, 929 if c in ('c6', 'c9') else 907)                                     # 1er étage
    if c not in ('c3', 'c7'):
        fen(a, 959, b, 1001)                                                              # rez-de-chaussée surélevé
        creux(a, 1033, b, 1053, -0.08)                                                    # soupiraux
creux(246, 957, 307, 1060, -0.25); creux(588, 956, 658, 1060, -0.25)                       # portes d'entrée
# côtés (texture redressée, 32 px/m : u = px / 32, z = (349 - py) / 32)
def fq(x0, y0, x1, y1, **kw): d_ = dict(u0=x0 / 32, u1=x1 / 32, z0=(349 - y1) / 32, z1=(349 - y0) / 32); d_.update(kw); return d_
FC = [fq(153, 30, 190, 108), fq(201, 37, 228, 82), fq(238, 38, 256, 82), fq(280, 44, 297, 63),
      fq(153, 135, 192, 215), fq(203, 140, 230, 192), fq(238, 140, 256, 192), fq(280, 142, 298, 192),
      fq(153, 248, 195, 302), fq(204, 248, 236, 302), fq(240, 248, 258, 302), fq(279, 248, 304, 302)]
FG = [fq(x0, y0, x1, y1) for (y0, y1) in ((50, 97), (137, 181), (228, 271)) for (x0, x1) in ((90, 146), (213, 269))]
# arrière : 9 travées comme la façade, 3 niveaux + porte de service
FR = [dict(u0=W - X(b) + 0.05, u1=W - X(a) - 0.05, z0=z0, z1=z1) for (a, b) in COLS.values()
      for (z0, z1) in ((Zf(1001), Zf(959)), (Zf(907), Zf(867)), (Zf(819), Zf(778)))]
FR = [f for f in FR if not (abs((f['u0'] + f['u1']) / 2 - (W - X(623))) < 1 and f['z0'] < 3)]
OUVERTURES = dict(avant=dict(auto=False, ajouter=FA), cote=dict(auto=False, ajouter=FC), cote_g=dict(auto=False, ajouter=FG),
                  arriere=dict(auto=False, ajouter=FR))
R2 = [(W - X(658), 0, W - X(588), Zf(956), -0.25)]                                         # porte de service à l'arrière
HEROS = 'd'
RELIEFS = dict(avant=R, arriere=R2)

# petits balcons à barreaux (dalle + garde-corps à lisses), 2e étage et 1er étage
BALCONNETS = [(97, 142, 842, 816), (180, 222, 842, 816), (256, 298, 842, 816), (336, 379, 842, 816),
              (515, 560, 842, 816), (790, 841, 842, 816), (515, 560, 929, 904), (790, 841, 929, 904)]
DALLES = [dict(chemin=[(X(a), 0), (X(b), 0)], z=Zf(yb), ep=0.08, saillie=0.32, plan='avant') for (a, b, yb, yh) in BALCONNETS]
DALLES.append(dict(chemin=SOL, z=H, ep=Zf(729) - Zf(741), saillie=0.15, plan='avant', ferme=True))     # corniche
COULEURS = dict(fer=(0.13, 0.17, 0.17), toit=(0.33, 0.31, 0.3))     # toit gris uni (vue plongeante)

OBJETS = []
CHEM = [(X(82.7), X(103.8), 2), (X(304), X(335), 3), (X(488), X(517), 2), (X(577), X(605), 2), (X(832), X(859), 3)]
ZC = H + 1.15
def souche(x0, x1, y0, n):
    OBJETS.append(('boite', x0, y0, x1 - x0, 0.6, ZT, ZC - ZT))
    OBJETS.append(('boite', x0 - 0.06, y0 - 0.06, x1 - x0 + 0.12, 0.72, ZC, 0.08, 'beton'))
    for k in range(n):
        OBJETS.append(('cylindre', x0 + (x1 - x0) * (k + 0.5) / n, y0 + 0.3, 0.1, ZC + 0.08, 0.32, 'beton'))
for (a, b, n) in CHEM: souche(a, b, 0.12, n)
souche(5.0, 5.9, D - 0.9, 2); souche(19.0, 19.9, D - 0.9, 3)
OBJETS += [('parabole', 21.2, 3.4, ZT, 15), ('parabole', 22.6, 3.6, ZT, -20)]

def EXTRA(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']; PL = k['PLANS']; ba = k['boite_axe']
    def repere(pl):
        q = PL[pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d)
        return o, d, np.array([d[1], -d[0]])
    def balcon_plein(pl, u0, u1, zb, zp, s, ep=0.2, t=0.12):
        """Balcon à garde-corps plein : dalle (dessous zb, sol zb+ep), parapet jusqu'à zp, saillie s (photo projetée dehors)."""
        o, d, n = repere(pl); up = np.array([0, 0, 1.0]); n3 = np.array([n[0], n[1], 0]); d3 = np.array([d[0], d[1], 0])
        A, B = o + d * u0, o + d * u1; Ao, Bo = A + n * s, B + n * s
        Ai, Bi = A + d * t, B - d * t; Aoi, Boi = Ao + d * t - n * t, Bo - d * t - n * t
        zf = zb + ep
        P = lambda p, z: (p[0], p[1], z)
        face([P(A, zb), P(B, zb), P(Bo, zb), P(Ao, zb)], 'beton', None, -up)
        face([P(Ai, zf), P(Bi, zf), P(Boi, zf), P(Aoi, zf)], 'beton', None, up)
        face_plan([P(Ao, zb), P(Bo, zb), P(Bo, zp), P(Ao, zp)], pl, n3)
        face_plan([P(A, zb), P(Ao, zb), P(Ao, zp), P(A, zp)], pl, -d3)
        face_plan([P(B, zb), P(Bo, zb), P(Bo, zp), P(B, zp)], pl, d3)
        for (a, b, c, e) in ((A, Ao, Aoi, Ai), (Ao, Bo, Boi, Aoi), (Bo, B, Bi, Boi)):
            face([P(a, zp), P(b, zp), P(c, zp), P(e, zp)], 'beton', None, up)
        face([P(Aoi, zf), P(Boi, zf), P(Boi, zp), P(Aoi, zp)], 'mur', None, -n3)
        face([P(Ai, zf), P(Aoi, zf), P(Aoi, zp), P(Ai, zp)], 'mur', None, d3)
        face([P(Bi, zf), P(Boi, zf), P(Boi, zp), P(Bi, zp)], 'mur', None, -d3)
    # grand balcon filant du 1er étage + refend en biseau
    balcon_plein('avant', X(87), X(388), Zf(938), Zf(905), 1.3)
    x0, x1 = X(221), X(221) + 0.15; zf = Zf(938) + 0.2
    prof = [(0.0, zf), (-1.18, zf), (-1.18, Zf(875)), (-0.35, Zf(841)), (0.0, Zf(841))]
    for x, sg in ((x0, -1), (x1, 1)): face([(x, y, z) for (y, z) in prof], 'mur', None, np.array([sg, 0, 0.0]))
    for i in range(1, len(prof)):
        (ya, za), (yb, zb) = prof[i - 1], prof[i]; nn = np.array([0, -(zb - za), yb - ya])     # profil horaire : normale à gauche
        face([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)], 'mur', None, nn)
    # balcons du côté droit (vers l'arrière), garde-corps pleins
    for zb in (3.8, 6.9): balcon_plein('cote', 7.6, 11.6, zb, zb + 1.2, 1.2)
    # garde-corps à lisses des balconnets (4 lisses + poteaux d'angle), couleur fer
    for (a, b, yb, yh) in BALCONNETS:
        s = 0.3; z0 = Zf(yb); h = Zf(yh) - z0; ua, ub = X(a) + 0.03, X(b) - 0.03
        ch = [(ua, 0.0), (ua, -s), (ub, -s), (ub, 0.0)]
        for f in (0.12, 0.38, 0.64, 0.95):
            for i in range(3): ba(ch[i], ch[i + 1], z0 + h * f - 0.022, z0 + h * f + 0.022, 0.035, 'fer')
        for p in ch[1:3]: ba((p[0] - 0.02, p[1]), (p[0] + 0.02, p[1]), z0, z0 + h * 0.97, 0.04, 'fer')
