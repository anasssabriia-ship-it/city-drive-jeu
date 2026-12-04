"""#1 (2026-11-26, l'utilisateur : « une clôture en métal comme celle qu'on utilisait avec le motif végétal, sauf que cette
fois sans motif et en métal ») : même gabarit que tools/grillage_foret/build.py (soubassement béton 0,5 m + couvertine,
barreaux 20 mm tous les 11 cm, poteaux 60 x 60 tous les 2,5 m sur platines, deux lisses plates), mais barreaux DROITS
et acier galvanisé gris (léger reflet), hauteur totale ~2,4 m, sur le pourtour fermé du polygone #1 ; portail à deux
battants (5 m) du même métal au milieu du côté est (le plus long sur le boulevard), soubassement interrompu, seuil béton.
    blender -b --python tools/bourgogne_retouches/cloture_metal.py  ->  assets/bourgogne_retouches/cloture_metal.glb"""
import sys; sys.path.insert(0, 'C:/dev/game/tools/bourgogne_retouches')
import bpy
from commun import *
bpy.ops.wm.read_factory_settings(use_empty=True)
TX = R / 'assets/models_touche_claude/grillage_vert_paysager/textures'
M = {'beton': mat('cm_beton_soubassement', (220, 218, 210), .85, tex=TX / 'beton_soubassement.jpg'),
     'acier': mat('cm_acier_galvanise', (168, 172, 174), .38, .75)}
g = Geo(M, {'beton': (2., 2.), 'acier': (1., 1.)})
P = poly(1, tol=.8); H, T, F = .5, .25, 1.82          # soubassement, son épaisseur, hauteur de grille (total ~2,4 m)
n = len(P)
# portail : côté le plus long qui touche le boulevard (côté est : x moyen le plus grand)
cotes = [(i, P[i], P[(i + 1) % n]) for i in range(n)]
ip, pa, pb = max(cotes, key=lambda c: (c[1][0] + c[2][0]) / 2)
Lp = np.linalg.norm(pb - pa); LG = 5.0; s_g0, s_g1 = Lp / 2 - LG / 2, Lp / 2 + LG / 2
print('portail sur le côté', ip, pa.round(1), pb.round(1), '%.1f m' % Lp)
for i, a, b in cotes:
    L = np.linalg.norm(b - a); t = (b - a) / L; side = np.array([t[0], -t[1], 0])
    morceaux = [(0, L)] if i != ip else [(0, s_g0 - .1), (s_g1 + .1, L)]
    for s0, s1 in morceaux:
        A, Bp = a + t * s0, a + t * s1
        for (h0, h1, w) in ((-.2, H, T), (H, H + .02, T + .02)):
            g.boite('beton', W(A, (h0 + h1) / 2), W(Bp, (h0 + h1) / 2), UP, w, h1 - h0)
        for z in (H + .2, H + F - .12):                                   # lisses plates
            g.boite('acier', W(A, z), W(Bp, z), UP, .012, .045)
        for s in np.arange(s0 + .055, s1 - .02, .11):                       # barreaux droits
            if abs(s / 2.5 - round(s / 2.5)) * 2.5 < .05: continue
            p = a + t * s; g.boite('acier', W(p, H + .02), W(p, H + F), side, .02, .02, bouts=False)
            g.face('acier', [W(p, H + F) + np.array(q) for q in ((-.012, 0, 0), (0, -.012, .03), (.012, 0, 0), (0, .012, .03))][:3])   # pointe
    for s in list(np.arange(0, L - .3, 2.5)):                               # poteaux + platines
        if i == ip and s_g0 - .3 < s < s_g1 + .3: continue
        p = a + t * s
        g.boite('acier', W(p, H), W(p, H + F + .1), side, .06, .06)
        g.boite('acier', W(p, H + .02), W(p, H + .032), side, .16, .16)
        g.boite('acier', W(p, H + F + .1), W(p, H + F + .12), side, .08, .08)  # chapeau
# portail : deux piliers 15 x 15, deux battants (cadre 60 x 40, barreaux 20 mm / 11 cm, traverse, tôle basse), seuil
a, b = pa, pb; t = (b - a) / Lp; side = np.array([t[0], -t[1], 0]); HG = H + F
for s in (s_g0 - .1, s_g1 + .1):
    p = a + t * s; g.boite('acier', W(p, 0), W(p, HG + .25), side, .15, .15); g.boite('acier', W(p, HG + .25), W(p, HG + .28), side, .2, .2)
A_, B_ = a + t * (s_g0 - .02), a + t * (s_g1 + .02)
g.boite('beton', W(A_, -.09), W(B_, -.09), UP, .4, .2)                     # seuil
for v0, v1 in ((s_g0 + .03, Lp / 2 - .015), (Lp / 2 + .015, s_g1 - .03)):
    p0, p1 = a + t * v0, a + t * v1
    for z in (.1, 1.05, HG):                                               # traverses du cadre
        g.boite('acier', W(p0, z), W(p1, z), UP, .04, .06)
    for v in (v0 + .02, v1 - .02):                                         # montants du cadre
        q = a + t * v; g.boite('acier', W(q, .07), W(q, HG + .03), side, .06, .04)
    q0, q1 = a + t * (v0 + .04), a + t * (v1 - .04)
    g.boite('acier', W((q0 + q1) / 2, .13), W((q0 + q1) / 2, 1.02), side, .015, np.linalg.norm(q1 - q0))   # tôle basse
    for v in np.arange(v0 + .12, v1 - .08, .11):                           # barreaux + pointes
        q = a + t * v; g.boite('acier', W(q, 1.02), W(q, HG + .12), side, .02, .02, bouts=False)
        g.face('acier', [W(q, HG + .12) + np.array(d) for d in ((-.014, 0, 0), (0, 0, .05), (.014, 0, 0))])
    if v0 < Lp / 2:                                                        # serrure / poignée sur le battant gauche
        q = a + t * (v1 - .05); g.boite('acier', W(q, 1.0), W(q, 1.2), side, .08, .1)
g.objets('cloture_metal_')
exporter(OUT / 'cloture_metal.glb')
