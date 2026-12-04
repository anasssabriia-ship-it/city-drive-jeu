"""Résidence Zerktouni (2026-12-03) : tour R+12 sur socle commercial, d'après l'élévation de l'utilisateur (planche retouchée
par tools/residence_zerktouni/planche.py : UN bandeau « Résidence Zerktouni | إقامة الزرقطوني » à la place des 5 enseignes)
et la photo réelle (flanc droit : la pub Coca-Cola remplacée par une fresque graffiti marocaine générée).
Façade : 8 travées de balcons blancs en saillie (parapets pleins), colonnes de panneaux brique, ailettes verticales sombres
dépassant du toit ; vraies fenêtres (verre PBR) derrière chaque balcon. Échelle 23,3 px/m (étages 70 px = 3 m), sol 1297 px.
Côtés / arrière : bandes de la façade (travées blanches + brique) en tuiles, socle de boutiques ; flanc droit : fresque."""
S = 23.3; G = 1297; X0P = 42
X = lambda px: (px - X0P) / S
Z = lambda py: (G - py) / S
U = lambda px: (px - X0P) / S
W = X(1078); D = 20.0
H = Z(240); HS = Z(1146); HF = Z(188)
HEROS = 'd'

BAIES_B = [(68, 141), (150, 211), (305, 402), (413, 504), (607, 692), (702, 787), (896, 981), (992, 1058)]     # travées de balcons
AILETTES = [(52, 66), (142, 150), (216, 230), (243, 255), (296, 304), (403, 412), (523, 529), (552, 558), (599, 607), (692, 700), (831, 860), (881, 896), (982, 992), (1061, 1071)]
PARAPETS = [(320, 343), (386, 413), (454, 481), (517, 552), (586, 620), (655, 688), (725, 760), (795, 830), (864, 898), (932, 966), (999, 1031), (1067, 1098)]
FENETRES = [(271, 320)] + [(PARAPETS[i][1], PARAPETS[i + 1][0]) for i in range(len(PARAPETS) - 1)] + [(1098, 1140)]

TEXTURES = dict(
    avant=dict(rect=(X0P, 188, 1078, G), l=W, h=HF, px_m=34),
    cote=dict(rect=(240, 240, 705, 1146), l=(705 - 240) / S, h=Z(240) - Z(1146), px_m=30),
    socle_cote=dict(rect=(1003, 1146, 1078, G), l=(1078 - 1003) / S, h=HS, px_m=34),          # (bandeau sans texte)
    fresque=dict(rect=(300, 400, 340, 440), l=1.0, h=1.0, px_m=24),          # (remplacées par les fresques générées après prep :
    fresque_g=dict(rect=(300, 400, 340, 440), l=1.0, h=1.0, px_m=24),        #  tools/residence_zerktouni/fresques.py)
    mur=dict(rect=(620, 300, 680, 318), l=2.5, h=0.8, px_m=30),
    toit=dict(rect=(620, 300, 680, 318), l=4.0, h=4.0, px_m=24))
ECHELLES = dict(toit=4.0, mur=2.0)
PLANS = dict(
    avant=dict(o=(0, 0), d=(1, 0), l=W, z0=0, z1=HF),
    cote_d=dict(tex='cote', o=(W, 0), d=(0, 1), l=(705 - 240) / S, z0=HS, z1=H),
    cote_g=dict(tex='cote', o=(0, D), d=(0, -1), l=(705 - 240) / S, z0=HS, z1=H),
    cote_ar=dict(tex='cote', o=(W, D), d=(-1, 0), l=(705 - 240) / S, z0=HS, z1=H),
    socle_d=dict(tex='socle_cote', o=(W, 0), d=(0, 1), l=(1078 - 1003) / S, z0=0, z1=HS),
    socle_g=dict(tex='socle_cote', o=(0, D), d=(0, -1), l=(1078 - 1003) / S, z0=0, z1=HS),
    socle_ar=dict(tex='socle_cote', o=(W, D), d=(-1, 0), l=(1078 - 1003) / S, z0=0, z1=HS))
MURS = [dict(sol=[(0, 0), (W, 0), (W, D), (0, D)], z0=0, z1=HS, plans=['avant', 'socle_d', 'socle_ar', 'socle_g']),
        dict(sol=[(0, 0), (W, 0), (W, D), (0, D)], z0=HS, z1=H, plans=['avant', 'cote_d', 'cote_ar', 'cote_g'], toit=dict(z=H - 1.0))]
R = []
for (a, b) in BAIES_B:
    for (yt, yb) in FENETRES: R.append((U(a) + 0.05, Z(yb), U(b) - 0.05, Z(yt), -0.6))           # fond des loggias (fenêtres en retrait)
    for (yt, yb) in PARAPETS: R.append((U(a), Z(yb), U(b), Z(yt), 0.55))                           # parapets pleins en saillie
for (a, b) in AILETTES: R.append((U(a), HS, U(b), H, 0.95))                                        # ailettes
R.append((0, Z(1213), W, HS, 0.35))                                                                # bandeau « Résidence Zerktouni »
for (a, b) in ((75, 228), (243, 385), (397, 540), (552, 695), (707, 885), (897, 1062)): R.append((U(a), 0, U(b), Z(1213), -0.35))   # boutiques
RELIEFS = dict(avant=R)
OUVERTURES = dict(avant=dict(auto=False, cadre=(0.82, 0.82, 0.8), ajouter=[dict(u0=U(a) + 0.12, z0=Z(yb) + 0.05, u1=U(b) - 0.12, z1=Z(yt) - 0.08, etat='vitre')
                                                                           for (a, b) in BAIES_B for (yt, yb) in FENETRES]))
DALLES = [dict(chemin=[(X(a), 0), (X(b), 0)], z=Z(yb) - 0.12, ep=0.18, saillie=0.6, plan='avant') for (a, b) in BAIES_B for (yt, yb) in PARAPETS]
COULEURS = dict(beton=(0.2, 0.2, 0.21), toit=(0.6, 0.59, 0.57), metal=(0.3, 0.3, 0.31), blanc=(0.88, 0.88, 0.86))
OBJETS = [('boite', X(a), 0.0, (b - a) / S, D * 0.6, H - 1.0, HF - H + 1.0, 'beton') for (a, b) in AILETTES if b - a >= 8]       # ailettes au-dessus du toit
OBJETS += [('boite', X(150), 2.5, 4.0, 4.0, H - 1.0, 2.6, 'blanc'), ('antenne', X(170), 4.0, H + 1.6, 4.0), ('antenne', X(165), 5.5, H + 1.6, 3.0),
           ('boite', X(520), 6.0, 5.0, 4.0, H - 1.0, 2.4, 'blanc'), ('boite', X(820), 8.0, 4.0, 3.0, H - 1.0, 2.0, 'blanc')]
GARDE_CORPS = [dict(chemin=[(X(a), 0.6), (X(b), 0.6)], z=H - 1.0, h=1.0, style='barreaux') for (a, b) in BAIES_B]   # garde-corps des terrasses du toit

def EXTRA(k):
    """Fresques murales peintes sur les deux flancs (2026-12-04, « plus artistique, des deux côtés ») : droite « Atlantique »
    (à la place de la pub Coca-Cola de la photo), gauche « Sahara » ; 14 x 34 m chacune."""
    np = k['np']; ya, yb, za, zb = 3.0, 17.0, 8.5, 42.5
    x = W + 0.03; k['face']([(x, ya, za), (x, yb, za), (x, yb, zb), (x, ya, zb)], 'fresque', [(0, 0), (1, 0), (1, 1), (0, 1)], np.array([1.0, 0, 0]))
    x = -0.03; k['face']([(x, yb, za), (x, ya, za), (x, ya, zb), (x, yb, zb)], 'fresque_g', [(0, 0), (1, 0), (1, 1), (0, 1)], np.array([-1.0, 0, 0]))
