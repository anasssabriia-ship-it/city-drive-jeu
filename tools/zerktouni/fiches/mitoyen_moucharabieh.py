"""Deux immeubles mitoyens R+3 (planche assets/bourgonne/planches/mitoyen_moucharabieh.png) : à gauche un immeuble beige
décrépi (fenêtres à grilles galbées, volets roulants, corniches fines, parabole, climatiseurs) ; au milieu une travée de
balcons en creux (cage d'escalier) un peu plus haute ; à droite un immeuble blanc moderne EN SAILLIE à angle gauche
ARRONDI (arc de 12 segments), bandeaux arrondis filants, loggias fermées par des grilles en moucharabieh (photo sur un plan
en retrait) ; boutiques à rideaux, stores beige et rouge. Mesures : élévation (en haut à droite, 34 px/m ; la partie
blanche, vue en légère perspective, est redressée par quad) ; flanc gauche : vue trois-quarts gauche ; flanc droit : vue
trois-quarts droite ; arrière : vue arrière (en bas à droite)."""
import math
S = 34.0; X = lambda px: (px - 801) / S; Zf = lambda py: (534 - py) / S
XC = X(1071); XW = X(1150); W = X(1497); D = 12.0; SW = 0.5           # début travée centrale, début partie blanche, saillie du blanc
HG = Zf(39); HC = Zf(13); HW = Zf(42); ZB = Zf(418)
HEROS = 'g'
TEXTURES = dict(av=dict(rect=(801, 39, 1150, 534), l=XW, h=HG),
                blanc=dict(quad=((1150, 42), (1497, 100), (1497, 534), (1150, 534)), l=W - XW, h=HW),
                gauche=dict(quad=((22, 200), (181, 14), (172, 537), (14, 527)), l=D, h=HG),
                murb=dict(rect=(850, 700, 895, 745), l=2.5, h=2.5),
                arr_b=dict(rect=(818, 624, 1065, 1006), l=W - XW, h=HW),
                arr_g=dict(rect=(1065, 596, 1450, 1006), l=XW, h=HC),
                mur=dict(rect=(1300, 860, 1350, 900), l=2.5, h=2.5))
PLANS = dict(av=dict(o=(0, 0), d=(1, 0), l=XW, z0=0, z1=HG),
             blanc=dict(o=(XW, -SW), d=(1, 0), l=W - XW, z0=0, z1=HW),
             gauche=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=HG),
             droite=dict(tex='murb', o=(W, -SW), d=(0, 1), l=2.5, z0=0, z1=2.5),
             arr_b=dict(o=(W, D), d=(-1, 0), l=W - XW, z0=0, z1=HW),
             arr_g=dict(o=(XW, D), d=(-1, 0), l=XW, z0=0, z1=HC))
ARC = [(XW + SW - SW * math.cos(math.radians(90 * j / 12)), -SW * math.sin(math.radians(90 * j / 12))) for j in range(13)]
MURS = [dict(sol=[(0, 0), (XC, 0), (XC, D), (0, D)], z0=0, z1=HG, plans=['av', None, 'arr_g', 'gauche'], toit=dict(z=HG - 0.7)),
        dict(sol=[(XC, 0), (XW, 0), (XW, D), (XC, D)], z0=0, z1=HC, plans=['av', None, 'arr_g', None], toit=dict(z=HC - 0.4)),
        dict(sol=ARC + [(W, -SW), (W, D), (XW, D)], z0=0, z1=HW, plans=['blanc'] * len(ARC) + ['droite', 'arr_b', None], toit=dict(z=HW - 0.6))]
# travée centrale en creux (balcons) ; loggias à moucharabieh en retrait ; rideaux des boutiques
UB = lambda px: (px - 1150) / 347 * (W - XW)
RAV = [(XC + 0.05, Zf(410), XW, Zf(63), -1.0)]
RAV += [(X(a), 0, X(b), Zf(442), -0.2) for (a, b) in ((830, 945), (958, 1061))]
TZ = lambda y: (1 - y / 463) * HW                       # px (vertical) de la texture 'blanc' redressée -> m
RBL = [(SW, TZ(b), UB(1282), TZ(a), -0.3) for (a, b) in ((55, 118), (150, 220), (252, 323))]
RBL += [(UB(a), 0, UB(b), Zf(445), -0.2) for (a, b) in ((1190, 1285), (1353, 1490))]
RELIEFS = dict(av=RAV, blanc=RBL)
# bandeaux arrondis de la partie blanche (tournent l'angle) ; corniches fines beiges ; balcons de la travée centrale
DALLES = [dict(chemin=ARC + [(W, -SW)], z=TZ(a), ep=TZ(a) - TZ(b), saillie=0.22) for (a, b) in ((323, 350), (220, 252), (118, 150), (0, 55))]
DALLES += [dict(chemin=[(-0.01, 0), (XC, 0)], z=Zf(y), ep=0.13, saillie=0.16, plan='av') for y in (89, 144, 192, 305, 410)]
DALLES += [dict(chemin=[(XC, 1.0), (XW, 1.0)], z=Zf(y), ep=0.18, saillie=0.95, plan='av', gc=dict(h=1.0, style='barreaux'))
           for y in (168, 279, 394)]
AUVENTS = [dict(plan='av', u0=X(953), u1=XW - 0.05, zh=Zf(432), zb=Zf(460), saillie=1.1),
           dict(plan='blanc', u0=UB(1182), u1=UB(1356), zh=Zf(428), zb=Zf(458), saillie=1.0),
           dict(plan='blanc', u0=UB(1356), u1=UB(1497) - 0.1, zh=Zf(428), zb=Zf(466), saillie=1.2)]
COULEURS = dict(enduit=(0.86, 0.86, 0.84), tableau=(0.8, 0.79, 0.76), beton=(0.8, 0.8, 0.78), toit=(0.55, 0.53, 0.5))
OBJETS = [('boite', 13.0, 3.0, 2.0, 1.6, HW - 0.6, 1.1, 'beton'), ('boite', 16.5, 4.0, 3.5, 2.5, HW - 0.6, 0.9, 'beton'),
          ('cheminee', 17.0, 1.0, HW - 0.6, 0.4, 1.3), ('boite', 3.0, 6.0, 2.5, 2.0, HG - 0.7, 1.2, 'beton'),
          ('cylindre', 5.5, 8.0, 0.6, HG - 0.7, 1.1, 'blanc'), ('parabole', X(940), -0.25, Zf(380), 200)]

# ---- vraies fenêtres (px des textures redressées ; u = x / largeur * l, z = z0 + (1 - y / hauteur) * h)
def _px(TW, TH, L, h, z0=0.0):
    def f(x0, y0, x1, y1, v=0.0):
        o = dict(u0=x0 / TW * L, u1=x1 / TW * L, z0=z0 + (1 - y1 / TH) * h, z1=z0 + (1 - y0 / TH) * h)
        if v: o.update(etat='roulant', volet=v, c_volet=(0.55, 0.53, 0.5))
        return o
    return f
fa = _px(328, 465, XW, HG); fb = _px(326, 463, W - XW, HW); fg = _px(328, 490, XW, HC)
FAV = [fa(30, 53, 94, 94, 1.0), fa(155, 59, 214, 94), fa(27, 150, 78, 200, 0.9), fa(150, 150, 212, 201), fa(24, 257, 80, 310), fa(150, 260, 212, 310),
       fa(257, 64, 317, 98), fa(257, 163, 317, 209), fa(257, 268, 317, 316)]
FBL = [fb(a, y0, b, y1) for (a, b) in ((171, 209), (258, 295)) for (y0, y1) in ((62, 110), (164, 212), (264, 314))]
# flanc droit : enduit blanc net de la planche + vraies baies relevées sur la vue trois-quarts droite (trop floue pour une photo)
fdr = lambda x0, y0, x1, y1: dict(u0=x0 / 384 * (D + SW), u1=x1 / 384 * (D + SW), z0=(1 - y1 / 463) * HW, z1=(1 - y0 / 463) * HW)
FDR = [fdr(9, a, 64, b) for (a, b) in ((75, 110), (170, 205), (268, 305), (372, 410))] +       [fdr(179, a, 244, b) for (a, b) in ((65, 105), (162, 200), (262, 300), (372, 410))]
FTOUR = [fg(3, y0, 24, y1) for (y0, y1) in ((45, 70), (125, 155), (210, 240), (295, 330))]
OUVERTURES = dict(av=dict(auto=False, ajouter=FAV, profondeur=0.22, cadre=(0.82, 0.8, 0.76), barreaux=False),
                  blanc=dict(auto=False, ajouter=FBL, profondeur=0.22, cadre=(0.3, 0.3, 0.32)),
                  gauche=dict(), arr_b=dict(exclure=[(0, 0, 1.0, 20)]), arr_g=dict(ajouter=FTOUR))

