"""Build Calypso, EuroLUX and Suisse with the architectural geometry V2 pipeline."""
import sys
import math
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from building_3d_common import Building, BASE


def palette(b):
    eurolux = b.key == 'immeuble_eurolux'
    suisse = b.key == 'hotel_suisse'
    def tex(filename):
        path = b.out / 'material_textures' / filename
        if not path.is_file():
            path = BASE / 'material_textures' / filename
        return path if path.is_file() else None
    wall_texture = tex('eurolux_enduit.jpg') if eurolux else tex('suisse_enduit.jpg') if suisse else None
    glass_texture = tex('eurolux_vitrage.jpg') if eurolux else tex('suisse_vitrage.jpg') if suisse else None
    if suisse:
        wall_texture = tex('hotel_suisse_enduit_photo.jpg') or wall_texture
        glass_texture = tex('hotel_suisse_vitrage_photo.jpg') or glass_texture
    return {
        'white': b.mat('Enduit ivoire', (.80, .79, .75), .88, image=wall_texture),
        'trim': b.mat('Beton peint clair', (.85, .84, .80) if suisse else (.88, .87, .83), .8,
                      image=tex('eurolux_beton.jpg') if eurolux else None),
        'black': b.mat('Bardage anthracite', (.018, .023, .027), .67),
        'steel': b.mat('Acier peint fonce', (.037, .043, .047), .44, .45),
        'silver': b.mat('Aluminium satine', (.48, .50, .49), .42 if eurolux else .37, .48 if eurolux else .60,
                        image=tex('eurolux_aluminium.jpg') if eurolux else None),
        'glass': b.mat('Vitrage fume', (.048, .081, .099), .19 if (eurolux or suisse) else .23,
                       .22 if (eurolux or suisse) else .40, image=glass_texture),
        'clear': b.mat('Verre de garde corps', (.38, .60, .65), .18, .10, alpha=.32),
        'roof': b.mat('Etancheite grise', (.25, .26, .25), .95),
        'paving': b.mat('Beton du parvis', (.43, .42, .39), .92),
        'red': b.mat('Toile rouge', (.61, .015, .025), .85),
        'blue': b.mat('Habillage bleu', (.015, .25, .43), .50, .15),
        'sand': b.mat('Toile taupe des parasols', (.19, .17, .13), .92),
    }


def rear_windows(b, m, width, depth, floors, floor_h, base=0):
    holes = []
    for floor in range(floors):
        z = base + floor * floor_h
        for i in range(max(1, int((width - 2) / 3.6))):
            x = 1.0 + i * 3.6
            holes.append((x, x + 1.65, z + .9, z + 2.30))
            b.window('Fenetre arriere', 'X', depth, x, x + 1.65, z + .9, z + 2.30, m['steel'], m['glass'], outward=1)
    b.wall('X', depth - .13, .26, width - .26, base, base + floors * floor_h, holes, m['white'])


def build_calypso():
    b = Building('complexe_calypso')
    m = palette(b)
    front_paint = b.mat('Peinture fresque avant', (1, 1, 1), .83, image=b.out / 'textures/fresque_avant.jpg')
    side_paint = b.mat('Peinture fresque laterale', (1, 1, 1), .83, image=b.out / 'textures/fresque_laterale.jpg')
    b.box('Petit parvis horizontal', (16, 15, -.08), (36, 40, .16), m['paving'], 'Parvis')
    b.box('Plancher du club', (14, 9, .06), (28, 18, .12), m['paving'], 'Planchers')
    holes = [(1 + i * 3.5, 3.8 + i * 3.5, .15, 2.85) for i in range(7)]
    b.wall('X', .15, 0, 27.2, .12, 7.8, holes, m['black'], group='Murs')
    for a, c, z0, z1 in holes:
        b.window('Vitrine du club', 'X', 0, a, c, z0, z1, m['steel'], m['glass'])
    side_holes = [(1.2 + i * 3.25, 3.9 + i * 3.25, .18, 2.85) for i in range(5)]
    b.wall('Y', 27.85, .8, 18, .12, 7.8, side_holes, m['black'])
    for a, c, z0, z1 in side_holes:
        b.window('Vitrine laterale du club', 'Y', 28, a, c, z0, z1, m['steel'], m['glass'], outward=1)
    # Bevelled corner joins both street elevations.
    b.mesh('Mur du pan coupe', [(27.2, 0, .12), (28, .8, .12), (28, .8, 7.8), (27.2, 0, 7.8)], [(0, 1, 2, 3)], m['black'], 'Murs', .22)
    b.wall('Y', .15, .3, 18, .12, 7.8, [], m['black'])
    b.wall('X', 17.85, .3, 27.7, .12, 7.8, [], m['black'])
    b.box('Dalle de toiture club', (14, 9, 7.77), (28.2, 18.2, .18), m['roof'], 'Toiture_club')
    for z in [3.3 + i * .19 for i in range(24)]:
        ob = b.box('Lame peinte avant', (13.6, -.053, z + .085), (27.2, .085, .17), front_paint, 'Bardage_peint_3D')
        b.painted_uv(ob, 'X', 0, 27.2, 3.3, 7.84)
        ob = b.box('Lame peinte laterale', (28.053, 9.4, z + .085), (.085, 17.2, .17), side_paint, 'Bardage_peint_3D')
        b.painted_uv(ob, 'Y', .8, 18, 3.3, 7.84)
    b.box('Couvertine avant', (13.6, -.04, 7.9), (27.4, .25, .17), m['black'], 'Toiture_club')
    b.box('Couvertine laterale', (28.02, 9.4, 7.9), (.25, 17.4, .17), m['black'], 'Toiture_club')
    # Deep, thick canopy sheets with ribs. The right sheet contains real skylight holes.
    def front_z(y): return 3.42 + y * .145
    b.mesh('Marquise avant epaisse', [(0, 0, 3.42), (27.2, 0, 3.42), (27.2, -4, front_z(-4)), (0, -4, front_z(-4))],
           [(0, 3, 2, 1)], m['silver'], 'Marquises', .055)
    for i in range(137):
        x = 27.2 * i / 136
        b.rod('Nervure marquise avant', (x, 0, 3.46), (x, -4, front_z(-4) + .04), .014, m['silver'], 'Nervures_marquises', 6)
    for i in range(20):
        a, c = -math.pi / 2 + i * math.pi / 40, -math.pi / 2 + (i + 1) * math.pi / 40
        def p(angle, r, z): return (27.2 + r * math.cos(angle), .8 + r * math.sin(angle), z)
        b.mesh('Marquise tournante', [p(a, .8, 3.42), p(c, .8, 3.42), p(c, 4.8, 2.84), p(a, 4.8, 2.84)],
               [(0, 3, 2, 1)], m['silver'], 'Marquises', .055)
        b.rod('Nervure du coin', p(a, .8, 3.46), p(a, 4.8, 2.88), .014, m['silver'], 'Nervures_marquises', 6)
        b.beam('Bandeau bleu du coin', p(a, 4.8, 2.78), p(c, 4.8, 2.78), .14, .22, m['blue'], 'Bandeaux_bleus')
    roof_holes = [(29.0, 31.25, 3.0, 5.5), (29.0, 31.25, 8.4, 10.9), (29.0, 31.25, 13.8, 16.3)]
    def side_z(x): return 3.42 - (x - 28) * .145
    xs, ys = [28, 29, 31.25, 32], [.8, 3, 5.5, 8.4, 10.9, 13.8, 16.3, 18]
    for a, c in zip(xs, xs[1:]):
        for d, e in zip(ys, ys[1:]):
            if any(h[0] < (a + c) / 2 < h[1] and h[2] < (d + e) / 2 < h[3] for h in roof_holes): continue
            b.mesh('Tole entre lanterneaux', [(a, d, side_z(a)), (c, d, side_z(c)), (c, e, side_z(c)), (a, e, side_z(a))],
                   [(0, 1, 2, 3)], m['silver'], 'Marquises', .055)
    for i in range(87):
        y = .8 + 17.2 * i / 86
        spans = [(28, 29), (31.25, 32)] if any(h[2] < y < h[3] for h in roof_holes) else [(28, 32)]
        for a, c in spans:
            b.rod('Nervure marquise laterale', (a, y, side_z(a) + .04), (c, y, side_z(c) + .04), .014, m['silver'], 'Nervures_marquises', 6)
    for a, c, d, e in roof_holes:
        vs = [(a, d, side_z(a) - .045), (c, d, side_z(c) - .045), (c, e, side_z(c) - .045), (a, e, side_z(a) - .045)]
        b.mesh('Vitre de lanterneau', vs, [(0, 1, 2, 3)], m['glass'], 'Lanterneaux', .015)
        for p, q in zip(vs, vs[1:] + vs[:1]): b.rod('Cadre lanterneau', Vector(p) + Vector((0, 0, .09)), Vector(q) + Vector((0, 0, .09)), .035, m['steel'], 'Lanterneaux')
    b.box('Bandeau bleu avant', (13.6, -4.02, 2.78), (27.2, .16, .22), m['blue'], 'Bandeaux_bleus')
    b.box('Bandeau bleu lateral', (32.02, 9.4, 2.78), (.16, 17.2, .22), m['blue'], 'Bandeaux_bleus')
    for x in (1, 6, 11, 16, 21, 26):
        b.box('Poteau marquise avant', (x, -3.9, 1.44), (.10, .10, 2.86), m['steel'], 'Poteaux_marquises')
    for y in (1, 4.2, 7.4, 10.6, 13.8, 17.4):
        b.box('Poteau marquise laterale', (31.9, y, 1.44), (.10, .10, 2.86), m['steel'], 'Poteaux_marquises')
    for y in (2.6, 5.8, 9, 12.2, 15.4):
        b.box('Pare vent bas', (31.94, y, .48), (.08, 3.03, .85), m['paving'], 'Pare_vent')
        b.box('Pare vent vitre', (31.94, y, 1.67), (.025, 3.03, 1.5), m['glass'], 'Pare_vent')
    # The vertical pylon is a thick object on the bevelled corner.
    b.box('Totem epais Calypso', (27.73, .23, 5.2), (1.05, .25, 5.6), m['steel'], 'Totem_Calypso', .025, math.pi / 4)
    for i, char in enumerate('CALYPSO'):
        b.text('Lettre verticale', char, (27.84, .12, 7.45 - i * .70), .55, m['trim'], 'Totem_Calypso', angle=math.pi / 4)
    # Attached street-facing retail block, with real storefront and upstairs openings.
    b.box('Plancher commerces', (26.9, 26.7, .08), (9.8, 17.4, .16), m['paving'], 'Commerces')
    retail_holes = []
    for level in range(3):
        for i in range(5):
            a = 18.6 + i * 3.2
            z = level * 3.25 + (.2 if level == 0 else .8)
            retail_holes.append((a, a + 2.5, z, level * 3.25 + 2.9))
            b.window('Baie commerces', 'Y', 31.8, a, a + 2.5, z, level * 3.25 + 2.9, m['silver'], m['glass'], outward=1)
    b.wall('Y', 31.65, 18, 35.4, .16, 9.9, retail_holes, m['white'])
    b.wall('Y', 22.15, 18, 35.4, .16, 10.8, [], m['white'])
    b.wall('X', 18.15, 22.3, 31.5, .16, 10.8, [], m['white'])
    b.wall('X', 35.25, 22.3, 31.5, .16, 9.9, [], m['white'])
    for z in (3.25, 6.5, 9.9): b.box('Dalle des commerces', (27, 26.7, z), (9.8, 17.4, .18), m['trim'], 'Commerces')
    for i in range(5):
        y = 19.8 + i * 3.2
        if i in (1, 3): b.box('Trumeau bleu commerces', (31.83, y + 1.4, 5.2), (.10, .48, 9.25), m['blue'], 'Commerces')
        b.mesh('Store bleu boutique', [(31.8, y - 1.3, 2.9), (33.1, y - 1.3, 2.6), (33.1, y + 1.3, 2.6), (31.8, y + 1.3, 2.9)], [(0, 1, 2, 3)], m['blue'], 'Stores_commerces', .025)
        b.text('Enseigne boutique', ['LOUNGE', 'CAFE', 'RESTAURANT', 'SHOP', 'TERRASSE'][i], (31.89, y, 3.6), .28, m['steel'], side=True)
    for a, c in [((22.2, 18.2), (31.7, 18.2)), ((31.7, 18.2), (31.7, 35.1)), ((22.2, 35.1), (31.7, 35.1))]: b.railing(a, c, 10.05, m['steel'], horizontal=4)
    for y in (21, 26.5, 32):
        b.umbrella(27.1, y, 10.05, 2.6, m['red'], m['steel'], square=True, group='Terrasse_rouge')
        for dx in (-1.65, 1.65):
            for dy in (-1.65, 1.65): b.box('Pied de tonnelle rouge', (27.1+dx, y+dy, 10.94), (.045,.045,1.78), m['steel'], 'Terrasse_rouge')
    for x in (23, 26.5, 30):
        b.box('Poteau pergola', (x, 19.2, 11.1), (.08, .08, 2.1), m['steel'], 'Pergola')
    b.box('Couverture pergola', (26.5, 20, 12.16), (7.3, 3.2, .10), m['roof'], 'Pergola')
    b.checks = [dict(name='vitrine_avant_percee', origin=[2.4, -1, 1.5], direction=[0, 1, 0], length=1.5, hit=False),
                dict(name='pilier_avant_solide', origin=[.5, -1, 1.5], direction=[0, 1, 0], length=1.5, hit=True)]
    b.export([32, 35.4, 12.26], dict(direction=[1, -1.7, .15], detail=[27.5, 1, 4.5], detail_width=15),
             'Club avec bardage peint nervure, marquise tournante et lanterneaux perces, commerces et terrasse rouge.')


def build_eurolux():
    b = Building('immeuble_eurolux')
    m = palette(b)
    W, D = 24, 19
    b.box('Parvis horizontal', (12, 9, -.08), (27.5, 22.5, .16), m['paving'], 'Parvis')
    for z in (.08, 4.1, 7.5, 10.9, 14.3):
        b.box('Dalle porteuse', (12, 9.5, z), (23.7, 18.7, .18), m['white'], 'Planchers')
    # The two curtain walls have no solid cube behind them.
    for floor in range(4):
        low = .18 if floor == 0 else 4.2 + (floor - 1) * 3.4
        high = 4.0 if floor == 0 else low + 3.22
        b.window('Mur rideau avant', 'X', 0, 4 if floor == 0 else .25, 23.25, low, high, m['silver'], m['glass'])
        b.window('Mur rideau lateral', 'Y', 24, .75, 18.72, low, high, m['silver'], m['glass'], outward=1)
        b.mesh('Vitre du pan coupe', [(23.25, .18, low), (23.82, .75, low), (23.82, .75, high), (23.25, .18, high)], [(0, 1, 2, 3)], m['glass'], 'Vitrages', .025)
    b.wall('X', .13, 0, 4, .18, 4.1, [], m['white'])
    left_holes = [(4, 6, 1, 3)] + [(3 + i * 4, 5 + i * 4, 5.1 + j * 3.4, 7 + j * 3.4) for j in range(3) for i in range(4)]
    b.wall('Y', .13, .26, 18.74, .18, 14.74, left_holes, m['white'])
    for a, c, z0, z1 in left_holes:
        b.window('Fenetre gauche', 'Y', 0, a, c, z0, z1, m['silver'], m['glass'], outward=-1)
    rear_windows(b, m, W, D, 4, 3.65, .18)
    b.box('Bandeau superieur avant', (12,.06,14.55), (24,.24,.6), m['white'], 'Structure')
    b.box('Bandeau superieur lateral', (23.94,9.5,14.55), (.24,19,.6), m['white'], 'Structure')
    # Actual structural columns and small vertical fixing rails behind the fins.
    for x in (4, 8, 12, 16, 20, 23.1): b.box('Colonne avant', (x, .43, 7.2), (.18, .22, 14.2), m['white'], 'Structure')
    for y in (1, 5, 9, 13, 17.8): b.box('Colonne laterale', (23.57, y, 7.2), (.22, .18, 14.2), m['white'], 'Structure')
    for x in range(1, 24, 2): b.box('Support vertical des lames', (x, -.12, 9.35), (.045, .08, 10.4), m['steel'], 'Supports_brise_soleil')
    for y in range(1, 19, 2): b.box('Support vertical lateral', (24.12, y, 9.35), (.08, .045, 10.4), m['steel'], 'Supports_brise_soleil')
    for i in range(60):
        z = 4.22 + i * .175
        ob = b.box('Lame avant', (11.63, -.29, z), (23.25, .30, .043), m['silver'], 'Lames_brise_soleil')
        ob.rotation_euler.x = math.radians(-10)
        ob = b.box('Lame laterale', (24.29, 9.88, z), (.30, 18.25, .043), m['silver'], 'Lames_brise_soleil')
        ob.rotation_euler.y = math.radians(10)
        b.beam('Retour de lame sur pan coupe', (23.25, -.29, z), (24.29, .75, z), .30, .043, m['silver'], 'Lames_brise_soleil')
    for i in range(9):
        z = 1.85 + i * .26
        b.box('Lame basse avant', (13.63, -.29, z), (19.25, .29, .048), m['silver'], 'Lames_basses')
        b.box('Lame basse laterale', (24.29, 9.88, z), (.29, 18.25, .048), m['silver'], 'Lames_basses')
        b.beam('Retour lame basse', (23.25, -.29, z), (24.29, .75, z), .29, .048, m['silver'], 'Lames_basses')
    # Entrance leaves, handles, real setback from the sun-shading layer.
    for y in (9.1, 10.0):
        b.box('Porte entree', (23.72, y, 1.7), (.06, .86, 3.15), m['glass'], 'Portes')
        b.rod('Poignee entree', (24.02, y - .05, 1.25), (24.02, y - .05, 1.75), .018, m['silver'], 'Portes')
    # Logo mounted on the right elevation rather than the front elevation.
    b.text('Lettres EUROLUX en relief', 'EUROLUX', (24.60, 13.25, 5.85), 1.07, m['trim'], side=True)
    for radius in (.57, .47):
        for i in range(48):
            a, c = math.tau * i / 48, math.tau * (i + 1) / 48
            b.rod('Cercle du logo', (24.61, 8.25 + radius * math.cos(a), 5.85 + radius * math.sin(a)),
                  (24.61, 8.25 + radius * math.cos(c), 5.85 + radius * math.sin(c)), .016, m['trim'], 'Enseignes', 6)
    b.text('Monogramme logo', 'E', (24.62, 8.25, 5.85), .65, m['trim'], side=True)
    # Roof terrace and transparent balustrade following the cut corner.
    b.box('Dalle de terrasse', (12, 9.5, 14.85), (24.3, 19.3, .24), m['trim'], 'Toiture')
    b.box('Etancheite terrasse', (12, 9.5, 14.98), (23.8, 18.8, .025), m['roof'], 'Toiture')
    for a, c in [((.15, -.03), (23.25, -.03)), ((23.25, -.03), (24.03, .75)), ((24.03, .75), (24.03, 18.9))]:
        delta = Vector(c) - Vector(a)
        n = math.ceil(delta.length / 1.6)
        for i in range(n):
            p = Vector(a).lerp(Vector(c), i / n)
            q = Vector(a).lerp(Vector(c), (i + 1) / n)
            b.mesh('Panneau de garde corps vitre', [(p.x, p.y, 15.02), (q.x, q.y, 15.02), (q.x, q.y, 16.08), (p.x, p.y, 16.08)], [(0, 1, 2, 3)], m['clear'], 'Garde_corps_vitres', .012)
            b.rod('Montant garde corps', (p.x, p.y, 15), (p.x, p.y, 16.12), .018, m['silver'], 'Garde_corps_vitres')
        b.rod('Main courante', (*a, 16.12), (*c, 16.12), .023, m['silver'], 'Garde_corps_vitres')
    b.wall('X', 3.0, 2.0, 10.3, 15, 17.5, [(4, 8.4, 15.2, 17.2)], m['white'], group='Local_toiture')
    b.window('Baie local toiture', 'X', 2.87, 4, 8.4, 15.2, 17.2, m['silver'], m['glass'])
    for x in (2.0, 10.3): b.box('Joue du local toiture', (x, 7.2, 16.25), (.25, 8.4, 2.5), m['white'], 'Local_toiture')
    b.box('Mur arriere local toiture', (6.15, 11.4, 16.25), (8.55, .25, 2.5), m['white'], 'Local_toiture')
    b.box('Auvent du local toiture', (6.1, 7.1, 17.65), (9.3, 9.1, .28), m['trim'], 'Local_toiture', .025)
    for x in (11.3, 16.3, 21.3):
        for y in (4.8, 12.8):
            top = 17.48-math.tan(math.radians(5))*(y-8.8)-.05
            b.box('Poteau pergola terrasse', (x,y,(15+top)/2), (.10,.10,top-15), m['silver'], 'Pergola_toiture')
    pergola = b.box('Toit pergola terrasse', (16.3, 8.8, 17.48), (10.4, 8.6, .10), m['trim'], 'Pergola_toiture')
    pergola.rotation_euler.x = math.radians(-5)
    for y in (4.9, 6.5, 8.1, 9.7, 11.3, 12.7):
        b.box('Traverse pergola', (16.3,y,17.48-math.tan(math.radians(5))*(y-8.8)-.11), (10.2,.08,.12), m['silver'], 'Pergola_toiture')
    for y in (5.5, 12.5, 17):
        b.box('Bac plante', (25.05, y, .3), (.75, .8, .6), m['trim'], 'Jardinieres', .035)
        b.rod('Tige plante', (25.05, y, .6), (25.05, y, 1.0), .025, m['steel'], 'Jardinieres')
        for i in range(9):
            a = math.tau * i / 9
            b.mesh('Feuille jardiniere', [(25.05, y, .96), (25.05 + .30 * math.cos(a), y + .30 * math.sin(a), 1.15),
                   (25.05 + .4 * math.cos(a + .15), y + .4 * math.sin(a + .15), .92)], [(0, 1, 2)], m['roof'], 'Jardinieres')
    b.checks = [dict(name='mur_rideau_sans_bloc_opaque', origin=[8, -1, 2], direction=[0, 1, 0], length=1.5, hit=False),
                dict(name='soubassement_service_solide', origin=[2, -1, 2], direction=[0, 1, 0], length=1.5, hit=True)]
    b.export([24.6, 19.3, 17.8], dict(direction=[1.15, -1.2, .45], detail=[23.4, 8, 6.4], detail_width=14),
             'Mur rideau avec lames separees, pan coupe, entree et logo en relief, terrasse vitree et pergola.')


def rounded_upper_corner(b, x, y, z, r, right, depth, mat):
    # Fill outside the rounded corner of a rectangular balcony opening.
    center = x - r if right else x + r
    arc = []
    for i in range(13):
        a = math.pi / 2 - i * math.pi / 24 if right else math.pi / 2 + i * math.pi / 24
        arc.append((center + r * math.cos(a), z - r + r * math.sin(a)))
    outline = [(x, z)] + arc
    n = len(outline)
    vertices = [(px, yy, pz) for yy in (y - depth / 2, y + depth / 2) for px, pz in outline]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    b.mesh('Angle arrondi de loggia', vertices, faces, mat, 'Encadrements_loggias')


def build_suisse_legacy():
    b = Building('hotel_suisse')
    m = palette(b)
    sign = b.mat('Enseigne hotel originale', (1, 1, 1), .68, image=b.out / 'textures/enseigne_hotel.jpg')
    billboard_path = b.out / 'textures/billboard_hotel.jpg'
    billboard_mat = b.mat('Affiche rue extraite de la photo', (1, 1, 1), .8,
                          image=billboard_path if billboard_path.is_file() else None)
    asphalt = b.mat('Asphalte rue', (.11, .12, .13), .96)
    sidewalk = b.mat('Trottoir pierre claire', (.57, .56, .53), .92)
    grout = b.mat('Joints trottoir', (.37, .37, .35), .95)
    palm_trunk = b.mat('Tronc palmier', (.29, .19, .11), .94)
    palm_leaf = b.mat('Feuillage palmier', (.11, .23, .09), .8)
    lamp_glass = b.mat('Diffuseur lampadaire', (.85, .79, .55), .36)
    signal_red = b.mat('Feu signal rouge', (.82, .035, .02), .3)
    signal_amber = b.mat('Feu signal orange', (.9, .36, .015), .3)
    signal_green = b.mat('Feu signal vert', (.035, .42, .08), .3)
    W, D, bay, storey, start = 37.8, 17, 4.2, 3.25, 8.0
    # Street-facing sidewalk and carriageway replace the one-piece grey square apron.
    b.box('Trottoir avant', (21.5, -6.55, -.035), (50, 4.1, .13), sidewalk, 'Voirie')
    b.box('Chaussee asphaltee', (21.5, -14.8, -.11), (60, 12.2, .16), asphalt, 'Voirie')
    b.box('Bordure trottoir', (21.5, -8.66, .075), (50, .22, .22), m['trim'], 'Voirie', .025)
    for x in range(-2, 48, 3):
        b.box('Joint dalle trottoir', (x, -6.55, .032), (.018, 4.0, .006), grout, 'Voirie')
    for x in range(-3, 49, 8):
        b.box('Marquage discontinu route', (x, -17.3, -.024), (3.2, .13, .008), m['trim'], 'Voirie')

    def palm(x, y, trunk_h, radius):
        # Curved tapered trunk, a compact crown and individual swept fronds.
        sections = 6
        centers = []
        for i in range(sections + 1):
            t = i / sections
            centers.append(Vector((x + .22 * math.sin(t * math.pi), y + .10 * t, trunk_h * t)))
        for i in range(sections):
            r = .22 * (1 - .56 * i / sections)
            b.rod('Tronc segmente palmier', centers[i], centers[i+1], r, palm_trunk, 'Palmiers', 10)
            if i in (1, 3, 5):
                b.rod('Anneau tronc palmier', centers[i], centers[i] + Vector((0,0,.035)), r*1.04,
                      m['trim'], 'Palmiers', 10)
        crown = centers[-1]
        for k in range(11):
            angle = math.tau * k / 11 + .12
            direction = Vector((math.cos(angle), math.sin(angle), 0))
            side = Vector((-direction.y, direction.x, 0))
            verts = []
            for j in range(6):
                t = j / 5
                p = crown + direction * (radius * t) + Vector((0,0, .55*math.sin(math.pi*t) - radius*.39*t))
                width = .22 * (1-t)**.7 + .012
                verts.extend((p - side*width, p + side*width))
            faces = [(2*j, 2*j+1, 2*j+3, 2*j+2) for j in range(5)]
            b.mesh('Palme feuille retombee', verts, faces, palm_leaf, 'Palmiers', .012)
        # The young central spear gives each crown a recognisable palm silhouette.
        for k in range(5):
            angle = math.tau * k / 5
            d = Vector((math.cos(angle), math.sin(angle), 0))
            tip = crown + d*.95 + Vector((0,0,1.45))
            b.mesh('Palme feuille centrale', [crown, crown+d*.28+Vector((0,0,.75)), tip,
                   crown+d*.12+Vector((0,0,.74))], [(0,1,2,3)], palm_leaf, 'Palmiers', .018)

    # Palm placement follows the source photo's street composition; these are
    # genuine low-poly meshes, not part of a baked background image.
    palm(-3.0, -5.1, 9.2, 2.1)
    palm(9.2, -4.9, 9.8, 2.15)
    palm(15.3, -4.8, 10.7, 2.25)
    palm(47.0, -5.0, 13.7, 2.7)

    # Rectified roadside advertisement from the reference photo, on a separate
    # board in front of the left podium.
    b.box('Cadre panneau publicitaire', (4.6, -5.12, 2.63), (3.7, .18, 2.72), m['steel'], 'Panneau_rue', .035)
    b.mesh('Image panneau publicitaire', [(2.88,-5.222,1.42),(6.32,-5.222,1.42),
           (6.32,-5.222,3.84),(2.88,-5.222,3.84)], [(0,1,2,3)], billboard_mat,
           'Panneau_rue', .006, uv=[(0,0),(1,0),(1,1),(0,1)])
    for x in (3.0, 6.2): b.box('Pied panneau publicitaire', (x,-5.12,.72), (.09,.09,1.5), m['steel'], 'Panneau_rue')

    # One street light and traffic signal make the street-level view read like
    # the supplied photograph without painting either into the façade.
    b.rod('Poteau lampadaire rue', (-.55,-7.1,.08), (-.55,-7.1,7.1), .065, m['silver'], 'Mobilier_urbain', 10)
    b.rod('Bras lampadaire rue', (-.55,-7.1,6.9), (.55,-8.0,7.0), .045, m['silver'], 'Mobilier_urbain', 8)
    b.box('Luminaire rue', (.7,-8.0,6.95), (.86,.22,.14), lamp_glass, 'Mobilier_urbain', .025)
    b.rod('Poteau feu tricolore', (12.2,-8.15,.05), (12.2,-8.15,3.55), .045, m['silver'], 'Mobilier_urbain', 8)
    b.box('Boitier feu tricolore', (12.2,-8.15,3.08), (.35,.25,1.0), m['steel'], 'Mobilier_urbain', .035)
    for z, lens_mat in ((3.39,signal_red),(3.08,signal_amber),(2.77,signal_green)):
        verts=[(12.2+.095*math.cos(math.tau*k/16),-8.285,z+.095*math.sin(math.tau*k/16)) for k in range(16)]
        b.mesh('Lentille feu tricolore', verts, [tuple(range(16))], lens_mat, 'Mobilier_urbain')
    # Upper block: floors, real rooms and deep recessed balconies.
    for level in range(6):
        z = start + level * storey
        b.box('Dalle hotel', (18.9, 10.45, z), (37.8, 13.1, .18), m['white'], 'Planchers')
    for level in range(5):
        z = start + level * storey
        for i in range(9):
            a, c = i * bay + .16, (i + 1) * bay - .16
            center = (a + c) / 2
            b.box('Plancher profond de balcon', (center, 4.85, z + .08), (bay - .12, 1.9, .16), m['trim'], 'Balcons')
            # The back wall is separate from the opening's front frame.
            b.wall('X', 5.91, i * bay + .08, (i + 1) * bay - .08, z + .18, z + 3.2,
                   [(center - .95, center + .95, z + .40, z + 2.6)], m['white'])
            b.window('Baie au fond de loggia', 'X', 5.78, center - .95, center + .95, z + .40, z + 2.6, m['steel'], m['glass'])
            b.box('Separatif de balcon', (i * bay + .08, 4.95, z + 1.65), (.16, 1.7, 3.12), m['white'], 'Separatifs_balcons')
            for x in (a - .08, c + .08):
                b.box('Montant facade loggia', (x, 3.94, z + 1.65), (.16, .32, 3.12), m['trim'], 'Encadrements_loggias')
            b.box('Linteau plat de loggia', (center, 3.94, z + 3.10), (bay, .32, .30), m['trim'], 'Encadrements_loggias')
            rounded_upper_corner(b, a, 3.94, z + 2.95, .38, False, .32, m['trim'])
            rounded_upper_corner(b, c, 3.94, z + 2.95, .38, True, .32, m['trim'])
            b.box('Allege blanche balcon', (center, 3.86, z + .44), (bay - .12, .16, .56), m['trim'], 'Garde_corps_balcons', .015)
            b.box('Main courante blanche', (center, 3.84, z + .94), (bay - .10, .12, .11), m['trim'], 'Garde_corps_balcons', .012)
            for x in (center - 1.2, center + 1.2): b.box('Entretoise garde corps', (x, 3.85, z + .76), (.06, .08, .30), m['trim'], 'Garde_corps_balcons')
        b.box('Dernier separatif balcon', (W - .08, 4.95, z + 1.65), (.16, 1.7, 3.12), m['white'], 'Separatifs_balcons')
    # Continuous pale piers hide thin seams where the repeated loggia bays meet
    # and reproduce the projecting vertical divisions visible in the reference.
    for i in range(10):
        x = i * bay
        b.box('Pilastre vertical facade', (x, 3.67, (start + 24.25) / 2),
              (.22, .50, 24.25 - start), m['trim'], 'Encadrements_loggias', .025)
    # End and rear elevations also contain real apertures.
    side_holes = [(7 + j * 4.2, 8.5 + j * 4.2, start + f * storey + 1.0, start + f * storey + 2.3) for f in range(5) for j in range(2)]
    for x, outward in ((.13, -1), (W - .13, 1)):
        b.wall('Y', x, 5.78, 16.74, start, 24.25, side_holes, m['white'])
        for a, c, lo, hi in side_holes:
            b.window('Fenetre de pignon', 'Y', 0 if outward < 0 else W, a, c, lo, hi, m['steel'], m['glass'], outward=outward)
    rear_windows(b, m, W, D, 5, storey, start)
    b.box('Bande rouge verticale', (27.30, 3.63, 14.15), (.58, .34, 12.3), m['red'], 'Bande_rouge', .009)
    # Curved roof fins, characteristic of the source, at every balcony boundary.
    for i in range(10):
        x = i * bay
        profile = [(3.72, 24.20), (3.72, 25.34), (3.96, 25.34), (4.04, 25.02),
                   (4.28, 24.74), (5.7, 24.35)]
        n = len(profile)
        verts = [(xx, y, z) for xx in (x - .07, x + .07) for y, z in profile]
        b.mesh('Ailette courbe en toiture', verts, [tuple(range(n - 1, -1, -1)), tuple(range(n, 2*n))] +
               [(j, (j+1)%n, (j+1)%n+n, j+n) for j in range(n)], m['trim'], 'Ailettes_toiture')
    b.box('Etancheite toiture', (18.9, 11.3, 24.36), (37.2, 10.8, .025), m['roof'], 'Toiture')
    for x in (0, W): b.box('Acrotere lateral', (x, 11.3, 24.58), (.18, 11.4, .5), m['trim'], 'Toiture')
    b.box('Acrotere arriere', (18.9, 16.95, 24.58), (37.9, .18, .5), m['trim'], 'Toiture')
    b.box('Conduit toiture', (13.5, 12, 25.15), (.8, .8, 1.65), m['white'], 'Equipements_toiture')
    b.box('Chapeau conduit', (13.5, 12, 26.02), (1.05, 1.05, .12), m['silver'], 'Equipements_toiture')
    # Lower left block and stepped entrance/restaurant wing.
    lower_holes = [(1 + i * 3.2, 3.6 + i * 3.2, 4.2, 5.7) for i in range(6)] + [(4, 8, .15, 3.3), (13, 17, .15, 3.3)]
    b.wall('X', .14, 0, 20, .15, 7.8, lower_holes, m['white'])
    for a, c, lo, hi in lower_holes:
        b.window('Baie aile basse', 'X', 0, a, c, lo, hi, m['steel'], m['glass'])
    b.wall('Y', .13, .28, 5.78, .15, 8, [(1.1, 2.5, 4.2, 5.7)], m['white'])
    b.window('Baie aile gauche', 'Y', 0, 1.1, 2.5, 4.2, 5.7, m['steel'], m['glass'])
    b.box('Terrasse basse gauche', (10, 1.95, 7.85), (20.2, 4.1, .2), m['trim'], 'Terrasses')
    b.box('Cage escalier en saillie', (21.1, 1, 4.65), (3.3, 6.4, 9.3), m['white'], 'Cage_escalier', .035)
    annex_holes = [(22.45 + i * 3.4, 25.35 + i * 3.4, .22, 3.2) for i in range(6)]
    annex_holes += [(22.5, 42.7, 4.2, 5.35)]
    b.wall('X', -3.87, 22, 43, .15, 7.5, annex_holes, m['white'])
    for a, c, lo, hi in annex_holes:
        b.window('Baie restaurant accueil', 'X', -4.0, a, c, lo, hi, m['steel'], m['glass'])
    b.wall('Y', 42.87, -3.74, 4, .15, 7.5, [(-2.8, 2.5, .2, 3.2), (-3, 2.8, 4.2, 5.35)], m['white'])
    for a, c, lo, hi in [(-2.8, 2.5, .2, 3.2), (-3, 2.8, 4.2, 5.35)]:
        b.window('Baie retour restaurant', 'Y', 43, a, c, lo, hi, m['steel'], m['glass'], outward=1)
    b.box('Toit terrasse accueil', (32.5, 0, 7.55), (21.3, 8.3, .22), m['trim'], 'Terrasses', .018)
    b.box('Bandeau entree sombre', (32.5, -4.17, 3.55), (20.4, .35, .45), m['black'], 'Entree')
    b.box('Marche entree', (32.5, -4.42, .13), (4.5, .9, .26), m['trim'], 'Entree', .02)
    # Physical sign box with the rectified bilingual lettering only.
    b.box('Caisson enseigne Suisse', (35.5, -4.18, 6.43), (10.5, .22, 1.96), m['black'], 'Enseigne_hotel', .025)
    b.mesh('Texte de l enseigne', [(30.3, -4.302, 5.49), (40.7, -4.302, 5.49), (40.7, -4.302, 7.37), (30.3, -4.302, 7.37)],
           [(0, 1, 2, 3)], sign, 'Enseigne_hotel', uv=[(0,0), (1,0), (1,1), (0,1)])
    for a, c, z in [((.2, .05), (19.2, .05), 7.98), ((22.4, -3.95), (42.7, -3.95), 7.7), ((42.7, -3.95), (42.7, 3.8), 7.7)]:
        b.railing(a, c, z, m['silver'], horizontal=5, height=1)
    for x in (4, 10, 16): b.umbrella(x, 2.2, 7.98, 1.5, m['sand'], m['steel'])
    for x in (25, 30, 35, 40): b.umbrella(x, .0, 7.70, 1.65, m['sand'], m['steel'])
    # Street fence on the left, with individually modelled steel pickets.
    b.box('Muret cloture hotel', (9.8, -2.35, .38), (19.5, .18, .76), m['white'], 'Cloture')
    for x in range(0, 20, 3): b.box('Pilier cloture', (x, -2.35, .92), (.28, .28, 1.84), m['trim'], 'Cloture')
    for i in range(123):
        x = 19.5 * i / 122
        b.rod('Barreau cloture', (x, -2.35, .7), (x, -2.35, 1.65), .010, m['steel'], 'Cloture', 6)
    b.rod('Lisse cloture', (0, -2.35, 1.52), (19.5, -2.35, 1.52), .018, m['steel'], 'Cloture')
    # Waving Moroccan flag, on a real mast, with a green pentagram on both sides.
    fx, fy = 36.3, -4.75
    b.rod('Hampe devant hotel', (fx, fy, .1), (fx, fy, 6.15), .025, m['silver'], 'Drapeau', 12)
    green = b.mat('Etoile verte', (.005, .16, .035), .9)
    def flag(u,v,off=0): return (fx - .03 - 1.45*u, fy + .13*u*math.sin(7*u+v) + off, 6.0 - 1.0*v - .16*u*u)
    verts = [flag(i/24,j/12) for j in range(13) for i in range(25)]
    b.mesh('Tissu ondule', verts, [(j*25+i, j*25+i+1, (j+1)*25+i+1, (j+1)*25+i) for j in range(12) for i in range(24)], m['red'], 'Drapeau', .003)
    tips = [(.52+.13*math.sin(math.tau*k/5), .48-.19*math.cos(math.tau*k/5)) for k in range(5)]
    for off in (-.006,.007):
        for k in range(5):
            a,c=Vector(tips[k]),Vector(tips[(k+2)%5]);delta=c-a
            normal=Vector((-delta.y,delta.x)).normalized()*.006
            vs=[]
            for j in range(9):
                p=a.lerp(c,j/8)
                for s in (-1,1):
                    q=p+normal*s;vs.append(flag(q.x,q.y,off))
            b.mesh('Pentagramme vert',vs,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(8)],green,'Drapeau')
    b.checks = [dict(name='loggia_ouverte_et_profonde', origin=[2.1,3.2,10], direction=[0,1,0], length=2.1, hit=False),
                dict(name='fond_loggia_perce_pour_baie', origin=[2.1,5.3,10], direction=[0,1,0], length=1.0, hit=False),
                dict(name='mur_loggia_a_cote_baie', origin=[.6,5.3,10], direction=[0,1,0], length=1.0, hit=True)]
    b.export([43,21.1,26.1], dict(direction=[-.85,-1.5,.45], detail=[27.3,4.2,16.3], detail_width=13),
             'Neuf travees et cinq niveaux de loggias profondes, angles arrondis, bande rouge, accueil en saillie, terrasse et parasols.')


def build_suisse():
    from build_hotel_suisse_reference_v2 import build
    build()


if __name__ == '__main__':
    requested = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['calypso','eurolux','suisse']
    builders = dict(calypso=build_calypso, eurolux=build_eurolux, suisse=build_suisse)
    for key in requested:
        builders[key]()
