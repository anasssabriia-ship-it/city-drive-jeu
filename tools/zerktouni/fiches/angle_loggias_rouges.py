"""Grand immeuble d'angle en 3 corps sur un îlot à angle obtus (planche assets/zerktouni/planches/angle_loggias_rouges.png) :
  - à gauche, aile blanche longue (RDC commercial + 4 étages, volets roulants réguliers, édicules et cheminées) ;
  - au centre, tour d'angle (RDC + 6 étages + couronne) : loggias rouges à balcons filants dont les nez de dalle suivent
    un VRAI ARC sur l'angle gauche (travée 1), travée de fenêtres, loggias rectangulaires (travée 2), garde-corps fins,
    mât d'antennes télécom haubané sur le toit, pignon à petites fenêtres sur le côté droit / l'arrière ;
  - à droite, aile beige patinée (RDC + 4 étages), colonne de loggias en bout, cheminées et garde-corps sur le toit.
Vue principale (en haut) : la tour est vue de face (19 px/m), l'aile blanche fuit à gauche, l'aile beige à droite ->
textures par quadrilatères (homographies) ; côté droit de la tour = vue de côté (au milieu à droite, 8,4 px/m).
Plan : façade de la tour en y = 0 (vers -y) ; aile blanche tournée de 25° (fuit vers l'arrière gauche), raccordée à la
tour par un pan étroit (colonne de fenêtres) puis un arc de 8,6 m de rayon ; aile beige accrochée au côté droit de la tour
et tournée de 35° (fuit vers l'arrière droit) -> angle de l'îlot de 120° (obtus). Palmiers et trottoir : hors modèle."""
import math
import numpy as _np

# ------------------------------------------------------------------ mesures (vue principale, tour de face : 19 px/m)
S = 19.0
Zt = lambda py: (551 - py) / S                      # hauteur (m) d'un point de la façade de la tour (vue principale)
Ut = lambda px: (px - 545) / S                      # abscisse dans le plan 'tour' (px 545 = fin de l'arc)
H = Zt(107)                                         # 23,37 m (haut de la couronne)
HW = 16.6; LW = 31.0; DW = 12.0                     # aile blanche
HB = 17.4; LB = 31.0; DB = 12.0                     # aile beige
TH = math.radians(25.0); PHI = math.radians(35.0)   # rotation des ailes
RA = 8.6                                            # rayon de l'arc d'angle (projection de face : 3,63 m = 69 px)
LS = 1.77                                           # pan étroit (colonne de fenêtres) entre l'aile blanche et l'arc
DT = 20.0; YB = 8.9                                 # profondeur de la tour ; l'aile beige commence à YB sur le côté droit
ew = (math.cos(TH), -math.sin(TH))                  # sens de la façade blanche (vers la tour)
XA = RA * math.sin(TH) + (LS + LW) * math.cos(TH)   # début de la façade droite de la tour (fin de l'arc) -> x(A) = 0
E = (XA - RA * math.sin(TH), RA * (1 - math.cos(TH)))          # bout gauche de l'arc
B = (E[0] - LS * ew[0], E[1] - LS * ew[1])                     # jonction aile blanche / pan étroit
A = (B[0] - LW * ew[0], B[1] - LW * ew[1])                     # bout gauche de l'aile blanche
WT = XA + Ut(840)                                              # coin avant droit de la tour
nw = (math.sin(TH), math.cos(TH))                              # vers l'intérieur de l'aile blanche
C_ = (B[0] + DW * nw[0], B[1] + DW * nw[1]); D_ = (A[0] + DW * nw[0], A[1] + DW * nw[1])
eb = (math.cos(PHI), math.sin(PHI)); nb = (-math.sin(PHI), math.cos(PHI))
P_ = (WT, YB); Q_ = (WT + LB * eb[0], YB + LB * eb[1])
Q2 = (Q_[0] + DB * nb[0], Q_[1] + DB * nb[1]); P2 = (P_[0] + DB * nb[0], P_[1] + DB * nb[1])
DL = 1.5                                            # profondeur des loggias
ZR = Zt(490)                                        # dessus du RDC (bas du 1er nez de dalle)
BANDES = [471, 412, 356, 299, 241, 188]             # haut des nez de dalle (px, vue principale)
EPB = 1.0                                           # épaisseur des nez de dalle (19 px)
ZC = Zt(148)                                        # bas de la couronne
HEROS = 'd'


def arc(r, a0, a1, n):
    """Arc de centre (XA, RA) ; angle t (deg) mesuré depuis la façade (t = 0 -> point (XA, RA - r))."""
    return [(XA - r * math.sin(math.radians(a0 + (a1 - a0) * i / n)), RA - r * math.cos(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def _homog(src, dst):
    M = []; b = []
    for (x, y), (u, v) in zip(src, dst):
        M.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        M.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    h = _np.linalg.solve(_np.array(M, float), _np.array(b, float)); return _np.append(h, 1).reshape(3, 3)


def _uv(Hm, px, py):
    p = Hm @ _np.array([px, py, 1.0]); return p[0] / p[2], p[1] / p[2]


# ------------------------------------------------------------------ textures
QW = ((108, 340), (452, 226), (452, 547), (108, 538))          # aile blanche (vue principale)
QB = ((967, 220), (1346, 296), (1346, 547), (967, 549))        # aile beige (vue principale)
QT = ((545, 107), (840, 99), (840, 550), (545, 551))           # tour, partie droite
QA = ((476, 140), (545, 107), (545, 551), (476, 551))          # tour, arc
QS = ((452, 165), (476, 140), (476, 551), (452, 551))          # pan étroit
QD = ((930, 617), (1005, 604), (1005, 801), (930, 801))        # côté droit de la tour (vue de côté)
QP = ((1005, 611), (1100, 642), (1100, 801), (1005, 801))      # pignon à petites fenêtres (vue de côté)
TEXTURES = dict(
    # aile blanche : palmiers devant les deux bouts -> la façade est recomposée en répétant la partie propre du milieu
    # (u 10,4 -> 19,75 m : 5 travées, de mi-trumeau à mi-trumeau), comme une barre à travées régulières
    blanc=dict(quad=QW, l=LW, h=HW, px_m=36, u_noeuds=[(0.3355, 0), (0.6371, 0.297), (0.3355, 0.2971), (0.6371, 0.594),
                                                          (0.3355, 0.5941), (0.6371, 0.891), (0.3355, 0.8911), (0.4445, 1.0)]),
    beige=dict(quad=QB, l=LB, h=HB, px_m=36),
    tour=dict(quad=QT, l=Ut(840), h=H, px_m=40),
    arc=dict(quad=QA, l=XA - E[0], h=H, px_m=40),
    pan=dict(quad=QS, l=LS, h=H, px_m=40),
    tour_d=dict(quad=QD, l=YB, h=H, px_m=32),
    pignon=dict(quad=QP, l=DT - YB, h=H, px_m=32),
    pignon2=dict(quad=QP, l=DT, h=H, px_m=32, u_noeuds=[(0, 0), (1, 0.5), (0, 0.5005), (1, 1)]),
    mur=dict(rect=(1012, 690, 1038, 730), l=3.1, h=4.8),
    toit=dict(rect=(690, 880, 730, 905), l=4.0, h=4.0),
    rouge=dict(rect=(482, 214, 492, 236), l=0.8, h=1.6),
)
# aile beige : palmiers devant les étages 2 et 3 -> l'étage du haut (propre) recopié un et deux étages plus bas, par bandes
# de 40 px (la vue est en perspective : haut de l'étage du haut r1(x) et pas d'étage p(x) relevés à la grille) ;
# colonne de loggias du bout : recopiée d'une loggia plus haut ; troncs : bande voisine d'une travée.
def _rangs():
    out = []
    for (xa, xb) in ((985, 1025), (1025, 1065), (1065, 1105), (1105, 1135), (1145, 1185), (1185, 1225), (1225, 1265), (1265, 1301)):
        xc = (xa + xb) / 2; r1 = 256 + 0.196 * (xc - 990); p = 61 - 0.033 * (xc - 990); y0 = int(round(r1 - 9)); y1 = int(round(r1 - 9 + p))
        out += [(xa, y0, xb, y1, 0, int(round(p))), (xa, y0, xb, y1, 0, int(round(2 * p)))]
    return out
RETOUCHES = _rangs() + [
    (1300, 334, 1347, 371, 0, 47), (1300, 371, 1347, 423, 0, 47),                 # colonne de loggias (palmiers 6 et 7)
    (1086, 428, 1104, 549, -38, -2), (1236, 441, 1252, 549, -36, -1), (1250, 452, 1264, 549, 33, 1),   # troncs 4, 5, 6
    (1334, 462, 1341, 549, 7, 0), (1062, 374, 1111, 378, 0, 5)]          # (dernier bout de palme)

# ------------------------------------------------------------------ plans
def _pl(tex, o, d, l, z1=None, z0=0.0):
    n = math.hypot(*d); return dict(tex=tex, o=o, d=(d[0] / n, d[1] / n), l=l, z0=z0, z1=H if z1 is None else z1)
E_IN = (E[0] + DL * nw[0], E[1] + DL * nw[1])
PLANS = dict(
    blanc=_pl('blanc', A, ew, LW, HW),
    pan=_pl('pan', B, ew, LS),
    arc=_pl('arc', (E[0], 0), (1, 0), XA - E[0]),
    tour=_pl('tour', (XA, 0), (1, 0), Ut(840)),
    tour_l=_pl('tour', (XA, DL), (1, 0), Ut(840)),
    tour_d=_pl('tour_d', (WT, 0), (0, 1), YB),
    pignon=_pl('pignon', (WT, YB), (0, 1), DT - YB),
    arr_t=_pl('pignon2', (WT, DT), (-1, 0), WT - B[0]),
    gauche_t=_pl('pignon2', (B[0], DT), (0, -1), DT - B[1]),
    beige=_pl('beige', P_, eb, LB, HB),
    joue_e=_pl('rouge', E, nw, 0.8),
    joue_d=_pl('rouge', (XA + Ut(608), DL), (0, -1), 0.8),
    mur_w=_pl('mur', D_, (A[0] - D_[0], A[1] - D_[1]), 3.1, 4.8),
    mur_wa=_pl('mur', C_, (D_[0] - C_[0], D_[1] - C_[1]), 3.1, 4.8),
    mur_b=_pl('mur', Q_, nb, 3.1, 4.8),
    mur_ba=_pl('mur', Q2, (-eb[0], -eb[1]), 3.1, 4.8),
)

# ------------------------------------------------------------------ volumes
X608 = XA + Ut(608)
ARC_O = arc(RA, 25, 0, 8)                                      # arc extérieur (de E vers la façade)
ARC_I = arc(RA - DL, 25, 0, 8)                                 # fond des loggias de l'arc
SOL_RDC = [B] + ARC_O + [(WT, 0), (WT, YB), (WT, DT), (B[0], DT)]
PL_RDC = ['pan'] + ['arc'] * (len(ARC_O) - 1) + ['tour', 'tour_d', 'pignon', 'arr_t', 'gauche_t']
SOL_HAUT = [B, E] + ARC_I + [(X608, DL), (X608, 0), (WT, 0), (WT, YB), (WT, DT), (B[0], DT)]
PL_HAUT = ['pan', 'joue_e'] + ['arc'] * (len(ARC_I) - 1) + ['tour_l', 'joue_d', 'tour', 'tour_d', 'pignon', 'arr_t', 'gauche_t']
MURS = [dict(sol=SOL_RDC, z0=0, z1=ZR, plans=PL_RDC, toit=dict(z=ZR, acrotere=False)),
        dict(sol=SOL_HAUT, z0=ZR, z1=H, plans=PL_HAUT, toit=dict(z=H - 1.1)),
        dict(sol=[A, B, C_, D_], z0=0, z1=HW, plans=['blanc', None, 'mur_wa', 'mur_w'], toit=dict(z=HW - 1.0)),
        dict(sol=[P_, Q_, Q2, P2], z0=0, z1=HB, plans=['beige', 'mur_b', 'mur_ba', None], toit=dict(z=HB - 1.0))]

# ------------------------------------------------------------------ loggias, nez de dalle, garde-corps
U2a, U2b = Ut(685), Ut(830)                                    # travée 2 (loggias rectangulaires)
R_T = [(U2a, ZR, U2b, ZC, -DL)]
for yb in BANDES: R_T.append((U2a, Zt(yb) - EPB, U2b, Zt(yb), 0.0))
RELIEFS = dict(tour=R_T)
DALLES = []
CH1 = ARC_I + [(X608, DL)]
for yb in BANDES:
    DALLES.append(dict(chemin=ARC_I, z=Zt(yb), ep=EPB, saillie=DL, plan='arc', gc=dict(h=0.6)))
    DALLES.append(dict(chemin=[ARC_I[-1], (X608, DL)], z=Zt(yb), ep=EPB, saillie=DL, plan='tour', gc=dict(h=0.6)))
DALLES.append(dict(chemin=ARC_I, z=H, ep=H - ZC, saillie=DL, plan='arc'))
DALLES.append(dict(chemin=[ARC_I[-1], (X608, DL)], z=H, ep=H - ZC, saillie=DL, plan='tour'))
GARDE_CORPS = [dict(chemin=[(XA + U2a + 0.05, -0.04), (XA + U2b - 0.05, -0.04)], z=Zt(yb), h=0.6) for yb in BANDES]
COULEURS = dict(metal=(0.07, 0.07, 0.075), toit=(0.55, 0.53, 0.5))
OBJETS = []

# ------------------------------------------------------------------ nez de dalle (mesurés sur la texture 'tour' redressée)
ZB = [4.17, 7.25, 10.19, 13.21, 16.19, 19.15]                 # haut des nez de dalle (m)
EPB = 0.95; ZR = 3.2; ZC = 21.25
for m_ in MURS[:2]: pass
MURS[0]['z1'] = ZR; MURS[0]['toit'] = dict(z=ZR, acrotere=False); MURS[1]['z0'] = ZR
R_T = [(U2a, ZR, U2b, ZC, -DL, 'f')] + [(U2a, z - EPB, U2b, z, 0.0) for z in ZB]     # ('f' : sols / plafonds des loggias enduits)
DALLES = []
for z in ZB:
    DALLES.append(dict(chemin=ARC_I, z=z, ep=EPB, saillie=DL, plan='arc', gc=dict(h=0.6)))
    DALLES.append(dict(chemin=[ARC_I[-1], (X608, DL)], z=z, ep=EPB, saillie=DL, plan='tour', gc=dict(h=0.6)))
DALLES.append(dict(chemin=ARC_I, z=H, ep=H - ZC, saillie=DL, plan='arc'))
DALLES.append(dict(chemin=[ARC_I[-1], (X608, DL)], z=H, ep=H - ZC, saillie=DL, plan='tour'))
GARDE_CORPS = [dict(chemin=[(XA + U2a + 0.05, -0.04), (XA + U2b - 0.05, -0.04)], z=z, h=0.6) for z in ZB]

# ------------------------------------------------------------------ rez-de-chaussée : vitrines et rideaux en retrait entre les piliers
def _rdc(L, pleins, zh, p=-0.35):
    out = []; u = 0.0
    for (a, b) in pleins + [(L, L)]:
        if a - u > 0.2: out.append((u, 0, a, zh, p))
        u = b
    return out
R_W = _rdc(LW, [(0, 0.83), (1.08, 1.47), (3.56, 3.94), (5.33, 6.83), (9.08, 10.03), (10.31, 10.69), (12.75, 13.17), (14.53, 16.03),
                (18.31, 19.22), (19.5, 19.89), (21.94, 22.36), (23.72, 25.22), (27.64, 28.44), (28.72, 29.11), (30.7, 31)], 3.25)
R_B = _rdc(LB, [(0, 0.9), (1.45, 1.95), (4.5, 4.9), (7.75, 8.2), (10.9, 11.6), (14.2, 14.75), (16.9, 17.65), (19.0, 19.85),
                (21.9, 22.8), (24.55, 24.95), (27.4, 28.05), (30.45, 31)], 2.95)
R_T = _rdc(Ut(840), [(0, 0.3), (3.4, 4.1), (7.1, 7.8), (11.1, 11.9), (15.2, 15.53)], 3.0) + R_T
R_D = _rdc(YB, [(0, 0.3), (1.66, 1.85), (3.82, 4.07), (5.0, YB)], 3.0)
# colonne de loggias au bout de l'aile beige
ZL = [6.15, 9.5, 12.9]
R_B += [(28.2, 6.15 - 0.2, 30.9, 16.0, -1.2)]
for z in ZL: DALLES.append(dict(chemin=[(Q_[0] - eb[0] * 2.8 + nb[0] * 1.2, Q_[1] - eb[1] * 2.8 + nb[1] * 1.2), (Q_[0] - eb[0] * 0.1 + nb[0] * 1.2, Q_[1] - eb[1] * 0.1 + nb[1] * 1.2)],
                                 z=z, ep=0.22, saillie=1.6, plan='beige', gc=dict(h=1.0)))
DALLES.append(dict(chemin=[(Q_[0] - eb[0] * 2.8 + nb[0] * 1.2, Q_[1] - eb[1] * 2.8 + nb[1] * 1.2), (Q_[0] - eb[0] * 0.1 + nb[0] * 1.2, Q_[1] - eb[1] * 0.1 + nb[1] * 1.2)],
                   z=16.2, ep=0.25, saillie=1.6, plan='beige'))
RELIEFS = dict(tour=R_T, blanc=R_W, beige=R_B, tour_d=R_D)
# auvents des boutiques de l'aile blanche (caissons gris, un par travée répétée)
AUVENTS = [dict(plan='blanc', u0=u, u1=u + 2.3, zh=2.62, zb=2.35, saillie=0.6, joue=0.25) for u in (6.6, 15.8, 25.0)]

# ------------------------------------------------------------------ vraies fenêtres
# Détection (tools/zerktouni/ouvertures.py -> <tex>.ouv.json) relue ici, contrôlée sur les images _ouv, corrigée à la main
# (faux positifs retirés, fenêtres manquées ajoutées, travée de fenêtres de la tour : une baie par fenêtre).
# Budget : menuiseries complètes (tools/menuiseries) sur la tour (travée de fenêtres, pan étroit) ; partout ailleurs
# menuiseries légères aux MÊMES positions (baie creusée à tableaux enduits, photo du volet roulant au fond, vitrage sous le
# volet, dormant, meneau, appui).
import json as _js, os as _os
_T = 'C:/dev/game/assets/zerktouni/textures/angle_loggias_rouges/'


def _auto(tex, pl, zmin=-1, zmax=99, umin=-1, umax=999, hmin=0.6, exclure=()):
    f = _T + tex + '.ouv.json'
    if not _os.path.exists(f): return []
    q = PLANS[pl]; L = q['l']; out = []
    for o in _js.load(open(f)):
        w = dict(u0=o['u0'] * L, u1=o['u1'] * L, z0=q['z0'] + o['v0'] * (q['z1'] - q['z0']), z1=q['z0'] + o['v1'] * (q['z1'] - q['z0']))
        uc, zc = (w['u0'] + w['u1']) / 2, (w['z0'] + w['z1']) / 2
        if not (zmin <= zc <= zmax and umin <= uc <= umax) or w['z1'] - w['z0'] < hmin: continue
        if any(a <= uc <= b and c <= zc <= d for (a, c, b, d) in exclure): continue
        if o['etat'] == 'roulant': w.update(etat='roulant', volet=o['volet'], c_volet=tuple(o['c_volet']))
        out.append(w)
    return out


_bu = lambda x: x * 31 / 1116; _bz = lambda y: 17.4 * (1 - y / 626)          # px de la texture 'beige' -> m
F_BLANC = _auto('blanc', 'blanc', zmin=4.0)
F_BEIGE = _auto('beige', 'beige', zmin=3.6, umax=27.9, exclure=[(5.5, 3.6, 7.6, 6.2), (25.0, 3.6, 27.5, 6.2)]) + [
    dict(u0=_bu(a), u1=_bu(b), z0=_bz(d), z1=_bz(c), etat='roulant', volet=0.7, c_volet=(0.36, 0.26, 0.2))
    for (a, c, b, d) in ((525, 68, 585, 128), (525, 188, 585, 248), (525, 305, 585, 365))] + [
    dict(u0=_bu(a), u1=_bu(b), z0=_bz(d), z1=_bz(c)) for (a, c, b, d) in ((538, 418, 600, 478), (742, 418, 782, 478), (210, 418, 262, 478), (912, 418, 980, 478), (1030, 440, 1092, 485))] + [
    dict(u0=28.5, u1=29.6, z0=z + 0.05, z1=z + 2.3) for z in ZL]                     # portes-fenêtres de la colonne de loggias
_TB = _auto('tour', 'tour', zmin=3.6, zmax=21.0, umin=3.9, umax=7.2)
F_TOUR = []
for w in _TB:                                                     # travée de fenêtres : deux fenêtres par étage (trumeau 5,3-5,65)
    F_TOUR += [dict(w, u0=max(w['u0'], 4.05), u1=5.28), dict(w, u0=5.68, u1=min(w['u1'], 6.85))]
F_LOG = []                                                        # fonds de loggias : portes-fenêtres (photo : vitrages sombres)
for k_, z in enumerate(ZB):
    zt = (ZB[k_ + 1] - EPB if k_ + 1 < len(ZB) else ZC) - 0.12
    for (a, b) in ((7.9, 10.0), (12.3, 14.4)): F_LOG.append(('tour', dict(u0=a, u1=b, z0=z + 0.02, z1=min(z + 2.3, zt))))
    F_LOG.append(('tour_l', dict(u0=0.55, u1=2.9, z0=z + 0.02, z1=min(z + 2.3, zt))))
F_PAN = _auto('pan', 'pan', zmin=3.6, hmin=0.8)
F_D = _auto('tour_d', 'tour_d', zmin=3.6, hmin=0.7)
F_PG = _auto('pignon', 'pignon', zmin=HB - 0.2)
F_AR = _auto('pignon2', 'arr_t', zmin=0.5, exclure=[(0, 0, 5.3, HB)])
F_GA = _auto('pignon2', 'gauche_t', zmin=HW + 0.2)
OUVERTURES = dict(tour=dict(auto=False, ajouter=F_TOUR), pan=dict(auto=False, ajouter=F_PAN))


def _base(pl, u, z):
    p = 0.0
    for r_ in RELIEFS.get(pl, []):
        if r_[0] <= u <= r_[2] and r_[1] <= z <= r_[3]: p = r_[4]
    return p


LEGERES = []
_LST = [('blanc', F_BLANC), ('beige', F_BEIGE), ('tour_d', F_D), ('pignon', F_PG), ('arr_t', F_AR), ('gauche_t', F_GA)]
_LST += [(pl, [o]) for (pl, o) in F_LOG]
for pl, L in _LST:
    for o in L:
        b = _base(pl, (o['u0'] + o['u1']) / 2, (o['z0'] + o['z1']) / 2); LEGERES.append((pl, o, b))
for (pl, o, b) in LEGERES: RELIEFS.setdefault(pl, []).append((o['u0'], o['z0'], o['u1'], o['z1'], b - 0.22, 'f'))


def _leg(pl, us, zs, w=1.1, h=1.3, vol=(0.5, 0.3, 0.7, 0.0)):
    """Arrières des ailes (aucune vue de la planche ne les montre) : mur nu + quelques fenêtres légères aux étages."""
    i = 0
    for z in zs:
        for u in us:
            o = dict(u0=u, u1=u + w, z0=z, z1=z + h, etat='roulant', volet=vol[i % len(vol)]); i += 1
            LEGERES.append((pl, o, 0.0)); RELIEFS.setdefault(pl, []).append((o['u0'], o['z0'], o['u1'], o['z1'], -0.22, 'f'))


_leg('mur_wa', [2.5, 6.0, 10.0, 13.5, 17.5, 21.0, 25.0], [4.6 + 2.9 * k for k in range(4)])
_leg('mur_ba', [3.0, 6.5, 10.5, 14.0, 18.0, 21.5, 25.5], [4.4 + 3.25 * k for k in range(4)])
COULEURS.update(vitrage=(0.07, 0.085, 0.1), toit_r=(0.6, 0.3, 0.24), blanc=(0.86, 0.85, 0.82), verre=(0.12, 0.15, 0.18), cadre=(0.86, 0.85, 0.82),
                tableau=(0.8, 0.78, 0.74), brique=(0.58, 0.3, 0.22), antenne=(0.88, 0.88, 0.86))

# ------------------------------------------------------------------ toits : édicules, cheminées, mât télécom
ZTT = H - 1.1; ZTW = HW - 1.0; ZTB = HB - 1.0
_HW = _homog(QW, [(0, 0), (1, 0), (1, 1), (0, 1)]); _HB = _homog(QB, [(0, 0), (1, 0), (1, 1), (0, 1)])
uw = lambda px: _uv(_HW, px, 400)[0] * LW                     # abscisse (m) le long de l'aile blanche d'un x de la vue principale
ub = lambda px: _uv(_HB, px, 400)[0] * LB
pw = lambda u, t: (A[0] + u * ew[0] + t * nw[0], A[1] + u * ew[1] + t * nw[1])
pb = lambda u, t: (P_[0] + u * eb[0] + t * nb[0], P_[1] + u * eb[1] + t * nb[1])
ED_W = [(uw(137), uw(175), 3.0, 6.0, 2.4), (uw(202), uw(256), 2.5, 6.0, 2.8), (uw(289), uw(356), 2.0, 6.5, 2.6), (uw(427), uw(452), 1.5, 4.0, 2.2),
        (8.0, 12.0, 7.0, 10.5, 2.6)]
CH_W = [uw(127), uw(262), uw(363), uw(388)]
CH_B = [ub(x) for x in (1006, 1024, 1067, 1116, 1175, 1205, 1239, 1260, 1290)]


def EXTRA(k):
    np = k['np']; face = k['face']; ba = k['boite_axe']; up = np.array([0, 0, 1.0])

    def barre(p, q, w=0.06, m='metal'):
        p, q = np.array(p, float), np.array(q, float); e = q - p; e /= np.linalg.norm(e)
        a = np.cross(e, up) if abs(e[2]) < 0.9 else np.cross(e, np.array([1.0, 0, 0])); a /= np.linalg.norm(a); b = np.cross(e, a)
        c = [(a + b) * w / 2, (-a + b) * w / 2, (-a - b) * w / 2, (a - b) * w / 2]
        for i in range(4): face([p + c[i], q + c[i], q + c[(i + 1) % 4], p + c[(i + 1) % 4]], m, None, c[i] + c[(i + 1) % 4])

    def boite_r(p0, p1, t, zb, zh, mat='mur', cap=True):         # boîte le long d'une direction (ailes tournées)
        p0, p1 = np.array(p0, float), np.array(p1, float); e = (p1 - p0) / np.linalg.norm(p1 - p0); n = np.array([-e[1], e[0]])
        c0, c1 = p0 + n * t / 2, p1 + n * t / 2; ba(c0, c1, zb, zh, t, mat)
        if cap: ba(c0 - e * 0.08, c1 + e * 0.08, zh, zh + 0.1, t + 0.16, 'beton')
    # aile blanche : édicules et cheminées
    for (u0, u1, t0, t1, h) in ED_W: boite_r(pw(u0, t0), pw(u1, t0), t1 - t0, ZTW, ZTW + h)
    for u in CH_W: boite_r(pw(u, 1.2), pw(u + 0.6, 1.2), 0.6, ZTW, ZTW + 2.6)
    # aile beige : cheminées alignées derrière la façade, édicule de briques, terrasse rouge, garde-corps du toit
    for i, u in enumerate(CH_B): boite_r(pb(u, 1.4), pb(u + 0.55, 1.4), 0.55, ZTB, ZTB + (2.2 if i % 3 else 2.9))
    boite_r(pb(8.5, 6.0), pb(13.5, 6.0), 4.0, ZTB, ZTB + 3.0, 'brique')
    boite_r(pb(20.0, 5.0), pb(23.0, 5.0), 3.0, ZTB, ZTB + 2.5)
    q = [pb(2.0, 2.0), pb(27.0, 2.0), pb(27.0, 10.0), pb(2.0, 10.0)]
    face([(*p, ZTB + 0.02) for p in q], 'toit_r', None, up)
    k['garde_corps']([pb(0.3, 0.12), pb(27.9, 0.12)], HB, 0.9, 'tubes')
    # tour : terrasse rouge le long du côté droit, édicules, cheminée
    face([(WT - 3.4, 0.25, ZTT + 0.02), (WT - 0.25, 0.25, ZTT + 0.02), (WT - 0.25, DT - 0.25, ZTT + 0.02), (WT - 3.4, DT - 0.25, ZTT + 0.02)], 'toit_r', None, up)
    boite_r((XA + 0.5, 12.0), (XA + 4.5, 12.0), 4.0, ZTT, ZTT + 2.6)
    boite_r((WT - 4.2, 13.0), (WT - 0.8, 13.0), 4.0, ZTT, ZTT + 2.6)
    boite_r((XA + 13.2, 2.2), (XA + 14.5, 2.2), 1.3, ZTT, ZTT + 2.4)
    boite_r((WT - 1.4, 6.0), (WT - 0.9, 6.0), 0.5, ZTT, ZTT + 2.0)
    # mât télécom : socle, mât en treillis triangulaire, 3 antennes-panneaux sur une tête triangulaire, haubans
    cx, cy = XA + 10.8, 8.0; z0 = ZTT; zt = Zt(10)
    ba((cx - 0.7, cy), (cx + 0.7, cy), z0, z0 + 0.45, 1.4, 'beton')
    r = 0.28; N = 7; zs = [z0 + 0.45 + (zt - 0.4 - z0 - 0.45) * i / N for i in range(N + 1)]
    pt = lambda i, z: (cx + r * math.cos(math.radians(90 + 120 * i)), cy + r * math.sin(math.radians(90 + 120 * i)), z)
    for i in range(3): barre(pt(i, zs[0]), pt(i, zt), 0.07)
    for n in range(N + 1):
        for i in range(3): barre(pt(i, zs[n]), pt((i + 1) % 3, zs[n]), 0.04)
    for n in range(N):
        for i in range(3): barre(pt(i, zs[n]), pt((i + 1) % 3, zs[n + 1]), 0.035)
    for ang in (90, 210, 330):
        a = math.radians(ang); e = np.array([math.cos(a), math.sin(a)]); t = np.array([-e[1], e[0]]) * 0.16
        p = np.array([cx, cy]) + e * 0.75
        ba(p - t, p + t, zt - 1.9, zt, 0.12, 'antenne')
        for zz in (zt - 1.6, zt - 0.4): barre((cx, cy, zz), (p[0], p[1], zz), 0.05)
    for (dx, dy) in ((-3.6, -2.6), (3.6, -2.6), (-3.6, 3.4), (3.6, 3.4)):
        barre((cx, cy, zt - 2.6), (cx + dx, cy + dy, z0 + 0.05), 0.025)
    # fenêtres légères (aux positions relevées) + écriture pour le contrôle
    fj = k['TEX'] + '_fenetres_posees.json'; J = _js.load(open(fj)) if _os.path.exists(fj) else {}
    for (pl, w, b) in LEGERES:
        q = k['PLANS'][pl]; tx = q.get('tex', pl)
        if tx == 'mur': continue
        J.setdefault(tx, []).append(dict(plan=pl, u0=w['u0'] / q['l'], u1=w['u1'] / q['l'], v0=(w['z0'] - q['z0']) / (q['z1'] - q['z0']),
                                         v1=(w['z1'] - q['z0']) / (q['z1'] - q['z0']), etat=w.get('etat', 'vitre'), volet=w.get('volet', 0)))
    _js.dump(J, open(fj, 'w'))
    for (pl, w, b) in LEGERES:
        q = k['PLANS'][pl]; tx = q.get('tex', pl); o = np.array(q['o'], float); d = np.array(q['d'], float); d /= np.linalg.norm(d); n = np.array([d[1], -d[0]])
        P = lambda u, dp, z: (*(o + d * u + n * dp), z); n3 = np.array([n[0], n[1], 0])
        u0, u1, z0_, z1_ = w['u0'], w['u1'], w['z0'], w['z1']
        zv = z1_ - (w.get('volet', 0.0) if w.get('etat') == 'roulant' else 0.0) * (z1_ - z0_)
        g = b - 0.12; e = 0.055; f_ = b - 0.1
        if zv > z0_ + 0.05 and tx == 'mur':                                    # (faces photographiées : vitrage de la photo au fond)
            face([P(u0, g, z0_), P(u1, g, z0_), P(u1, g, zv), P(u0, g, zv)], 'vitrage', None, n3)
        for (a0, c0, a1, c1) in ((u0, z0_, u0 + e, z1_), (u1 - e, z0_, u1, z1_), (u0 + e, z0_, u1 - e, z0_ + e), (u0 + e, zv - e / 2, u1 - e, zv + e / 2)):
            face([P(a0, f_, c0), P(a1, f_, c0), P(a1, f_, c1), P(a0, f_, c1)], 'cadre', None, n3)
        if u1 - u0 > 0.7 and zv > z0_ + 0.2:
            um = (u0 + u1) / 2; face([P(um - 0.03, f_, z0_), P(um + 0.03, f_, z0_), P(um + 0.03, f_, zv), P(um - 0.03, f_, zv)], 'cadre', None, n3)
        if z1_ - z0_ < 2.0:                                                      # appui (pas pour les portes-fenêtres)
            a0, a1, pa = u0 - 0.06, u1 + 0.06, b + 0.06
            face([P(a0, b - 0.22, z0_), P(a1, b - 0.22, z0_), P(a1, pa, z0_), P(a0, pa, z0_)], 'beton', None, up)
            face([P(a0, pa, z0_ - 0.06), P(a1, pa, z0_ - 0.06), P(a1, pa, z0_), P(a0, pa, z0_)], 'beton', None, n3)
