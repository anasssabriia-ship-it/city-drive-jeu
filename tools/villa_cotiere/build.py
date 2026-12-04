"""Villa côtière (planche de l'utilisateur, 2026-11-07) : modèle de référence des zones villa.
    blender -b --python tools/villa_cotiere/build.py [-- --rendus]
Tout ce qui se voit de la rue suit la planche (vue héros = autorité) : mur sable à piliers et chaperons, bout blanc
à balustrade, haies taillées au-dessus du mur, massifs mixtes devant, gros buisson rond, auvent blanc de l'entrée,
pin de Norfolk sur le trottoir, palmiers des Canaries, lampadaire bleu, poteau bois, trottoir terre cuite, villa
blanche à corniche épaisse. L'intérieur n'est pas modélisé (murs blancs et fenêtres).
Repère : x le long de la rue de devant (0 = bout gauche du mur, 28 = angle), y vers l'intérieur (0 = face rue du mur
de devant ; rue de côté le long de x = 28), z 0 = chaussée, trottoir 0.16, jardin 0.45, sol de la villa 1.0.
Sorties : assets/villa_cotiere/villa_cotiere.glb (sans palmiers ni pin), villa_cotiere.plantes.json (palmiers, pin),
assets/plants/palmier_canaries.glb, assets/plants/pin_norfolk.glb ; rendus : comparaisons/villa_cotiere_<date>/."""
import bpy, math, random, sys, json
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import kit
from kit import Mesh, mat, add_box, wall, balustrade, planter, shrub_row, lumpy, hedge, offset_poly

ROOT = kit.ROOT
OUT = ROOT / 'assets/villa_cotiere'; OUT.mkdir(parents=True, exist_ok=True)
RENDUS = '--rendus' in sys.argv
rng = random.Random(2026)

bpy.ops.wm.read_factory_settings(use_empty=True)
COLL = {}
def coll(name):
    if name not in COLL:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); COLL[name] = c
    return COLL[name]

# --------------------------------------------------------------------------------------------------- matériaux
STUC = mat('stuc_blanc', 'r_stuc.jpg', normal='r_stuc_n.jpg', orm='r_stuc_orm.jpg')
SABLE = mat('enduit_sable', 'r_sable.jpg', normal='r_sable_n.jpg', orm='r_sable_orm.jpg', nstrength=1.3)
CHAP = mat('chaperon', 'r_chaperon.jpg', normal='r_chaperon_n.jpg', orm='r_chaperon_orm.jpg')
TERRE = mat('terre_cuite', 'r_terre_cuite.jpg', normal='r_terre_cuite_n.jpg', orm='r_terre_cuite_orm.jpg')
GAZON = mat('gazon', 'gazon.jpg', rough=0.95)
HAIE = mat('haie', 'haie_coeur.jpg', rough=0.9, normal='haie_coeur_n.jpg')
MIXTE = mat('massif_mixte', 'massif_mixte_coeur.jpg', rough=0.9, normal='massif_mixte_coeur_n.jpg')
ROUGE = mat('massif_rouge', 'buisson_rond_coeur.jpg', rough=0.9, normal='buisson_rond_coeur_n.jpg')   # (coeur vert, frange bronze)
BOULE = mat('buisson_rond', 'buisson_rond_coeur.jpg', rough=0.9, normal='buisson_rond_coeur_n.jpg')
BAS = mat('massif_bas', 'massif_bas_coeur.jpg', rough=0.9, normal='massif_bas_coeur_n.jpg')
RIDEAUX = mat('fenetre_rideaux', 'fenetre_rideaux.jpg', rough=0.3)
ETROITE = mat('fenetre_etroite', 'fenetre_etroite2.jpg', rough=0.25)
VITRE = mat('vitre_sombre', color=(0.035, 0.045, 0.05), rough=0.08)
CADRE = mat('cadre_sombre', color=(0.06, 0.06, 0.06), rough=0.5)
TERRE_BAC = mat('terre_bac', 'r_terre.jpg', normal='r_terre_n.jpg', orm='r_terre_orm.jpg')
BORDURE = mat('bordure_grise', 'r_bordure.jpg', normal='r_bordure_n.jpg', orm='r_bordure_orm.jpg')
BLANC = mat('bordure_blanche', 'r_bordure_blanche.jpg', normal='r_bordure_blanche_n.jpg', orm='r_bordure_blanche_orm.jpg')
ROUTE = mat('route', color=(0.11, 0.11, 0.115), rough=0.9)
BLEU = mat('lampadaire_bleu', color=(0.10, 0.38, 0.60), rough=0.45, metal=0.3)
TETE = mat('lampadaire_tete', color=(0.55, 0.56, 0.56), rough=0.4, metal=0.4)
LUMIERE = mat('lampadaire_lumiere', color=(1.0, 0.95, 0.8), emit=(1.0, 0.9, 0.7))
BOIS = mat('poteau_bois', color=(0.24, 0.17, 0.12), rough=0.9)
PORTAIL = mat('portail', 'r_metal.jpg', normal='r_metal_n.jpg', orm='r_metal_orm.jpg', metal=1.0)
ALLEE = mat('allee_beige', 'r_beige.jpg', normal='r_beige_n.jpg', orm='r_beige_orm.jpg')
kit.GRIME = (mat('salissure_pied', 'salissure_pied.png', blend=True, rough=1.0), mat('coulures', 'coulures.png', blend=True, rough=1.0))
F_HAIE = mat('feuilles_haie', 'feuilles_haie.png', rough=0.85, alpha=True)
F_BOULE = mat('feuilles_buisson', 'feuilles_buisson.png', rough=0.85, alpha=True)
F_ROUGE = mat('feuilles_rouge', 'feuilles_rouge.png', rough=0.85, alpha=True)
F_MIXTE = mat('feuilles_mixte', 'feuilles_mixte.png', rough=0.85, alpha=True)
F_BAS = mat('feuilles_bas', 'feuilles_bas.png', rough=0.85, alpha=True)
FRANGE = {'haie': F_HAIE, 'buisson_rond': F_BOULE, 'massif_rouge': F_ROUGE, 'massif_mixte': F_MIXTE, 'massif_bas': F_BAS}
def add_fringes(M, rng, density=4.0):
    """Franges de feuilles sur toutes les masses végétales déjà posées dans M (avant to_objects)."""
    for name, (m, b) in list(M.parts.items()):
        if name not in FRANGE: continue
        faces = [f for f in b.faces if f.normal.length > 0.5]
        taillee = name == 'haie'      # (haies taillées : franges plus petites, collées à la surface)
        bas = name == 'massif_bas'    # (petits massifs : petites cartes)
        size = (0.34, 0.5) if taillee else (0.27, 0.43) if bas else (0.46, 0.74)
        kit.fringe(M, FRANGE[name], faces, rng, density=0.6 * density * (1.3 if taillee or bas else 1), size=size, out=0.04 if taillee or bas else 0.1)

G = 0.45      # sol du jardin
T = 0.16      # dessus du trottoir

# --------------------------------------------------------------------------------------------------- trottoir
M = Mesh('trottoir')
def sidewalk():
    b = M.bm(TERRE); uv = b.loops.layers.uv.active
    # bande de devant (y -3.4..0), bande de côté (x 28..31.4), coin arrondi (quart de disque centré sur l'angle)
    def poly(pts, m=TERRE, z=T, s=3.2):
        bb = M.bm(m); vs = [bb.verts.new((x, y, z)) for x, y in pts]; f = bb.faces.new(vs); f.normal_update()
        if f.normal.z < 0: f.normal_flip()
        kit.box_uv(bb, s, [f])
    poly([(-1.0, -3.15), (17.2, -3.15), (17.2, 0), (-1.0, 0)])
    poly([(21.2, -3.15), (28.0, -3.15), (28.0, 0), (21.2, 0)])
    poly([(17.2, -3.15), (21.2, -3.15), (21.2, 0), (17.2, 0)], ALLEE, T + 0.005, 2.0)           # allée devant l'entrée
    poly([(28.0, 0), (31.15, 0), (31.15, 35.0), (28.0, 35.0)])
    arc = [(28 + 3.15 * math.cos(-math.pi / 2 + k / 12 * math.pi / 2), 3.15 * math.sin(-math.pi / 2 + k / 12 * math.pi / 2)) for k in range(13)]
    poly([(28.0, 0)] + arc)
    # bordure grise (dessus clair 0.22 m + flanc) le long du bord extérieur
    edge = [(-1.0, -3.15), (28.0, -3.15)] + arc[1:-1] + [(31.15, 0), (31.15, 35.0)]
    for (x0, y0), (x1, y1) in zip(edge[:-1], edge[1:]):
        A, d, n, L = kit.seg_frame((x0, y0), (x1, y1))
        kit.obox(M, BORDURE, A, d, n, 0, L, 0.0, 0.22, 0.0, T + 0.01, scale=1.1, skip=('bottom', 'in'))
    # chaussée (rendus seulement : objet « route » non exporté)
    poly([(-6, -12), (40, -12), (40, -3.15 + 0.22), (-6, -3.15 + 0.22)], ROUTE, 0.0, 4)
    poly([(31.15 + 0.22, -12), (40, -12), (40, 40), (31.15 + 0.22, 40)], ROUTE, 0.0, 4)
sidewalk()
objs_trottoir = M.to_objects(coll('trottoir'))
for o in objs_trottoir:
    if o.name.endswith('route'): o.name = 'route_rendu'

# --------------------------------------------------------------------------------------------------- clôture
M = Mesh('cloture')
# devant : bout blanc à balustrade, marche sable, bloc sable haut, mur bas sable à piliers, entrée, mur jusqu'à l'angle
wall(M, (0.0, 0), (0.5, 0), 1.3, T, SABLE, CHAP)                       # (petit bout sable, planche)
wall(M, (0.5, 0), (2.6, 0), 1.3, T, STUC, CHAP, pillars=(0.2,), ph=2.1, m_pillar=STUC)
add_box(M, STUC, 2.35, -0.18, T, 2.85, 0.32, 2.2, 1.0, ('bottom',)); add_box(M, CHAP, 2.3, -0.23, 2.2, 2.9, 0.37, 2.28, 1.0, ('bottom',))
balustrade(M, (0.9, 0), (2.35, 0), 1.36, 0.6, STUC)
wall(M, (2.85, 0), (3.4, 0), 1.6, T, SABLE, CHAP)
wall(M, (3.4, 0), (6.0, 0), 2.3, T, SABLE, CHAP)
wall(M, (6.0, 0), (17.0, 0), 1.75, T, SABLE, CHAP, pillars=(6.2, 8.2, 10.2, 12.2, 14.2, 16.2), ph=2.3)
add_box(M, SABLE, 5.92, -0.2, 2.3, 6.48, 0.33, 2.9, 1.0, ('bottom',)); add_box(M, CHAP, 5.87, -0.25, 2.9, 6.53, 0.38, 2.98, 1.0, ('bottom',))
# entrée : murets de retour, portail sombre à lames, auvent blanc
add_box(M, SABLE, 16.85, -0.1, T, 17.15, 2.4, 2.45, 1.0, ('bottom',)); add_box(M, SABLE, 21.25, -0.1, T, 21.55, 2.4, 2.45, 1.0, ('bottom',))
add_box(M, PORTAIL, 17.15, 2.25, T, 21.25, 2.32, 2.25, 1.0, ('bottom',))
for i in range(28):
    x = 17.25 + i * 0.145; add_box(M, PORTAIL, x, 2.20, T + 0.05, x + 0.06, 2.25, 2.2, 1.0, ('bottom', 'top'))
add_box(M, STUC, 16.2, -0.85, 2.45, 22.2, 2.5, 2.78, 1.5)
add_box(M, ALLEE, 17.15, 0.0, T, 21.25, 2.25, T + 0.02, 2.0, ('bottom',))   # sol de l'entrée
wall(M, (21.55, 0), (28.0, 0), 1.75, T, SABLE, CHAP, pillars=(23.1, 24.9, 26.7), ph=2.3)
add_box(M, SABLE, 27.5, -0.1, T, 28.1, 0.5, 2.3, 1.0, ('bottom',)); add_box(M, CHAP, 27.45, -0.15, 2.3, 28.15, 0.55, 2.38, 1.0, ('bottom',))
# côté (face rue = +x) : mur sable à piliers, partie haute à piliers, bout blanc
wall(M, (28.0, 0.5), (28.0, 18.3), 1.75, T, SABLE, CHAP, pillars=(2.7, 5.9, 9.0, 13.8), ph=2.3)
wall(M, (28.0, 18.3), (28.0, 29.3), 1.75, T, SABLE, CHAP, pillars=(0.1, 3.6, 7.1, 10.6), ph=2.3)
wall(M, (28.0, 29.3), (28.0, 33.4), 2.0, T, STUC, CHAP)
wall(M, (28.0, 33.4), (28.0, 34.0), 2.0, T, SABLE, CHAP, pillars=(0.3,), ph=2.5)
# fond et côté gauche (voisins) : murs blancs simples
wall(M, (28.0, 34.0), (0.0, 34.0), 2.0, G, STUC, CHAP)
wall(M, (0.0, 34.0), (0.0, 0.0), 2.0, G, STUC, CHAP)
cloture = M.to_objects(coll('villa'))

# --------------------------------------------------------------------------------------------------- jardin (sol)
M = Mesh('jardin')
add_box(M, GAZON, 0.25, 0.25, T, 27.75, 33.75, G, 2.0, ('bottom', '-x', '+x', '-y', '+y'))
M.to_objects(coll('villa'))

# --------------------------------------------------------------------------------------------------- villa
M = Mesh('maison')
Z0, ZW = 1.0, 5.6          # sol, haut des murs (bas de corniche) ; planche : la villa dépasse nettement des haies
R = 1.2
arc = [(16.2 + R * math.cos(math.pi + k / 8 * math.pi / 2), 10 + R + R * math.sin(math.pi + k / 8 * math.pi / 2)) for k in range(9)]
OUTLINE = [(16.2, 10.0), (20.4, 10.0), (20.4, 8.0), (25.5, 8.0), (25.5, 27.0), (15.0, 27.0)] + arc[:-1]
# soubassement (jardin -> sol de la villa), un peu en saillie
def ring(m, outline, o_in, o_out, z0, z1, top=True, bottom=True, scale=2.4):
    A = offset_poly(outline, o_out); B = offset_poly(outline, o_in) if o_in is not None else None
    b = M.bm(m); n = len(A); made = []
    a0 = [b.verts.new((x, y, z0)) for x, y in A]; a1 = [b.verts.new((x, y, z1)) for x, y in A]
    for i in range(n):
        j = (i + 1) % n; made.append(b.faces.new([a0[i], a0[j], a1[j], a1[i]]))
    if B is None:
        if top: made.append(b.faces.new(a1))
    else:
        b0 = [b.verts.new((x, y, z0)) for x, y in B]; b1 = [b.verts.new((x, y, z1)) for x, y in B]
        for i in range(n):
            j = (i + 1) % n; made.append(b.faces.new([b0[j], b0[i], b1[i], b1[j]]))
            if top: made.append(b.faces.new([a1[i], a1[j], b1[j], b1[i]]))
            if bottom: made.append(b.faces.new([a0[j], a0[i], b0[i], b0[j]]))
    for f in made: f.normal_update()
    kit.box_uv(b, scale, made)
ring(CHAP, OUTLINE, None, 0.05, G, Z0, top=False)
# couronnement (vue de côté de la planche) : bandeau, débord mince, haut bandeau (acrotère), couvertine
ring(STUC, OUTLINE, -0.3, 0.05, ZW - 0.18, ZW, top=False)
kit.profile_ring(M, STUC, OUTLINE, [(0.05, ZW), (0.12, ZW + 0.05), (0.44, ZW + 0.22), (0.46, ZW + 0.22), (0.46, ZW + 0.36),
                                    (0.40, ZW + 0.36), (0.10, ZW + 0.44), (0.07, ZW + 0.44)])   # corniche moulurée (planche)
ring(STUC, OUTLINE, -0.25, 0.07, ZW + 0.13, ZW + 0.78)                      # acrotère haut, à l'aplomb du mur
ring(CHAP, OUTLINE, -0.3, 0.14, ZW + 0.78, ZW + 0.88)                       # couvertine
ring(CHAP, OUTLINE, None, -0.25, ZW + 0.4, ZW + 0.42)                       # toit-terrasse
# pilastre entre les deux volumes (côté rue de côté, vue de côté de la planche)
add_box(M, STUC, 25.5, 17.3, Z0, 25.58, 17.65, ZW, 1.2, ('bottom',))
# gradin d'acrotère sur le volume arrière (plus haut)
add_box(M, STUC, 17.2, 17.5, ZW + 0.78, 25.55, 27.05, ZW + 1.05, 1.2, ('bottom',))
add_box(M, CHAP, 17.1, 17.4, ZW + 1.05, 25.65, 27.15, ZW + 1.13, 1.0, ('bottom',))
# façades percées (fenêtres : tableau creusé, vitre texturée, appui)
OPEN = {   # arête (index du point de départ) : [(s, largeur, z bas, z haut, type)]
    0: [(0.8, 0.42, 2.6, 4.15, 'e'), (3.0, 0.42, 2.6, 4.15, 'e')],
    2: [(1.6, 1.55, 2.75, 4.25, 'r')],
    3: [(1.2, 0.42, 2.7, 4.1, 'e'), (11.6, 0.62, 3.0, 4.05, 'r'), (14.2, 0.8, 3.0, 4.05, 'r')],
    4: [(2.75, 3.4, Z0, 3.55, 'b'), (7.75, 3.4, Z0, 3.55, 'b')],
    5: [(4.0, 0.42, 2.1, 3.5, 'e'), (9.0, 0.42, 2.1, 3.5, 'e')],
}
n = len(OUTLINE)
for i in range(n):
    a, b = OUTLINE[i], OUTLINE[(i + 1) % n]
    ops = OPEN.get(i, [])
    A, d, nn, L = kit.facade_with_openings(M, STUC, a, b, Z0, ZW - 0.15, [(s, w, z0, z1) for s, w, z0, z1, _ in ops])
    kit.grime(M, kit.GRIME[0], kit.GRIME[1], a, b, G, ZW - 0.18, base_h=0.7, streak_h=1.1, off=0.065)
    for s, w, z0, z1, kind in ops:
        if kind == 'b':      # baies vitrées du jardin : vitre sombre + montants
            kit.window(M, STUC, VITRE, CHAP, A, d, nn, s, w, z0, z1, depth=0.25, sill=False)
            for k in range(5):
                ss = s - w / 2 + w * k / 4
                kit.obox(M, CADRE, A, d, nn, ss - 0.04, ss + 0.04, -0.27, -0.2, z0, z1, scale=1.0, skip=('bottom',))
            kit.obox(M, CADRE, A, d, nn, s - w / 2, s + w / 2, -0.27, -0.2, z1 - 0.08, z1, scale=1.0)
        else:
            kit.window(M, STUC, RIDEAUX if kind == 'r' else ETROITE, CHAP, A, d, nn, s, w, z0, z1, depth=0.16)
# auvent du devant en retrait (forte avancée sous la corniche, planche vue héros) et blocs du toit
Rl = 1.4
loggia = [(14.6 + Rl + Rl * math.cos(math.pi + k / 8 * math.pi / 2), 8.6 + Rl + Rl * math.sin(math.pi + k / 8 * math.pi / 2)) for k in range(9)]
canopy = [(20.4, 8.6), (20.4, 10.4), (14.6, 10.4)] + loggia
kit.prism(M, STUC, canopy, ZW - 0.05, ZW + 0.13, scale=1.2, cap_top=True, cap_bottom=True)
for x, y in ((15.15, 9.15), (17.6, 8.95), (19.9, 8.95)):
    add_box(M, STUC, x - 0.17, y - 0.17, Z0, x + 0.17, y + 0.17, ZW - 0.05, 1.2, ('bottom',))
add_box(M, CHAP, 14.6, 8.6, G, 20.4, 10.0, Z0, 1.2, ('bottom',))           # sol de la loggia
for (x0, y0, x1, y1, h) in ((21.6, 11.4, 24.6, 14.6, 1.0), (19.0, 19.0, 24.2, 23.2, 1.5), (16.0, 20.0, 18.2, 23.0, 0.8)):
    add_box(M, STUC, x0, y0, ZW + 0.46, x1, y1, ZW + 0.46 + h, 1.2, ('bottom',))
    add_box(M, CHAP, x0 - 0.12, y0 - 0.12, ZW + 0.46 + h, x1 + 0.12, y1 + 0.12, ZW + 0.56 + h, 1.0, ('bottom',))
    add_box(M, CADRE, (x0 + x1) / 2 - 0.35, y0 - 0.01, ZW + 0.46 + h * 0.45, (x0 + x1) / 2 + 0.35, y0 + 0.02, ZW + 0.46 + h * 0.75, 1.0)
# terrasse du jardin : dalle, colonnes, pergola (dalle + plantes retombantes), marches, pelouse en contrebas
add_box(M, CHAP, 14.6, 27.0, G, 25.9, 29.8, Z0, 1.2, ('bottom',))
for x in (15.2, 19.9, 21.0, 25.3):
    kit.tube(M, STUC, [Vector((x, 29.4, Z0)), Vector((x, 29.4, 3.95))], [0.17, 0.15], sides=12, u_rep=1, v_scale=1.5)
add_box(M, STUC, 14.7, 27.0, 3.95, 25.8, 29.75, 4.2, 1.2)
for k in range(5):
    add_box(M, CHAP, 19.4, 29.8 + k * 0.32, G, 21.6, 29.8 + (k + 1) * 0.32, Z0 - k * 0.11, 1.0, ('bottom',))
maison = M.to_objects(coll('villa'))
M = Mesh('pergola')
for k in range(9):
    lumpy(M, HAIE, (15.0 + k * 0.6, 29.6, 3.85 - rng.uniform(0.0, 0.4)), (0.45, 0.35, 0.55), rng, sub=2, amp=0.35, freq=2.2, flat_bottom=False)
maison += M.to_objects(coll('villa'))
# (vue aérienne et vue héros : l'angle avant de la villa est juste derrière la haie -> villa avancée de 3 m)
DY = -3.0
for o in maison: o.location.y += DY

# --------------------------------------------------------------------------------------------------- végétation taillée
M = Mesh('haies')
# derrière le mur de devant (dépassent du mur), coupée à l'entrée ; derrière le mur de côté
hedge(M, HAIE, 0.3, 0.3, G, 2.4, 1.1, 2.0, rng)
hedge(M, HAIE, 2.4, 0.3, G, 6.0, 1.2, 2.85, rng)
hedge(M, HAIE, 6.0, 0.3, G, 16.8, 1.25, 2.75, rng)
hedge(M, HAIE, 21.6, 0.3, G, 27.7, 1.25, 2.72, rng)
hedge(M, HAIE, 26.75, 1.25, G, 27.7, 18.3, 2.62, rng)
hedge(M, HAIE, 26.65, 18.3, G, 27.7, 29.3, 2.95, rng)
hedge(M, HAIE, 26.75, 29.3, G, 27.7, 33.7, 2.45, rng)
hedge(M, HAIE, 0.3, 33.0, G, 26.75, 33.7, 2.5, rng)
hedge(M, HAIE, 0.3, 1.1, G, 1.0, 33.0, 2.5, rng)
# bacs à bordure blanche sur le trottoir
planter(M, BLANC, TERRE_BAC, 0.15, -0.8, 4.9, 0.0, T)
planter(M, BLANC, TERRE_BAC, 6.1, -1.05, 16.85, 0.0, T)
planter(M, BLANC, TERRE_BAC, 18.7, -1.75, 21.55, -0.1, T)
planter(M, BLANC, TERRE_BAC, 21.6, -2.35, 24.6, -1.05, T)
planter(M, BLANC, TERRE_BAC, 21.6, -1.05, 28.0, 0.0, T)
planter(M, BLANC, TERRE_BAC, 28.0, 0.5, 29.05, 6.1, T)
planter(M, BLANC, TERRE_BAC, 28.0, 6.2, 28.95, 9.3, T)
planter(M, BLANC, TERRE_BAC, 28.0, 9.5, 29.1, 18.2, T, h=0.35)
# haie taillée du trottoir (devant le mur, à droite du pin) et grande haie du côté
hedge(M, HAIE, 22.0, -0.95, T + 0.15, 24.7, -0.15, 2.45, rng)
hedge(M, HAIE, 28.12, 9.62, T + 0.3, 28.98, 18.08, 2.6, rng)
add_fringes(M, rng, 9.0)
haies = M.to_objects(coll('villa'))

M = Mesh('massifs')
kit.massif(M, BAS, 0.3, -0.7, 4.75, -0.1, T + 0.15, 1.0, rng)
kit.massif(M, MIXTE, 6.25, -0.95, 16.7, -0.12, T + 0.15, 1.45, rng)
lumpy(M, BOULE, (20.2, -1.0, T + 1.45), (1.65, 1.05, 1.42), rng, sub=3, amp=0.12, freq=1.4, scale=1.6)
lumpy(M, BOULE, (18.0, -0.75, T + 0.6), (0.6, 0.55, 0.55), rng, sub=2, amp=0.2, freq=2.0)
for (x, y, r, h) in ((25.3, -0.55, 0.95, 1.7), (26.5, -0.5, 1.0, 1.85), (27.45, -0.45, 0.65, 1.35)):
    lumpy(M, ROUGE, (x, y, T + 0.15 + h / 2), (r, 0.6, h / 2), rng, sub=2, amp=0.18, freq=1.8, scale=0.9)
kit.massif(M, BAS, 21.75, -2.25, 24.45, -1.15, T + 0.15, 0.45, rng)
lumpy(M, BOULE, (28.55, 1.6, T + 1.0), (0.85, 0.65, 1.0), rng, sub=2, amp=0.15)
lumpy(M, BOULE, (28.55, 3.7, T + 1.1), (0.9, 0.65, 1.05), rng, sub=2, amp=0.15)
lumpy(M, BOULE, (28.6, 5.4, T + 0.75), (0.55, 0.5, 0.7), rng, sub=2, amp=0.18)
kit.massif(M, ROUGE, 28.1, 6.3, 28.85, 9.2, T + 0.15, 1.3, rng)
# jardin : masses vertes au pied des palmiers (le fond de la planche est très touffu)
for (x, y, r, h) in ((3.0, 6.0, 1.4, 2.2), (8.0, 4.0, 1.6, 2.6), (12.0, 5.0, 1.5, 2.4), (5.5, 10.0, 1.8, 2.8), (10.5, 9.0, 1.4, 2.2),
                     (3.0, 17.0, 1.6, 2.5), (8.5, 15.0, 1.7, 2.6), (4.0, 26.0, 1.8, 2.6), (11.0, 24.0, 1.6, 2.4), (13.0, 31.0, 1.5, 2.2),
                     (25.5, 31.5, 1.4, 2.0), (16.0, 32.0, 1.2, 1.8), (26.0, 4.0, 1.0, 1.8), (13.5, 14.0, 1.2, 2.0)):
    lumpy(M, BOULE if rng.random() < 0.6 else HAIE, (x, y, G + h / 2), (r, r * 0.9, h / 2), rng, sub=2, amp=0.18)
add_fringes(M, rng, 11.0)
massifs = M.to_objects(coll('villa'))
# petits arbres à couronne ronde et jeunes palmiers bas : remplissent les vides derrière la haie (vues héros, de côté)
ECORCE = mat('pin_ecorce', 'r_ecorce.jpg', rough=0.95, normal='r_ecorce_n.jpg', orm='r_ecorce_orm.jpg')
M = Mesh('petits_arbres')
for (x, y, h, c) in ((7.8, 5.6, 4.6, 1.3), (26.9, 21.6, 4.4, 1.15), (11.8, 4.4, 3.8, 1.1), (3.6, 9.0, 4.0, 1.2)):
    kit.small_tree(M, BOULE, ECORCE, rng, (x, y, G), h, c)
add_fringes(M, rng, 8.0)
M.to_objects(coll('villa'))
JEUNES = [(5.0, 2.1, 0.7, 1.8), (10.3, 2.0, 0.9, 1.9), (16.0, 2.2, 0.6, 1.7), (24.2, 2.4, 0.8, 1.9), (26.6, 6.5, 0.7, 1.8), (26.6, 13.5, 0.9, 1.9)]

# --------------------------------------------------------------------------------------------------- mobilier de rue
M = Mesh('rue')
kit.street_lamp(M, BLEU, TETE, LUMIERE, 8.9, -2.75, h=8.2, toward=(0, -1))
kit.wood_pole(M, BOIS, 13.5, -2.8, h=8.6)
rue = M.to_objects(coll('villa'))

# --------------------------------------------------------------------------------------------------- arbres (pièces du kit)
# palmiers : (x, y, tronc, longueur des palmes) ; relevés sur la vue de face + vue aérienne
PALMIERS = [   # (x, y, tronc, palmes) : vue de face (x, hauteurs) + vue aérienne (y) ; vue de côté : ciel au-dessus de la villa
    (1.6, 3.2, 3.9, 2.5), (4.0, 4.6, 7.1, 2.9), (7.0, 3.0, 4.3, 2.6), (9.4, 6.0, 8.3, 3.0), (11.0, 2.6, 5.1, 2.5),
    (12.6, 7.8, 7.3, 2.8), (14.0, 2.8, 3.7, 2.3), (14.9, 5.4, 8.0, 3.0), (6.2, 8.5, 5.9, 2.7), (2.6, 7.5, 5.3, 2.7),
    (26.7, 26.6, 3.0, 2.4), (25.5, 31.5, 3.8, 2.6), (20.5, 32.5, 3.4, 2.5), (15.5, 32.2, 4.0, 2.6),
    (2.6, 13.0, 3.4, 2.6), (3.0, 20.0, 3.6, 2.6), (2.8, 27.0, 3.8, 2.7), (8.0, 31.5, 3.6, 2.6), (8.5, 13.5, 2.8, 2.3)]
PIN = (22.9, -1.7, 19.0)
plantes = {'palmier_canaries': [], 'pin_norfolk': []}
c_arbres = coll('arbres')
for i, (x, y, th, fl) in enumerate(PALMIERS + JEUNES):
    M = Mesh(f'palmier_{i}')
    kit.palm_canary(M, rng, base=(x, y, G), trunk_h=th, frond_len=fl, lean=(rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)))
    M.to_objects(c_arbres)
    taille = 'jeune' if th < 1.5 else 'petit' if th < 4.3 else 'moyen' if th < 6.4 else 'grand'   # (variante de plants.py la plus proche)
    plantes['palmier_canaries'].append({'x': x, 'y': y, 'z': G, 'tronc': th, 'palmes': fl, 'kind': f'palm_canary_{taille}_free'})
M = Mesh('pin'); kit.norfolk_pine(M, rng, base=(PIN[0], PIN[1], T + 0.15), h=PIN[2], bare=0.36, branch_max=5.0); M.to_objects(c_arbres)
plantes['pin_norfolk'].append({'x': PIN[0], 'y': PIN[1], 'z': T + 0.15, 'h': PIN[2], 'kind': 'pine_norfolk_free'})
(OUT / 'villa_cotiere.plantes.json').write_text(json.dumps(plantes, indent=1))

# --------------------------------------------------------------------------------------------------- regroupement
# (allègement 2026-11-07) un matériau = un appel de dessin : les matériaux proches sont regroupés dans des images
# communes (textures.py) et leurs UV ramenées dans leur case ; puis un seul objet par matériau.
ATLAS_FEUILLES = ['feuilles_haie', 'feuilles_buisson', 'feuilles_rouge', 'feuilles_mixte', 'feuilles_bas']
DIVERS = ['lampadaire_bleu', 'lampadaire_tete', 'lampadaire_lumiere', 'poteau_bois', 'portail', 'terre_bac', 'allee_beige', 'pin_ecorce']
COEUR = mat('coeur', 'haie_coeur.jpg', rough=0.9, normal='haie_coeur_n.jpg')
FEUILLES = mat('feuilles', 'feuilles_atlas.png', rough=0.85, alpha=True)
FENETRES = mat('fenetres', 'fenetres_atlas.jpg', rough=0.3)
DIV = mat('divers', 'divers_atlas.jpg', rough=0.7)
SALES = mat('salissures', 'salissures.png', blend=True, rough=1.0)
def regle(name):
    """-> (matériau final, fonction (u, v) -> (u, v)) pour un matériau de construction."""
    if name in ('haie', 'buisson_rond', 'massif_rouge', 'massif_mixte', 'massif_bas'): return COEUR, None
    if name in ATLAS_FEUILLES:
        i = ATLAS_FEUILLES.index(name); c, r = i % 4, i // 4
        return FEUILLES, lambda u, v: ((c + min(max(u, 0), 1)) / 4, 1 - (r + 1 - min(max(v, 0), 1)) / 2)
    if name == 'fenetre_rideaux': return FENETRES, lambda u, v: (u * 0.625, v)
    if name == 'fenetre_etroite': return FENETRES, lambda u, v: (0.625 + u * 0.1875, v)
    if name == 'vitre_sombre': return FENETRES, lambda u, v: (0.906, 0.75)
    if name == 'cadre_sombre': return FENETRES, lambda u, v: (0.906, 0.25)
    if name in DIVERS:
        i = DIVERS.index(name); return DIV, lambda u, v: (((i % 8) + 0.5) / 8, 1 - ((i // 8) + 0.5) / 8)
    if name == 'coulures': return SALES, lambda u, v: (u, 0.5 + 0.5 * min(max(v, 0.002), 0.998))
    if name == 'salissure_pied': return SALES, lambda u, v: (u, 0.5 * min(max(v, 0.002), 0.998))
    if name == 'bordure_blanche': return CHAP, None
    return None, None
def consolidate(objs):
    groups = {}
    for o in objs:
        if o.type != 'MESH' or not o.data.materials: continue
        m0 = o.data.materials[0]; m1, f = regle(m0.name)
        if m1 is not None:
            if f:
                uv = o.data.uv_layers.active.data
                for l in uv: l.uv = f(*l.uv)
            o.data.materials[0] = m1
        groups.setdefault(o.data.materials[0].name, []).append(o)
    out = []
    for name, os_ in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in os_:
            o.select_set(True)
        bpy.context.view_layer.objects.active = os_[0]
        if len(os_) > 1: bpy.ops.object.join()
        os_[0].name = f'villa_{name}'; out.append(os_[0])
    return out

# --------------------------------------------------------------------------------------------------- export
def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_image_format='AUTO', export_yup=True)
villa = consolidate([o for o in coll('villa').objects] + [o for o in coll('trottoir').objects if o.name != 'route_rendu'])
export(OUT / 'villa_cotiere.glb', villa)
# version lointaine (au-delà de ~110 m, createLandmarkLod) : sans franges ni salissures, coeurs décimés
loin = []
for o in villa:
    if o.data.materials[0].name in ('feuilles', 'salissures'): continue
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); loin.append(c)
    if o.data.materials[0].name == 'coeur':
        dm = c.modifiers.new('d', 'DECIMATE'); dm.ratio = 0.25
        bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); bpy.context.view_layer.objects.active = c
        bpy.ops.object.modifier_apply(modifier='d')
        c.data.materials[0] = mat('coeur_loin', 'haie.jpg', rough=0.9)   # (sans franges : coeur à la teinte des feuilles, pas assombri)
export(OUT / 'villa_cotiere_loin.glb', loin)
tris_loin = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in loin)
for o in loin: bpy.data.objects.remove(o)
print('INFO loin', tris_loin, 'triangles', len(loin), 'matériaux ;', (OUT / 'villa_cotiere_loin.glb').stat().st_size // 1024, 'Ko')
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in villa)
tris_arbres = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in c_arbres.objects if o.type == 'MESH')
print('INFO villa', tris, 'triangles,', len(villa), 'matériaux ; arbres (rendus)', tris_arbres, ';', (OUT / 'villa_cotiere.glb').stat().st_size // 1024, 'Ko')

# --------------------------------------------------------------------------------------------------- rendus
if RENDUS:
    import apercu, datetime
    D = ROOT / f'comparaisons/villa_cotiere_{datetime.date.today():%Y%m%d}'; D.mkdir(parents=True, exist_ok=True)
    cam = apercu.setup((1600, 560))
    apercu.shot(cam, D / 'rendu_heros.png', (34.0, -17.0, 1.7), (11.5, 6.0, 4.6), lens=21)
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1400, 500
    apercu.shot(cam, D / 'rendu_face.png', (14.6, -80, 6.2), (14.6, 0, 6.2), ortho=31)
    apercu.shot(cam, D / 'rendu_cote.png', (100, 16.5, 6.2), (0, 16.5, 6.2), ortho=38)
    apercu.shot(cam, D / 'rendu_arriere.png', (14.0, 110, 6.2), (14.0, 0, 6.2), ortho=31)
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1400, 700
    apercu.shot(cam, D / 'rendu_aerien.png', (62, -38, 42), (14, 16, 0), ortho=52)
    # gros plans (détails du kit) : bout gauche à balustrade, entrée + pin, angle
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1200, 700
    apercu.shot(cam, D / 'detail_gauche.png', (6.5, -9.0, 1.6), (3.0, 0.5, 1.6), lens=30)
    apercu.shot(cam, D / 'detail_entree.png', (19.5, -10.0, 1.7), (20.5, 0.5, 2.6), lens=28)
    apercu.shot(cam, D / 'detail_angle.png', (33.5, -6.5, 1.7), (27.0, 1.0, 2.4), lens=28)
    apercu.shot(cam, D / 'detail_maison.png', (31.0, -3.5, 2.0), (22.5, 6.0, 4.6), lens=30)
    apercu.shot(cam, D / 'detail_fenetre.png', (20.0, 0.6, 3.2), (22.4, 5.0, 4.4), lens=24)
