"""Hotel Bellevue - "touche Claude".

Reprend la pipeline V2.3 de Codex (tools/hotel_bellevue_v23/build.py, textures
photo rectifiees de assets/all_new_models_v23/hotel_bellevue/textures) mais
change la volumetrie pour coller a la reference :
  - plan en L concave : aile hotel (enseignes) au fond de la cour, longue aile
    droite (restaurant) qui avance vers la rue, comme sur la photo ;
  - angles arrondis style streamline / Art deco (angle avant-gauche de l'aile
    hotel, angle sud-est de l'aile droite, auvent d'entree arrondi) ;
  - bandeaux horizontaux continus (cordon de rez-de-chaussee, appuis bleus,
    casquettes blanches, couvertines) qui epousent les arrondis ;
  - hauteurs en gradins : aile hotel 11.6 m, aile droite 12.6 m, cage
    d'escalier et lame verticale a 13.9 m ; rez-de-chaussee restaurant en
    avancee beige sous un bandeau en porte-a-faux ;
  - cour pavee fermee par la cloture (muret calcaire, barreaux bleus, totems
    roses), drapeaux devant les enseignes, palmier, jardinieres.
Meme repere que l'ancien GLB (Z haut dans Blender, rue cote -Y, sol z=0),
emprise conservee ~ X[-0.5,23] Y[-5.6,20.1].

Lancement : blender -b -t 4 --python tools/touche_claude/hotel_bellevue/build.py
"""
import os, sys, math, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUTROOT = ROOT / 'assets/models_touche_claude'
os.environ['BUILDING_V2_OUTPUT_ROOT'] = str(OUTROOT)
sys.path.insert(0, str(ROOT / 'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building

SRC = ROOT / 'assets/all_new_models_v23/hotel_bellevue'   # lecture seule
T = SRC / 'textures'
ann = json.loads((SRC / 'facade_annotations.json').read_text())
b = Building('hotel_bellevue')


def lin(rgb):
    return tuple((v/255/12.92 if v/255 <= .04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)

# ---------------------------------------------------------------- materials
# Teintes echantillonnees sur reference.png
white = b.mat('Enduit blanc', lin((226, 224, 216)), .88)
trim = b.mat('Beton clair corniche', lin((206, 205, 196)), .8)
beige = b.mat('Enduit beige rdc', lin((222, 202, 172)), .86)
blue = b.mat('Bleu Bellevue', lin((10, 82, 150)), .45, .1)
band_blue = b.mat('Bandeau bleu', lin((32, 112, 175)), .5, .1)
letters = b.mat('Lettres bleues', lin((22, 62, 140)), .45)
alum = b.mat('Aluminium', lin((155, 165, 163)), .32, .55)
glass = b.mat('Verre bleu sombre', lin((48, 78, 96)), .25, .15)
sand = b.mat('Pierre calcaire', lin((208, 182, 140)), .86)
dark = b.mat('Interieur ombre', lin((25, 28, 27)), .91)
roof = b.mat('Etancheite toiture', lin((172, 170, 163)), .94)
pink = b.mat('Chapeaux roses', lin((226, 160, 182)), .84)
wood = b.mat('Portes bois', lin((88, 46, 20)), .6)
paving = b.mat('Dallage beige', lin((192, 176, 158)), .9)
rail_blue = b.mat('Garde-corps bleu', lin((40, 150, 205)), .4, .3)
leaf = b.mat('Feuillage', lin((60, 104, 34)), .94)
hedge = b.mat('Haie', lin((52, 92, 34)), .95)
trunk = b.mat('Tronc palmier', lin((120, 98, 72)), .95)


def sphere(name, loc, radius, mat, group, seg=10, rings=6):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=radius, location=loc)
    return b.add(bpy.context.object, name, mat, group)

# ---------------------------------------------------------------- geometry helpers
SEG = 10  # segments per rounded corner


def rr_loop(x0, y0, x1, y1, r, seg=SEG):
    """Rounded rectangle loop (CCW from top). r = dict(sw,se,ne,nw)."""
    pts = []
    corners = [('sw', x0, y0, 180), ('se', x1, y0, 270), ('ne', x1, y1, 0), ('nw', x0, y1, 90)]
    for key, cx, cy, a0 in corners:
        rad = r.get(key, 0)
        if rad <= 1e-6:
            pts.append((cx, cy))
            continue
        sx = 1 if key in ('sw', 'nw') else -1
        sy = 1 if key in ('sw', 'se') else -1
        ccx, ccy = cx + sx*rad, cy + sy*rad
        for i in range(seg + 1):
            a = math.radians(a0 + 90*i/seg)
            pts.append((ccx + rad*math.cos(a), ccy + rad*math.sin(a)))
    return pts


def offset_rr(x0, y0, x1, y1, r, d, seg=SEG):
    """Same rounded rectangle grown by d (negative shrinks); radii follow."""
    rr = {k: (v + d if v > 0 else 0) for k, v in r.items()}
    return rr_loop(x0 - d, y0 - d, x1 + d, y1 + d, rr, seg)


def prism(name, loop, z0, z1, mat, group):
    n = len(loop)
    verts = [(x, y, z0) for x, y in loop] + [(x, y, z1) for x, y in loop]
    faces = [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))]
    faces += [(i, (i+1) % n, (i+1) % n + n, i + n) for i in range(n)]
    return b.mesh(name, verts, faces, mat, group)


def ring(name, outer, inner, z0, z1, mat, group):
    n = len(outer)
    assert n == len(inner)
    v = [(x, y, z0) for x, y in outer] + [(x, y, z1) for x, y in outer] + \
        [(x, y, z0) for x, y in inner] + [(x, y, z1) for x, y in inner]
    O0, O1, I0, I1 = 0, n, 2*n, 3*n
    f = []
    for i in range(n):
        j = (i+1) % n
        f.append((O0+i, O0+j, O1+j, O1+i))        # outer side
        f.append((I0+j, I0+i, I1+i, I1+j))        # inner side
        f.append((O1+i, O1+j, I1+j, I1+i))        # top
        f.append((O0+j, O0+i, I0+i, I0+j))        # bottom
    return b.mesh(name, v, f, mat, group)


def arc_wall(name, cx, cy, r_out, r_in, a0, a1, z0, z1, mat, group='Murs', seg=SEG):
    outer = [(cx + r_out*math.cos(math.radians(a0 + (a1-a0)*i/seg)), cy + r_out*math.sin(math.radians(a0 + (a1-a0)*i/seg))) for i in range(seg+1)]
    inner = [(cx + r_in*math.cos(math.radians(a0 + (a1-a0)*i/seg)), cy + r_in*math.sin(math.radians(a0 + (a1-a0)*i/seg))) for i in range(seg+1)]
    n = seg + 1
    v = [(x, y, z0) for x, y in outer] + [(x, y, z1) for x, y in outer] + [(x, y, z0) for x, y in inner] + [(x, y, z1) for x, y in inner]
    O0, O1, I0, I1 = 0, n, 2*n, 3*n
    f = []
    for i in range(seg):
        j = i + 1
        f += [(O0+i, O0+j, O1+j, O1+i), (I0+j, I0+i, I1+i, I1+j), (O1+i, O1+j, I1+j, I1+i), (O0+j, O0+i, I0+i, I0+j)]
    f += [(O0, O1, I1, I0), (O0+seg, I0+seg, I1+seg, O1+seg)]
    return b.mesh(name, v, f, mat, group)


def uv_pane(ob, axis, lo, hi, z0, z1, flip=False):
    layer = ob.data.uv_layers.active.data
    for loop in ob.data.loops:
        v = ob.data.vertices[loop.vertex_index].co + ob.location
        along = v.x if axis == 'X' else v.y
        u = (along - lo)/(hi - lo)
        layer[loop.index].uv = ((1 - u) if flip else u, (v.z - z0)/(z1 - z0))


def photo_band(axis, face, a, c, z0, z1, name, outward, flip=False):
    """Inset photo-textured panes from the measured intervals (Codex V2.3)."""
    holes = []
    for i, (u, v) in enumerate(ann[name]['intervals']):
        if flip:
            lo, hi = c - (c-a)*v, c - (c-a)*u
        else:
            lo, hi = a + (c-a)*u, a + (c-a)*v
        pane = b.mat(name + ' vitre ' + str(i), (1, 1, 1), .5, .02, image=T/(name + '_' + str(i) + '.jpg'))
        pane.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .15
        b.window('Baie Bellevue', axis, face, lo, hi, z0, z1, alum, pane, outward)
        uv_pane(b.groups['Vitrages'][-1], axis, lo, hi, z0, z1, flip)
        holes.append((lo, hi, z0, z1))
    return holes


def plain_windows(axis, face, spans, z0, z1, outward):
    for lo, hi in spans:
        b.window('Fenetre', axis, face, lo, hi, z0, z1, alum, glass, outward)
    return [(lo, hi, z0, z1) for lo, hi in spans]

# ======================================================================
# Footprint (metres, Blender Z-up, street on -Y)
#   Aile hotel  : X 0..15.5,  Y 9.5..19, h 11.6, angle SW arrondi R 2.5
#   Aile droite : X 15.5..22.8, Y -3.4..20.1, h 12.6, angle SE arrondi R 2.5
#   RDC restaurant en avancee : X 14.6..15.5, Y -3.4..9.5, h 3.45
# ======================================================================
FX0, FX1, FY0, FY1, FH, FR = 0.0, 15.5, 9.5, 19.0, 11.6, 2.5
RX0, RX1, RY0, RY1, RH, RR = 15.5, 22.8, -3.4, 20.1, 12.6, 2.5
GX0 = 14.6
TW = .26     # wall thickness
ZB = [(4.4, 5.9), (7.6, 9.1)]    # window bands (bas, haut)

# ---------------------------------------------------------------- aile hotel
FW0, FW1 = 6.6, 14.9   # measured window band on the hotel facade
front_holes = []
for (z0, z1), name in zip(ZB, ('fenetres_avant_bas', 'fenetres_avant_haut')):
    front_holes += photo_band('X', FY0, FW0, FW1, z0, z1, name, -1)
front_holes += [(2.9, 7.8, .55, 2.6), (8.9, 14.5, .3, 3.2)]
b.wall('X', FY0 + TW/2, FX0 + FR, FX1, 0, FH, front_holes, white)
arc_wall('Angle arrondi aile hotel', FX0 + FR, FY0 + FR, FR, FR - TW, 180, 270, 0, FH, white)
west_holes = plain_windows('Y', FX0, [(13.4, 14.8), (16.2, 17.6)], 4.4, 5.9, -1) + \
    plain_windows('Y', FX0, [(13.4, 14.8), (16.2, 17.6)], 7.6, 9.1, -1)
b.wall('Y', FX0 + TW/2, FY0 + FR, FY1 - TW, 0, FH, west_holes, white)   # walls butt, never overlap coplanar
back_spans = [(1.2, 3.2), (4.6, 6.6), (8.0, 10.0), (11.4, 13.4)]
back_holes = []
for z0, z1 in ZB:
    back_holes += plain_windows('X', FY1, back_spans, z0, z1, 1)
back_holes += plain_windows('X', FY1, [(2.0, 4.0), (9.0, 11.0)], .9, 2.4, 1)
b.wall('X', FY1 - TW/2, FX0, FX1, 0, FH, back_holes, white)

fr = dict(sw=FR)
prism('Dalle sol aile hotel', offset_rr(FX0, FY0, FX1, FY1, fr, -.02), .02, .18, trim, 'Planchers')
prism('Toiture aile hotel', offset_rr(FX0, FY0, FX1, FY1, fr, -TW + .01), FH - .45, FH - .3, roof, 'Toitures')
ring('Couvertine aile hotel', offset_rr(FX0, FY0, FX1, FY1, fr, .12), offset_rr(FX0, FY0, FX1, FY1, fr, -.34), FH, FH + .14, trim, 'Acroteres')
# Cordon continu du rez-de-chaussee qui epouse l'arrondi
ring('Cordon rdc aile hotel', offset_rr(FX0, FY0, FX1 - .02, FY1, fr, .16), offset_rr(FX0, FY0, FX1 - .02, FY1, fr, -.05), 3.3, 3.55, trim, 'Bandeaux')
# Bandeau haut sous l'acrotere (ligne d'ombre Art deco)
ring('Bandeau haut aile hotel', offset_rr(FX0, FY0, FX1 - .02, FY1, fr, .07), offset_rr(FX0, FY0, FX1 - .02, FY1, fr, -.05), FH - .75, FH - .55, trim, 'Bandeaux')
# Appuis bleus et casquettes blanches de la bande vitree
for z0, z1 in ZB:
    b.box('Appui bleu', ((FW0 + FW1)/2 + .1, FY0 - .1, z0 - .07), (FW1 - FW0 + .5, .26, .12), band_blue, 'Appuis')
    b.box('Casquette', ((FW0 + FW1)/2 + .1, FY0 - .14, z1 + .16), (FW1 - FW0 + .5, .34, .1), trim, 'Bandeaux')
# Zellige entre les groupes de baies (positions mesurees par Codex)
zellige = b.mat('Mosaique bleue photo', (1, 1, 1), .83, image=T/'zellige.jpg')
for u in (.249, .65, .976):
    x = FW0 + (FW1 - FW0)*u
    for z0, z1 in ZB:
        ob = b.box('Panneau zellige', (x, FY0 - .03, (z0+z1)/2), (.36, .06, 1.5), zellige, 'Zellige')
        b.painted_uv(ob, 'X', x - .18, x + .18, z0, z1)
# Lettrage principal en relief
b.text('hotel bellevue facade', 'hotel bellevue', ((FW0 + FW1)/2, FY0 - .05, 10.25), .98, letters)
# Quatre caissons d'enseigne bleus arrondis, en saillie au-dessus de l'angle arrondi
for name, z in [('hotel', 9.45), ('terrasse', 7.85), ('restaurant', 6.25), ('cafeteria', 4.65)]:
    b.box('Enseigne bleue ' + name, (3.9, FY0 - .15, z), (5.0, .72, 1.08), blue, 'Caissons_enseignes', .16)
    mat = b.mat('Texte photo ' + name, (1, 1, 1), .8, image=T/(name + '.jpg'))
    b.mesh('Face enseigne ' + name, [(1.5, FY0 - .515, z - .43), (6.3, FY0 - .515, z - .43), (6.3, FY0 - .515, z + .43), (1.5, FY0 - .515, z + .43)],
           [(0, 1, 2, 3)], mat, 'Textes_enseignes', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
# Rez-de-chaussee : baie a grille bleue sous les enseignes
b.window('Baie basse grille', 'X', FY0, 2.9, 7.8, .55, 2.6, blue, glass, -1)
for x in [2.95 + i*.38 for i in range(13)]:
    b.rod('Grille avant', (x, FY0 - .08, .55), (x, FY0 - .08, 2.6), .017, blue, 'Grilles', 6)
for z in (.65, 1.05, 1.45, 1.85, 2.25):
    b.rod('Traverse grille', (2.9, FY0 - .08, z), (7.8, FY0 - .08, z), .018, blue, 'Grilles', 6)
# Hall vitre + auvent arrondi sur colonnes
b.window('Entree vitree', 'X', FY0, 8.9, 14.5, .3, 3.2, alum, glass, -1)
for x in (11.2, 12.2):
    b.rod('Poignee entree', (x, FY0 + .12, 1.2), (x, FY0 + .12, 1.85), .023, alum, 'Poignees')
cr = dict(sw=1.0, se=0.0)
prism('Auvent entree', rr_loop(8.6, FY0 - 3.1, 14.6, FY0 + .2, cr), 3.4, 3.72, trim, 'Entree')
ring('Rive bleue auvent', offset_rr(8.6, FY0 - 3.1, 14.6, FY0 + .2, cr, .04), offset_rr(8.6, FY0 - 3.1, 14.6, FY0 + .2, cr, -.02), 3.36, 3.5, band_blue, 'Entree')
for x in (9.3, 13.9):
    b.rod('Colonne auvent', (x, FY0 - 2.55, .2), (x, FY0 - 2.55, 3.4), .15, alum, 'Entree', 16)
b.text('hotel bellevue auvent', 'hotel bellevue', (11.6, FY0 - 2.75, 3.98), .55, letters)
for i in range(3):
    b.box('Marche entree', (11.6, FY0 - 3.35 - i*.3, .08 + (2-i)*.075), (4.2, .5, .15), trim, 'Escalier')

# ---------------------------------------------------------------- aile droite
RW0, RW1 = RY0 + 1.0, FY0 - .6   # ribbon window band on the courtyard face (photo strips)
west_r = []
for (z0, z1), name in zip(ZB, ('fenetres_droite_bas', 'fenetres_droite_haut')):
    west_r += photo_band('Y', RX0, RW0, RW1, z0, z1, name, -1, flip=True)
b.wall('Y', RX0 + TW/2, RY0 + TW, RY1 - TW, 0, RH, west_r, white)
# south (street) face, straight part then rounded SE corner
vent = (17.3, 19.3, 9.65, 11.45)   # grille reduite dans le bandeau haut
# Facade rue de l'aile droite : deux rangees de fenetres en bandeau (vitres photo mesurees)
SW0, SW1, NP = 16.6, 20.25, 4
south_holes = [vent]
for (z0, z1), name in zip(ZB, ('fenetres_droite_bas', 'fenetres_droite_haut')):
    step = (SW1 - SW0)/NP
    for k, idx in enumerate((1, 3, 6, 8)):
        lo, hi = SW0 + k*step + .035, SW0 + (k+1)*step - .035
        pane = b.mat(name + ' vitre ' + str(idx), (1, 1, 1), .5, .02, image=T/(name + '_' + str(idx) + '.jpg'))
        b.window('Baie rue aile droite', 'X', RY0, lo, hi, z0, z1, alum, pane, -1)
        uv_pane(b.groups['Vitrages'][-1], 'X', lo, hi, z0, z1)
        south_holes.append((lo, hi, z0, z1))
b.wall('X', RY0 + TW/2, RX0, RX1 - RR, 0, RH, south_holes, white)
# Angle arrondi sud-est : bandeaux vitres courbes qui prolongent la facade rue
ACX, ACY = RX1 - RR, RY0 + RR
for z0, z1 in ((0, ZB[0][0]), (ZB[0][1], ZB[1][0]), (ZB[1][1], RH)):
    arc_wall('Angle arrondi aile droite', ACX, ACY, RR, RR - TW, 270, 360, z0, z1, white)
for z0, z1 in ZB:
    arc_wall('Vitrage courbe', ACX, ACY, RR - .16, RR - .19, 270, 360, z0, z1, glass, 'Vitrages')
    for zz in (z0 + .025, z1 - .025):
        arc_wall('Traverse courbe', ACX, ACY, RR - .1, RR - .2, 270, 360, zz - .025, zz + .025, alum, 'Huisseries')
    for k in range(1, 4):
        a = math.radians(270 + 90*k/4); r = RR - .13
        b.box('Meneau courbe', (ACX + r*math.cos(a), ACY + r*math.sin(a), (z0 + z1)/2), (.05, .05, z1 - z0), alum, 'Huisseries')
east_spans = [(2.0 + i*2.25, 3.7 + i*2.25) for i in range(8)]
east_holes = []
for z0, z1 in ZB + [(.9, 2.4)]:
    east_holes += plain_windows('Y', RX1, east_spans, z0, z1, 1)
b.wall('Y', RX1 - TW/2, RY0 + RR, RY1 - TW, 0, RH, east_holes, white)
north_holes = []
for z0, z1 in ZB:
    north_holes += plain_windows('X', RY1, [(17.0, 18.6), (19.6, 21.2)], z0, z1, 1)
b.wall('X', RY1 - TW/2, RX0, RX1, 0, RH, north_holes, white)

rr_ = dict(se=RR)
prism('Dalle sol aile droite', offset_rr(RX0, RY0, RX1, RY1, rr_, -.02), .02, .18, trim, 'Planchers')
prism('Toiture aile droite', offset_rr(RX0, RY0, RX1, RY1, rr_, -TW + .01), RH - .45, RH - .3, roof, 'Toitures')
ring('Couvertine aile droite', offset_rr(RX0, RY0, RX1, RY1, rr_, .12), offset_rr(RX0, RY0, RX1, RY1, rr_, -.34), RH, RH + .14, trim, 'Acroteres')
ring('Bandeau haut aile droite', offset_rr(RX0, RY0, RX1, RY1, rr_, .07), offset_rr(RX0, RY0, RX1, RY1, rr_, -.05), RH - .75, RH - .55, trim, 'Bandeaux')
# Continuous streamline bands wrapping the rounded corner: blue sills + white eyebrows
for z0, z1 in ZB:
    ring('Appui bleu filant', offset_rr(RX0, RY0, RX1, RY1, rr_, .18), offset_rr(RX0, RY0, RX1, RY1, rr_, -.05), z0 - .13, z0 - .01, band_blue, 'Appuis')
    ring('Casquette filante', offset_rr(RX0, RY0, RX1, RY1, rr_, .3), offset_rr(RX0, RY0, RX1, RY1, rr_, -.05), z1 + .12, z1 + .24, trim, 'Bandeaux')
# Ventilation grille recessed in the street face
b.box('Fond grille ventilation', ((vent[0]+vent[1])/2, RY0 + .2, (vent[2]+vent[3])/2), (vent[1]-vent[0], .04, vent[3]-vent[2]), dark, 'Ventilation')
for z in [vent[2] + .1 + i*.16 for i in range(int((vent[3]-vent[2]-.15)/.16))]:
    b.box('Lame ventilation', ((vent[0]+vent[1])/2, RY0 + .1, z), (vent[1]-vent[0] - .04, .1, .05), alum, 'Ventilation')
# Tall vertical fin at the street corner, rising above the roof (stepped silhouette)
b.box('Lame verticale angle', (RX0 + .45, RY0 - .2, 13.9/2), (1.0, .95, 13.9), white, 'Volumes_toiture')
b.box('Chapeau lame', (RX0 + .45, RY0 - .2, 13.95), (1.15, 1.1, .12), trim, 'Volumes_toiture')
# Stair tower at the junction of the two wings
b.box('Cage escalier', (17.4, 10.8, (RH + 13.9)/2 - .2), (3.4, 3.2, 13.9 - RH + .4), white, 'Volumes_toiture')
b.box('Couvertine cage escalier', (17.4, 10.8, 13.95), (3.6, 3.4, .12), trim, 'Volumes_toiture')
b.box('Cage technique', (20.0, 16.5, RH + .6), (2.4, 2.6, 1.6), white, 'Volumes_toiture')
for x in (6.0, 9.5):
    b.rod('Conduit toiture', (x, 14.0, FH - .3), (x, 14.0, FH + 1.0), .09, alum, 'Cheminees', 10)
    b.box('Chapeau conduit', (x, 14.0, FH + 1.05), (.3, .3, .08), alum, 'Cheminees')

# ---------------------------------------------------------------- RDC restaurant (avancee beige)
g_holes = [(7.0, 8.9, .65, 2.3), (2.6, 4.2, .2, 2.85), (4.5, 6.1, .2, 2.85), (-1.6, 1.2, .65, 2.3)]
b.wall('Y', GX0 + TW/2, RY0, FY0, 0, 3.45, g_holes, beige)
b.wall('X', RY0 + TW/2, GX0 + TW, RX0, 0, 3.45, [], beige)
b.box('Dalle porte-a-faux rdc', ((GX0 + RX0)/2 - .1, (RY0 + FY0)/2 - .08, 3.57), (RX0 - GX0 + .5, FY0 - RY0 + .25, .26), trim, 'Bandeaux')
b.box('Rive bleue rdc', (GX0 - .34, (RY0 + FY0)/2 - .08, 3.5), (.04, FY0 - RY0 + .25, .14), band_blue, 'Bandeaux')
for a, c in ((7.0, 8.9), (-1.6, 1.2)):
    b.window('Fenetre restaurant', 'Y', GX0, a, c, .65, 2.3, blue, glass, -1)
    for y in [a + .05 + i*.32 for i in range(int((c - a)/.32) + 1)]:
        b.rod('Grille restaurant', (GX0 - .08, y, .65), (GX0 - .08, y, 2.3), .016, blue, 'Grilles', 6)
    for z in (.75, 1.15, 1.55, 1.95):
        b.rod('Traverse grille restaurant', (GX0 - .08, a, z), (GX0 - .08, c, z), .016, blue, 'Grilles', 6)
for a, c in ((2.6, 4.2), (4.5, 6.1)):
    b.window('Porte restaurant', 'Y', GX0, a, c, .2, 2.85, wood, wood, -1)
    b.box('Seuil restaurant', (GX0 - .1, (a + c)/2, .1), (.35, c - a, .12), sand, 'Restaurant')
    for y in (a + .55, c - .55):
        b.rod('Poignee restaurant', (GX0 - .06, y, .95), (GX0 - .06, y, 1.45), .022, alum, 'Poignees')
# Rounded blue awning (quarter round) with photo lettering
SA0, SA1 = 2.2, 6.5
for i in range(12):
    a = i*math.pi/24; c = (i+1)*math.pi/24
    def p(t, y):
        return (GX0 - 1.2*math.sin(t), y, 2.95 + .8*math.cos(t))
    b.mesh('Store restaurant', [p(a, SA0), p(c, SA0), p(c, SA1), p(a, SA1)], [(0, 1, 2, 3)], band_blue, 'Store_restaurant', .025)
for y in (SA0, SA1):
    pts = [(GX0, y, 2.95)] + [(GX0 - 1.2*math.sin(i*math.pi/24), y, 2.95 + .8*math.cos(i*math.pi/24)) for i in range(13)]
    b.mesh('Joue store', pts, [tuple(range(len(pts)))], band_blue, 'Store_restaurant')
store = b.mat('Lettrage restaurant photo', (1, 1, 1), .8, image=T/'restaurant_store.jpg')
b.mesh('Bandeau restaurant', [(GX0 - 1.235, SA1, 2.45), (GX0 - 1.235, SA0, 2.45), (GX0 - 1.235, SA0, 2.96), (GX0 - 1.235, SA1, 2.96)],
       [(0, 1, 2, 3)], store, 'Store_restaurant', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
b.mesh('Bandeau store toile', [(GX0 - 1.225, SA0, 2.45), (GX0 - 1.225, SA1, 2.45), (GX0 - 1.225, SA1, 2.96), (GX0 - 1.225, SA0, 2.96)],
       [(0, 1, 2, 3)], band_blue, 'Store_restaurant')
for i in range(24):
    y = SA0 + i*(SA1 - SA0)/24
    b.mesh('Festons toile', [(GX0 - 1.24, y, 2.46), (GX0 - 1.24, y + (SA1-SA0)/48, 2.36), (GX0 - 1.24, y + (SA1-SA0)/24, 2.46)], [(0, 1, 2)], band_blue, 'Store_restaurant', .01)

# ---------------------------------------------------------------- cour, cloture, drapeaux
b.box('Parvis', (11.25, (-5.55 + FY0)/2, -.08), (23.5, FY0 + 5.55, .16), paving, 'Parvis')
FENCE_Y = -5.2
def fence(a, c, piers=True):
    b.box('Muret calcaire', ((a + c)/2, FENCE_Y, .35), (c - a, .26, .7), sand, 'Cloture')
    b.box('Couvertine muret', ((a + c)/2, FENCE_Y, .73), (c - a, .34, .06), trim, 'Cloture')
    b.railing((a, FENCE_Y), (c, FENCE_Y), .76, rail_blue, 'Cloture_bleue', height=.95, horizontal=4)
    if piers:
        for x in [a + i*1.9 for i in range(int((c - a)/1.9) + 1)]:
            b.box('Pilier pierre cloture', (x, FENCE_Y, .95), (.34, .4, 1.9), sand, 'Piliers')
            b.box('Chapeau pilier', (x, FENCE_Y, 1.93), (.42, .48, .08), trim, 'Piliers')
            sphere('Globe luminaire', (x, FENCE_Y, 2.1), .14, white, 'Luminaires')
fence(-.3, 9.2)
fence(14.0, 22.8, piers=False)
for x in (14.0, 22.8):
    b.box('Pilier pierre cloture', (x, FENCE_Y, .95), (.34, .4, 1.9), sand, 'Piliers')
# side fences closing the courtyard
b.box('Muret lateral', (-.3, (FENCE_Y + 12.0)/2, .35), (.26, 12.0 - FENCE_Y, .7), sand, 'Cloture')
b.railing((-.3, FENCE_Y), (-.3, 12.0), .7, rail_blue, 'Cloture_bleue', height=.95, horizontal=4)
b.box('Haie', (4.4, FENCE_Y + .75, .55), (9.0, .9, 1.1), hedge, 'Vegetation', .2)
b.box('Haie restaurant', (19.0, RY0 - 1.0, .45), (5.5, .8, .9), hedge, 'Vegetation', .2)
# Entrance totems with pink pyramid caps and photo panels
for x, label in ((9.85, 'totem_panneau'), (13.35, 'entree_panneau')):
    b.box('Pilier entree', (x, FENCE_Y, 1.65), (.95, .85, 3.3), sand, 'Piliers_entree', .025)
    verts = [(x + dx, FENCE_Y + dy, 3.3) for dx, dy in ((-.6, -.55), (.6, -.55), (.6, .55), (-.6, .55))] + [(x, FENCE_Y, 3.9)]
    b.mesh('Chapeau rose', verts, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], pink, 'Piliers_entree')
    b.box('Corniche totem', (x, FENCE_Y, 3.27), (1.1, 1.0, .1), pink, 'Piliers_entree')
    mat = b.mat(label, (1, 1, 1), .87, image=T/(label + '.jpg'))
    b.mesh('Panneau entree', [(x - .39, FENCE_Y - .44, .8), (x + .39, FENCE_Y - .44, .8), (x + .39, FENCE_Y - .44, 2.98), (x - .39, FENCE_Y - .44, 2.98)],
           [(0, 1, 2, 3)], mat, 'Panneaux_entree', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
# Flags in front of the signs (same cloth construction as Codex)
flag_specs = [('USA', [(177, 20, 37), (245, 242, 233)], 'stripe'), ('France', [(12, 52, 135), (239, 238, 227), (195, 25, 43)], 'vertical'),
              ('Europe', [(11, 48, 140)], 'europe'), ('Algerie', [(15, 117, 69), (239, 238, 229)], 'vertical'),
              ('Maroc', [(188, 23, 37)], 'maroc'), ('Italie', [(11, 129, 76), (238, 236, 225), (193, 29, 41)], 'vertical')]
for idx, (name, colors, kind) in enumerate(flag_specs):
    x = 5.6 + idx*.75; y = FY0 - 2.6; top = 7.4 + idx*.28
    b.rod('Mat drapeau ' + name, (x, y, 0), (x, y, top), .03, alum, 'Drapeaux', 10)
    sphere('Boule mat', (x, y, top + .07), .075, trim, 'Drapeaux', 8, 5)
    mats = [b.mat(name + str(i), lin(rgb), .9) for i, rgb in enumerate(colors)]
    nx, nz = 10, 16; verts = []
    for iz in range(nz + 1):
        t = iz/nz
        for ix in range(nx + 1):
            u = ix/nx
            verts.append((x - .02 - u*.7*(.7 + .3*t), y - .03 - .12*math.sin(u*8 + t*5)*u, top - .15 - t*2.6 - .1*u))
    faces = [(iz*(nx+1) + ix, iz*(nx+1) + ix + 1, (iz+1)*(nx+1) + ix + 1, (iz+1)*(nx+1) + ix) for iz in range(nz) for ix in range(nx)]
    ob = b.mesh('Toile drapeau ' + name, verts, faces, mats[0], 'Drapeaux', .006)
    for m in mats[1:]:
        ob.data.materials.append(m)
    for face in ob.data.polygons:
        ix = face.index % nx; iz = face.index//nx
        face.material_index = (iz % 2 if kind == 'stripe' else min(len(mats) - 1, ix*len(mats)//nx))
    if kind == 'maroc':
        green = b.mat('Etoile verte Maroc', lin((0, 100, 51)), .9)
        pts = [(x - .37 + .13*math.sin(i*4*math.pi/5), y - .2, top - 1.45 + .13*math.cos(i*4*math.pi/5)) for i in range(5)]
        for i in range(5):
            b.rod('Etoile Maroc', pts[i], pts[(i + 1) % 5], .009, green, 'Drapeaux', 5)
# Palm tree near the entrance, potted plants beside the steps
PX, PY = 10.3, 2.2
b.rod('Stipe palmier', (PX, PY, 0), (PX + .15, PY, 5.6), .2, trunk, 'Vegetation', 10)
for j in range(14):
    ang = j*math.tau/14; L = 2.0 + .3*math.sin(j*1.7)
    base = Vector((PX + .15, PY, 5.6)); pts = []
    for k in range(6):
        t = k/5
        pts.append(base + Vector((math.cos(ang)*L*t, math.sin(ang)*L*t, .55*t - 1.3*t*t)))
    verts = []; faces = []
    for k, p in enumerate(pts):
        w = .32*math.sin(math.pi*min(.95, k/5 + .05))
        side = Vector((-math.sin(ang), math.cos(ang), 0))*w
        verts += [tuple(p - side), tuple(p + Vector((0, 0, .06))), tuple(p + side)]
        if k:
            o = (k - 1)*3
            faces += [(o, o + 3, o + 4, o + 1), (o + 1, o + 4, o + 5, o + 2)]
    b.mesh('Palme', verts, faces, leaf, 'Vegetation')
for x in (8.95, 14.15):
    b.box('Jardiniere', (x, FY0 - 3.9, .4), (.75, .75, .8), white, 'Jardinieres', .03)
    for j in range(12):
        ang = j*math.tau/12; root = (x, FY0 - 3.9, .78); tip = (x + .5*math.cos(ang), FY0 - 3.9 + .5*math.sin(ang), 1.1 + .3*math.sin(j*2.1)**2)
        b.mesh('Feuille', [root, (tip[0] - .07, tip[1], tip[2]), (tip[0], tip[1], tip[2] + .12), (tip[0] + .07, tip[1], tip[2])], [(0, 1, 2, 3)], leaf, 'Vegetation', .005)

# ---------------------------------------------------------------- export
for group, obs in b.groups.items():
    for ob in obs:
        bpy.context.view_layer.objects.active = ob
        for mod in list(ob.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = group
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='SELECT')
path = b.out / 'hotel_bellevue_claude.glb'
bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
tris = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)
print('EXPORTED', path, tris, 'triangles', flush=True)
