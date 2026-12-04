"""Maison historique à arcades (planche assets/bourgonne/planches/maison_arcades.png) : 27,4 x 8,9 x 8,6 m (cotes de la
planche). Bloc à arcades à gauche (8,9 x 8,9 m, 2 niveaux de 3 arcades sur la rue longue et sur le bout), long mur latéral
de 18,5 m à fenêtres cintrées à encadrement rouge et barreaux, arcade aveugle au bout du mur.
Repère : façade longue (vue A) en y = 0, bloc à arcades de x = 0 à 8,9 ; bout à arcades (élévation C) en x = 0.
Textures : façade longue redressée (quad) sur la vue A (bloc et mur séparément), bout à arcades = élévation C,
bout droit = vue E (quad) ; façade arrière absente de la planche -> enduit usé de la planche."""
import math
L = 27.4; D = 8.9; H = 8.6; XB = 8.9; ZT = H - 0.5
TEXTURES = dict(bloc=dict(quad=((92, 150), (452, 100), (452, 420), (92, 412)), l=XB, h=H, px_m=60),
                long=dict(quad=((455, 87), (1078, 12), (1078, 425), (455, 421)), l=L - XB, h=H, px_m=48),
                bout=dict(rect=(860, 486, 1086, 656), l=D, h=H, px_m=48),
                bout_d=dict(quad=((978, 742), (1077, 806), (1077, 927), (978, 948)), l=D, h=H, px_m=40),
                mur=dict(rect=(700, 270, 800, 370), l=3.0, h=3.0),
                # arrière (absent de la planche) : bande du long mur sans fenêtre (coulures, plaques, soubassement sali) répétée
                arr=dict(quad=((873, 37), (960, 26), (960, 424), (873, 424)), l=2.6, h=H, px_m=48),
                galerie=dict(rect=(238, 232, 286, 272), l=1.6, h=1.6),          # enduit ocre usé du fond des galeries (vue A)
                toit=dict(rect=(560, 385, 680, 418), l=6.0, h=2.0))             # chape sale (soubassement du long mur)
PLANS = dict(bloc=dict(o=(0, 0), d=(1, 0), l=XB, z0=0, z1=H),
             long=dict(o=(XB, 0), d=(1, 0), l=L - XB, z0=0, z1=H),
             bout=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H),
             bout_d=dict(o=(L, 0), d=(0, 1), l=D, z0=0, z1=H),
             arriere=dict(tex='arr', o=(L, D), d=(-1, 0), l=4.6, z0=0, z1=H))
MURS = [dict(sol=[(0, 0), (XB, 0), (L, 0), (L, D), (0, D)], z0=0, z1=H, plans=['bloc', 'long', 'bout_d', 'arriere', 'bout'],
             toit=dict(z=ZT))]
HEROS = 'g'
# fond blanc vu au travers des arcades d'angle (vue A) : recopié de la galerie sombre voisine
RETOUCHES = [(138, 220, 150, 290, 13, 0), (143, 335, 154, 400, 12, 0)]
COULEURS = dict(enduit=(0.45, 0.38, 0.28), beton=(0.3, 0.26, 0.2), porte=(0.07, 0.06, 0.05), fer=(0.08, 0.07, 0.07))
# ---- arcades (u0, u1, bas, clé) relevées sur les textures redressées ; galerie de 2 m derrière
ARC_BLOC = [(0.75, 2.04, 3.95, 7.39), (2.79, 5.50, 3.95, 7.47), (6.27, 7.79, 3.95, 7.39),
            (0.71, 2.04, 0.0, 3.02), (2.79, 5.46, 0.0, 3.08), (6.27, 7.77, 0.0, 3.08)]
ARC_BOUT = [(1.25, 2.58, 3.95, 6.93), (3.44, 5.73, 3.95, 7.04), (6.51, 7.83, 3.95, 7.01),
            (1.30, 2.58, 0.0, 2.75), (3.44, 5.71, 0.0, 2.80), (6.51, 7.83, 0.0, 2.77)]
GAL = 2.0
# ---- fenêtres cintrées du long mur (baie intérieure, u dans le plan 'long') et arcade aveugle
FEN = [(0.52, 1.67, 4.05, 6.00), (4.27, 5.46, 4.05, 6.10), (7.40, 8.58, 4.05, 6.20), (10.73, 12.08, 4.12, 6.35)]
AVEUGLE = (15.25, 17.32, 4.30, 6.72)
RELIEFS = dict(bloc=[(a, b, c, d, -GAL) for (a, c, b, d) in []] , bout=[])
RELIEFS['bloc'] = [(u0, zb, u1, zc, -GAL) for (u0, u1, zb, zc) in ARC_BLOC]
RELIEFS['bout'] = [(u0, zb, u1, zc, -GAL) for (u0, u1, zb, zc) in ARC_BOUT]
RELIEFS['long'] = [(AVEUGLE[0], AVEUGLE[2], AVEUGLE[1], AVEUGLE[3], -0.08)]
OUVERTURES = dict(long=dict(auto=False, ajouter=[dict(u0=a, u1=b, z0=c, z1=d) for (a, b, c, d) in FEN],
                            profondeur=0.3, barreaux=True, cadre=(0.35, 0.08, 0.06), appui=False),
                  arriere=dict(auto=False, ajouter=[dict(u0=u, u1=u + 0.9, z0=4.4, z1=5.6) for u in (6.0, 17.0)],
                               profondeur=0.3, barreaux=True, cadre=(0.35, 0.08, 0.06), appui=False))
ECHELLES = dict(toit=7.0)
MEDAILLONS = dict(bloc=[(u, z) for u in (0.29, 2.42, 5.88, 8.29) for z in (7.35, 3.0)],
                  bout=[(u, 6.93) for u in (0.78, 2.92, 6.15, 8.34)] + [(u, 2.7) for u in (0.65, 2.95, 6.13, 8.37)])
# corniches : bandeau entre les niveaux et corniche haute, sur les deux faces du bloc (chemin en L autour de l'angle)
CH = [(0, D), (0, 0), (XB, 0)]
DALLES = [dict(chemin=CH, z=3.75, ep=0.22, saillie=0.28), dict(chemin=CH, z=8.15, ep=0.4, saillie=0.45),
          dict(chemin=[(XB, 0), (L, 0), (L, D), (0, D)], z=H, ep=0.12, saillie=0.06)]          # chaperon du long mur

def EXTRA(k):
    np = k['np']; face = k['face']; face_plan = k['face_plan']; ba = k['boite_axe']
    def arc_creux(pl, u0, u1, zb, zc, prof, n=6):
        """remplit les écoinçons d'une baie rectangulaire en creux pour en faire une arcade en plein cintre (2 x n segments) :
        écoinçons au nu de la façade (photo projetée) + intrados courbe sur toute la profondeur."""
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); nx = np.array([d[1], -d[0]])
        P = lambda u, z, t: (*(o + d * u - nx * t), z)
        r = (u1 - u0) / 2; uc = u0 + r; zs = zc - r
        for (cu, a0, a1) in ((u0, 180, 90), (u1, 0, 90)):
            A = [(uc + r * math.cos(math.radians(a0 + (a1 - a0) * j / n)), zs + r * math.sin(math.radians(a0 + (a1 - a0) * j / n))) for j in range(n + 1)]
            for j in range(n):
                (ua, za), (ub, zb_) = A[j], A[j + 1]
                face_plan([P(cu, zc, 0), P(ua, za, 0), P(ub, zb_, 0)], pl, np.array([nx[0], nx[1], 0]))
                m = np.array([uc - (ua + ub) / 2, zs - (za + zb_) / 2]); v = d * m[0]
                face([P(ua, za, 0), P(ub, zb_, 0), P(ub, zb_, prof), P(ua, za, prof)], 'beton', None, np.array([v[0], v[1], m[1]]))
    for (u0, u1, zb, zc) in ARC_BLOC: arc_creux('bloc', u0, u1, zb, zc, GAL)
    for (u0, u1, zb, zc) in ARC_BOUT: arc_creux('bout', u0, u1, zb, zc, GAL)
    for (u0, u1, zb, zc) in FEN: arc_creux('long', u0, u1, zb, zc, 0.3)
    arc_creux('long', AVEUGLE[0], AVEUGLE[1], AVEUGLE[2], AVEUGLE[3], 0.08)
    # appuis de la galerie haute (garde-corps plein bas, comme sur la photo)
    for (u0, u1, zb, zc) in ARC_BLOC[:3]: ba((u0, -0.05), (u1, -0.05), zb, zb + 0.12, 0.25, 'beton')
    for (u0, u1, zb, zc) in ARC_BOUT[:3]: ba((-0.05, D - u0), (-0.05, D - u1), zb, zb + 0.12, 0.25, 'beton')

_EX0 = EXTRA
def EXTRA(k):
    _EX0(k); np = k['np']; face = k['face']; face_plan = k['face_plan']
    def rep(pl):
        q = k['PLANS'][pl]; o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d)
        return o, d, np.array([d[1], -d[0]])
    # fond des galeries : enduit ocre usé (au lieu de la photo étirée), porte / fenêtre sombre en creux au fond
    for pl, ARCS in (('bloc', ARC_BLOC), ('bout', ARC_BOUT)):
        o, d, nx = rep(pl); P = lambda u, z, t: (*(o + d * u - nx * t), z); n3 = np.array([nx[0], nx[1], 0]); d3 = np.array([d[0], d[1], 0])
        for (u0, u1, zb, zc) in ARCS:
            r = (u1 - u0) / 2; zs = zc - r; e = 0.015
            face([P(u0, zb, GAL - e), P(u1, zb, GAL - e), P(u1, zc, GAL - e), P(u0, zc, GAL - e)], 'galerie', None, n3)
            face([P(u0 + e, zb, 0.25), P(u0 + e, zb, GAL), P(u0 + e, zs, GAL), P(u0 + e, zs, 0.25)], 'galerie', None, d3)
            face([P(u1 - e, zb, 0.25), P(u1 - e, zb, GAL), P(u1 - e, zs, GAL), P(u1 - e, zs, 0.25)], 'galerie', None, -d3)
            if zb > 0.1: face([P(u0, zb + e, 0), P(u1, zb + e, 0), P(u1, zb + e, GAL), P(u0, zb + e, GAL)], 'beton', None, np.array([0, 0, 1.0]))
            c = (u0 + u1) / 2; w, h = (0.55, 1.5) if zb > 0.1 else (0.6, 2.1)
            face([P(c - w, zb + (0.5 if zb > 0.1 else 0), GAL - 2 * e), P(c + w, zb + (0.5 if zb > 0.1 else 0), GAL - 2 * e),
                  P(c + w, zb + h + (0.5 if zb > 0.1 else 0), GAL - 2 * e), P(c - w, zb + h + (0.5 if zb > 0.1 else 0), GAL - 2 * e)], 'porte', None, n3)
    # médaillons ovales en léger relief (12 segments, photo projetée)
    for pl, L_ in MEDAILLONS.items():
        o, d, nx = rep(pl); P = lambda u, z, t: (*(o + d * u + nx * t), z); n3 = np.array([nx[0], nx[1], 0])
        for (u, z) in L_:
            C = [(u + 0.2 * math.cos(2 * math.pi * i / 12), z + 0.28 * math.sin(2 * math.pi * i / 12)) for i in range(12)]
            face_plan([P(a, b, 0.07) for (a, b) in C], pl, n3)
            for i in range(12):
                (a, b), (a2, b2) = C[i], C[(i + 1) % 12]; m = np.array([(a + a2) / 2 - u, (b + b2) / 2 - z]); v = d * m[0] + nx * 0
                face_plan([P(a, b, 0), P(a2, b2, 0), P(a2, b2, 0.07), P(a, b, 0.07)], pl, np.array([v[0], v[1], m[1]]))
