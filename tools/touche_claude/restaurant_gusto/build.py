"""Restaurant Gusto — « touche Claude ».
Reprend tools/gusto_v23/build.py (mêmes textures relevées, même emprise 46 x 15,5 m, même repère)
mais avec les proportions de la référence : bâtiment plus haut (attique ~11,2 m au lieu de 8,8 m),
pilastre d'angle pleine hauteur, gros bandeau blanc en porte-à-faux à extrémité arrondie au-dessus
de vitrines en retrait, panneau de monogramme saillant et monogramme agrandi, volumes droits en
encorbellement à angles arrondis, bandeaux saillants, bandeau gris + garde-corps en toiture.
Lancement : BUILDING_V2_OUTPUT_ROOT=<tmp>/build blender -b -t 4 --python build.py
"""
import os, sys, math, json
from pathlib import Path
GAME = Path(__file__).resolve().parents[3]
assert os.environ.get('BUILDING_V2_OUTPUT_ROOT'), 'BUILDING_V2_OUTPUT_ROOT requis (dossier temporaire)'
sys.path.insert(0, str(GAME / 'tools'))
import bpy
from building_3d_common import Building

SRC = GAME / 'assets/all_new_models_v23/restaurant_gusto'   # lecture seule
T = SRC / 'textures'
ann = json.loads((SRC / 'facade_annotations.json').read_text())
shapes = json.loads((SRC / 'lettering.json').read_text())
b = Building('restaurant_gusto')

def lin(rgb): return tuple((v/255/12.92 if v/255 <= .04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name, rgb, rough=.8, metal=0): return b.mat(name, lin(rgb), rough, metal)
white = b.mat('Pierre claire photo', (1, 1, 1), .9, image=T/'pierre_claire.jpg')
stone = b.mat('Pierre anthracite photo', (1, 1, 1), .93, image=T/'pierre_soubassement.jpg')
cream = mat('Enduit creme lisse', (226, 218, 203), .85)
steel = mat('Acier anthracite', (35, 37, 35), .4, .4); silver = mat('Lisses inox', (129, 128, 115), .35, .6)
roof = mat('Toiture terrasse', (143, 140, 131)); joint = mat('Joint pierre', (170, 163, 150))
grey = mat('Bandeau gris anthracite', (72, 74, 74), .7); soffit = mat('Sous face sombre', (48, 42, 37), .8)
wood = mat('Lames bois brun', (80, 61, 42)); red = mat('Enseigne bordeaux', (112, 22, 46), .4, .1)
pave = mat('Dallage terrasse', (150, 144, 131)); leaf = mat('Feuillage', (54, 89, 22)); pot = mat('Bacs noirs', (45, 47, 44))
cushion = mat('Assises taupe', (128, 122, 110)); lamp = mat('Diffuseur chaud', (244, 195, 104), .4)
centreglass = b.mat('Vitrage etage centre', (1, 1, 1), .5, image=T/'baie_centre.jpg')
frontglass = b.mat('Vitrines interieur photo', (1, 1, 1), .65, image=T/'vitrines.jpg')
rightglass = b.mat('Vitrines droite photo', (1, 1, 1), .65, image=T/'vitrine_droite.jpg')
for m in (centreglass, frontglass, rightglass): m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .12

# ---------- helpers: rounded plan prisms ----------
def rrect(x0, y0, x1, y1, r=(0, 0, 0, 0), seg=10):
    """Plan polygon CCW (vu du dessus). r = rayons (avant-gauche, avant-droit, arriere-droit, arriere-gauche); avant = -Y."""
    pts = []
    for (cx, cy, a0), rad in zip(((x0, y0, math.pi), (x1, y0, 1.5*math.pi), (x1, y1, 0), (x0, y1, .5*math.pi)), r):
        if rad <= 0:
            pts.append((cx, cy)); continue
        ox = cx + (rad if cx == x0 else -rad); oy = cy + (rad if cy == y0 else -rad)
        for i in range(seg + 1):
            a = a0 + (math.pi/2) * i / seg
            pts.append((ox + rad*math.cos(a), oy + rad*math.sin(a)))
    return pts

def prism(name, poly, z0, z1, m, group):
    n = len(poly)
    verts = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    faces = [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))] + [(i, (i+1) % n, (i+1) % n + n, i + n) for i in range(n)]
    ob = b.mesh(name, verts, faces, m, group)
    me = ob.data; layer = me.uv_layers.new(name='UVMap')
    cum = [0.0]
    for i in range(n): cum.append(cum[-1] + math.dist(poly[i], poly[(i+1) % n]))
    for p in me.polygons:
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index; x, y, z = me.vertices[vi].co
            if p.index < 2: uv = (x/3, y/3)
            else:
                i = p.index - 2; uv = ((cum[i] if vi % n == i else cum[i+1])/3, z/3)
            layer.data[li].uv = uv
    return ob

def logo(name, x, y, z, w, h, depth):
    curve = bpy.data.curves.new(name, 'CURVE'); curve.dimensions = '2D'; curve.resolution_u = 1; curve.fill_mode = 'BOTH'
    curve.extrude = depth; curve.bevel_depth = .012; curve.bevel_resolution = 1
    for loop in shapes[name]:
        sp = curve.splines.new('POLY'); sp.points.add(len(loop) - 1)
        for p, (u, v) in zip(sp.points, loop): p.co = (u*w, v*h, 0, 1)
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, curve); bpy.context.collection.objects.link(ob)
    ob.location = (x, y, z); ob.rotation_euler = (math.pi/2, 0, 0)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.convert(target='MESH')
    b.add(bpy.context.object, name, red, 'Enseignes_3D'); ob.select_set(False)

def storefront(a, c, wy, n, glass, z1, paint=(None, None)):
    """Vitrines en retrait : mur percé (centre wy) + vitrages peints + traverses."""
    step = (c - a - .5) / n; holes = []
    for i in range(n):
        x0 = a + .25 + i*step + .09; x1 = x0 + step - .18; holes.append((x0, x1, .85, z1 - .1))
        b.window('Vitrine restaurant', 'X', wy - .15, x0, x1, .85, z1 - .1, steel, glass, -1)
        ob = b.groups['Vitrages'][-1]; b.painted_uv(ob, 'X', a if paint[0] is None else paint[0], c if paint[1] is None else paint[1], .85, z1 - .1)
        for z in (2.45, 3.0):
            b.box('Traverse vitrine', ((x0 + x1)/2, wy - .175, z), (x1 - x0, .07, .045), steel, 'Huisseries')
    b.wall('X', wy, a, c, .8, z1, holes, white)

FRONT_ROUND = 1.1  # rayon des angles arrondis des bandeaux

# =============== Bloc gauche (0-24) : 3 niveaux visuels, le plus haut ===============
# Pilastre d'angle pleine hauteur, saillant.
prism('Pilastre angle', rrect(0, -1.0, 1.55, 1.3, (.10, .10, 0, 0), 3), 0, 11.75, white, 'Pilastres')
for z in (2.6, 4.4, 6.2, 8.0, 9.8):
    b.box('Joint pilastre', (.775, -1.008, z), (1.5, .02, .03), joint, 'Joints_pierre')
b.box('Couvertine pilastre', (.775, .15, 11.79), (1.65, 2.45, .08), grey, 'Couvertines')
# RDC vitré en retrait (mur à y=1.25).
storefront(1.55, 24, 1.25, 7, frontglass, 4.0, (1.55, 33))
# Sous-face sombre du porte-à-faux + spots.
prism('Sous face porte a faux', rrect(1.55, -1.4, 18.8, 1.3, (0, FRONT_ROUND, 0, 0)), 3.92, 4.0, soffit, 'Sous_faces')
b.box('Sous face bandeau droit', (21.4, .35, 3.96), (5.2, 1.9, .08), soffit, 'Sous_faces')
for x in [2.6 + j*2.0 for j in range(8)]:
    for yy in (-.7, .5): b.box('Spot sous marquise', (x, yy, 3.9), (.12, .12, .035), lamp, 'Eclairage')
# Gros bandeau blanc en porte-à-faux, extrémité droite arrondie (enseigne « Gutado »).
prism('Bandeau porte a faux', rrect(1.55, -1.4, 18.8, .3, (0, FRONT_ROUND, 0, 0)), 4.0, 5.9, white, 'Bandeaux')
prism('Corniche bandeau', rrect(1.55, -1.5, 18.9, .3, (0, FRONT_ROUND + .1, 0, 0)), 5.9, 6.0, cream, 'Corniches')
prism('Bandeau droit', rrect(18.6, -.6, 24, .3, (0, 0, 0, 0)), 4.0, 5.75, white, 'Bandeaux')
b.box('Joint bandeau', (9.6, -1.41, 4.95), (16.0, .02, .03), joint, 'Joints_pierre')
for x in (5.4, 9.3):
    b.box('Joint bandeau', (x, -1.41, 4.95), (.03, .02, 1.88), joint, 'Joints_pierre')
# Étage : baies inclinées relevées (positions recalées entre pilastre et bloc central).
up0, up1, wy = 6.15, 8.25, .15
f = lambda x: 1.75 + (x - .5) * (23.65 - 1.75) / 23.1
holes = []
for i, (r0, r1) in enumerate(ann['world_ranges']):
    x0, x1 = f(r0), f(r1); holes.append((x0, x1, up0, up1))
    verts = [(x0, .0, up0), (x1, .0, up0), (x1, -.36, up1), (x0, -.36, up1)]
    b.mesh('Vitrage incline', verts, [(0, 1, 2, 3)], b.mat('Vitrage individuel '+str(i), (1, 1, 1), .55, .03, image=T/('baie_mesuree_'+str(i)+'.jpg')), 'Vitrages', .025, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    for j in range(4): b.rod('Cadre baie incline', verts[j], verts[(j+1) % 4], .055, steel, 'Huisseries', 4)
    for xx in (x0 - .07, x1 + .07):
        b.mesh('Tableau incline pierre', [(xx-.11, -.48, up1+.06), (xx+.11, -.48, up1+.06), (xx+.11, -.02, up0-.05), (xx-.11, -.02, up0-.05)], [(0, 1, 2, 3)], white, 'Tableaux_inclines', .18)
b.wall('X', wy, 1.55, 24, 6.0, 8.45, holes, white)
# Attique haut (gauche), panneau du monogramme en saillie, attique bas + bandeau gris (droite).
prism('Attique haut', rrect(.02, -.5, 13.6, 10.85), 8.45, 11.2, white, 'Attiques')
prism('Attique bas', rrect(13.6, -.4, 24, 10.85), 8.45, 9.95, white, 'Attiques')
b.box('Bandeau gris attique', (20.75, -.42, 9.62), (6.5, .1, .66), grey, 'Bandeaux_gris')
prism('Panneau monogramme', rrect(13.5, -.85, 17.5, 1.0, (.3, .3, 0, 0), 6), 8.3, 11.85, white, 'Panneaux')
prism('Couvertine monogramme', rrect(13.45, -.9, 17.55, 1.05, (.32, .32, 0, 0), 6), 11.85, 11.93, grey, 'Couvertines')
for x in [1.55 + j*1.72 for j in range(1, 7)]:
    b.box('Joint pierre', (x, -.508, 9.82), (.03, .02, 2.74), joint, 'Joints_pierre')
b.box('Joint pierre', (7.6, -.508, 9.85), (12.0, .02, .03), joint, 'Joints_pierre')
for x in (16.0, 19.2, 22.4): b.box('Joint pierre', (x, -.408, 8.87), (.03, .02, .8), joint, 'Joints_pierre')
b.railing((1.7, -.25), (13.4, -.25), 11.2, silver, height=.95, horizontal=5)
b.railing((17.6, -.15), (23.9, -.15), 9.95, silver, height=.95, horizontal=5)
# Monogramme agrandi (≈3 m) et enseigne « Gutado » sur le bandeau, en relief épais.
logo('monogramme', 14.15, -.85 - .09, 8.55, 2.7, 3.05, .09)
logo('enseigne', 11.9, -1.4 - .07, 4.2, 5.7, 1.55, .07)

# =============== Bloc central (24-33) : étage en encorbellement, angle arrondi ===============
storefront(24, 33, 1.3, 3, frontglass, 4.1, (1.55, 33))
FY = -.9
prism('Sous face encorbellement', rrect(24, FY, 33, 1.3, (0, 1.0, 0, 0)), 4.0, 4.1, soffit, 'Sous_faces')
mh = []
for i in range(3):
    x0 = 24.7 + i*2.6; x1 = x0 + 2.0; mh.append((x0, x1, 5.45, 7.55))
    b.window('Baie etage', 'X', FY + .13 - .15, x0, x1, 5.45, 7.55, steel, centreglass, -1)
b.wall('X', FY + .13, 24, 32.0, 4.1, 9.45, mh, white)
prism('Angle arrondi central', [(32.0, .1)] + [(32.0 + math.cos(a)*1.0, .1 + math.sin(a)*1.0) for a in [-math.pi/2 + (math.pi/2)*k/12 for k in range(13)]], 4.1, 9.45, white, 'Angles_arrondis')
for z0, z1 in ((4.1, 5.3), (7.65, 9.45)):
    prism('Bandeau saillant central', rrect(24, FY - .1, 33.1, .3, (0, 1.1, 0, 0)), z0, z1, white, 'Bandeaux')
prism('Couvertine centrale', rrect(24, FY - .15, 33.15, .3, (0, 1.15, 0, 0)), 9.45, 9.6, grey, 'Couvertines')
b.wall('Y', 24, FY, .3, 4.0, 9.6, [], white, group='Murs')  # retour vers le bloc gauche
b.wall('Y', 33.0, .3, 1.0, 4.0, 9.0, [], white); b.wall('Y', 33.0, 1.0, 10.85, 8.9, 9.45, [], white)
for x in (24.55, 32.45):
    b.box('Pilier entree', (x, -.55, 2.4), (.9, .6, 3.2), white, 'Pilastres')
b.railing((24.3, -.75), (32.0, -.75), 9.6, silver, height=.95, horizontal=5)

# =============== Bloc droit (33-46) : en retrait, angle droit arrondi ===============
storefront(33, 46, 1.3, 5, rightglass, 4.0)
RY = .35
prism('Sous face droite', rrect(33, RY - .08, 46, 1.3, (0, .6, 0, 0)), 3.92, 4.0, soffit, 'Sous_faces')
rh = []
for i in range(6):
    x0 = 33.5 + i*1.97; x1 = x0 + 1.45; rh.append((x0, x1, 5.4, 7.4))
    b.window('Baie etage', 'X', RY + .13 - .15, x0, x1, 5.4, 7.4, steel, centreglass, -1)
b.wall('X', RY + .13, 33, 45.3, 4.0, 9.0, rh, white)
prism('Angle arrondi droit', [(45.3, .95)] + [(45.3 + math.cos(a)*.6, .95 + math.sin(a)*.6) for a in [-math.pi/2 + (math.pi/2)*k/10 for k in range(11)]], 4.0, 8.45, white, 'Angles_arrondis')
for z0, z1, m in ((4.0, 5.2, white), (7.4, 8.45, white), (8.45, 9.0, grey)):
    prism('Bandeau saillant droit', rrect(33, RY - .1, 46, 1.0, (0, .7, 0, 0)), z0, z1, m, 'Bandeaux' if m is white else 'Bandeaux_gris')
prism('Toiture droite', rrect(33, RY, 46, 10.85, (0, .6, 0, 0)), 8.9, 9.05, roof, 'Toitures')
b.railing((33.3, RY + .05), (45.3, RY + .05), 9.0, silver, height=.95, horizontal=5)

# Toitures (blocs centre/droit), planchers.
prism('Toiture centrale', rrect(24, FY, 33, 10.85, (0, 1.0, 0, 0)), 9.3, 9.45, roof, 'Toitures')
for a, c in ((1.55, 24), (24, 33), (33, 46)): b.box('Plancher batiment', ((a + c)/2, 6.0, .74), (c - a, 10, .14), pave, 'Planchers')

# Retours latéraux et façade arrière (plus simples).
for x, sgn, top in ((0, -1, 8.45), (46, 1, 9.0)):
    hl = []
    for y in (3, 6, 8.5):
        hl.append((y, y + 1.5, 5.4, 7.2)); b.window('Fenetre retour', 'Y', x, y, y + 1.5, 5.4, 7.2, steel, centreglass, sgn)
    b.wall('Y', .15 if x == 0 else 45.77, 1.3 if x == 0 else .95, 10.85, .8, top, hl, white)
for a, c, top in ((0, 24, 8.45), (24, 33, 9.3), (33, 46, 8.9)):
    hl = []
    for x in range(int(a) + 1, int(c) - 1, 3):
        hl.append((x, x + 1.8, 5.2, 7.0)); b.window('Fenetre arriere', 'X', 11, x, x + 1.8, 5.2, 7.0, steel, centreglass, 1)
    b.wall('X', 10.85, a + .2, c - .2, .8, top, hl, white)

# Terrasse sur soubassement en pierre, marches, garde-corps.
b.box('Dalle terrasse', (23, -2, .52), (46, 4.5, .54), pave, 'Terrasses')
for a, c in ((0, 28), (30.5, 46)):
    ob = b.box('Soubassement pierre', ((a + c)/2, -4.27, .4), (c - a, .23, .8), stone, 'Soubassements'); b.painted_uv(ob, 'X', a, c, 0, .8)
    b.railing((a + .1, -4.3), (c - .1, -4.3), .8, silver, height=1.05, horizontal=4)
for i in range(4): b.box('Marche terrasse', (29.25, -4.85 + i*.28, .1 + i*.18), (2.5, .3, .2), stone, 'Escalier')
b.railing((.1, -4.2), (.1, -1.15), .8, steel, height=1.05, horizontal=5)
# Écrans à lames bois (entrée centrale, bloc droit).
for a, c, y, z0, z1 in [(25.2, 27.3, 1.0, 1.0, 3.9), (37.3, 39.7, 1.05, 1.0, 3.8), (41.4, 43.8, 1.05, 1.0, 3.8)]:
    for z in [z0 + i*.13 for i in range(int((z1 - z0)/.13))]:
        b.box('Lame bois facade', ((a + c)/2, y, z), (c - a, .09, .06), wood, 'Lames_bois')
menu = b.mat('Menu photographique', (1, 1, 1), .8, image=T/'menu.jpg')
b.box('Cadre menu', (24.55, -.9, 2.3), (.72, .1, 1.5), wood, 'Menu')
b.mesh('Carte du menu', [(24.24, -.96, 1.62), (24.86, -.96, 1.62), (24.86, -.96, 2.98), (24.24, -.96, 2.98)], [(0, 1, 2, 3)], menu, 'Menu', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

# Pergolas de toit, mobilier, jardinières (repris de la V2.3, remontés aux nouvelles toitures).
def pergola(x, y, w, d, z):
    for dx in (-w/2, w/2):
        for dy in (-d/2, d/2): b.box('Montant pergola', (x + dx, y + dy, z + 1.1), (.12, .12, 2.2), steel, 'Pergolas')
    for dy in (-d/2, d/2): b.box('Poutre pergola', (x, y + dy, z + 2.2), (w + .35, .16, .18), steel, 'Pergolas')
    for j in range(int(w/.45) + 1): b.box('Lame pergola', (x - w/2 + j*.45, y, z + 2.35), (.14, d + .55, .12), wood, 'Pergolas')
pergola(28.3, 3, 7, 4, 9.45); pergola(39.5, 5.5, 6, 4, 9.05)
def chair(x, y, z):
    b.box('Assise fauteuil', (x, y, z + .46), (.52, .52, .13), cushion, 'Mobilier')
    b.box('Dossier fauteuil', (x, y + .23, z + .78), (.52, .09, .58), cushion, 'Mobilier')
    for dx in (-.21, .21):
        for dy in (-.21, .21): b.rod('Pied fauteuil', (x + dx, y + dy, z), (x + dx, y + dy, z + .45), .014, steel, 'Mobilier', 6)
def table(x, y, z):
    b.box('Plateau table', (x, y, z + .79), (.9, .7, .07), wood, 'Mobilier', .02); b.rod('Pied table', (x, y, z), (x, y, z + .77), .035, steel, 'Mobilier')
    for dx in (-.6, .6): chair(x + dx, y, z)
for x in (3.5, 7, 11, 15, 19, 26, 33, 37, 41): table(x, -2.8, .8)
for x in (26, 29): table(x, 3, 9.45)
for x in (36, 39): table(x, 3, 9.05)
def planter(x, y, z, sz=.6):
    b.box('Bac vegetal', (x, y, z + .4), (sz, sz, .8), pot, 'Jardinieres', .025)
    for j in range(16):
        a = j*2.399; tip = (x + .43*math.cos(a), y + .43*math.sin(a), z + 1 + .55*(j % 5)/5); root = (x, y, z + .75)
        b.rod('Tige plante', root, tip, .008, wood, 'Vegetation', 5)
        b.mesh('Feuille plante', [root, (tip[0] - .06, tip[1], tip[2]), (tip[0], tip[1], tip[2] + .16), (tip[0] + .06, tip[1], tip[2])], [(0, 1, 2, 3)], leaf, 'Vegetation', .004)
for x in (2.2, 5, 12, 18, 22, 26, 31, 35, 39, 44.5): planter(x, -3.4, .8)
for x in (26, 31): planter(x, 1, 9.45)
for x in (35, 39, 44): planter(x, 1.6, 9.05)
# Appliques murales (sous les baies, comme sur la référence).
for x, y, z in [(4.3, -1.4, 5.55), (11.0, -1.4, 5.55), (18.0, -1.0, 5.55), (21.5, -.6, 5.4), (27.0, FY - .1, 4.95), (30.3, FY - .1, 4.95),
                (35.2, RY - .1, 4.85), (39.4, RY - .1, 4.85), (43.6, RY - .1, 4.85)]:
    b.box('Applique murale', (x, y - .14, z), (.42, .25, .24), steel, 'Eclairage'); b.box('Lumiere applique', (x, y - .18, z - .135), (.32, .18, .035), lamp, 'Eclairage')

b.checks = [dict(name='baie_etage_percee', origin=[2.9, -1, 7.2], direction=[0, 1, 0], length=2, hit=False),
            dict(name='mur_solide', origin=[5, -1, 8.35], direction=[0, 1, 0], length=2, hit=True)]
b.export([46, 15.5, 11.9], dict(direction=(-.8, -2, .48)), 'Restaurant Gusto — touche Claude : proportions hautes, porte-à-faux arrondi, monogramme agrandi.')
