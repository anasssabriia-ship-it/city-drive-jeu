"""Longue barre blanche de 6 niveaux (rez-de-chaussée gris foncé à rideaux), tête d'angle à pan coupé avec balcons
filants à garde-corps blancs (une loggia vitrée verte), pignon aveugle à l'autre bout, édicules sur le toit
(planche assets/bourgonne/planches/barre_blanche.png).
Passe d'affinage 2026-11-26 : barre raccourcie (58 m, la tête pèse comme sur la grande vue) ; façade avant = alternance de
DEUX travées différentes prises sur la grande vue (A : pile de balcons-boîtes ; B : fenêtres jumelées + loggia) ; façade
arrière = travée prise sur la vue arrière-gauche (pile de balcons à gauche), plus de recopie de l'avant ; vraies fenêtres
(ouvertures.py + ajouts) partout ; tête = élévation de la tête ; pignon = élévation du pignon."""
H = 19.6
D = 13.5; LA = 8.0; LB = 6.5; NP = 4; L = NP * (LA + LB)        # profondeur, travées A et B, paires de travées
NR = 8; LR = L / NR                                             # travées arrière
YC = D * (250 - 89) / (316 - 89); C = D - YC                    # début du pan coupé et sa taille
S2 = 16.0; Zt = lambda py: (1071 - py) / S2                     # élévation de la tête
TEXTURES = dict(avA=dict(quad=((578, 125), (737, 80), (737, 701), (578, 699)), l=LA, h=H, px_m=48),
                avB=dict(quad=((470, 205), (570, 132), (570, 699), (470, 694)), l=LB, h=H, px_m=48),
                ar=dict(quad=((612, 762), (705, 808), (705, 1050), (612, 1052)), l=LR, h=H, px_m=40),
                tete=dict(rect=(89, 758, 316, 1071), l=D, h=H, px_m=40),
                pignon=dict(rect=(1150, 755, 1350, 1072), l=D, h=H, px_m=40),
                mur=dict(rect=(1180, 840, 1240, 900), l=3.0, h=3.0))
PLANS = dict(tete=dict(o=(L, 0), d=(0, 1), l=D, z0=0, z1=H),
             pignon=dict(o=(0, D), d=(0, -1), l=D, z0=0, z1=H))
COULEURS = dict(metal=(0.86, 0.86, 0.85), enduit=(0.86, 0.86, 0.86), beton=(0.8, 0.8, 0.8))
zx = lambda yt, ht=940.0: H * (1 - yt / ht)
# 2e passe : fenêtres MESURÉES sur chaque texture redressée (x0, x1, haut, bas en px ; état ; part fermée du volet)
def _w(px_w, px_h, l, lst):
    return [dict(u0=a / px_w * l, u1=b / px_w * l, z0=H * (1 - bb / px_h), z1=H * (1 - h / px_h), etat='roulant' if v else 'vitre',
                 volet=v, c_volet=(0.78, 0.78, 0.76)) for (a, b, h, bb, v) in lst]
_WA = _w(384, 940, LA, [(52, 98, t, t + 105, 0.0) for t in (108, 240, 373, 507, 640)] +
         [(128, 158, h, h + 62, 0.7) for h in (86, 222, 372, 517, 662)] + [(190, 218, h, h + 62, 0.7) for h in (66, 212, 360, 507, 662)] +
         [(296, 330, h, h + 38, 0.0) for h in (213, 372, 520, 672)])
_WB = _w(312, 940, LB, [(50, 85, h, h + 62, 0.55) for h in (150, 285, 420, 550, 685)] +
         [(118, 175, h, h + 62, 0.55) for h in (148, 280, 415, 548, 682)] +
         [(225, 270, b - 100, b, 0.0) for b in (219, 346, 473, 600, 732)])
_WT = _w(540, 784, D, [(45, 145, h, b, 0.7) for (h, b) in [(65, 140), (185, 262), (425, 505), (545, 625)]] +
         [(185, 235, h + 5, b, 0.0) for (h, b) in [(65, 140), (185, 262), (425, 505), (545, 625)]] +
         [(260, 350, h, b, 0.75) for (h, b) in [(65, 140), (185, 262), (425, 505), (545, 625)]] +
         [(95, 355, 290, 352, 0.0)])
_WP = _w(540, 784, D, [(300, 378, h, b, 0.4) for (h, b) in [(78, 138), (198, 258), (320, 390), (438, 508), (555, 625)]])
# longues façades (136 baies) : trop de triangles pour des menuiseries complètes -> fenêtres simplifiées AUX VRAIES
# POSITIONS mesurées (baies creusées de 0,22 m, tableaux peints, photo au fond) ; menuiseries complètes sur la tête et le pignon
def _simples(lst, rel):
    out = []
    for o in lst:
        uc, zc = (o['u0'] + o['u1']) / 2, (o['z0'] + o['z1']) / 2
        base = ([r[4] for r in rel if r[0] <= uc <= r[2] and r[1] <= zc <= r[3]] or [0.0])[-1]   # sur une boîte / dans la loggia
        out.append((o['u0'], o['z0'], o['u1'], o['z1'], base - 0.22, 'f'))
    return out
SOL = [(0, 0)]; PL = []; RELIEFS = {}; OUVERTURES = {}; DALLES = []; x = 0.0
for k in range(NP):
    for (t, l) in (('avA', LA), ('avB', LB)):
        nom = '%s%d' % (t, k); PLANS[nom] = dict(tex=t, o=(x, 0), d=(1, 0), l=l, z0=0, z1=H)
        if t == 'avA':                                               # pile de balcons-boîtes en saillie (u 5,25 -> 7,95)
            RELIEFS[nom] = [(5.25, zx(b), 7.95, zx(h), 1.4) for (h, b) in [(98, 176), (251, 327), (400, 473), (544, 620), (690, 764)]]
            for yt in (213, 345, 478, 612, 745):                     # balconnets à lisses
                DALLES.append(dict(chemin=[(x + 0.65, 0), (x + 2.15, 0)], z=zx(yt), ep=0.15, saillie=0.45, plan=nom,
                                   gc=dict(h=0.95, style='tubes')))
            RELIEFS[nom] += _simples(_WA, RELIEFS[nom])
        else:                                                        # loggia à droite (u 4,35 -> 5,75) avec balcon
            RELIEFS[nom] = [(4.35, 3.6, 5.75, H - 0.6, -1.3)]
            for yt in (163, 258, 352, 447, 545):
                DALLES.append(dict(chemin=[(x + 4.35, 0), (x + 5.75, 0)], z=zx(yt, 700.0), ep=0.2, saillie=0.05, plan=nom,
                                   gc=dict(h=1.0, style='tubes')))
            RELIEFS[nom] += _simples(_WB, RELIEFS[nom])
        x += l; SOL.append((x, 0)); PL.append(nom)
SOL += [(L, YC), (L - C, D)]; PL += ['tete', 'tete']
import json as _js, os as _os
_f = 'C:/dev/game/assets/bourgonne/textures/barre_blanche/ar.ouv.json'
_DET_AR = _js.load(open(_f)) if _os.path.exists(_f) else []
for k in range(NR):                                                  # arrière : de droite (x = L - C) à gauche (x = 0)
    nom = 'ar%d' % k; x0 = L - (k + 1) * LR
    PLANS[nom] = dict(tex='ar', o=(L - k * LR, D), d=(-1, 0), l=LR, z0=0, z1=H)
    RELIEFS[nom] = [(0.35, zx(b, 700.0), 3.1, zx(h, 700.0), 1.3) for (h, b) in [(90, 165), (215, 290), (340, 412), (460, 530), (580, 640)]]
    # façade arrière (moins vue) : fenêtres simplifiées aux vraies positions détectées (baies creusées, tableaux peints)
    for d_ in _DET_AR:
        if d_['v0'] * H > 3.6 and d_['u0'] * LR > 3.2:
            RELIEFS[nom].append((d_['u0'] * LR, d_['v0'] * H, d_['u1'] * LR, d_['v1'] * H, -0.22, 'f'))
    for yt in (110, 235, 355, 478, 598):
        DALLES.append(dict(chemin=[(L - k * LR - 6.6, D), (L - k * LR - 7.2, D)], z=zx(yt, 700.0), ep=0.12, saillie=0.4,
                           plan=nom, gc=dict(h=0.95, style='tubes')))
# le pan coupé mange le début de la 1re travée arrière (C ~ 3,9 m < LR)
SOL2 = SOL + [(L - (k + 1) * LR, D) for k in range(NR)]
PL2 = PL + ['ar%d' % k for k in range(NR)] + ['pignon']
MURS = [dict(sol=SOL2, z0=0, z1=H, plans=PL2, toit=dict(z=H - 0.9))]
# tête : balcons filants qui tournent le pan coupé (garde-corps blancs à lisses)
import math as _m
def _conge(a, b, c, r, n=12):
    """chemin a -> b -> c avec l'angle en b arrondi (rayon r, n segments)."""
    a, b, c = [tuple(map(float, p)) for p in (a, b, c)]
    d1 = ((b[0] - a[0]), (b[1] - a[1])); l1 = _m.hypot(*d1); d1 = (d1[0] / l1, d1[1] / l1)
    d2 = ((c[0] - b[0]), (c[1] - b[1])); l2 = _m.hypot(*d2); d2 = (d2[0] / l2, d2[1] / l2)
    th = _m.acos(max(-1, min(1, d1[0] * d2[0] + d1[1] * d2[1]))); t = r * _m.tan(th / 2)
    p1 = (b[0] - d1[0] * t, b[1] - d1[1] * t); p2 = (b[0] + d2[0] * t, b[1] + d2[1] * t)
    pts = []
    for i in range(n + 1):                                   # Bézier quadratique p1 -> b -> p2 (proche de l'arc)
        s_ = i / n; pts.append(((1 - s_) ** 2 * p1[0] + 2 * s_ * (1 - s_) * b[0] + s_ * s_ * p2[0],
                                (1 - s_) ** 2 * p1[1] + 2 * s_ * (1 - s_) * b[1] + s_ * s_ * p2[1]))
    return [a] + pts + [c]
TETE = _conge((L, D * (125 - 89) / 227), (L, YC), (L - C, D), 2.0)
DALLES += [dict(chemin=TETE, z=Zt(y), ep=0.5, saillie=1.5, plan='tete', gc=dict(h=1.05, style='tubes'))
           for y in (1008, 961, 913, 866, 819)]
DALLES.append(dict(chemin=TETE, z=H, ep=0.45, saillie=1.5, plan='tete'))            # auvent de toit de la tête
OUVERTURES.update(tete=dict(auto=False, ajouter=_WT), pignon=dict(auto=False, ajouter=_WP))
OBJETS = [('boite', L - 9.0, 3.5, 4.5, 3.0, H - 0.9, 2.2), ('boite', 3.0, 4.0, 4.0, 3.0, H - 0.9, 1.6),
          ('boite', L - 16.0, 6.0, 1.2, 0.8, H - 0.9, 0.9, 'blanc'), ('boite', 20.0, 5.0, 3.0, 3.0, H - 0.9, 2.0)]
# têtes des piles de balcons qui dépassent du toit (silhouette en redents de la grande vue)
for k in range(NP):
    OBJETS.append(('boite', k * (LA + LB) + 5.25, -1.4, 2.7, 3.2, H - 0.9, 1.8))
HEROS = 'd'
