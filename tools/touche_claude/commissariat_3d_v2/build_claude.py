"""Touche Claude: commissariat_3d_v2 rebuilt taller, with a deep overhanging
fascia, readable porch, rear barrel roof lower than the front parapet and
projecting past the side wall on posts (as in the reference).
Copied from tools/build_commissariat_3d_v2.py and modified.

Run prep_commissariat_3d_v2.py first, then Blender with this script.
Blender coordinates: facade X=0..12, depth Y=0..8.4, vertical Z.
All openings pass through the wall thickness. No full-facade image is used.
"""
from pathlib import Path
from collections import defaultdict
import math
import json
import random
import shutil
import bpy
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'assets/models_touche_claude/commissariat_3d_v2'
TEX = ROOT / 'assets/image_models_20261025/commissariat_3d_v2/textures'
TEX23 = ROOT / 'assets/all_new_models_v23/commissariat_3d_v2/textures'
OUT.mkdir(parents=True, exist_ok=True)
WT = 4.17   # wall top (was 3.72)
FB, FT = 4.0, 5.25   # front fascia bottom / top (was 3.61 / 4.59)
RZ = 4.27   # roof slab bottom
VY0, VY1, VZ, VR = 4.45, 8.55, 4.35, 1.0   # barrel roof span / spring / rise
VX0, VX1 = -.30, 13.25   # barrel roof length, overhangs the right side on posts
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(53)
GROUPS = defaultdict(list)


def material(name, color, rough=.75, metal=0, texture=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if texture:
        image = bpy.data.images.load(str(texture), check_existing=True)
        image.pack()
        node = mat.node_tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        mat.node_tree.links.new(node.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


PLASTER = material('Enduit blanc casse', (.79, .79, .75), .88)
FASCIA = material('Bandeaux blancs', (.86, .86, .82), .74)
STEEL = material('Acier noir peint', (.024, .028, .031), .40, .35)
DOOR = material('Porte gris anthracite', (.095, .105, .105), .48, .25)
GLASS = material('Vitrage fume en retrait', (.055, .08, .09), .23, .42)
ALU = material('Aluminium patine', (.35, .38, .39), .45, .7)
CAMERA = material('Boitier camera blanc', (.78, .79, .76), .38, .08)
LENS = material('Optique camera', (.008, .018, .027), .12, .5)
ROOF = material('Etancheite toiture gris clair', (.50, .50, .47), .94)
SHEET = material('Tole courbe gris clair', (.66, .68, .68), .40, .55)
CONCRETE = material('Beton du seuil', (.39, .37, .33), .88)
ASPHALT = material('Asphalte du parvis', (.18, .18, .17), .96, texture=TEX / 'asphalte.jpg')
MORTAR = material('Joints du soubassement', (.50, .45, .35), .95)
RED = material('Tissu rouge du drapeau', (.58, .009, .018), .85)
GREEN = material('Pentagramme vert', (.006, .15, .035), .86)
SIGN = material('Enseigne nationale extraite de la reference', (1, 1, 1), texture=TEX / 'enseigne_principale.jpg')
SMALL_SIGN = material('Plaque police extraite de la reference', (1, 1, 1), texture=TEX / 'enseigne_police.jpg')
STONES = [material('Pierre reference %02d' % i, (1, 1, 1), .91, texture=TEX / ('stone_%02d.jpg' % i)) for i in range(1, 6)]
LEAVES = [material('Feuillage %d' % i, c, .9) for i, c in enumerate([(.075, .11, .022), (.14, .18, .035), (.22, .25, .05)])]


def add(obj, group, mat=None):
    GROUPS[group].append(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj


def box(name, center, size, mat, group='Murs', bevel=0, angle=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_euler.z = angle
    # Metric UVs on construction materials; entire sample per stone face.
    uv = obj.data.uv_layers.active.data
    for face in obj.data.polygons:
        axis = max(range(3), key=lambda k: abs(face.normal[k]))
        axes = [k for k in range(3) if k != axis]
        for j, li in enumerate(face.loop_indices):
            co = obj.data.vertices[obj.data.loops[li].vertex_index].co
            uv[li].uv = ((0, 0), (1, 0), (1, 1), (0, 1))[j] if mat in STONES else (co[axes[0]], co[axes[1]])
    if bevel:
        mod = obj.modifiers.new('Rayon des aretes', 'BEVEL')
        mod.width = bevel
        mod.segments = 2
    return add(obj, group, mat)


def rod(name, a, b, radius, mat=STEEL, group='Ferronnerie', sides=8):
    a, b = Vector(a), Vector(b)
    delta = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=delta.length, location=(a + b) / 2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = delta.to_track_quat('Z', 'Y').to_euler()
    return add(obj, group, mat)


def mesh(name, vertices, faces, mat, group, thickness=0, uv_coords=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    if uv_coords:
        uv = data.uv_layers.new(name='UVMap')
        for face in data.polygons:
            for li in face.loop_indices:
                uv.data[li].uv = uv_coords[data.loops[li].vertex_index]
    if thickness:
        mod = obj.modifiers.new('Epaisseur reelle', 'SOLIDIFY')
        mod.thickness = thickness
    return add(obj, group, mat)


def wall(axis, fixed, a, b, bottom, top, holes=(), thick=.28, name='Mur'):
    """Decompose the wall around openings, leaving real empty space."""
    xs = sorted(set([a, b] + [v for h in holes for v in h[:2] if a < v < b]))
    zs = sorted(set([bottom, top] + [v for h in holes for v in h[2:] if bottom < v < top]))
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            xc, zc = (x0 + x1) / 2, (z0 + z1) / 2
            if any(h[0] < xc < h[1] and h[2] < zc < h[3] for h in holes):
                continue
            loc = (xc, fixed, zc) if axis == 'X' else (fixed, xc, zc)
            size = (x1 - x0, thick, z1 - z0) if axis == 'X' else (thick, x1 - x0, z1 - z0)
            box(name, loc, size, PLASTER)


def stone_wall(axis, fixed, start, end, bottom=.13, top=1.39):
    rows = 5
    h = (top - bottom) / rows
    for row in range(rows):
        x = start
        first = True
        while x < end - .005:
            w = min(random.uniform(.48, .85) * (.6 if first and row % 2 else 1), end - x)
            center = (x + w / 2, fixed, bottom + h * (row + .5)) if axis == 'X' else (fixed, x + w / 2, bottom + h * (row + .5))
            size = (w - .008, .065, h - .009) if axis == 'X' else (.065, w - .008, h - .009)
            box('Bloc de pierre', center, size, random.choice(STONES), 'Soubassements_en_pierre', .003)
            x += w
            first = False


def front_window(name, x0, x1, y, z0, z1, bars=True):
    w, h = x1 - x0, z1 - z0
    xc, zc = (x0 + x1) / 2, (z0 + z1) / 2
    box(name + ' vitre', (xc, y + .19, zc), (w - .1, .025, h - .1), GLASS, 'Vitrages_en_retrait')
    for x in (x0 + .035, x1 - .035):
        box(name + ' dormant', (x, y + .13, zc), (.07, .12, h), STEEL, 'Encadrements_fenetres', .006)
    for z in (z0 + .035, z1 - .035):
        box(name + ' traverse', (xc, y + .13, z), (w, .12, .07), STEEL, 'Encadrements_fenetres', .006)
    for i in range(1, max(2, round(w / .65))):
        x = x0 + w * i / max(2, round(w / .65))
        box(name + ' meneau', (x, y + .125, zc), (.035, .08, h - .1), ALU, 'Encadrements_fenetres')
    box(name + ' appui', (xc, y + .09, z0 - .025), (w + .08, .44, .05), CONCRETE, 'Encadrements_fenetres', .008)
    if bars:
        for z in (z0 + .03, z1 - .03):
            box(name + ' lisse grille', (xc, y - .15, z), (w + .03, .05, .045), STEEL, 'Grilles_fenetres', .004)
        n = math.ceil(w / .13)
        for i in range(n + 1):
            box(name + ' barreau', (x0 + w * i / n, y - .15, zc), (.023, .035, h - .06), STEEL, 'Grilles_fenetres', .003)
        for x in (x0 + .08, x1 - .08):
            for z in (z0 + .15, z1 - .15):
                rod('Ancrage grille', (x, y - .15, z), (x, y + .10, z), .018, group='Grilles_fenetres')


def side_window(y0, y1, z0, z1):
    length, height = y1 - y0, z1 - z0
    box('Long vitrage lateral', (11.81, (y0 + y1) / 2, (z0 + z1) / 2), (.025, length - .07, height - .08), GLASS, 'Vitrages_en_retrait')
    for z in (z0 + .03, z1 - .03):
        box('Dormant lateral', (11.88, (y0 + y1) / 2, z), (.12, length, .06), STEEL, 'Encadrements_fenetres')
        box('Lisse grille laterale', (12.15, (y0 + y1) / 2, z), (.045, length, .045), STEEL, 'Grilles_fenetres')
    n = math.ceil(length / .13)
    for i in range(n + 1):
        box('Barreau lateral', (12.15, y0 + length * i / n, (z0 + z1) / 2), (.035, .023, height - .06), STEEL, 'Grilles_fenetres', .003)
    for i in range(9):
        y = y0 + length * i / 8
        box('Meneau lateral', (11.89, y, (z0 + z1) / 2), (.07, .045, height), STEEL, 'Encadrements_fenetres')
        for z in (z0 + .16, z1 - .16):
            rod('Patte grille laterale', (11.95, y, z), (12.17, y, z), .018, group='Grilles_fenetres')
    box('Appui lateral', (11.98, (y0 + y1) / 2, z0 - .025), (.42, length, .05), CONCRETE, 'Encadrements_fenetres', .006)


def front_frame(name, x0, x1, y, z0, z1):
    for x in (x0 + .045, x1 - .045):
        box(name + ' jambage', (x, y + .12, (z0 + z1) / 2), (.09, .23, z1 - z0), STEEL, 'Huisseries_portes', .008)
    box(name + ' linteau', ((x0 + x1) / 2, y + .12, z1 - .045), (x1 - x0, .23, .09), STEEL, 'Huisseries_portes', .008)
    box(name + ' seuil', ((x0 + x1) / 2, y + .12, z0), (x1 - x0 + .12, .5, .06), CONCRETE, 'Huisseries_portes', .006)


# Flat, short apron. Its horizontal top is at ground level; no perspective ramp.
box('Parvis horizontal', (6, 3.45, -.07), (15.4, 12.0, .14), ASPHALT, 'Parvis')
box('Dalle interieure', (6, 4.2, .06), (12, 8.4, .12), CONCRETE, 'Sol_interieur')
box('Sol du porche', (2.63, .70, .07), (5.25, 1.5, .14), CONCRETE, 'Porche', .012)

# The facade has two depths: a left recessed porch and the entrance wing.
wall('X', 1.54, 0, 5.25, .12, WT,
     holes=[(2.2, 3.6, .12, 2.98), (4.3, 5.25, 1.4, 2.98)], name='Mur au fond du porche')
wall('X', .14, 5.25, 12, .12, WT,
     holes=[(5.85, 7.45, .12, 3.02), (10.05, 12, 1.4, 2.75)], name='Facade avec vraies ouvertures')
wall('Y', 5.39, .28, 1.4, .12, WT, name='Retour du porche')
wall('Y', 11.86, .28, 8.4, .12, VZ,
     holes=[(0, 7.85, 1.4, 2.75)], name='Mur lateral ouvert')
wall('Y', .14, 1.68, 8.4, .12, VZ,
     holes=[(4.4, 5.9, 1.8, 2.8)], name='Mur gauche')
wall('X', 8.26, .28, 11.72, .12, VZ,
     holes=[(2.2, 3.8, 1.65, 2.8), (8.2, 9.8, 1.65, 2.8)], name='Mur arriere')
# Inner partition makes the depth visible through the partly open entrance.
wall('X', 3.8, .28, 11.72, .12, WT, holes=[(5.8, 7.5, .12, 2.8)], thick=.12, name='Cloison interieure')
box('Comptoir accueil', (9.3, 2.1, .62), (2.1, .6, 1.0), DOOR, 'Interieur', .025)

for a, b in ((0, 2.2), (3.6, 5.25)):
    stone_wall('X', 1.365, a, b)
for a, b in ((5.25, 5.85), (7.45, 12)):
    stone_wall('X', -.035, a, b)
stone_wall('Y', 12.035, 0, 8.4)
stone_wall('Y', 5.215, 0, 1.4)
# Plain rear/left plinth with believable closed geometry.
box('Soubassement arriere', (6, 8.43, .73), (12.06, .07, 1.22), MORTAR, 'Murs')
box('Soubassement gauche', (-.03, 4.95, .73), (.07, 6.9, 1.22), MORTAR, 'Murs')

# Porche, column and eave beam; all three have visible thickness.
box('Poutre basse du porche', (2.55, -.22, FB - .17), (5.4, .52, .34), FASCIA, 'Porche', .02)
box('Sous-face du porche', (2.62, .66, FB - .04), (5.3, 1.80, .08), FASCIA, 'Porche')
box('Retour de poutre gauche', (-.02, .66, FB - .17), (.36, 1.80, .34), FASCIA, 'Porche', .02)
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=.25, radius2=.21, depth=FB - .34 - .30, location=(.42, -.22, .30 + (FB - .34 - .30) / 2))
col = bpy.context.object; col.name = 'Colonne ronde'; add(col, 'Porche', PLASTER)
for p in col.data.polygons: p.use_smooth = len(p.vertices) == 4
box('Base de colonne', (.42, -.22, .21), (.62, .62, .18), CONCRETE, 'Porche', .02)
box('Chapiteau de colonne', (.42, -.22, FB - .40), (.58, .58, .12), FASCIA, 'Porche', .02)
front_window('Fenetre etroite du porche', 4.3, 5.25, 1.4, 1.4, 2.98)
front_window('Fenetre avant en angle', 10.05, 11.97, 0, 1.4, 2.75)
side_window(.03, 7.85, 1.4, 2.75)
box('Montant noir angle vitre', (11.96, .04, 2.075), (.065, .065, 1.35), STEEL, 'Encadrements_fenetres')
# Rear window assemblies face outward, with real apertures in the wall.
for x0, x1 in ((2.2, 3.8), (8.2, 9.8)):
    box('Vitre arriere', ((x0 + x1) / 2, 8.22, 2.225), (x1 - x0 - .1, .03, 1.05), GLASS, 'Vitrages_en_retrait')
    for x in (x0 + .03, x1 - .03):
        box('Montant arriere', (x, 8.35, 2.225), (.06, .08, 1.15), STEEL, 'Encadrements_fenetres')
    for z in (1.68, 2.77):
        box('Traverse arriere', ((x0 + x1) / 2, 8.35, z), (x1 - x0, .08, .06), STEEL, 'Encadrements_fenetres')
box('Vitre gauche', (.20, 5.15, 2.3), (.03, 1.42, .92), GLASS, 'Vitrages_en_retrait')
for y in (4.43, 5.87):
    box('Montant gauche', (.03, y, 2.3), (.08, .06, 1), STEEL, 'Encadrements_fenetres')
for z in (1.83, 2.77):
    box('Traverse gauche', (.03, 5.15, z), (.08, 1.5, .06), STEEL, 'Encadrements_fenetres')

# The porch's barred service door.
front_frame('Porte de service', 2.2, 3.6, 1.4, .14, 2.98)
box('Vitre porte de service', (2.9, 1.60, 1.55), (1.26, .035, 2.70), GLASS, 'Porte_service')
for z in (.23, 1.49, 1.72, 2.88):
    box('Traverse porte service', (2.9, 1.36, z), (1.30, .07, .07 if z != 1.49 else .23), STEEL, 'Porte_service')
for i in range(9):
    box('Barreau porte service', (2.3 + i * .15, 1.36, 1.55), (.027, .045, 2.67), STEEL, 'Porte_service', .003)
rod('Poignee service', (3.38, 1.27, 1.42), (3.38, 1.27, 1.68), .025, ALU, 'Porte_service')

# Entrance door: a framed metal leaf rotated into the room, plus open grille.
front_frame('Entree', 5.85, 7.45, 0, .14, 3.02)
def leaf_point(origin, angle, point):
    return Vector(origin) + Matrix.Rotation(angle, 3, 'Z') @ Vector(point)


def leaf_box(name, origin, angle, center, size, mat, group, bevel=.005):
    return box(name, leaf_point(origin, angle, center), size, mat, group, bevel, angle)


origin = (5.94, .20, .16)
angle = math.radians(21)
dw, dh = 1.40, 2.76
leaf_box('Vantail entrouvert', origin, angle, (dw / 2, 0, dh / 2), (dw, .055, dh), DOOR, 'Porte_entrouverte', .012)
leaf_box('Panneau central de porte', origin, angle, (dw / 2, -.035, dh / 2), (dw - .22, .028, dh - .28), STEEL, 'Porte_entrouverte', .008)
leaf_box('Panneau en retrait', origin, angle, (dw / 2, -.053, dh / 2), (dw - .29, .018, dh - .35), DOOR, 'Porte_entrouverte', .006)
for z in (.35, 1.38, 2.48):
    rod('Paumelle porte', leaf_point(origin, angle, (0, 0, z)), leaf_point(origin, angle, (0, 0, z + .12)), .035, ALU, 'Porte_entrouverte')
rod('Poignee entree', leaf_point(origin, angle, (1.22, -.11, 1.28)), leaf_point(origin, angle, (1.04, -.11, 1.28)), .025, STEEL, 'Porte_entrouverte')

origin = (7.44, -.10, .14)
angle = math.radians(-35)
gw, gh = 1.48, 2.83
for u in (0, gw):
    leaf_box('Montant portail ouvert', origin, angle, (u, 0, gh / 2), (.055, .055, gh), STEEL, 'Grille_porte_ouverte')
for z in (.025, 1.35, 1.57, gh - .025):
    leaf_box('Traverse portail ouvert', origin, angle, (gw / 2, 0, z), (gw, .055, .055 if z != 1.35 else .25), STEEL, 'Grille_porte_ouverte')
for lo, hi in ((.08, 1.21), (1.62, gh - .08)):
    slope = .43
    for i in range(-4, 9):
        b = i * .18
        pts = []
        for z in (lo, hi):
            u = b + slope * (z - lo)
            if .045 <= u <= gw - .045:
                pts.append((u, 0, z))
        for u in (.045, gw - .045):
            z = lo + (u - b) / slope
            if lo < z < hi:
                pts.append((u, 0, z))
        if len(pts) == 2:
            rod('Barre inclinee portail', leaf_point(origin, angle, pts[0]), leaf_point(origin, angle, pts[1]), .014, STEEL, 'Grille_porte_ouverte')
rod('Poignee portail', leaf_point(origin, angle, (gw - .12, -.09, 1.31)), leaf_point(origin, angle, (gw - .12, -.09, 1.55)), .023, STEEL, 'Grille_porte_ouverte')
for z in (.45, 2.45):
    rod('Gond portail', (7.44, -.1, z), (7.44, -.1, z + .12), .04, ALU, 'Grille_porte_ouverte')

# Flat roof hidden behind a tall overhanging fascia; the barrel roof sits
# behind it, its crown just below the parapet, and overhangs the right side.
box('Sol du porche avance', (2.63, -.33, .07), (5.25, .56, .14), CONCRETE, 'Porche', .012)
box('Dalle de toiture avant', (6, 2.0, RZ + .10), (12.20, 4.9, .20), FASCIA, 'Toiture', .015)
box('Etancheite en retrait', (6, 2.15, RZ + .207), (11.4, 4.3, .025), ROOF, 'Toiture')
for x in (2, 4, 6, 8, 10):
    box('Joint etancheite', (x, 2.15, RZ + .224), (.014, 4.28, .008), DOOR, 'Toiture')
box('Dalle de toiture arriere', (6, 6.45, VZ - .08), (12.20, 4.2, .16), FASCIA, 'Toiture', .01)
# Deep front fascia (0.5 m overhang) with a soffit, drip lip and coping.
box('Bandeau avant epais', (6, -.10, (FB + FT) / 2), (12.70, .80, FT - FB), FASCIA, 'Bandeaux', .015)
box('Larmier sous bandeau', (6, -.47, FB - .03), (12.74, .10, .06), FASCIA, 'Bandeaux', .008)
box('Couvertine avant', (6, -.10, FT + .022), (12.78, .86, .045), ALU, 'Toiture', .005)
for x0, x1, name in ((11.70, 12.35, 'Bandeau lateral droit'), (-.35, .30, 'Acrotere gauche')):
    xc = (x0 + x1) / 2
    box(name, (xc, (-.10 + VY0) / 2 + .2, (FB + FT) / 2), (x1 - x0, VY0 + .10, FT - FB), FASCIA, 'Bandeaux', .015)
    box(name + ' couvertine', (xc, (.33 + VY0 + .15) / 2, FT + .022), (x1 - x0 + .06, VY0 + .15 - .33, .045), ALU, 'Toiture', .005)
    box(name + ' larmier', (x1 - .02 if x1 > 6 else x0 + .02, (-.10 + VY0) / 2 + .2, FB - .03), (.10, VY0 + .10, .06), FASCIA, 'Bandeaux', .008)
box('Acrotere arriere du toit plat', (6, VY0 - .05, (RZ + FT) / 2 - .10), (12.0, .24, FT - RZ - .2), FASCIA, 'Bandeaux', .01)
box('Bandeau arriere', (6, 8.48, VZ - .18), (12.70, .30, .40), FASCIA, 'Bandeaux', .01)
for x in (-.19, 12.19):
    box('Bandeau lateral bas arriere', (x, (VY0 + 8.63) / 2, VZ - .18), (.32, 8.63 - VY0, .40), FASCIA, 'Bandeaux', .01)

cross = [(VY0 + (VY1 - VY0) * i / 40, VZ + VR * math.sin(math.pi * i / 40)) for i in range(41)]
verts = [(x, y, z) for x in (VX0, VX1) for y, z in cross]
mesh('Tole cintree avec epaisseur', verts, [(i, i + 41, i + 42, i + 1) for i in range(40)], SHEET, 'Verriere_cintree', .035)
for i in range(1, 40, 2):
    y, z = cross[i]
    rod('Joint debout de tole', (VX0, y, z + .022), (VX1, y, z + .022), .012, ALU, 'Verriere_cintree')
for y, z in (cross[0], cross[-1]):
    rod('Gouttiere', (VX0, y, z - .02), (VX1, y, z - .02), .07, ALU, 'Verriere_cintree', 12)
for x in (VX0 + .1, 4, 8, 11.9, VX1 - .06):
    for p, q in zip(cross, cross[1:]):
        rod('Arceau porteur', (x, p[0], p[1] - .035), (x, q[0], q[1] - .035), .045, STEEL, 'Charpente_verriere')
    rod('Entrait de charpente', (x, VY0, VZ), (x, VY1, VZ), .05, STEEL, 'Charpente_verriere')
    for i in range(0, 40, 5):
        p, q = cross[i], cross[min(i + 5, 40)]
        rod('Diagonale de charpente', (x, p[0], VZ), (x, q[0], q[1] - .06), .022, STEEL, 'Charpente_verriere')
        rod('Montant de charpente', (x, q[0], VZ), (x, q[0], q[1] - .06), .022, STEEL, 'Charpente_verriere')
# Left gable glazed; the right end stays open (canopy over the side yard).
mesh('Vitrage de tympan cintre', [(VX0 + .12, (VY0 + VY1) / 2, VZ)] + [(VX0 + .12, y, z - .06) for y, z in cross],
     [(0, i + 1, i + 2) for i in range(40)], GLASS, 'Vitrages_verriere', .018)
for y in (VY0 + .1, VY1 - .1):
    rod('Poteau verriere droite', (VX1 - .06, y, .05), (VX1 - .06, y, VZ), .06, STEEL, 'Charpente_verriere', 12)
    box('Platine poteau', (VX1 - .06, y, .03), (.25, .25, .04), STEEL, 'Charpente_verriere')
    rod('Console poteau', (VX1 - .06, y, VZ - .9), (12.0, y, VZ - .05), .03, STEEL, 'Charpente_verriere')
rod('Longrine de rive', (12.0, VY0 + .1, VZ - .03), (VX1, VY0 + .1, VZ - .03), .05, STEEL, 'Charpente_verriere')
rod('Longrine de rive', (12.0, VY1 - .1, VZ - .03), (VX1, VY1 - .1, VZ - .03), .05, STEEL, 'Charpente_verriere')


def signboard(name, x0, x1, y, z0, z1, mat):
    box(name + ' caisson', ((x0 + x1) / 2, y + .04, (z0 + z1) / 2), (x1 - x0 + .045, .10, z1 - z0 + .045), ALU, 'Enseignes', .012)
    mesh(name + ' visuel', [(x0, y - .014, z0), (x1, y - .014, z0), (x1, y - .014, z1), (x0, y - .014, z1)],
         [(0, 1, 2, 3)], mat, 'Enseignes', uv_coords=[(0, 0), (1, 0), (1, 1), (0, 1)])


signboard('Enseigne surete nationale', 3.45, 8.15, -.60, 4.13, 5.13, SIGN)
signboard('Plaque police projetante', -1.62, -.12, -.64, 4.02, 5.06, SMALL_SIGN)
rod('Fixation plaque police', (-1.62, -.60, 5.13), (.25, -.60, 5.13), .03, ALU, 'Enseignes')
for x in (-1.3, -.45):
    rod('Suspente plaque police', (x, -.60, 5.06), (x, -.60, 5.13), .018, ALU, 'Enseignes')


def camera(name, anchor, direction):
    p, d = Vector(anchor), Vector(direction).normalized()
    outward = Vector((0, -1, 0)) if p.x < 12 else Vector((1, 0, 0))
    stem = p + outward * .16
    rod(name + ' platine', p - outward * .025, p + outward * .025, .085, CAMERA, name, 20)
    rod(name + ' bras', p, stem, .028, ALU, name, 12)
    center = stem + Vector((0, 0, -.035))
    rod(name + ' corps cylindrique', center - d * .13, center + d * .17, .065, CAMERA, name, 24)
    rod(name + ' pare soleil', center - d * .02 + Vector((0, 0, .012)), center + d * .20 + Vector((0, 0, .012)), .070, CAMERA, name, 24)
    rod(name + ' bague noire', center + d * .198, center + d * .216, .057, STEEL, name, 24)
    rod(name + ' lentille', center + d * .217, center + d * .223, .029, LENS, name, 24)


camera('Camera_avant_gauche', (1.35, -.505, 3.80), (-.28, -1, -.24))
camera('Camera_avant_droite', (11.65, -.015, 3.72), (-.65, -1, -.25))
camera('Camera_laterale_avant', (12.015, .45, 3.72), (1, -.65, -.25))
camera('Camera_laterale_arriere', (12.015, 7.8, 2.97), (1, .35, -.26))

# Small left access rail and rear boundary fence.
for y in (-.3, .9, 2.1):
    rod('Potelet rampe', (-1.10, y, .05), (-1.10, y, 1.10), .033, ALU, 'Garde_corps')
for z in (.38, .72, 1.10):
    rod('Lisse rampe', (-1.10, -.3, z), (-1.10, 2.1, z), .028, ALU, 'Garde_corps')
box('Bordure rampe', (-1.10, .9, .12), (.15, 2.8, .24), CONCRETE, 'Garde_corps', .015)
box('Muret cloture arriere droite', (12.45, 9.05, .25), (.16, 1.30, .5), CONCRETE, 'Cloture_arriere', .015)
for y in (8.4, 9.0, 9.65):
    box('Poteau cloture', (12.45, y, 1.0), (.045, .045, 1.55), STEEL, 'Cloture_arriere')
for z in (.56, .87, 1.18, 1.49, 1.73):
    rod('Fil horizontal cloture', (12.45, 8.4, z), (12.45, 9.65, z), .006, STEEL, 'Cloture_arriere', 6)
for i in range(23):
    y = 8.4 + 1.25 * i / 22
    rod('Fil vertical cloture', (12.45, y, .55), (12.45, y, 1.74), .006, STEEL, 'Cloture_arriere', 6)

# Lattice telecom mast with four tapered legs, antenna and real tension cables.
mx, my, base, height = 10.60, 1.45, RZ + .20, 3.70
def mast_corner(z, sx, sy):
    half = .34 - .20 * (z - base) / height
    return (mx + sx * half, my + sy * half, z)
for sx in (-1, 1):
    for sy in (-1, 1):
        rod('Montant pylone', mast_corner(base, sx, sy), mast_corner(base + height, sx, sy), .023, ALU, 'Pylone_telecom')
for level in range(8):
    z0, z1 = base + height * level / 8, base + height * (level + 1) / 8
    for side in range(4):
        corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        a, b = corners[side], corners[(side + 1) % 4]
        rod('Entretoise pylone', mast_corner(z0, *a), mast_corner(z0, *b), .014, ALU, 'Pylone_telecom')
        rod('Diagonale pylone', mast_corner(z0, *a), mast_corner(z1, *b), .012, ALU, 'Pylone_telecom')
box('Antenne panneau', (mx + .30, my, base + height - .25), (.18, .11, .60), CAMERA, 'Pylone_telecom', .028)
box('Socle pylone', (mx, my, base + .06), (.9, .9, .12), CONCRETE, 'Pylone_telecom', .01)
for endpoint in ((0.0, -.15, FT + .07), (12.0, VY0 - .05, FT + .07), (0.0, VY0 - .05, FT + .07)):
    box('Ancrage de hauban', endpoint, (.12, .12, .045), ALU, 'Haubans', .004)
    # Slight cable sag between anchor points, modelled as short tube segments.
    a, b = Vector((mx, my, base + height * .7)), Vector(endpoint)
    pts = [a.lerp(b, i / 16) - Vector((0, 0, .12 * math.sin(math.pi * i / 16))) for i in range(17)]
    for p, q in zip(pts, pts[1:]):
        rod('Hauban', p, q, .008, STEEL, 'Haubans', 6)

# A subdivided waving flag, with a pentagram following the fabric on both sides.
fx, fy, ftop = mx - .02, my - .02, base + height + 1.75
rod('Hampe drapeau', (fx, fy, base + height - 1.2), (fx, fy, ftop + .12), .035, ALU, 'Drapeau', 16)
rod('Pommeau hampe', (fx, fy, ftop + .12), (fx, fy, ftop + .2), .05, ALU, 'Drapeau', 12)
for z in (base + height - 1.15, base + height - .05):
    box('Collier hampe', (fx, fy, z), (.30, .30, .05), ALU, 'Drapeau', .005)
def cloth(u, v, offset=0):
    return (fx - .035 - 1.95 * u,
            fy + .16 * u * math.sin(7 * u + 1.4 * v) + offset,
            ftop - 1.32 * v - .27 * u * u + .045 * math.sin(9 * u) * u)
nu, nv = 32, 16
verts = [cloth(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
faces = []
for j in range(nv):
    for i in range(nu):
        a = j * (nu + 1) + i
        faces.append((a, a + 1, a + nu + 2, a + nu + 1))
flag = mesh('Tissu ondule', verts, faces, RED, 'Drapeau', .004)
for p in flag.data.polygons:
    p.use_smooth = True
tips = [(.52 + .14 * math.sin(2 * math.pi * k / 5), .49 - .205 * math.cos(2 * math.pi * k / 5)) for k in range(5)]
for offset in (-.007, .008):
    for k in range(5):
        a, b = Vector(tips[k]), Vector(tips[(k + 2) % 5])
        normal = Vector((-(b - a).y, (b - a).x)).normalized() * .006
        vs = []
        for j in range(13):
            p = a.lerp(b, j / 12)
            for s in (-1, 1):
                q = p + normal * s
                vs.append(cloth(q.x, q.y, offset))
        mesh('Etoile verte sur tissu', vs, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(12)], GREEN, 'Drapeau')

# Compact planted shrub: actual leaf polygons distributed in a volume.
for i in range(6):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(8.47 + .22 * i, -.38, .35))
    core = bpy.context.object
    core.name = 'Coeur dense du buisson'
    core.scale = (.29, .25, .25)
    add(core, 'Massif_vegetal', LEAVES[0])
for idx, leafmat in enumerate(LEAVES):
    verts, faces = [], []
    for i in range(340):
        x, y, z = random.uniform(8.25, 9.80), random.uniform(-.72, -.07), random.uniform(.12, .66)
        radius = random.uniform(.032, .072)
        rot = Matrix.Rotation(random.uniform(0, math.tau), 3, 'Z') @ Matrix.Rotation(random.uniform(-1.2, 1.2), 3, 'X')
        start = len(verts)
        for p in ((-radius, 0, 0), (0, radius * .48, .008), (radius, 0, 0), (0, -radius * .48, 0)):
            verts.append(tuple(Vector((x, y, z)) + rot @ Vector(p)))
        faces.append((start, start + 1, start + 2, start + 3))
    mesh('Feuilles du massif', verts, faces, leafmat, 'Massif_vegetal')

# V23 photographic glazing (same three textures as the Codex revision),
# mapped 0..1 across each pane instead of metric UVs.
def photo_glass(name, tex, axis):
    m = material('V23 ' + tex, (1, 1, 1), .58, texture=TEX23 / (tex + '.jpg'))
    obj = next(o for o in GROUPS['Vitrages_en_retrait'] if o.name.startswith(name))
    obj.data.materials.clear(); obj.data.materials.append(m)
    vs = [v.co for v in obj.data.vertices]
    lo = min(v[axis] for v in vs); hi = max(v[axis] for v in vs)
    zl = min(v.z for v in vs); zh = max(v.z for v in vs)
    uv = obj.data.uv_layers.active.data
    for li, loop in enumerate(obj.data.loops):
        v = vs[loop.vertex_index]
        uv[li].uv = ((v[axis] - lo) / (hi - lo), (v.z - zl) / (zh - zl))
photo_glass('Fenetre etroite du porche vitre', 'vitre_porche', 0)
photo_glass('Fenetre avant en angle vitre', 'vitre_angle', 0)
photo_glass('Long vitrage lateral', 'vitre_laterale', 1)

# Apply bevels/thickness, then merge by named architectural part for Godot.
for group, objects in GROUPS.items():
    for obj in objects:
        bpy.context.view_layer.objects.active = obj
        for mod in list(obj.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    objects[0].name = group

objects = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
for obj in objects:
    obj.select_set(True)
    obj.data.update()
bpy.context.view_layer.objects.active = objects[0]
bpy.ops.export_scene.gltf(filepath=str(OUT / 'commissariat_3d_v2_claude.glb'), export_format='GLB',
    use_selection=True, export_apply=True, export_image_format='AUTO', export_yup=True)
stats = {'vertices': sum(len(o.data.vertices) for o in objects),
         'triangles': sum(len(p.vertices) - 2 for o in objects for p in o.data.polygons)}
print('EXPORTED', OUT / 'commissariat_3d_v2_claude.glb', stats)
