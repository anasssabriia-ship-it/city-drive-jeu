"""Tour de bureaux blanche (2026-12-04, l'utilisateur : « génère ces deux bâtiments », vue de trois-quarts
assets/bureaux_blancs/source/reference.png). Reconstruction en géométrie propre (kit de façades) :
  - trois blocs empilés et décalés comme sur l'image : socle R+3 (rez-de-chaussée 4,3 m), bloc médian de 4 niveaux en
    léger débord (avant et droite), attique de 3 niveaux en retrait avec un pan coupé à l'avant droit ;
  - bardage de panneaux blancs en modules verticaux de 1,4 m (texture panneau_blanc à joints fins) ;
  - fenêtres étroites verticales (1,05 m) en vrai verre, d'un ou deux niveaux, en quinconce par colonne de modules
    (motif fixe, graine 7) ; plus serrées dans l'attique ;
  - hall d'entrée vitré au centre de la façade avant (verre transparent, hall de l'image au fond, portes, plantes en pot) ;
  - socle en pierre grise, toit-terrasse avec acrotère.
    blender -b --python assets/bureaux_blancs/kit/bureaux.py -- <sortie.glb>"""
import bpy, sys, math, random
sys.path.insert(0, 'C:/dev/game/tools/facade_kit')
import kit as K
OUT = sys.argv[sys.argv.index('--') + 1]; D_ = 'C:/dev/game/assets/bureaux_blancs/'
k = K.Kit('bureaux_blancs')
k.mur('panneau', (1.0, 1.0, 1.0), texture='panneau_blanc', taille=(1.4, 1.7))
k.mur('socle', (0.62, 0.62, 0.6), texture='pierre', taille=(1.5, 1.0))
k.mur('toit', (0.66, 0.65, 0.62), texture='toit', taille=4.0, patine=False)
k.verre('verre', (0.035, 0.06, 0.07)); k.couleur('cadre', (0.42, 0.44, 0.46), rough=0.35, metal=0.7)
k.couleur('alu', (0.55, 0.56, 0.58), rough=0.3, metal=0.85); k.couleur('pot', (0.92, 0.92, 0.9), rough=0.5); k.couleur('plante', (0.1, 0.32, 0.08), rough=0.9)
k.couleur('glace', (0.55, 0.7, 0.72), rough=0.03, coat=0.6)
gm = k.mats['glace'][0]; gm.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.2
try: gm.surface_render_method = 'BLENDED'
except Exception: gm.blend_method = 'BLEND'
k.image('hall', D_ + 'kit/hall.jpg', rough=0.8, emission=0.2)
RDC, ET = 4.3, 3.3
def z_niv(n): return 0.0 if n == 0 else RDC + (n - 1) * ET
MOD = 1.4; FW = 1.05
rng = random.Random(7)
def motif(ncol, n0, n1, dense):
    """Fenêtres en quinconce régulier (comme l'image) : chaque colonne de modules a une fenêtre à presque tous les niveaux ;
    un niveau sur trois est sauté, décalé d'un niveau à chaque colonne (diagonales) ; certaines baies couvrent deux niveaux."""
    out = []
    for c in range(ncol):
        n = n0
        while n < n1:
            saut = (n + c) % 3 == 0 and not (dense and c % 2)
            if saut: n += 1; continue
            haute = (n + 2 * c) % 5 == 0 and n + 1 < n1 and (n + 1 + c) % 3 != 0
            z0 = z_niv(n) + (0.15 if n else 0.6); z1 = z_niv(n + (2 if haute else 1)) - 0.1
            out.append((c * MOD + (MOD - FW) / 2, z0, c * MOD + (MOD + FW) / 2, z1))
            n += 2 if haute else 1
    return out
def bloc(x0, y0, x1, y1, n0, n1, dense=False, entree=False, coupe=None):
    """Bloc de niveaux n0..n1 (exclu) sur l'emprise rectangulaire ; coupe = pan coupé (dx, dy) à l'angle avant droit."""
    za, zb = z_niv(n0), z_niv(n1)
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)] if not coupe else [(x0, y0), (x1 - coupe[0], y0), (x1, y0 + coupe[1]), (x1, y1), (x0, y1)]
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]; L = math.dist(a, b); d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        ncol = int(L / MOD); marge = (L - ncol * MOD) / 2
        F = [(u0 + marge, z0, u1 + marge, z1) for (u0, z0, u1, z1) in motif(ncol, n0, n1, dense) if z0 >= za and z1 <= zb]
        if entree and i == 0:                                                 # hall d'entrée au centre de la façade avant
            hu0, hu1 = L / 2 - 2.6, L / 2 + 2.6
            F = [f for f in F if not (f[0] < hu1 + 0.3 and f[2] > hu0 - 0.3 and f[1] < RDC)]
            F.append((hu0, 0.0, hu1, RDC - 0.5))
        k.mur_perce(a, d, L, za, zb, [f[:4] for f in F], 'panneau')
        for (u0, z0, u1, z1) in F:
            if entree and i == 0 and z0 == 0.0 and u1 - u0 > 4:
                o = a; c_ = lambda u, z, w: K.Kit.P(o, d, u, z, w); pr = 0.35
                for q in ([c_(u1, z1, 0), c_(u0, z1, 0), c_(u0, z1, -pr), c_(u1, z1, -pr)], [c_(u0, z1, 0), c_(u0, z0, 0), c_(u0, z0, -pr), c_(u0, z1, -pr)], [c_(u1, z0, 0), c_(u1, z1, 0), c_(u1, z1, -pr), c_(u1, z0, -pr)]):
                    k.face(q, 'panneau')
                k.quad(o, d, u0, z0, u1, z1, -3.0, 'hall', uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                k.quad(o, d, u0, z0, u1, z1, -pr, 'glace')
                for u in [u0 + (u1 - u0) * j / 4 for j in range(5)]: k.boite(o, d, u - 0.04, z0, u + 0.04, z1, -pr - 0.02, -pr + 0.05, 'alu')
                k.boite(o, d, u0, 2.4, u1, 2.48, -pr - 0.02, -pr + 0.05, 'alu')
                for side in (-1, 1):                                          # flancs du hall (profondeur 3 m)
                    uu = u0 if side < 0 else u1
                    k.quad(K.Kit.P(o, d, uu, 0, -3.0)[:2], (d[1] * side * -1, -d[0] * side * -1) if False else (-d[1] * side, d[0] * side), 0, z0, 3.0 - pr, z1, 0, 'socle')
                for uu in (u0 + 0.6, u1 - 0.6):                               # plantes en pot
                    p = K.Kit.P(o, d, uu, 0, -0.9); k.boite((p[0] - 0.25, p[1] - 0.25), (1, 0), 0, 0, 0.5, 0.6, -0.5, 0, 'pot')
                    k.boite((p[0] - 0.3, p[1] - 0.3), (1, 0), 0, 0.6, 0.6, 1.5, -0.6, 0, 'plante')
                continue
            k.fenetre(a, d, u0, z0, u1, z1, 'panneau', prof=0.16, nv=0, nh=1 if z1 - z0 > 4 else 0, cadre='cadre', ep=0.045, appui=False)
    # nez de dalle entre blocs + toit
    k.prisme(pts, zb - 0.05, zb + 0.12, 'panneau', haut=True, bas=True)
    return pts
W, P = 20.0, 15.0
x0, y0 = -W / 2, 0.0
bloc(x0, y0, x0 + W, y0 + P, 0, 4, entree=True)
bloc(x0 - 0.15, y0 - 0.5, x0 + W + 0.5, y0 + P, 4, 7)
pts = bloc(x0 + 0.3, y0 + 0.9, x0 + W - 0.4, y0 + P - 0.2, 7, 10, dense=True, coupe=(4.2, 2.0))
zt = z_niv(10)
PENTE = 1.3                                                                   # haut légèrement incliné (plus haut à gauche, comme la photo)
zh = lambda x: zt + 1.0 + PENTE * (x0 + W - x) / W
k.face([(x, y, zt + 0.12) for (x, y) in pts], 'toit')
for i in range(len(pts)):                                                     # acrotère
    a, b = pts[i], pts[(i + 1) % len(pts)]; L = math.dist(a, b); d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    n_ = (d[1], -d[0]); ai = (a[0] - 0.25 * n_[0], a[1] - 0.25 * n_[1]); bi = (b[0] - 0.25 * n_[0], b[1] - 0.25 * n_[1])   # acrotère en pente
    k.face([(a[0], a[1], zt), (b[0], b[1], zt), (b[0], b[1], zh(b[0])), (a[0], a[1], zh(a[0]))], 'panneau')
    k.face([(bi[0], bi[1], zt), (ai[0], ai[1], zt), (ai[0], ai[1], zh(a[0])), (bi[0], bi[1], zh(b[0]))], 'panneau')
    k.face([(a[0], a[1], zh(a[0])), (b[0], b[1], zh(b[0])), (bi[0], bi[1], zh(b[0])), (ai[0], ai[1], zh(a[0]))], 'panneau')
k.boite((x0 - 0.1, y0), (1, 0), 0, 0, W + 0.2, 0.25, -P, 0.12, 'socle', ('avant', 'haut', 'g', 'dr'))          # socle en pierre
k.boite((x0 + 5, P - 6), (1, 0), 0, zt, 4.0, zt + 2.6, -3.0, 0, 'panneau')                                       # édicule technique
k.patiner(sol=0.0, pied=(0.9, 1.0), coulure=0.96)
k.exporter(OUT)
