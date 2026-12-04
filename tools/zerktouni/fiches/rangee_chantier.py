"""Rangée de 4 immeubles mitoyens (photo détourée de face, assets/zerktouni/planches/rangee_chantier.png, 2048 x 1143) :
  1. R+5 moitié blanche / moitié beige, balcons à garde-corps (colonne de gauche débordant du pignon, travée du milieu),
     climatiseurs, rez-de-chaussée à rideaux métalliques ;
  2. R+7 blanc à caissons gris décalés, angle gauche arrondi vitré (vrai arc), loggias grises à droite, auvents au RDC ;
  3. R+7 blanc cassé / béton à bandeaux, grandes baies à volets roulants, enseigne verte « emai », retrait étroit à droite ;
  4. CHANTIER R+7 : ossature béton nue (dalles, poteaux) VIDE (on voit à travers), cloisons et remplissages de briques
     partiels, mât de monte-charge en treillis + cabine, tour d'échafaudage, plate-forme à garde-corps, étais, palettes,
     palissade de tôle à graffitis, panneau du promoteur.
Une seule échelle pour toute la photo : 35 px/m (étages de 2,9 à 3,3 m comme sur la photo) ; chaque immeuble a son propre
niveau de sol sur la photo (la rue descend légèrement vers la droite). x = 0 au bout des balcons de gauche (px 36).
Pas de vue de côté / arrière : pignons aveugles (enduit pris sur la photo), arrières sobres à fenêtres légères."""
import math, os
S = 35.0
X = lambda px: (px - 36) / S
G1, G2, G3, G4 = 1082, 1092, 1100, 1112                       # sol de chaque immeuble sur la photo (px)
Z1 = lambda py: (G1 - py) / S
Z2 = lambda py: (G2 - py) / S
Z3 = lambda py: (G3 - py) / S
Z4 = lambda py: (G4 - py) / S
D1, D2, D3, D4 = 12.0, 14.0, 14.0, 14.0                        # profondeurs
W = X(2020)                                                    # 56,7 m
U1 = lambda px: (px - 36) / S; U2 = lambda px: (px - 430) / S; U3 = lambda px: (px - 990) / S; U4 = lambda px: (px - 1468) / S
x2, x3, x4 = X(430), X(990), X(1468)
H1 = Z1(378); H1g = Z1(393); H2c = Z2(272); H2 = Z2(145); H2d = Z2(158); H3s = Z3(128); H3 = Z3(103); H3r = Z3(122)
HEROS = 'd'

# coin haut de la travée de gauche de l'immeuble 1 (ciel entre 378 et 393) : on recopie l'acrotère voisin
RETOUCHES = [(100, 376, 138, 395, -38, 0), (100, 376, 138, 395, -76, 0)]
TEXTURES = dict(
    b1=dict(rect=(36, 378, 430, G1), l=X(430), h=H1, px_m=36),
    b2=dict(rect=(430, 133, 990, G2), l=(990 - 430) / S, h=Z2(133), px_m=36),
    b3=dict(rect=(990, 103, 1468, G3), l=(1468 - 990) / S, h=H3, px_m=36),
    b4=dict(rect=(1468, 68, 2020, G4), l=(2020 - 1468) / S, h=Z4(68), px_m=36),
    pf=dict(rect=(1430, 450, 2020, 550), l=(2020 - 1430) / S, h=100 / S, px_m=40),       # plate-forme (garde-corps, pancarte)
    panneau=dict(rect=(1420, 890, 1525, G4), l=105 / S, h=Z4(890), px_m=40),            # panneau du promoteur
    mur1=dict(rect=(110, 598, 190, 640), l=80 / S, h=42 / S, px_m=36),                   # enduit blanc (immeuble 1)
    mur2=dict(rect=(575, 358, 690, 386), l=115 / S, h=28 / S, px_m=36),                  # enduit blanc (immeuble 2)
    mur3=dict(rect=(1100, 830, 1240, 855), l=140 / S, h=25 / S, px_m=36),                # enduit tyrolien gris (immeuble 3)
    mur=dict(rect=(575, 358, 690, 386), l=115 / S, h=28 / S, px_m=36),
    beton4=dict(rect=(1545, 106, 1610, 138), l=65 / S, h=32 / S, px_m=40),               # béton brut du chantier
    toit=dict(rect=(1100, 830, 1240, 855), l=4.0, h=0.7, px_m=24))
ECHELLES = dict(beton4=1.85, brique=1.2, brique_s=1.2, toit=4.0, mur=4.0, tole=3.0)

def _tuile(nom, o, d, l, h): return dict(tex=nom, o=o, d=d, l=l, z0=0, z1=h)
T1, T2, T3 = (80 / S, 42 / S), (115 / S, 28 / S), (140 / S, 25 / S)
PLANS = dict(
    b1=dict(o=(0, 0), d=(1, 0), l=X(430), z0=0, z1=H1),
    b2=dict(o=(x2, 0), d=(1, 0), l=(990 - 430) / S, z0=0, z1=Z2(133)),
    b3=dict(o=(x3, 0), d=(1, 0), l=(1468 - 990) / S, z0=0, z1=H3),
    b3r=dict(tex='b3', o=(x3, 1.0), d=(1, 0), l=(1468 - 990) / S, z0=0, z1=H3),
    b4=dict(o=(x4, 0), d=(1, 0), l=(2020 - 1468) / S, z0=0, z1=Z4(68)),
    pf=dict(o=(X(1430), -2.2), d=(1, 0), l=(2020 - 1430) / S, z0=Z4(550), z1=Z4(450)),
    panneau=dict(o=(X(1420), -1.6), d=(1, 0), l=105 / S, z0=0, z1=Z4(890)),
    # pignons et arrières : enduits de la photo en tuiles (u, z en m)
    pg1=_tuile('mur1', (X(62), D1), (0, -1), *T1), b1ar=_tuile('mur1', (X(430), D1), (-1, 0), *T1),
    pg2=_tuile('mur2', (x2, D2), (0, -1), *T2), pg2b=_tuile('mur2', (X(478), D2), (0, -1), *T2),
    b2ar=_tuile('mur2', (x3, D2), (-1, 0), *T2),
    pg3=_tuile('mur3', (x3, D3), (0, -1), *T3), pg3b=_tuile('mur3', (X(1003), D3), (0, -1), *T3),
    pg3d=_tuile('mur3', (x4, 1.0), (0, 1), *T3), b3ar=_tuile('mur3', (x4, D3), (-1, 0), *T3))

# ---------------------------------------------------------------- volumes
R2 = 1.45                                                       # rayon de l'angle arrondi vitré (immeuble 2)
ARC = [(x2 + R2 - R2 * math.cos(math.radians(a)), R2 - R2 * math.sin(math.radians(a))) for a in [90 * i / 14 for i in range(15)]]
# ARC va de (x2, R2) [a = 0 : cos 1 -> x2] ... à (x2 + R2, 0)
MURS = [
    dict(sol=[(X(62), 0), (X(430), 0), (X(430), D1), (X(62), D1)], z0=0, z1=H1, plans=['b1', None, 'b1ar', 'pg1'], toit=dict(z=H1 - 0.9)),
    dict(sol=[(x2, D2)] + ARC + [(X(478), 0), (X(478), D2)], z0=0, z1=H2c,
         plans=['pg2'] + ['b2'] * 14 + ['b2', None, 'b2ar'], toit=dict(z=H2c - 0.9)),
    dict(sol=[(X(478), 0), (X(800), 0), (X(800), D2), (X(478), D2)], z0=0, z1=H2, plans=['b2', None, 'b2ar', 'pg2b'], toit=dict(z=H2 - 0.9)),
    dict(sol=[(X(800), 0), (x3, 0), (x3, D2), (X(800), D2)], z0=0, z1=H2d, plans=['b2', None, 'b2ar', None], toit=dict(z=H2d - 0.9)),
    dict(sol=[(x3, 0), (X(1003), 0), (X(1003), D3), (x3, D3)], z0=0, z1=H3s, plans=['b3', None, 'b3ar', 'pg3'], toit=dict(z=H3s - 0.9)),
    dict(sol=[(X(1003), 0), (X(1425), 0), (X(1425), D3), (X(1003), D3)], z0=0, z1=H3, plans=['b3', None, 'b3ar', 'pg3b'], toit=dict(z=H3 - 0.9)),
    dict(sol=[(X(1425), 1.0), (x4, 1.0), (x4, D3), (X(1425), D3)], z0=0, z1=H3r, plans=['b3r', 'pg3d', 'b3ar', None], toit=dict(z=H3r - 0.9)),
]

# ---------------------------------------------------------------- reliefs des façades
R = []
R.append((U1(62), Z1(932), U1(100), H1, -0.9))                 # colonne de balcons de gauche (en creux)
R.append((U1(200), Z1(932), U1(290), Z1(425), -0.9))           # travée des balcons du milieu
for (a, b, y) in ((83, 157, 992), (183, 278, 992), (294, 341, 988), (359, 423, 992)):
    R.append((U1(a), 0, U1(b), Z1(y), -0.25))                  # vitrine, rideaux, porte d'immeuble
R.append((U1(75), Z1(988), U1(262), Z1(955), -0.12))            # grilles de ventilation de la mezzanine
R.append((U1(62), Z1(995), U1(430), Z1(983), 0.12))            # corniche du rez-de-chaussée
RB2 = []
for (yt, yb) in ((180, 285), (400, 505), (625, 712), (830, 935)):
    RB2.append((U2(497), Z2(yb), U2(697), Z2(yt), 0.22))       # caissons blancs en relief (étages « A »)
for (yt, yb) in ((290, 393), (510, 615), (715, 825)):
    RB2.append((U2(570), Z2(yb), U2(697), Z2(yt), 0.22))       # caissons décalés (étages « B »)
for (yt, yb) in ((165, 245), (285, 357), (395, 465), (505, 575), (610, 690), (720, 800), (830, 905)):
    RB2.append((U2(803), Z2(yb), U2(945), Z2(yt), -1.3))       # loggias grises (allèges pleines au nu de la façade)
for (a, b, y) in ((440, 500, 1000), (530, 610, 1000), (620, 700, 1000), (712, 880, 1010), (880, 990, 1028)):
    RB2.append((U2(a), 0, U2(b), Z2(y), -0.35))                # boutiques
RB2.append((U2(480), Z2(975), U2(700), Z2(945), -0.2))          # bandeau vitré de la mezzanine
RB2.append((U2(430), Z2(1001), U2(525), Z2(974), 0.15))         # enseigne bleue
RB3 = [(U3(1003), 0, U3(1425), Z3(990), -0.45),                 # devanture sombre
       (U3(1262), Z3(985), U3(1420), Z3(935), 0.2),             # enseigne verte « emai »
       (U3(1040), Z3(942), U3(1100), Z3(912), 0.12),            # petite enseigne verte
       (U3(1003), Z3(1000), U3(1425), Z3(985), 0.1)]            # bandeau au-dessus des boutiques
RELIEFS = dict(b1=R, b2=RB2, b3=RB3, b3r=[(U3(1425), 0, U3(1468), Z3(990), -0.3)])

DALLES = []
for (yt, yb) in ((497, 522), (600, 620), (700, 716), (800, 822), (903, 930)):
    for (a, b) in ((36, 100), (200, 290)):                     # balcons de l'immeuble 1
        DALLES.append(dict(chemin=[(X(a), 0.9), (X(b), 0.9)], z=Z1(yt), ep=(yb - yt) / S, saillie=1.35, plan='b1', gc=dict(h=0.55, style='tubes')))
for (a, b) in ((50, 100), (203, 290)):                          # dalles-auvents en haut des deux colonnes de balcons
    DALLES.append(dict(chemin=[(X(a), 0.9), (X(b), 0.9)], z=Z1(410), ep=0.42, saillie=1.35, plan='b1'))
AUVENTS = [dict(plan='b2', u0=U2(705), u1=U2(880), zh=Z2(980), zb=Z2(1008), saillie=1.6),
           dict(plan='b2', u0=U2(880), u1=U2(990), zh=Z2(972), zb=Z2(1028), saillie=2.0),
           dict(plan='b3', u0=U3(990), u1=U3(1100), zh=Z2(972), zb=Z2(1028), saillie=2.0)]

COULEURS = dict(metal=(0.2, 0.21, 0.22), tole=(0.55, 0.56, 0.57), verre=(0.12, 0.15, 0.18), volet=(0.78, 0.76, 0.72),
                cadre=(0.86, 0.85, 0.82), toit=(0.6, 0.58, 0.55), enduit=(0.82, 0.81, 0.79), beton=(0.72, 0.71, 0.69))
OBJETS = [
    ('boite', X(120), D1 - 4.0, 3.0, 3.2, H1 - 0.9, 2.6), ('boite', X(120) - 0.05, D1 - 4.05, 3.1, 3.3, H1 + 1.7, 0.1, 'beton'),
    ('cylindre', X(330), D1 - 2.0, 0.6, H1 - 0.9, 1.3, 'blanc'), ('cylindre', X(370), D1 - 2.0, 0.6, H1 - 0.9, 1.3, 'blanc'),
    ('parabole', X(250), 4.0, H1 - 0.9, 180), ('antenne', X(400), 6.0, H1 - 0.9, 3.0),
    ('boite', X(478), 0.05, 0.5, 0.6, H2, 0.35),                          # haut de la cheminée blanche (px 476-495)
    ('boite', X(600), D2 - 4.5, 3.2, 3.6, H2 - 0.9, 2.8), ('boite', X(600) - 0.05, D2 - 4.55, 3.3, 3.7, H2 + 1.9, 0.1, 'beton'),
    ('parabole', X(540), 5.0, H2 - 0.9, 180), ('parabole', X(720), 3.0, H2 - 0.9, 200), ('cylindre', X(880), D2 - 3.0, 0.65, H2d - 0.9, 1.4, 'blanc'),
    ('boite', X(1150), D3 - 5.0, 3.4, 3.8, H3 - 0.9, 2.8), ('boite', X(1150) - 0.05, D3 - 5.05, 3.5, 3.9, H3 + 1.9, 0.1, 'beton'),
    ('cylindre', X(1350), D3 - 2.5, 0.7, H3 - 0.9, 1.5, 'blanc'), ('parabole', X(1300), 4.0, H3 - 0.9, 170), ('antenne', X(1050), 5.0, H3s - 0.9, 3.2)]

# ---------------------------------------------------------------- texture de briques creuses (générée une fois, couleur relevée sur la photo)
def _briques():
    f = 'C:/dev/game/assets/zerktouni/textures/rangee_chantier/brique.jpg'
    if os.path.exists(f): return
    try:
        from PIL import Image, ImageDraw
        import random
    except ImportError: return
    os.makedirs(os.path.dirname(f), exist_ok=True); rnd = random.Random(4)
    N = 288; im = Image.new('RGB', (N, N), (150, 140, 128)); d = ImageDraw.Draw(im); bw, bh = N // 4, N // 6
    for r in range(6):
        off = (bw // 2) * (r % 2)
        for c in range(-1, 5):
            x0 = c * bw + off + 2; y0 = r * bh + 2; k = rnd.uniform(0.85, 1.1)
            col = tuple(int(v * k) for v in (172, 86, 58)); d.rectangle([x0, y0, x0 + bw - 5, y0 + bh - 5], fill=col)
            for j in range(3):                                            # alvéoles des briques creuses (vues de face)
                hx = x0 + 6 + j * (bw - 12) // 3; d.rectangle([hx, y0 + bh // 2 - 4, hx + (bw - 24) // 3, y0 + bh // 2 + 2], fill=tuple(int(v * 0.55) for v in col))
    im.save(f, quality=90)
    from PIL import ImageEnhance
    ImageEnhance.Brightness(im).enhance(0.5).save(f.replace('brique.jpg', 'brique_s.jpg'), quality=90)   # côté intérieur (ombre)
_briques()

# ---------------------------------------------------------------- éléments propres (chantier, climatiseurs, fenêtres légères)
CLIMS1 = [(307, 489, 333, 507), (299, 592, 325, 607), (386, 589, 412, 607), (299, 694, 325, 710), (378, 794, 399, 810),
          (299, 899, 325, 915), (223, 534, 249, 549), (223, 639, 246, 655), (223, 736, 249, 752), (83, 639, 99, 655)]
ETAGES4 = [(958, 985), (820, 838), (705, 718), (592, 606), (480, 494), (367, 380), (253, 266)]   # dalles du chantier (haut, bas) px
COLS4 = [(1468, 1484), (1625, 1641), (1795, 1808), (1932, 1948)]                             # poteaux de façade (px)


def EXTRA(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']; ba = k['boite_axe']; COUL = k['COUL']
    COUL.setdefault('brique', (0.62, 0.32, 0.22)); COUL.setdefault('palette', (0.55, 0.42, 0.28))
    up = np.array([0, 0, 1.0])

    def bloc(x0, x1, y0, y1, z0, z1, m, avant=None, faces='tbfaglr'):
        """boîte alignée ; avant = plan de la photo projetée sur la face avant (y = y0)."""
        if 'f' in faces:
            if avant: face_plan([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], avant, np.array([0, -1, 0.0]))
            else: face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], m, None, np.array([0, -1, 0.0]))
        if 'a' in faces: face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], m, None, np.array([0, 1, 0.0]))
        if 'l' in faces: face([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], m, None, np.array([-1, 0, 0.0]))
        if 'r' in faces: face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], m, None, np.array([1, 0, 0.0]))
        if 't' in faces: face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], m, None, up)
        if 'b' in faces: face([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], m, None, -up)

    def barre(p0, p1, w, m='metal'):
        """barre fine de section carrée w entre deux points 3D (4 faces)."""
        p0 = np.array(p0, float); p1 = np.array(p1, float); a = p1 - p0; L = np.linalg.norm(a)
        if L < 1e-4: return
        a /= L; r = np.array([0, 0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0, 0])
        u = np.cross(a, r); u /= np.linalg.norm(u); v = np.cross(a, u); h = w / 2
        if w < 0.05:                                                    # barres fines : section triangulaire (3 faces)
            C = [u * h * 1.2, (-u * 0.5 + v * 0.866) * h * 1.2, (-u * 0.5 - v * 0.866) * h * 1.2]
        else: C = [u * h + v * h, -u * h + v * h, -u * h - v * h, u * h - v * h]
        for i in range(len(C)):
            c0, c1 = C[i], C[(i + 1) % len(C)]; n = (c0 + c1) / 2
            face([tuple(p0 + c0), tuple(p0 + c1), tuple(p1 + c1), tuple(p1 + c0)], m, None, n)

    # --- climatiseurs de l'immeuble 1 (photo sur la face avant)
    for (a, c, b_, d) in CLIMS1:
        x0, x1, zb, zh = X(a), X(b_), Z1(d), Z1(c); yf = -_base('b1', (U1(a) + U1(b_)) / 2, (zb + zh) / 2) - 0.32
        face_plan([(x0, yf, zb), (x1, yf, zb), (x1, yf, zh), (x0, yf, zh)], 'b1', np.array([0, -1, 0.0]))
        bloc(x0, x1, yf, yf + 0.3, zb, zh, 'blanc', faces='tblr')

    # ================================================================ CHANTIER (immeuble 4)
    xa, xb = X(1468), X(1948)
    B = 'beton4'
    # poteaux de façade (photo devant), poteaux intérieurs et arrière
    for (a, b_) in COLS4:
        bloc(X(a), X(b_), 0, 0.42, 0, Z4(103), B, avant='b4', faces='falr')
    XC = [(X(a) + X(b_)) / 2 for (a, b_) in COLS4]
    for xc in XC:
        for yc in (D4 / 2, D4 - 0.25):
            bloc(xc - 0.18, xc + 0.18, yc - 0.18, yc + 0.18, 0, Z4(140), B, faces='falr')
    # dalles : plancher + poutres de rive (photo sur la rive avant)
    Zs = []
    for (yt, yb) in ETAGES4:
        zt, zb = Z4(yt), Z4(yb); Zs.append(zt)
        bloc(xa, xb, 0.42, D4, zt - 0.25, zt, B, faces='tbalr')                       # plancher
        bloc(xa, xb, 0, 0.42, zb, zt, B, avant='b4', faces='tbflr')                   # rive avant
        bloc(xa, xb, D4 - 0.35, D4, zt - 0.55, zt - 0.25, B, faces='ba')             # poutre arrière
    zr = Z4(140)
    bloc(xa, xb, 0.42, D4, zr, zr + 0.35, B, faces='tbalr')                           # toit-terrasse brut
    bloc(xa, X(1808), 0, 0.42, zr, Z4(103), B, avant='b4', faces='tbflr')            # acrotère / poutre de rive (gauche)
    bloc(X(1808), xb, 0, 0.42, zr, Z4(112), B, avant='b4', faces='tbflr')
    bloc(xa, xb, D4 - 0.3, D4, zr + 0.35, zr + 0.9, B)                                # rives du toit (arrière, côtés)
    bloc(xb - 0.3, xb, 0.42, D4 - 0.3, zr + 0.35, zr + 0.9, B)
    face([(xa, 0, 0.04), (xb, 0, 0.04), (xb, D4, 0.04), (xa, D4, 0.04)], B, None, up)   # dallage du rez-de-chaussée
    # attentes d'armatures au-dessus des poteaux
    for xc in XC:
        for yc in (0.2, D4 / 2, D4 - 0.25):
            for (dx, dy) in ((-0.1, -0.1), (0.1, 0.1)):
                barre((xc + dx, yc + dy, zr + 0.35), (xc + dx, yc + dy, zr + 1.4), 0.025)
    # remplissages de briques : mur arrière (étages bas avec baies), cloisons derrière les poteaux briquetés, flanc droit
    niveaux = [0.04] + Zs                                                             # sols des 8 niveaux
    plafonds = [Z4(yb) for (yt, yb) in ETAGES4] + [zr]

    def mur_brique(p0, p1, z0, z1, trous, ep=0.2, int_=(1, -1)):
        """mur de briques p0 -> p1 (au sol) de z0 à z1, percé de baies (s0, s1, za, zb) en m le long du mur."""
        p0 = np.array(p0, float); p1 = np.array(p1, float); L = np.linalg.norm(p1 - p0); e = (p1 - p0) / L
        nn = np.array([e[1], -e[0]]) * ep / 2
        cuts = sorted(set([0, L] + [t[0] for t in trous] + [t[1] for t in trous]))
        for i in range(len(cuts) - 1):
            s0, s1 = cuts[i], cuts[i + 1]; sm = (s0 + s1) / 2
            zz = [(z0, z1)]
            for (a, b_, za, zb) in trous:
                if a <= sm <= b_: zz = [(z0, za), (zb, z1)]
            for (c0, c1) in zz:
                if c1 - c0 < 0.02: continue
                A, Bp = p0 + e * s0, p0 + e * s1
                for sg in (1, -1):
                    q = nn * sg; n3 = np.array([q[0], q[1], 0])
                    face([(*(A + q), c0), (*(Bp + q), c0), (*(Bp + q), c1), (*(A + q), c1)], 'brique_s' if sg in int_ else 'brique', None, n3)
                face([(*(A - nn), c1), (*(Bp - nn), c1), (*(Bp + nn), c1), (*(A + nn), c1)], 'brique', None, up)
        for (a, b_, za, zb) in trous:                                             # tableaux des baies
            for s in (a, b_):
                P_ = p0 + e * s
                face([(*(P_ - nn), za), (*(P_ + nn), za), (*(P_ + nn), zb), (*(P_ - nn), zb)], 'brique', None, np.array([*(e if s == a else -e), 0]))

    baies = [(XC[i] + 0.25, XC[i + 1] - 0.25) for i in range(3)]
    for j in range(6):                                                               # mur arrière : 6 niveaux briquetés
        z0, z1 = niveaux[j], plafonds[j]
        zt = z1 if j < 5 else z0 + 1.1                                                # 6e niveau : à mi-hauteur (en cours)
        mur_brique((xa, D4 - 0.15), (xb, D4 - 0.15), z0, zt, [], int_=(1,))
    for j in range(1, 7):                                                            # cloisons derrière les poteaux briquetés
        z0, z1 = niveaux[j], plafonds[j]
        for xc in (XC[1], XC[2]):
            if (j, xc) in ((6, XC[1]),): continue
            Lc = 5.2 if j % 2 else 3.6
            mur_brique((xc, 0.42), (xc, 0.42 + Lc), z0, z1, [(Lc - 1.3, Lc - 0.3, z0, z0 + 2.1)] if Lc > 4 else [])
    for j in range(4):                                                               # flanc droit : 4 niveaux briquetés
        z0, z1 = niveaux[j], plafonds[j]
        mur_brique((xb - 0.15, 0.42), (xb - 0.15, D4 - 0.3), z0, z1, [(2.5, 3.7, z0 + 0.95, z0 + 2.2), (7.5, 8.7, z0 + 0.95, z0 + 2.2)])
    # étais (poteaux de coffrage) sous les dalles des étages hauts
    for j in range(3, 8):
        z0, z1 = niveaux[j], plafonds[j]
        for (a, b_) in baies:
            for (fx, fy) in ((0.3, 2.2), (0.7, 5.0)):
                x = a + (b_ - a) * fx; barre((x, fy, z0), (x, fy, z1), 0.06, 'metal')
    # palettes de briques / sacs de ciment posés sur les planchers (photo sur la face avant)
    PAL = [(1655, 330, 1692, Z4(367)), (1700, 345, 1735, Z4(367)), (1740, 350, 1768, Z4(367)), (1823, 343, 1925, Z4(380)),
           (1535, 668, 1575, Z4(705)), (1830, 660, 1882, Z4(705)), (1650, 925, 1780, Z4(958)), (1540, 910, 1610, Z4(958))]
    for (a, yt, b_, zs) in PAL:
        bloc(X(a), X(b_), 0.6, 1.6, zs, Z4(yt), 'palette', avant='b4', faces='ftlr')
    # échafaudage dans la travée droite du dernier étage et cadres en croix au 1er niveau
    def cadre_echaf(x0, x1, y, z0, z1):
        for x in (x0, x1): barre((x, y, z0), (x, y, z1), 0.05)
        n = max(1, int(round((z1 - z0) / 2.0)))
        for i in range(n + 1):
            z = z0 + (z1 - z0) * i / n; barre((x0, y, z), (x1, y, z), 0.045)
        for i in range(n):
            za, zb = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            barre((x0, y, za), (x1, y, zb), 0.04)
    for (a, b_) in ((1825, 1858), (1880, 1915)):
        cadre_echaf(X(a), X(b_), 0.9, Zs[-1], zr)
        cadre_echaf(X(a), X(b_), 2.0, Zs[-1], zr)
    for (a, b_) in ((1530, 1600), (1700, 1770), (1830, 1900)):
        cadre_echaf(X(a), X(b_), 0.8, Zs[0], Zs[1] - 0.4)
    # --- mât de monte-charge (pylône en treillis), de 0 à px 70
    def pylone(xc, yc, demi, z0, z1, pas=1.1):
        Cx = [(-demi, -demi), (demi, -demi), (demi, demi), (-demi, demi)]
        for (dx, dy) in Cx: barre((xc + dx, yc + dy, z0), (xc + dx, yc + dy, z1), 0.05)
        n = int((z1 - z0) / pas)
        for i in range(n + 1):
            z = z0 + i * pas
            for f in range(4):
                a, b_ = Cx[f], Cx[(f + 1) % 4]
                if i % 2 == 0 or i == n: barre((xc + a[0], yc + a[1], z), (xc + b_[0], yc + b_[1], z), 0.03)
                if i < n:
                    zb = z + pas
                    if i % 2: barre((xc + a[0], yc + a[1], z), (xc + b_[0], yc + b_[1], zb), 0.025)
                    else: barre((xc + b_[0], yc + b_[1], z), (xc + a[0], yc + a[1], zb), 0.025)
        return n
    xm, ym = X(1530), -0.85
    pylone(xm, ym, 0.27, 0, Z4(72), pas=1.25)
    for z in Zs[1::2]:                                                                # ancrages du mât aux dalles
        barre((xm - 0.27, ym + 0.27, z - 0.4), (xm - 0.6, 0.0, z - 0.4), 0.06)
        barre((xm + 0.27, ym + 0.27, z - 0.4), (xm + 0.6, 0.0, z - 0.4), 0.06)
    barre((xm - 1.0, ym, Z4(110)), (xm + 0.3, ym, Z4(110)), 0.06)                    # petite potence en tête
    barre((xm - 0.9, ym, Z4(110)), (xm - 0.9, ym, Z4(125)), 0.02)
    # cabine du monte-charge (photo devant)
    bloc(X(1518), X(1565), -2.1, -1.15, Z4(557), Z4(465), 'tole', avant='b4')
    # tour d'échafaudage de droite (px 1906-1930), jusqu'à la plate-forme
    pylone(X(1918), -0.75, 0.3, 0, Z4(500), pas=1.4)
    # --- plate-forme de travail le long de la façade (px 1435 -> 2020)
    p0, p1 = X(1435), X(2020); yf, yb = -2.2, -0.35; zd, zdb = Z4(490), Z4(510)
    bloc(p0, p1, yf, yb, zdb, zd, 'tole', avant='pf')
    k['garde_corps']([(p0 + 0.05, yb - 0.05), (p0 + 0.05, yf + 0.05), (p1 - 0.05, yf + 0.05), (p1 - 0.05, yb - 0.05)], zd, 0.98, 'tubes')
    zt_ = Z4(545); n = int((p1 - p0) / 1.0)                                          # treillis sous le plancher
    for y in (yf + 0.05, yb - 0.05):
        barre((p0, y, zt_), (p1, y, zt_), 0.06)
        for i in range(n):
            xa_, xb_ = p0 + (p1 - p0) * i / n, p0 + (p1 - p0) * (i + 1) / n
            barre((xa_, y, zt_), ((xa_ + xb_) / 2, y, zdb), 0.04); barre(((xa_ + xb_) / 2, y, zdb), (xb_, y, zt_), 0.04)
    for x in np.linspace(p0 + 0.5, p1 - 0.5, 6): barre((x, yf + 0.05, zt_), (x, 0.0, zdb - 0.6), 0.06)   # consoles
    face_plan([(X(1640), yf - 0.04, Z4(507)), (X(1715), yf - 0.04, Z4(507)), (X(1715), yf - 0.04, Z4(465)), (X(1640), yf - 0.04, Z4(465))], 'pf', np.array([0, -1, 0.0]))
    bloc(X(1640), X(1715), yf - 0.035, yf - 0.0, Z4(507), Z4(465), 'blanc', faces='tlra')                        # pancarte du promoteur
    bloc(X(1735), X(1792), yf + 0.3, yf + 1.2, zd, Z4(494), 'brique', avant='pf', faces='ftlr')                 # briques sur la plate-forme
    bloc(X(1808), X(1890), yf + 0.3, yf + 1.3, zd, Z4(466), 'brique', avant='pf', faces='ftlr')
    bloc(X(1690), X(1722), yb - 0.9, yb - 0.1, zd, Z4(428), 'blanc', avant='b4', faces='ftlr')                 # trémie / bac
    # --- palissade de tôle (photo devant, tôle grise derrière) et panneau du promoteur
    yp = -1.45; xp0, xp1 = X(1527), X(2020); zp = Z4(990)
    face_plan([(xp0, yp, 0), (xp1, yp, 0), (xp1, yp, zp), (xp0, yp, zp)], 'b4', np.array([0, -1, 0.0]))
    face([(xp0, yp + 0.02, 0), (xp1, yp + 0.02, 0), (xp1, yp + 0.02, zp), (xp0, yp + 0.02, zp)], 'tole', None, np.array([0, 1, 0.0]))
    for px in (1527, 1551, 1669, 1769, 1893, 2018):
        bloc(X(px) - 0.04, X(px) + 0.04, yp + 0.03, yp + 0.12, 0, zp, 'metal', faces='abtlr')
        barre((X(px), yp + 0.1, zp * 0.7), (X(px), yp + 1.0, 0), 0.05)                 # jambes de force
    face_plan([(X(1420), -1.6, 0), (X(1525), -1.6, 0), (X(1525), -1.6, Z4(890)), (X(1420), -1.6, Z4(890))], 'panneau', np.array([0, -1, 0.0]))
    bloc(X(1420), X(1525), -1.59, -1.5, 0, Z4(890), 'tole', faces='atlr')
    for px in (1440, 1505): bloc(X(px) - 0.05, X(px) + 0.05, -1.5, -1.4, 0, Z4(890) - 0.3, 'metal')

    # ================================================================ fenêtres légères (arrières)
    for (pl, w, b) in LEGERES:
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        P = lambda u, dp: o + d * u + n * dp
        zv = w['z1'] - w.get('volet', 0.0) * (w['z1'] - w['z0'])
        A, Bq = P(w['u0'], b - 0.2), P(w['u1'], b - 0.2); n3 = np.array([n[0], n[1], 0])
        if zv > w['z0'] + 0.02: face([(*A, w['z0']), (*Bq, w['z0']), (*Bq, zv), (*A, zv)], 'verre', None, n3)
        if zv < w['z1'] - 0.02: face([(*A, zv), (*Bq, zv), (*Bq, w['z1']), (*A, w['z1'])], 'volet', None, n3)
        um = (w['u0'] + w['u1']) / 2; M0, M1 = P(um - 0.03, b - 0.18), P(um + 0.03, b - 0.18)
        if zv > w['z0'] + 0.1: face([(*M0, w['z0']), (*M1, w['z0']), (*M1, zv), (*M0, zv)], 'cadre', None, n3)
        A0, A1, A2, A3 = P(w['u0'] - 0.05, b - 0.22), P(w['u1'] + 0.05, b - 0.22), P(w['u1'] + 0.05, b + 0.06), P(w['u0'] - 0.05, b + 0.06)
        face([(*A0, w['z0']), (*A1, w['z0']), (*A2, w['z0']), (*A3, w['z0'])], 'beton', None, np.array([0, 0, 1.0]))
        face([(*A3, w['z0'] - 0.06), (*A2, w['z0'] - 0.06), (*A2, w['z0']), (*A3, w['z0'])], 'beton', None, n3)


# fenêtres légères des arrières (aucune vue ne les montre) : alignées sur les étages de chaque immeuble
def _base(pl, u, z):
    p = 0.0
    for r_ in RELIEFS.get(pl, []):
        if r_[0] <= u <= r_[2] and r_[1] <= z <= r_[3]: p = r_[4]
    return p
LEGERES = []
def _legeres(pl, us, etages, w=1.25, h=1.35, ha=0.95, vol=(0.3, 0.6, 0.15, 0.45)):
    i = 0
    for z in etages:
        for u in us:
            o = dict(u0=u, u1=u + w, z0=z + ha, z1=z + ha + h, volet=vol[i % len(vol)]); i += 1
            LEGERES.append((pl, o, _base(pl, u, z + 1)))
    for (pl_, o, b) in LEGERES[-i:]: RELIEFS.setdefault(pl_, []).append((o['u0'], o['z0'], o['u1'], o['z1'], b - 0.22))
_legeres('b1ar', [0.9, 3.4, 5.9], [Z1(930) + 2.9 * k for k in range(5)])
_legeres('b1ar', [8.1], [Z1(930) + 2.9 * k + 1.45 for k in range(5)], w=0.6, h=0.8, ha=0.5)       # cage d'escalier
_legeres('b2ar', [0.9, 3.5, 6.1, 8.7, 11.6, 14.1], [Z2(935) + 3.1 * k for k in range(6)])
_legeres('b2ar', [6.1, 8.7, 14.1], [Z2(935) + 3.1 * 6])
_legeres('b2ar', [10.3], [Z2(935) + 3.1 * k + 1.5 for k in range(6)], w=0.6, h=0.8, ha=0.5)
_legeres('b3ar', [0.8, 3.4, 7.2, 10.4], [Z3(960) + 3.25 * k for k in range(7)], w=1.5)
_legeres('b3ar', [5.6], [Z3(960) + 3.25 * k + 1.6 for k in range(7)], w=0.6, h=0.8, ha=0.5)


# ---------------------------------------------------------------- (passes d'affinage) vraies fenêtres aux vraies positions
# relevées à la grille sur la photo : (x0, y0, x1, y1 en px ; volet = part du haut fermée par le volet roulant ; couleur du volet)
BR, BL = (0.42, 0.31, 0.24), (0.8, 0.78, 0.74)                  # volets bruns / blancs
F1 = [  # immeuble 1 (5 étages ; balcons : portes-fenêtres de la travée du milieu et de la colonne de gauche)
    (128, 448, 178, 484, .85, BL), (89, 460, 102, 495, 0, BL), (208, 452, 222, 490, 0, BL), (258, 457, 292, 494, 0, BL), (302, 450, 344, 488, .2, BL), (373, 448, 424, 487, .15, BL),
    (127, 550, 177, 588, 0, BL), (88, 560, 100, 597, 0, BL), (205, 555, 222, 593, 0, BL), (255, 555, 288, 593, 0, BL), (302, 552, 341, 590, .2, BL), (373, 551, 424, 588, .2, BL),
    (124, 653, 175, 690, 0, BL), (85, 660, 98, 700, 0, BL), (205, 653, 222, 692, 0, BL), (258, 657, 288, 692, 0, BL), (302, 655, 341, 690, 0, BL), (368, 653, 422, 690, .3, BR),
    (120, 755, 173, 793, .9, BL), (82, 758, 96, 800, 0, BL), (255, 758, 283, 797, 0, BL), (300, 756, 340, 792, .3, BL), (368, 755, 420, 793, .3, BL),
    (118, 860, 171, 898, .9, BL), (80, 862, 94, 905, 0, BL), (250, 860, 283, 897, 0, BL), (300, 860, 340, 897, .2, BL), (362, 858, 418, 897, .15, BL)]
F2 = [  # immeuble 2 : façade à caissons (colonnes 1-4) puis loggias grises (fond de loggia)
    (502, 200, 557, 251, .3, BL), (585, 199, 644, 249, .4, BR), (702, 201, 735, 247, 0, BL), (758, 199, 787, 245, 0, BL),
    (517, 309, 571, 361, 0, BL), (619, 306, 673, 357, .95, BR), (700, 304, 737, 353, .5, BL), (757, 303, 789, 347, 0, BL),
    (512, 417, 562, 467, .95, BR), (593, 415, 647, 465, .95, BR), (700, 410, 735, 463, 0, BL), (757, 408, 790, 461, 0, BL),
    (519, 524, 569, 571, .6, BR), (621, 525, 671, 571, .6, BR), (702, 525, 737, 569, .5, BL), (756, 525, 787, 569, .8, BR),
    (510, 632, 562, 680, 0, BL), (594, 632, 650, 680, 0, BL), (703, 623, 732, 677, 0, BL), (754, 621, 787, 669, 0, BL),
    (517, 740, 569, 790, .2, BR), (620, 740, 670, 788, 0, BL), (700, 738, 732, 786, 0, BL), (752, 736, 785, 786, 0, BL),
    (510, 848, 565, 896, .65, BR), (592, 848, 650, 896, .65, BR), (708, 850, 721, 894, 0, BL), (742, 846, 767, 873, 0, BL), (773, 846, 785, 873, 0, BL),
    (863, 217, 929, 245, 0, BL), (854, 323, 940, 357, 0, BL), (804, 404, 947, 461, 0, BL), (854, 536, 940, 573, 0, BL),
    (802, 622, 941, 681, 0, BL), (851, 744, 938, 788, .95, BR), (851, 850, 938, 894, 0, BL)]
F3 = [  # immeuble 3 : colonne de balcons, bandes de baies (milieu, droite), fenêtre étroite ; retrait (plan b3r)
    (1017, 176, 1087, 226, 0, BL), (1101, 172, 1237, 218, 1.0, BL), (1251, 162, 1370, 218, 0, BL), (1398, 162, 1420, 215, 0, BL),
    (1011, 290, 1087, 340, 0, BL), (1101, 289, 1237, 339, .5, BR), (1252, 281, 1365, 337, 0, BL), (1397, 277, 1421, 330, 0, BL),
    (1011, 421, 1087, 459, 0, BL), (1101, 409, 1239, 456, 0, BL), (1252, 399, 1369, 452, 0, BL), (1397, 396, 1421, 443, 0, BL),
    (1011, 521, 1089, 577, 0, BL), (1101, 524, 1239, 565, 0, BL), (1254, 515, 1370, 565, 0, BL), (1397, 512, 1421, 559, 0, BL),
    (1054, 646, 1086, 692, 0, BL), (1104, 636, 1237, 680, .5, BL), (1254, 627, 1370, 680, 0, BL), (1398, 624, 1423, 680, 0, BL),
    (1054, 752, 1086, 796, 0, BL), (1104, 755, 1239, 799, 0, BL), (1254, 746, 1370, 796, 0, BL), (1398, 743, 1423, 796, 0, BL),
    (1014, 864, 1086, 914, 0, BL), (1106, 870, 1239, 914, 0, BL), (1254, 864, 1370, 914, 0, BL), (1400, 864, 1420, 914, 0, BL)]
F3R = [(1429, 199, 1457, 237, 0, BL), (1426, 307, 1460, 349, 0, BL), (1432, 636, 1454, 683, 0, BL), (1431, 755, 1456, 817, 0, BL)]


def _ouv(lst, U, Z):
    out = []
    for (a, b, c, d, v, col) in lst:
        o = dict(u0=U(a), u1=U(c), z0=Z(d), z1=Z(b))
        if v > 0: o.update(etat='roulant', volet=v, c_volet=col)
        out.append(o)
    return out
OUVERTURES = dict(b1=dict(auto=False, ajouter=_ouv(F1, U1, Z1), profondeur=0.25),
                  b2=dict(auto=False, ajouter=_ouv(F2, U2, Z2), profondeur=0.25),
                  b3=dict(auto=False, ajouter=_ouv(F3, U3, Z3), profondeur=0.25, cadre=(0.72, 0.73, 0.74)),
                  b3r=dict(auto=False, ajouter=_ouv(F3R, U3, Z3), profondeur=0.25, cadre=(0.72, 0.73, 0.74)))

# balcons de la colonne de gauche de l'immeuble 3 (caissons pleins sous les fenêtres), relevés sur la photo
for (yt, yb) in ((226, 262), (343, 372), (459, 472), (585, 602), (692, 718), (800, 830)):
    DALLES.append(dict(chemin=[(X(1030), 0), (X(1095), 0)], z=Z3(yt), ep=(yb - yt) / S, saillie=0.7, plan='b3'))
# bandeaux filants sous les bandes de baies (immeuble 3)
for yb in (226, 345, 462, 573, 688, 806, 920):
    RELIEFS['b3'].append((U3(1095), Z3(yb + 8), U3(1425), Z3(yb), 0.12))
# bouts arrondis des encadrements des baies de droite (immeuble 3) : demi-cercles en élévation, (x bord gauche, y haut, y bas)
ARRONDIS3 = [(1250, 155, 222), (1250, 395, 457), (1250, 510, 570), (1250, 620, 684)]
_EX1 = EXTRA


def EXTRA(k):
    _EX1(k)
    np = k['np']; face = k['face']; face_plan = k['face_plan']
    for (xg, yh, yb) in ARRONDIS3:
        # encadrement en saillie (0,14 m) : rectangle jusqu'à px 1365 puis demi-cercle de rayon = demi-hauteur
        zh, zb = Z3(yh), Z3(yb); r = (zh - zb) / 2.0; zc = (zh + zb) / 2; xd = X(1362); rx = X(1381) - xd; p = -0.14
        pts = [(X(xg), zb), (xd, zb)] + [(xd + rx * math.sin(math.pi * i / 14), zc - r * math.cos(math.pi * i / 14)) for i in range(1, 14)] + [(xd, zh), (X(xg), zh)]
        # bande de 0,12 m (cadre) : on ne garde que le pourtour -> faces du bord + face avant en anneau
        ins = [(X(xg) + 0.12, zb + 0.12), (xd, zb + 0.12)] + [(xd + (rx - 0.1) * math.sin(math.pi * i / 14), zc - (r - 0.12) * math.cos(math.pi * i / 14)) for i in range(1, 14)] + [(xd, zh - 0.12), (X(xg) + 0.12, zh - 0.12)]
        n = len(pts)
        for i in range(n - 1):
            a, b = pts[i], pts[i + 1]; ai, bi = ins[i], ins[i + 1]
            face_plan([(a[0], p, a[1]), (b[0], p, b[1]), (bi[0], p, bi[1]), (ai[0], p, ai[1])], 'b3', np.array([0, -1, 0.0]))
            t = np.array([b[0] - a[0], 0, b[1] - a[1]]); nn = np.cross(t, np.array([0, 1.0, 0]))
            face_plan([(a[0], p, a[1]), (b[0], p, b[1]), (b[0], 0, b[1]), (a[0], 0, a[1])], 'b3', nn)
        face_plan([(pts[-1][0], p, pts[-1][1]), (ins[-1][0], p, ins[-1][1]), (ins[0][0], p, ins[0][1]), (pts[0][0], p, pts[0][1])], 'b3', np.array([0, -1, 0.0]))
        face_plan([(pts[-1][0], p, pts[-1][1]), (pts[0][0], p, pts[0][1]), (pts[0][0], 0, pts[0][1]), (pts[-1][0], 0, pts[-1][1])], 'b3', np.array([-1, 0, 0.0]))

# ---- budget (< ~27 000 triangles) : menuiseries complètes pour les baies vitrées ; fenêtres à volet roulant et baies
# étroites en menuiseries légères (baie creusée à tableaux enduits, photo du volet au fond, vitrage sous le volet, dormant,
# meneau, appui), aux mêmes positions
MOYENNES = []
for pl in ('b1', 'b2', 'b3', 'b3r'):
    cfg = OUVERTURES[pl]; garde = []
    for o in cfg['ajouter']:
        if o.get('volet', 0) > 0 or o['u1'] - o['u0'] < 0.62:
            b = _base(pl, (o['u0'] + o['u1']) / 2, (o['z0'] + o['z1']) / 2)
            RELIEFS[pl].append((o['u0'], o['z0'], o['u1'], o['z1'], b - 0.22, 'f')); MOYENNES.append((pl, o, b))
        else: garde.append(o)
    cfg['ajouter'] = garde
COULEURS['tableau'] = (0.78, 0.77, 0.74)
_EX2 = EXTRA


def EXTRA(k):
    _EX2(k)
    np = k['np']; face = k['face']
    import json as _js
    fj = k['TEX'] + '_fenetres_posees.json'; J = _js.load(open(fj)) if os.path.exists(fj) else {}
    for (pl, w, b) in MOYENNES:
        q = k['PLANS'][pl]; tx = q.get('tex', pl)
        J.setdefault(tx, []).append(dict(plan=pl, u0=w['u0'] / q['l'], u1=w['u1'] / q['l'], v0=(w['z0'] - q['z0']) / (q['z1'] - q['z0']),
                                         v1=(w['z1'] - q['z0']) / (q['z1'] - q['z0']), etat=w.get('etat', 'vitre'), volet=w.get('volet', 0)))
    _js.dump(J, open(fj, 'w'))
    for (pl, w, b) in MOYENNES:
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        P = lambda u, dp, z: (*(o + d * u + n * dp), z); n3 = np.array([n[0], n[1], 0]); up = np.array([0, 0, 1.0])
        u0, u1, z0, z1 = w['u0'], w['u1'], w['z0'], w['z1']; zv = z1 - w.get('volet', 0.0) * (z1 - z0)
        g = b - 0.12; e = 0.055
        if zv > z0 + 0.05: face([P(u0, g, z0), P(u1, g, z0), P(u1, g, zv), P(u0, g, zv)], 'verre', None, n3)
        f = b - 0.1
        for (a0, c0, a1, c1) in ((u0, z0, u0 + e, z1), (u1 - e, z0, u1, z1), (u0 + e, z0, u1 - e, z0 + e), (u0 + e, zv - e / 2, u1 - e, zv + e / 2)):
            if c1 <= z1 + 1e-3: face([P(a0, f, c0), P(a1, f, c0), P(a1, f, c1), P(a0, f, c1)], 'cadre', None, n3)
        if u1 - u0 > 0.7 and zv > z0 + 0.2:
            um = (u0 + u1) / 2; face([P(um - 0.03, f, z0), P(um + 0.03, f, z0), P(um + 0.03, f, zv), P(um - 0.03, f, zv)], 'cadre', None, n3)
        a0, a1, pa = u0 - 0.06, u1 + 0.06, b + 0.06                                                     # appui
        face([P(a0, b - 0.22, z0), P(a1, b - 0.22, z0), P(a1, pa, z0), P(a0, pa, z0)], 'beton', None, up)
        face([P(a0, pa, z0 - 0.06), P(a1, pa, z0 - 0.06), P(a1, pa, z0), P(a0, pa, z0)], 'beton', None, n3)

# angle arrondi vitré de l'immeuble 2 : balcons courbes (nez de dalle + garde-corps en vrais arcs) devant les vitrages,
# hauteurs relevées sur la photo (bas des garde-corps)
for yb in (503, 707, 806, 908):
    DALLES.append(dict(chemin=ARC, z=Z2(yb), ep=0.14, saillie=0.3, plan='b2'))
_EX3 = EXTRA


def EXTRA(k):
    _EX3(k)
    np = k['np']; face = k['face']
    G = k['decaler'](ARC, 0.25, ferme=False)                                 # garde-corps courbes (barres fines, légers)
    for yb in (503, 707, 806, 908):
        z = Z2(yb)
        for (zz, w) in ((z + 0.72, 0.045), (z + 0.36, 0.025)):
            for i in range(len(G) - 1):
                _barre3(face, np, (G[i][0], G[i][1], zz), (G[i + 1][0], G[i + 1][1], zz), w)
        for i in range(0, len(G), 3):
            _barre3(face, np, (G[i][0], G[i][1], z), (G[i][0], G[i][1], z + 0.72), 0.035)


def _barre3(face, np, p0, p1, w):
    p0 = np.array(p0, float); p1 = np.array(p1, float); a = p1 - p0; L = np.linalg.norm(a); a /= L
    r = np.array([0, 0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0, 0]); u = np.cross(a, r); u /= np.linalg.norm(u); v = np.cross(a, u)
    C = [u * w * 0.6, (-u * 0.5 + v * 0.866) * w * 0.6, (-u * 0.5 - v * 0.866) * w * 0.6]
    for i in range(3):
        c0, c1 = C[i], C[(i + 1) % 3]; face([tuple(p0 + c0), tuple(p0 + c1), tuple(p1 + c1), tuple(p1 + c0)], 'metal', None, (c0 + c1) / 2)
# rez-de-chaussée des arrières : petites baies hautes (réserves des boutiques) et porte de service
_legeres('b1ar', [1.5, 5.0], [0.0], w=1.4, h=0.7, ha=2.2, vol=(0.0,))
_legeres('b2ar', [2.0, 7.0, 12.5], [0.0], w=1.4, h=0.7, ha=2.4, vol=(0.0,))
_legeres('b3ar', [2.0, 9.0], [0.0], w=1.4, h=0.7, ha=2.4, vol=(0.0,))
for (pl, u) in (('b1ar', 8.1), ('b2ar', 10.2), ('b3ar', 5.5)):
    RELIEFS[pl].append((u, 0, u + 1.0, 2.2, -0.15))                    # porte de service (cage d'escalier)
