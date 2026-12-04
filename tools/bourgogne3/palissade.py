"""Bourgogne 3 (2026-11-27, #6) : la clôture métal grillagée #1 d'hier remplacée par une palissade de chantier pleine
(l'utilisateur : « le mur en métal ne doit pas être un grillage mais un mur comme celui utilisé dans les travaux : utilise
celui qui est sur rangée chantier, et un peu haut »).
  - tôle à graffitis et affiches de la rangée chantier de Codex (assets/bourgogne3/tex/palissade.jpg, copie de
    ilot_residentiel_chantier_v2_3_3d_v2_palissade.jpg : 4 panneaux sur 2 rangs ; une tuile = 12 m x 3 m) côté rue,
    tôle galvanisée unie côté terrain ; 3 m de haut, posée sur le sol (même tracé fermé que la clôture d'hier :
    assets/bourgogne3/palissade_6.json, tools/bourgogne3/placer.py) ;
  - poteaux métal tous les 2,5 m et jambes de force côté terrain, lisse haute ;
  - portail à deux battants (6 m) de la même tôle dans un cadre acier, au milieu du côté le plus à l'est (boulevard), comme
    le portail de la clôture d'hier.
GLB en coordonnées du monde -> assets/bourgogne3/palissade_6.glb.
    blender -b --python tools/bourgogne3/palissade.py"""
import sys; sys.path.insert(0, 'C:/dev/game/tools/bourgogne_retouches')
import bpy, json
import numpy as np
from commun import mat, Geo, W, UP, exporter, R
P = json.load(open(R / 'assets/bourgogne3/palissade_6.json')); Z0 = P['sol']; H = P['haut']
bpy.ops.wm.read_factory_settings(use_empty=True)
M = {'tole': mat('pal_tole_graffitis', (255, 255, 255), .55, .35, tex=R / 'assets/bourgogne3/tex/palissade.jpg'),
     'dos': mat('pal_tole_dos', (150, 154, 156), .5, .6), 'acier': mat('pal_acier', (95, 98, 100), .45, .7)}
g = Geo(M, {'tole': (12., 3.), 'dos': (2., 2.), 'acier': (1., 1.)})
C = [np.array(p, float) for p in P['chemin']]; n_ = len(C); cen = np.mean(C, 0); TU = 12.0
cotes = [(i, C[i], C[(i + 1) % n_]) for i in range(n_)]
ip = max(cotes, key=lambda c: (c[1][0] + c[2][0]) / 2)[0]                          # côté du portail (le plus à l'est)
LG = 6.0; s_cum = 0.0
def panneau(a, b, s0, ext):
    """tôle de a à b (carte), face photo vers ext (normale extérieure), u continu le long du tracé (s0 = abscisse de a)"""
    L = np.linalg.norm(b - a); A0, B0 = W(a, Z0 - 0.05), W(b, Z0 - 0.05); A1, B1 = W(a, Z0 + H), W(b, Z0 + H)
    e = np.array([ext[0], -ext[1], 0]) * 0.015
    u0, u1 = s0 / TU, (s0 + L) / TU
    tB = (B0 - A0) / L; droite = np.cross(-np.array([ext[0], -ext[1], 0]), np.array([0, 0, 1.0]))
    if np.dot(tB, droite) < 0: u0, u1 = -u0, -u1                                 # (texte lisible de la rue : u vers la droite du passant)
    f = [A0 + e, B0 + e, B1 + e, A1 + e]; uv = [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]
    nz = np.cross(f[1] - f[0], f[3] - f[0])
    if np.dot(nz, e) < 0: f, uv = f[::-1], uv[::-1]
    g.face('tole', f, uv)
    f2 = [A0 - e, B0 - e, B1 - e, A1 - e]
    if np.dot(np.cross(f2[1] - f2[0], f2[3] - f2[0]), -e) < 0: f2 = f2[::-1]
    g.face('dos', f2)
for i, a, b in cotes:
    L = np.linalg.norm(b - a); t = (b - a) / L; n = np.array([t[1], -t[0]])
    if np.dot((a + b) / 2 - cen, n) < 0: n = -n                                      # (n vers la rue)
    morceaux = [(0.0, L)] if i != ip else [(0.0, L / 2 - LG / 2 - 0.15), (L / 2 + LG / 2 + 0.15, L)]
    for m0, m1 in morceaux:
        panneau(a + t * m0, a + t * m1, s_cum + m0, n)
        g.boite('acier', W(a + t * m0 - n * 0.04, Z0 + H - 0.05), W(a + t * m1 - n * 0.04, Z0 + H - 0.05), UP, 0.05, 0.08)   # lisse haute
        for s in np.arange(m0, m1 + 0.01, 2.5):                                    # poteaux + jambes de force (côté terrain)
            p = a + t * min(s, m1) - n * 0.06
            g.boite('acier', W(p, Z0 - 0.1), W(p, Z0 + H + 0.05), np.array([t[0], -t[1], 0]), 0.07, 0.07)
            g.boite('acier', W(p, Z0 + H * 0.7), W(p - n * 1.1, Z0), np.array([t[0], -t[1], 0]), 0.05, 0.05)
    if i == ip:                                                                    # portail à deux battants
        s0, s1 = L / 2 - LG / 2, L / 2 + LG / 2
        for sp in (s0 - 0.08, s1 + 0.08):
            p = a + t * sp; g.boite('acier', W(p, Z0 - 0.1), W(p, Z0 + H + 0.25), np.array([t[0], -t[1], 0]), 0.16, 0.16)
        for v0, v1 in ((s0 + 0.02, L / 2 - 0.02), (L / 2 + 0.02, s1 - 0.02)):
            panneau(a + t * v0, a + t * v1, s_cum + v0 + 3.0, n)                  # (décalé : pas le même dessin que la tôle voisine)
            p0, p1 = a + t * v0 + n * 0.03, a + t * v1 + n * 0.03
            for z in (0.05, H - 0.05, H / 2):
                g.boite('acier', W(p0, Z0 + z), W(p1, Z0 + z), UP, 0.06, 0.08)
            for v in (v0 + 0.04, v1 - 0.04):
                q = a + t * v + n * 0.03; g.boite('acier', W(q, Z0), W(q, Z0 + H), np.array([t[0], -t[1], 0]), 0.08, 0.06)
            g.boite('acier', W(a + t * (v0 + 0.1) + n * 0.03, Z0 + 0.1), W(a + t * (v1 - 0.1) + n * 0.03, Z0 + H - 0.1), UP, 0.04, 0.04)   # écharpe
    s_cum += L
g.objets('palissade6_'); exporter(R / 'assets/bourgogne3/palissade_6.glb')
