"""Bourgogne 3 (2026-11-27, #5) : école à la place de l'immeuble vitré bleu gardé derrière le mur #19, et mur d'enceinte
BLANC plein (l'utilisateur : « supprime le bâtiment qui existe et mets comme une école, bâtiment blanc simple, comme sur cette
photo ; le mur doit être blanc et un peu haut » + capture 2026-11-27 004247 : mur d'enceinte blanc plein le long du
trottoir, portail vert, derrière un bâtiment bas blanc à bandeau brun, palmiers).
  - mur : chemin de assets/bourgogne3/ecole_5.json (tools/bourgogne3/placer.py : celui du mur #19 d'hier, retours prolongés
    jusqu'aux angles de l'école) ; enduit blanc 3 m, couvertine, pilastres tous les ~4 m ; PAS de grilles ;
  - portail vert à deux battants (6 m, cadre + barreaudage + tôle pleine en bas), piliers plus forts, au même endroit que le
    portail bleu du lycée de #19 (rien d'écrit) ;
  - école : bâtiment R+1 (7,9 m à l'acrotère), 16,5 m x ~48 m, façade principale vers la cour (est) : enduit blanc,
    bandeau brun à lames (bois_brun) sous les fenêtres de l'étage, fenêtres régulières (vitrage sombre, cadre blanc,
    appui), entrée vitrée sous auvent, toit plat (chape grise) ; fenêtres aussi sur les autres côtés.
GLB en coordonnées du monde (repère identité) -> assets/bourgogne3/mur_5.glb et assets/bourgogne3/ecole_5.glb.
    blender -b --python tools/bourgogne3/ecole.py"""
import sys; sys.path.insert(0, 'C:/dev/game/tools/bourgogne_retouches')
import bpy, json
import numpy as np
from commun import mat, Geo, W, UP, exporter, R
P = json.load(open(R / 'assets/bourgogne3/ecole_5.json')); Z0 = P['sol']; TX = R / 'assets/bourgogne3/tex'
H = P['haut_mur']
def nouveau():
    bpy.ops.wm.read_factory_settings(use_empty=True)
# ------------------------------------------------------------------------------------------------ mur + portail
nouveau()
M = {'blanc': mat('ec_enduit_blanc', (255, 255, 255), .9, tex=TX / 'enduit_blanc.jpg'), 'chape': mat('ec_couvertine', (205, 203, 196), .85),
     'vert': mat('ec_portail_vert', (40, 105, 62), .45, .6), 'beton': mat('ec_seuil', (160, 158, 150), .9)}
g = Geo(M, {'blanc': (4., 4.), 'chape': (1., 1.), 'vert': (1., 1.), 'beton': (2., 2.)})
C = [np.array(p, float) for p in P['chemin']]; PG = np.array(P['portail']); LG = 6.0
def plein(a, b):
    t = (b - a) / np.linalg.norm(b - a); L = np.linalg.norm(b - a)
    g.mur('blanc', a, b, Z0 - 0.2, Z0 + H, 0.3)
    g.mur('chape', a - t * 0.05, b + t * 0.05, Z0 + H, Z0 + H + 0.08, 0.42)
    k = max(1, round(L / 4.0))
    for i in range(k + 1):
        c = a + (b - a) * i / k; g.mur('blanc', c - t * 0.25, c + t * 0.25, Z0 - 0.2, Z0 + H + 0.15, 0.5)
for i in range(len(C) - 1):
    a, b = C[i], C[i + 1]; L = np.linalg.norm(b - a); t = (b - a) / L; s = float(np.dot(PG - a, t)); h_ = abs(np.cross(t, PG - a))
    if h_ < 1.0 and 0 < s < L:                                                   # côté du portail
        s0, s1 = s - LG / 2, s + LG / 2
        plein(a, a + t * (s0 - 0.35)); plein(a + t * (s1 + 0.35), b)
        for sp in (s0 - 0.35, s1 + 0.35):                                          # piliers du portail
            c = a + t * sp; g.mur('blanc', c - t * 0.35, c + t * 0.35, Z0 - 0.2, Z0 + H + 0.5, 0.7)
            g.mur('chape', c - t * 0.42, c + t * 0.42, Z0 + H + 0.5, Z0 + H + 0.6, 0.84)
        g.mur('beton', a + t * s0, a + t * s1, Z0 - 0.2, Z0 + 0.03, 0.5)           # seuil
        HG = H - 0.2
        for v0, v1 in ((s0 + 0.03, s - 0.02), (s + 0.02, s1 - 0.03)):              # deux battants
            p0, p1 = a + t * v0, a + t * v1
            for z in (0.08, 1.1, HG):                                              # traverses
                g.mur('vert', p0, p1, Z0 + z - 0.04, Z0 + z + 0.04, 0.06)
            for v in (v0 + 0.03, v1 - 0.03): q = a + t * v; g.mur('vert', q - t * 0.03, q + t * 0.03, Z0 + 0.05, Z0 + HG + 0.04, 0.06)
            g.mur('vert', p0, p1, Z0 + 0.12, Z0 + 1.06, 0.025)                    # tôle pleine en bas
            for v in np.arange(v0 + 0.14, v1 - 0.08, 0.13):                        # barreaux
                q = a + t * v; g.mur('vert', q - t * 0.012, q + t * 0.012, Z0 + 1.1, Z0 + HG + 0.1, 0.024)
    else:
        plein(a, b)
g.objets('mur5_'); exporter(R / 'assets/bourgogne3/mur_5.glb')
# ------------------------------------------------------------------------------------------------ école
nouveau()
M = {'blanc': mat('ec_enduit_blanc', (255, 255, 255), .9, tex=TX / 'enduit_blanc.jpg'), 'brun': mat('ec_bandeau_brun', (255, 255, 255), .8, tex=TX / 'bois_brun.jpg'),
     'verre': mat('ec_vitrage', (52, 64, 72), .12, .3), 'cadre': mat('ec_cadre', (238, 238, 234), .5), 'toit': mat('ec_toit', (150, 148, 142), .95),
     'appui': mat('ec_appui', (200, 196, 186), .8)}
g = Geo(M, {'blanc': (4., 4.), 'brun': (2., 2.), 'verre': (1., 1.), 'cadre': (1., 1.), 'toit': (3., 3.), 'appui': (1., 1.)})
E = [np.array(p, float) for p in P['ecole']]; u = np.array(P['u']); w = np.array(P['w'])
HT, HA = 7.3, 7.9                                                                  # toit, acrotère
cen = np.mean(E, 0)
for i in range(4):                                                                 # murs extérieurs (boîte pleine, épaisseur 0,4)
    a, b = E[i], E[(i + 1) % 4]; g.mur('blanc', a, b, Z0 - 0.2, Z0 + HA, 0.4)
    t = (b - a) / np.linalg.norm(b - a); n = np.array([t[1], -t[0]])
    if np.dot(cen - (a + b) / 2, n) > 0: n = -n                                    # (n vers l'extérieur)
    L = np.linalg.norm(b - a)
    g.mur('brun', a + n * 0.32 - t * 0.12, b + n * 0.32 + t * 0.12, Z0 + 3.35, Z0 + 4.45, 0.24)    # bandeau brun (plancher / allège)
    g.mur('appui', a + n * 0.3 - t * 0.1, b + n * 0.3 + t * 0.1, Z0 + HA - 0.06, Z0 + HA + 0.04, 0.5)  # couvertine
    k = int((L - 2.0) // 3.4)
    for j in range(k):
        s = (L - k * 3.4) / 2 + 1.7 + j * 3.4
        for z0, hh in ((1.0, 1.55), (4.6, 1.5)):
            if i == 0 and z0 < 2 and abs(s - L / 2) < 3.0: continue               # (entrée au milieu de la façade est)
            c = a + t * s + n * 0.21
            g.mur('verre', c - t * 0.85, c + t * 0.85, Z0 + z0, Z0 + z0 + hh, 0.03)
            for dz in (z0 - 0.06, z0 + hh): g.mur('cadre', c - t * 0.93 + n * 0.02, c + t * 0.93 + n * 0.02, Z0 + dz, Z0 + dz + 0.06, 0.05)
            for dt in (-0.9, 0.0, 0.9): q = c + t * dt + n * 0.02; g.mur('cadre', q - t * 0.03, q + t * 0.03, Z0 + z0, Z0 + z0 + hh, 0.05)
            g.mur('appui', c - t * 0.98 + n * 0.08, c + t * 0.98 + n * 0.08, Z0 + z0 - 0.12, Z0 + z0 - 0.05, 0.2)
    if i == 0:                                                                     # entrée vitrée + auvent
        c = a + t * L / 2 + n * 0.21
        g.mur('verre', c - t * 1.6, c + t * 1.6, Z0, Z0 + 2.7, 0.03)
        for dt in (-1.6, -0.8, 0.0, 0.8, 1.6): q = c + t * dt + n * 0.02; g.mur('cadre', q - t * 0.04, q + t * 0.04, Z0, Z0 + 2.7, 0.06)
        g.mur('cadre', c - t * 1.64 + n * 0.02, c + t * 1.64 + n * 0.02, Z0 + 2.7, Z0 + 2.8, 0.06)
        q = c + n * 1.1; g.mur('blanc', q - t * 2.6, q + t * 2.6, Z0 + 3.0, Z0 + 3.25, 2.2)
g.sol('toit', [tuple(p) for p in E], Z0 + HT)
g.objets('ecole5_'); exporter(R / 'assets/bourgogne3/ecole_5.glb')
