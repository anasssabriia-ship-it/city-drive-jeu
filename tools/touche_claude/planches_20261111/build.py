"""Six éléments d'après les planches de l'utilisateur (2026-11-11), méthode « touche Claude » : géométrie mesurée sur
chaque planche, textures découpées sur les planches ou générées (textures.py), végétation en géométrie.

    blender -b -t 4 --python-exit-code 1 --python tools/touche_claude/planches_20261111/build.py -- <clé|all>
clés : cloture, gazelle, escalier, mur, grillage, pont  -> assets/models_touche_claude/<nom>/<nom>_claude.glb
Repère : Blender Z vers le haut, façade vers -Y, sol à Z=0 (GLB : Y vers le haut, façade vers +Z).
"""
import sys, math, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Model, rounded_rect, hedge, ROOT, OUT
from mathutils import Vector
import bpy

HERE = Path(__file__).resolve().parent
SATISFY = str(HERE / 'polices' / 'Satisfy-Regular.ttf')
KAUSHAN = str(HERE / 'polices' / 'KaushanScript-Regular.ttf')
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'


def base_palette(m):
    return {
        'leaf': m.mat('Feuillage vert', (64, 103, 36), .86), 'leafdark': m.mat('Feuillage ombre', (31, 66, 28), .92),
        'leaflight': m.mat('Feuillage clair', (112, 146, 48), .84), 'trunk': m.mat('Ecorce', (112, 88, 60), .94),
        'soil': m.mat('Terre', (74, 60, 44), 1), 'dark': m.mat('Metal anthracite', (44, 47, 49), .40, .55),
        'black': m.mat('Noir mat', (26, 27, 28), .7), 'light': m.mat('Spots chauds', (255, 218, 145), .35, emission=(255, 210, 119)),
    }


# ------------------------------------------------------------------ plants
def frond(m, p, base, d, L, lift, droop, width, n=28, mats=None):
    """Feather frond: a spine bending down, two rows of many narrow leaflets (thin triangles 3 cm at the base)."""
    leaf, dark = mats or (p['leaf'], p['leafdark'])
    side = Vector((-d.y, d.x, 0)).normalized(); last = base
    for k in range(1, n + 1):
        t = k / n; q = base + d * L * t + Vector((0, 0, L * (lift * t - droop * t * t)))
        m.rod('Palmes_rachis', p['trunk'], tuple(last), tuple(q), .016 * (1 - t) + .004, 4)
        w = width * math.sin(math.pi * min(1, .15 + t * .95))
        step = (q - last)
        for sgn in (-1, 1):
            tip = q + side * w * sgn + d * w * .45 + Vector((0, 0, -w * .35))
            m.mesh('Palmes_folioles', leaf if (k + sgn) % 4 else dark,
                   [tuple(q - step * .5), tuple(q + step * .15), tuple(tip)], [(0, 1, 2)], smooth=True)
        last = q


def cycas(m, p, x, y, z, stem=.5, L=1.9, n=22, seed=0):
    """Low feather palm (Cycas / Phoenix roebelenii as on the fence sheet): short stem, a crown of arching fronds."""
    m.rod('Palmiers_troncs', p['trunk'], (x, y, z), (x, y, z + stem), .17, 10, .13)
    top = Vector((x, y, z + stem))
    for j in range(n):
        # fountain of fronds: inner ones steep (lift up to 1.6), outer ones arching over and down
        a = j * 2.39996 + seed; up = .7 + 1.0 * ((j * 7) % 5) / 4
        d = Vector((math.cos(a), math.sin(a), 0))
        frond(m, p, top, d, L * (.75 + .25 * ((j * 3) % 4) / 3), up, .75 + .25 * (j % 3) / 2, L * .16)


def date_palm(m, p, x, y, z, h, L=2.6, n=18):
    m.rod('Palmiers_troncs', p['trunk'], (x, y, z), (x + .2, y, z + h), .2, 12, .16)
    for i in range(int(h / .25)):
        zz = z + i * .25; m.rod('Anneaux_des_stipes', p['leafdark'], (x + .2 * zz / h, y, zz), (x + .2 * zz / h, y, zz + .05), .23 - .05 * zz / h, 10)
    top = Vector((x + .2, y, z + h))
    for j in range(n):
        a = j * math.tau / n + (.2 if j % 2 else 0)
        frond(m, p, top, Vector((math.cos(a), math.sin(a), 0)), L * (1 if j % 2 else .85), .45, .9 if j % 3 else .6, L * .17)


def fan_palm(m, p, x, y, z, heights=(1.6, 2.1, 1.2), seed=0):
    """Chamaerops clump (Gazelle sheet): fibrous trunks, palmate leaves on long petioles."""
    for i, h in enumerate(heights):
        a = seed + i * 2.1; bx, by = x + .28 * math.cos(a), y + .28 * math.sin(a); lean = Vector((math.cos(a), math.sin(a), 0)) * .25
        topv = Vector((bx, by, z + h)) + lean
        m.rod('Palmiers_troncs', p['trunk'], (bx, by, z), tuple(topv), .14, 10, .12)
        for k in range(int(h / .12)):
            q = Vector((bx, by, z)).lerp(topv, k / (h / .12))
            m.rod('Fibres_des_stipes', p['leafdark'] if k % 2 else p['trunk'], tuple(q), tuple(q + Vector((0, 0, .06))), .165, 8)
        for j in range(11):
            b = j * 2.39996 + i; d = Vector((math.cos(b), math.sin(b), 0)); el = .6 + .5 * (j % 3) / 2
            stem_end = topv + d * .55 + Vector((0, 0, .5 * el))
            m.rod('Petioles', p['trunk'], tuple(topv), tuple(stem_end), .014, 5)
            side = Vector((-d.y, d.x, 0)); up = Vector((0, 0, 1))
            for s in range(16):                                    # the fan: 16 radiating segments
                ang = -1.25 + 2.5 * s / 15; dirv = (d * math.cos(ang) + side * math.sin(ang)) * .9 + up * (.35 * el)
                tip = stem_end + dirv.normalized() * .62; mid = stem_end + dirv.normalized() * .3
                m.mesh('Palmes_eventail', p['leaf'] if (s + j) % 4 else p['leaflight'],
                       [tuple(stem_end), tuple(mid + side * .045), tuple(tip), tuple(mid - side * .045)], [(0, 1, 2), (0, 2, 3)], smooth=True)


def agave(m, p, x, y, z, s=.9, n=15):
    mat = m.materials.get('Agave') or m.mat('Agave', (98, 128, 62), .7)
    for j in range(n):
        a = j * 2.39996; d = Vector((math.cos(a), math.sin(a), 0)); el = math.radians(35 + 45 * ((j * 5) % 7) / 6)
        dirv = d * math.cos(el) + Vector((0, 0, math.sin(el))); side = Vector((-d.y, d.x, 0))
        b = Vector((x, y, z)) + d * .05; tip = b + dirv * s * (.7 + .3 * (j % 3) / 2); mid = b.lerp(tip, .35) + Vector((0, 0, .02))
        m.mesh('Agaves', mat, [tuple(b - side * .03), tuple(mid - side * .07), tuple(tip), tuple(mid + side * .07), tuple(b + side * .03)],
               [(0, 1, 2), (0, 2, 4), (4, 2, 3)], smooth=True)


def leaf_cloud(m, mats, center, radii, count, size=.12, group='Feuillage_masses', flower=None, fratio=0.0):
    rng = m.rng; c = Vector(center)
    for i in range(count):
        while True:
            v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
            if v.length <= 1: break
        pnt = c + Vector((v.x * radii[0], v.y * radii[1], v.z * radii[2])); a = rng.random() * math.tau
        u = Vector((math.cos(a), math.sin(a), rng.uniform(-.3, .5))) * size; w = Vector((-math.sin(a), math.cos(a), rng.uniform(.2, .9))) * size * .55
        mat = flower if (flower is not None and rng.random() < fratio) else mats[i % len(mats)]
        m.mesh(group, mat, [tuple(pnt - u), tuple(pnt - w), tuple(pnt + u), tuple(pnt + w)], [(0, 1, 2), (0, 2, 3)], smooth=True)


def tree(m, p, x, y, z, h=4.6, r=1.7):
    top = Vector((x, y, z + h * .55))
    m.rod('Arbres_troncs', p['trunk'], (x, y, z), tuple(top), .13, 10, .09)
    for a in (0, 2.1, 4.2):
        e = top + Vector((math.cos(a) * .7, math.sin(a) * .7, .9)); m.rod('Arbres_branches', p['trunk'], tuple(top), tuple(e), .06, 7, .03)
    for (dx, dy, dz, rr) in ((0, 0, 1.3, 1.0), (.8, .2, 1.0, .75), (-.8, .1, 1.1, .75), (.1, .7, 1.4, .7), (-.2, -.6, 1.2, .7)):
        leaf_cloud(m, (p['leaf'], p['leafdark'], p['leaflight']), (x + dx * r * .7, y + dy * r * .7, z + h * .55 + dz * r * .6),
                   (r * rr, r * rr, r * rr * .7), int(700 * rr), .13)


def hedge_block(m, mat, mats, x0, x1, y0, y1, z0, h, tufts=True):
    """Clipped hedge: a textured volume plus leaf tufts on top and along the front edge for an irregular outline."""
    m.box('Haies_taillees', mat, ((x0 + x1) / 2, (y0 + y1) / 2, z0 + h / 2), (x1 - x0, y1 - y0, h))
    if tufts:
        hedge(m, (x0 + .05, y0 + .1, 0), (x1 - .05, y0 + .1, 0), z0 + h - .12, .25, .22, mats)
        hedge(m, (x0 + .05, (y0 + y1) / 2, 0), (x1 - .05, (y0 + y1) / 2, 0), z0 + h - .1, (y1 - y0) * .8, .2, mats)


def rail_x(m, mat, x0, x1, y, z, r, sides=12, group='Lisses'):
    m.rod(group, mat, (x0, y, z), (x1, y, z), r, sides)


# ================================================================== 1. vegetated fence with gate
def cloture():
    """Granite plinth (0.45 m, 1 m blocks), anthracite flat posts with round caps, five round rails, a side gate at
    ground level, clipped hedges and two feather palms behind; a 13 m run turning back 2.2 m at the right end."""
    m = Model('cloture_vegetalisee_portail'); p = base_palette(m)
    granit = m.mat('Granit gris', (180, 178, 170), .72, image='granit.jpg'); haie = m.mat('Haie taillee', (60, 96, 34), .9, image='haie.jpg')
    steel = m.mat('Inox satine', (118, 122, 124), .28, .85); sheet = m.mat('Toles portail', (88, 92, 94), .45, .6)
    mats4 = (p['leaf'], p['leafdark'], p['trunk'], p['soil'])
    H = .45; T = .55; L = 13.0; R = 2.2; GA, GB = 3.55, 4.75       # plinth height/width, run, return, gate opening
    # plinth: granite blocks (separate 1 m blocks, 6 mm joints), ground slab under the gate
    def blocks(x0, x1, y, along='X'):
        n = max(1, round((x1 - x0) / 1.0)); w = (x1 - x0) / n
        for i in range(n):
            c = x0 + w * (i + .5)
            if along == 'X': m.box('Socle_granit', granit, (c, y, H / 2), (w - .006, T, H))
            else: m.box('Socle_granit', granit, (y, c, H / 2), (T, w - .006, H))
    blocks(0, GA, 0); blocks(GB, L, 0); blocks(T / 2, R, L - T / 2, 'Y')
    m.box('Seuil_portail', granit, ((GA + GB) / 2, 0, .04), (GB - GA, T, .08))
    m.box('Terre_massifs', p['soil'], (L / 2, 1.5, .02), (L, 2.4, .04))
    # posts: 80 x 50 mm flat steel, rounded cap, base plate
    top = H + 1.12
    posts = [0.05, 1.2, 2.35, GA - .06, GB + .06, 7.0, 9.6, L - .05]
    def post(x, y, ht=top):
        m.box('Poteaux', steel, (x, y, (H + ht) / 2), (.08, .05, ht - H))
        m.rod('Poteaux_chapeaux', steel, (x - .04, y, ht), (x + .04, y, ht), .025, 12)
        m.box('Platines', steel, (x, y, H + .006), (.14, .1, .012))
    for x in posts: post(x, 0)
    for yy in (.55, 1.4, R - .05): post(L - .05, yy)
    # five rails (42 mm, top 50 mm) through the posts, on both runs; none across the gate
    levels = [.17, .40, .63, .86, 1.09]
    for i, lv in enumerate(levels):
        r = .025 if i == 4 else .021
        for x0, x1 in ((0.05, GA - .06), (GB + .06, L - .05)): rail_x(m, steel, x0, x1, 0, H + lv, r)
        m.rod('Lisses', steel, (L - .05, 0, H + lv), (L - .05, R - .05, H + lv), r, 12)
    # gate (1.2 m): frame, lower solid sheet with two grooves, nine vertical bars, handle, hinges
    gx0, gx1 = GA + .02, GB - .02; gz0, gz1 = .1, top - .02
    for x in (gx0 + .025, gx1 - .025): m.box('Portail_cadre', steel, (x, 0, (gz0 + gz1) / 2), (.05, .05, gz1 - gz0))
    for z in (gz0 + .025, .78, gz1 - .025): m.box('Portail_cadre', steel, ((gx0 + gx1) / 2, 0, z), (gx1 - gx0, .05, .05))
    m.box('Portail_tole', sheet, ((gx0 + gx1) / 2, 0, (gz0 + .78) / 2), (gx1 - gx0 - .06, .02, .78 - gz0))
    for z in (.32, .55): m.box('Portail_rainures', p['black'], ((gx0 + gx1) / 2, -.012, z), (gx1 - gx0 - .1, .004, .01))
    for i in range(9):
        x = gx0 + .1 + i * (gx1 - gx0 - .2) / 8; m.rod('Portail_barreaux', steel, (x, 0, .8), (x, 0, gz1 - .04), .011, 8)
    m.rod('Poignee', steel, (gx1 - .1, -.06, 1.05), (gx1 - .1, -.06, 1.2), .012, 8)
    for z in (.3, 1.3): m.rod('Gonds', steel, (gx0, -.03, z), (gx0, -.03, z + .09), .016, 8)
    # planting: hedges stepping up to the right, two feather palms, soil
    hedge_block(m, haie, mats4, .2, GA - .1, .55, 1.6, 0, 1.25)
    hedge_block(m, haie, mats4, GB + .1, 8.3, .55, 1.8, 0, 1.35)
    hedge_block(m, haie, mats4, 8.3, L - .45, .45, 2.05, 0, 1.75)
    cycas(m, p, 2.1, 1.05, .05, stem=1.3, L=2.5, n=32, seed=.3)
    cycas(m, p, 7.6, 1.15, .05, stem=1.6, L=2.7, n=34, seed=1.1)
    m.checks = [{'name': 'entre_lisses', 'origin': [6.0, -1.0, H + .52], 'direction': [0, 1, 0], 'max_distance': .5, 'expect': 'clear_structure'},
                {'name': 'socle', 'origin': [6.0, -1.0, .2], 'direction': [0, 1, 0], 'max_distance': 1.5, 'expect': 'hit_structure'}]
    m.features = {'run_m': L, 'return_m': R, 'plinth': 'granit 0.45 m', 'rails': 5, 'posts': len(posts) + 3, 'gate': True, 'hedges': 3, 'palms': 2}
    return m.export([L, R + .3, 3.0], 'Clôture : socle en granit, poteaux plats anthracite, cinq lisses rondes, portillon, haies taillées et deux palmiers.')



# ================================================================== 2. green steel fence on a concrete plinth
def grillage():
    """RAL 6005 bar fence (sheet: height 2.0-2.2 m, bars every 10-12 cm, 60 x 60 mm posts on bolted base plates,
    concrete plinth 40-60 cm), bar tops bent outward, two flat rails; meadow with shrubs behind; 30 m."""
    m = Model('grillage_vert_paysager'); p = base_palette(m)
    beton = m.mat('Beton soubassement', (220, 218, 210), .85, image='beton_soubassement.jpg'); haie = m.mat('Prairie arbustive', (70, 110, 40), .95, image='haie.jpg')
    green = m.mat('Acier vert RAL 6005', (18, 58, 40), .45, .55); trottoir = m.mat('Trottoir beton', (172, 170, 164), .9)
    flower = m.mat('Fleurs jaunes', (226, 202, 58), .7)
    L = 30.0; H = .5; T = .25; F = 2.05                     # length, plinth height/thickness, fence height above plinth
    m.box('Trottoir', trottoir, (L / 2, -1.0, .03), (L + .4, 1.6, .06))
    m.box('Bordure', trottoir, (L / 2, -1.82, .08), (L + .4, .14, .16))
    m.box('Soubassement_beton', beton, (L / 2, 0, H / 2), (L, T, H))
    m.box('Soubassement_couvertine', beton, (L / 2, 0, H + .01), (L + .02, T + .02, .02))
    posts = [i * 2.5 for i in range(13)]
    for x in posts:
        m.box('Poteaux_60x60', green, (x, 0, H + F / 2 + .04), (.06, .06, F + .08))
        m.box('Poteaux_chapeaux', green, (x, 0, H + F + .085), (.07, .07, .012))
        m.box('Platines', green, (x, 0, H + .006), (.16, .16, .012))
        for dx in (-.055, .055):
            for dy in (-.055, .055): m.rod('Boulons', p['dark'], (x + dx, dy, H + .012), (x + dx, dy, H + .03), .009, 6)
    for z in (H + .22, H + 1.62):
        m.box('Lisses_plates', green, (L / 2, -.04, z), (L, .012, .045))
    # bars: 20 mm, straight to 1.82 m then bent 30 degrees outward (towards the street, -Y) over 0.26 m
    n = int(L / .11)
    for i in range(n + 1):
        x = i * L / n
        if any(abs(x - px) < .05 for px in posts): continue
        top = Vector((x, -.04, H + 1.82)); tip = top + Vector((0, -.13, .225))
        m.rod('Barreaux', green, (x, -.04, H + .05), tuple(top), .01, 6)
        m.rod('Barreaux_coudes', green, tuple(top), tuple(tip), .01, 6)
    # meadow behind: rolling mounds (textured) with shrub tufts and yellow flowers
    for i in range(10):
        x0 = i * 3.0; h = 1.0 + .5 * math.sin(i * 1.7) ** 2
        m.prism('Prairie_massifs', haie, rounded_rect(x0 - .2, .35, x0 + 3.2, 3.2, .9, 4), 0, h, smooth=True)
        hedge(m, (x0, .5, 0), (x0 + 3.0, .5, 0), h - .15, .5, .35, (p['leaf'], p['leafdark'], p['trunk'], p['soil']), False)
        for k in range(14):
            fx = x0 + m.rng.random() * 3; fy = .4 + m.rng.random() * .4; fz = .2 + m.rng.random() * (h - .3)
            m.rod('Fleurs_jaunes', flower, (fx, fy, fz), (fx, fy - .01, fz + .03), .03, 6)
    m.checks = [{'name': 'entre_barreaux', 'origin': [1.3, -1, 1.5], 'direction': [0, 1, 0], 'max_distance': .3, 'expect': 'clear_structure', 'only_group': 'Barreaux'},
                {'name': 'soubassement', 'origin': [1.3, -1, .25], 'direction': [0, 1, 0], 'max_distance': 1.5, 'expect': 'hit_structure', 'only_group': 'Soubassement'}]
    m.features = {'length_m': L, 'height_m': H + F + .1, 'bar_spacing_m': .11, 'bent_tops': True, 'post_section_mm': 60, 'colour': 'RAL 6005', 'plinth_m': H}
    return m.export([L, 3.4, H + F + .3], 'Grillage à barreaux vert RAL 6005 sur soubassement béton, têtes recourbées, poteaux 60 x 60 sur platines boulonnées, prairie arbustive.')


# ================================================================== 3. fortified Mediterranean wall
def merlons_round(m, mat, x0, x1, z, w, h, gap, y=0, t=.4):
    n = int((x1 - x0 + gap) / (w + gap)); off = (x1 - x0 - (n * w + (n - 1) * gap)) / 2
    for i in range(n):
        cx = x0 + off + w / 2 + i * (w + gap)
        # one piece: profile = rectangle + half circle, extruded through the wall (a box + a rod overlapped and
        # rendered half black)
        zc = z + h - w / 2; prof = [(cx - w / 2, z), (cx + w / 2, z)] + [(cx + w / 2 * math.cos(a), zc + w / 2 * math.sin(a)) for a in [math.pi * k / 12 for k in range(13)]]
        n = len(prof); v = [(px, y - t / 2, pz) for px, pz in prof] + [(px, y + t / 2, pz) for px, pz in prof]
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, (k + 1) % n, (k + 1) % n + n, k + n) for k in range(n)]
        m.mesh('Merlons_arrondis', mat, v, f, smooth=False)


def mur():
    """Lime-washed wall with rounded merlons (three heights), a crenellated gate tower with a round-arched door in an
    ochre stone surround, a gate under a small roof of olive glazed tiles, an electricity box, peeling render,
    bougainvillea and a palm behind; sidewalk; 32 m."""
    m = Model('mur_mediterraneen_fortifie'); p = base_palette(m)
    enduit = m.mat('Enduit chaux blanc', (236, 230, 216), .9, image='enduit.jpg'); ocre = m.mat('Pierre ocre', (176, 148, 100), .85, image='pierre_ocre.jpg')
    porte = m.mat('Bois porte blanchi', (220, 214, 200), .8, image='bois_porte.jpg'); tuile = m.mat('Tuiles vernissees olive', (118, 124, 78), .55, image='tuiles.jpg')
    ecaille = m.mat('Enduit ecaille', (210, 196, 170), .9, image='enduit_ecaille.jpg'); trottoir = m.mat('Trottoir', (168, 166, 160), .9)
    metal = m.mat('Coffret metal', (160, 162, 160), .5, .5); bouga = m.mat('Bougainvillee', (178, 32, 120), .7); bouga2 = m.mat('Bougainvillee claire', (214, 70, 150), .7)
    T = .4
    m.box('Trottoir', trottoir, (16, -1.1, .06), (32.4, 2.0, .12)); m.box('Bordure', trottoir, (16, -2.12, .1), (32.4, .16, .2))
    # A: low wall 0-9 m, 2.2 m, small rounded merlons
    m.box('Murs', enduit, (4.5, 0, 1.1), (9, T, 2.2)); m.box('Chaperons', enduit, (4.5, 0, 2.23), (9.04, T + .06, .06))
    merlons_round(m, enduit, 0, 9, 2.26, .32, .34, .2)
    # B: gate tower 9-13 m, 4.1 m, ochre cornice and square crenels, round arch door
    # the opening rises to the top of the round arch: wall pieces around it, the corners above the springing line
    # filled on both faces, and the intrados (soffit) of the arch
    YF, YB = -.36, .20
    holes = [(10.15, 11.85, .12, 3.40)]
    m.wall('Murs_tour', enduit, 'X', (YF + YB) / 2, 9, 13, 0, 4.1, holes, YB - YF)
    m.box('Murs_tour', enduit, (11, .6, 2.05), (4, .8, 4.1))
    arc = [(11 + .85 * math.cos(a), 2.55 + .85 * math.sin(a)) for a in [math.pi * i / 16 for i in range(17)]]
    for (x0, z0), (x1, z1) in zip(arc, arc[1:]):
        for y in (YF, YB): m.mesh('Murs_tour', enduit, [(x0, y, z0), (x1, y, z1), (x1, y, 3.40), (x0, y, 3.40)], [(0, 1, 2, 3)])
        m.mesh('Murs_tour_intrados', enduit, [(x0, YF, z0), (x1, YF, z1), (x1, YB, z1), (x0, YB, z0)], [(0, 1, 2, 3)])
    for x in (10.15, 11.85): m.mesh('Murs_tour', enduit, [(x, YF, 3.40), (x, YB, 3.40), (x, YB, 3.42), (x, YF, 3.42)], [(0, 1, 2, 3)])
    for (x0, z0), (x1, z1) in zip(arc, arc[1:]):             # ochre voussoirs, a real ring 0.24 m wide
        a0 = Vector((x0 - 11, 0, z0 - 2.55)).normalized(); a1 = Vector((x1 - 11, 0, z1 - 2.55)).normalized()
        o0 = Vector((x0, 0, z0)) + a0 * .26; o1 = Vector((x1, 0, z1)) + a1 * .26
        v = [(x0, -.42, z0), (x1, -.42, z1), (o1.x, -.42, o1.z), (o0.x, -.42, o0.z), (x0, -.35, z0), (x1, -.35, z1), (o1.x, -.35, o1.z), (o0.x, -.35, o0.z)]
        m.mesh('Encadrement_ocre', ocre, v, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (3, 2, 6, 7)])
    for x in (10.02, 11.98): m.box('Encadrement_ocre', ocre, (x, -.385, 1.33), (.26, .07, 2.45))
    m.box('Seuil_ocre', ocre, (11, -.25, .06), (2.2, .5, .12))
    # wooden door, planks + braces, in the arch (texture from the sheet), set 0.25 m back
    m.box('Porte_bois', porte, (11, -.02, 1.33), (1.7, .08, 2.45))
    for (x0, z0), (x1, z1) in zip(arc, arc[1:]): m.mesh('Porte_bois', porte, [(x0, -.06, z0), (x1, -.06, z1), (11, -.06, 2.55)], [(0, 1, 2)])
    m.box('Corniche_ocre', ocre, (11, -.06, 4.17), (4.2, T + .28, .16))
    for i in range(5):
        x = 9.25 + i * .875; m.box('Creneaux_ocre', ocre, (x, -.06, 4.53), (.58, T + .2, .56))
    # C: wall 13-18 m, 3.0 m, rounded merlons, electricity box and service hatch
    m.box('Murs', enduit, (15.5, 0, 1.5), (5, T, 3.0)); m.box('Chaperons', enduit, (15.5, 0, 3.03), (5.04, T + .06, .06))
    merlons_round(m, enduit, 13.1, 17.9, 3.06, .46, .44, .36)
    m.box('Coffret_electrique', metal, (14.1, -.23, 2.05), (.34, .06, .48)); m.box('Coffret_poignee', p['dark'], (14.22, -.27, 2.05), (.02, .02, .08))
    m.box('Trappe_compteur', enduit, (13.9, -.22, .55), (.4, .04, .55)); m.box('Trappe_joint', p['dark'], (13.9, -.205, .55), (.44, .005, .59))
    # D: carriage gate 18-23 m under a tiled roof
    m.wall('Murs', enduit, 'X', 0, 18, 23, 0, 3.3, [(18.7, 22.3, .12, 2.75)], T + .1)
    for x in (18.35, 22.65): m.box('Piliers_portail', enduit, (x, -.1, 1.65), (.7, T + .3, 3.3))
    for i, (x0, x1) in enumerate(((18.72, 20.5), (20.5, 22.28))):
        m.box('Portail_bois', porte, ((x0 + x1) / 2, .02, 1.43), (x1 - x0 - .02, .07, 2.62))
        for z in (.45, 2.4): m.box('Portail_traverses', porte, ((x0 + x1) / 2, -.03, z), (x1 - x0 - .1, .04, .12))
        a = Vector((x0 + .1, -.04, .5)); b = Vector((x1 - .1, -.04, 2.35))
        if i: a, b = Vector((x1 - .1, -.04, .5)), Vector((x0 + .1, -.04, 2.35))
        m.rod('Portail_echarpes', porte, tuple(a), tuple(b), .05, 4)
    eave, ridge = 3.35, 3.95
    for side in (-1, 1):                                     # gable roof: two tiled slopes, ridge along X
        v = [(17.7, -.75 * side if side < 0 else .55, eave), (23.3, -.75 if side < 0 else .55, eave), (23.3, -.1, ridge), (17.7, -.1, ridge)]
        v = [(x, y if side < 0 else .55, z) for x, y, z in v[:2]] + v[2:]
        m.mesh('Toit_tuiles', tuile, v, [(0, 1, 2, 3)] if side < 0 else [(1, 0, 3, 2)])
    for i in range(14):                                     # tile rows: half-round ridges on the street slope
        x = 17.8 + i * .4; m.rod('Tuiles_canal', tuile, (x, -.75, eave + .03), (x, -.1, ridge + .03), .07, 8)
    m.rod('Faitage', tuile, (17.7, -.1, ridge + .05), (23.3, -.1, ridge + .05), .09, 10)
    m.box('Sous_face_toit', enduit, (20.5, -.35, eave - .05), (5.6, .8, .1))
    # E: high wall 23-32 m, 3.2 m, big rounded merlons, peeling render on the lower half, end pier
    m.box('Murs', enduit, (27.5, 0, 1.6), (9, T, 3.2)); m.box('Chaperons', enduit, (27.5, 0, 3.23), (9.04, T + .06, .06))
    merlons_round(m, enduit, 23.2, 31.4, 3.26, .66, .62, .52)
    m.box('Pilier_extremite', enduit, (31.75, 0, 2.05), (.5, T + .1, 4.1))
    for i, (x0, w, z0, h) in enumerate(((24.0, 2.4, .45, .9), (26.7, 1.8, .7, .7), (29.0, 2.6, .35, 1.1), (5.5, 2.2, .4, .7), (15.0, 1.6, .5, .6))):
        m.mesh('Enduit_ecaille', ecaille, [(x0, -.205, z0), (x0 + w, -.205, z0), (x0 + w, -.205, z0 + h), (x0, -.205, z0 + h)], [(0, 1, 2, 3)],
               uv=[(i * .2, 0), (i * .2 + .25, 0), (i * .2 + .25, 1), (i * .2, 1)])
    # vegetation behind: palm, shrubs, bougainvillea cascading over the high wall
    date_palm(m, p, 1.2, 1.4, 0, 3.8, 2.4, 16)
    for (x, r) in ((3.2, 1.3), (5.0, 1.1), (7.0, .9), (14.5, 1.1), (16.6, 1.0), (31.0, .8)):
        leaf_cloud(m, (p['leaf'], p['leafdark'], p['leaflight']), (x, 1.0, 2.3 + r * .5), (r * 1.2, .8, r), int(1100 * r), .12)
    for k in range(9):
        x = 23.4 + k * .75; z = 3.3 + .4 * math.sin(k * 1.3)
        leaf_cloud(m, (p['leaf'], p['leafdark']), (x, .3, z), (.75, .6, .7), 650, .1, 'Bougainvillee', bouga if k % 2 else bouga2, .6)
        for j in range(8):                                   # strands hanging over the street face
            hx = x + m.rng.uniform(-.4, .4); hz = z - .2 - m.rng.random() * 1.1
            leaf_cloud(m, (p['leaf'],), (hx, -.28, hz), (.16, .07, .3), 45, .08, 'Bougainvillee', bouga, .65)
    m.checks = [{'name': 'porte_dans_l_arc', 'origin': [11, -2, 1.2], 'direction': [0, 1, 0], 'max_distance': 2.3, 'expect': 'hit_structure', 'only_group': 'Porte_bois'},
                {'name': 'mur_plein', 'origin': [27, -2, 1.6], 'direction': [0, 1, 0], 'max_distance': 2.5, 'expect': 'hit_structure'}]
    m.features = {'length_m': 32, 'wall_heights_m': [2.2, 3.0, 3.2], 'gate_tower': True, 'round_arch_door': True, 'tiled_gate_roof': True, 'rounded_merlons': True, 'bougainvillea': True}
    return m.export([32.4, 4.0, 4.9], 'Mur méditerranéen fortifié : enduit à la chaux, merlons arrondis, tour-porte crénelée à arc en plein cintre, portail sous toit de tuiles, bougainvillée.')


# ================================================================== 4. ruined arch bridge
def pont():
    """Twelve segmental arches (7 m clear span, 2 m piers with rounded cutwaters on both faces), stone spandrels with
    pilasters over each pier, a string course and a coped parapet, archivolt rings, barrel vaults, abutments with
    rubble slopes; asphalt deck 8 m wide; about 112 m."""
    m = Model('pont_en_ruine'); p = base_palette(m)
    pierre = m.mat('Pierre calcaire patinee', (170, 156, 130), .9, image='pierre_pont.jpg'); parapet = m.mat('Parapet pierre', (176, 162, 138), .9, image='parapet_pont.jpg')
    route = m.mat('Chaussee asphalte', (86, 86, 84), .92, image='chaussee.jpg'); vase = m.mat('Pied de pile algues', (70, 76, 52), .95); roche = m.mat('Enrochements', (112, 104, 92), .95)
    N = 12; S = 7.0; P = 2.0; A = 3.0; W = 8.0; SPR = 2.2; RISE = 2.4; DECK = 6.0; COR = 5.75; Z0 = -1.0
    R = (S * S / 4 + RISE * RISE) / (2 * RISE); ZC = SPR + RISE - R
    total = N * S + (N - 1) * P + 2 * A
    spans = [A + i * (S + P) for i in range(N)]              # left springing x of each span
    def arch(x0, k=40):
        cx = x0 + S / 2; half = math.asin(S / 2 / R); return [(cx + R * math.sin(-half + 2 * half * i / k), ZC + R * math.cos(-half + 2 * half * i / k)) for i in range(k + 1)]
    for y, sgn in ((0, -1), (W, 1)):
        # spandrel faces: columns from the arch up to the string course, piers and abutments as rectangles
        for x0 in spans:
            pts = arch(x0)
            for (xa, za), (xb, zb) in zip(pts, pts[1:]):
                v = [(xa, y, za), (xb, y, zb), (xb, y, COR), (xa, y, COR)]
                m.mesh('Tympans', pierre, v, [(0, 1, 2, 3)] if sgn < 0 else [(1, 0, 3, 2)])
            for (xa, za), (xb, zb) in zip(pts, pts[1:]):      # archivolt ring, 0.5 m, 6 cm proud
                ca = Vector((xa - x0 - S / 2, 0, za - ZC)).normalized(); cb = Vector((xb - x0 - S / 2, 0, zb - ZC)).normalized()
                oa = Vector((xa, 0, za)) + ca * .5; ob = Vector((xb, 0, zb)) + cb * .5; yy = y + sgn * .06
                v = [(xa, yy, za), (xb, yy, zb), (ob.x, yy, ob.z), (oa.x, yy, oa.z), (xa, y, za), (xb, y, zb), (ob.x, y, ob.z), (oa.x, y, oa.z)]
                m.mesh('Archivoltes', pierre, v, [(0, 1, 2, 3) if sgn < 0 else (1, 0, 3, 2), (0, 4, 5, 1) if sgn < 0 else (4, 0, 1, 5), (3, 2, 6, 7) if sgn < 0 else (2, 3, 7, 6)])
        for i in range(N + 1):
            if i == 0: xa, xb = 0, A
            elif i == N: xa, xb = total - A, total
            else: xa, xb = spans[i - 1] + S, spans[i]
            v = [(xa, y, Z0 if 0 < i < N else 0), (xb, y, Z0 if 0 < i < N else 0), (xb, y, COR), (xa, y, COR)]
            m.mesh('Piles_faces', pierre, v, [(0, 1, 2, 3)] if sgn < 0 else [(1, 0, 3, 2)])
            if 0 < i < N:
                cx = (xa + xb) / 2
                m.box('Pilastres', pierre, (cx, y + sgn * .15, (SPR + COR) / 2 + .3), (P * .7, .3, COR - SPR - .6))
        m.box('Cordon', parapet, (total / 2, y + sgn * .12, COR + .14), (total, .28, .28))
        m.box('Parapets', parapet, (total / 2, y - sgn * .05, DECK + .45), (total, .4, .9))
        m.box('Couvertines', parapet, (total / 2, y - sgn * .05, DECK + .94), (total, .5, .1))
        m.box('Parapets_base', parapet, (total / 2, y - sgn * .05, (COR + DECK) / 2 + .1), (total, .34, DECK - COR + .2))
    # barrel vaults (intrados) and pier cutwaters
    for x0 in spans:
        pts = arch(x0)
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            m.mesh('Voutes', pierre, [(xa, 0, za), (xb, 0, zb), (xb, W, zb), (xa, W, za)], [(1, 0, 3, 2)])
    for i in range(1, N):
        xa, xb = spans[i - 1] + S, spans[i]; cx = (xa + xb) / 2
        m.box('Piles_noyau', pierre, (cx, W / 2, (Z0 + SPR) / 2), (P, W, SPR - Z0))
        for y, sgn in ((0, -1), (W, 1)):                      # rounded cutwater, conical cap, footing ring, algae band
            m.rod('Avant_becs', pierre, (cx, y, Z0), (cx, y, SPR - .3), P / 2, 20)
            m.rod('Avant_becs_chapeaux', pierre, (cx, y, SPR - .3), (cx, y, SPR + .35), P / 2 + .05, 20, .25)
            m.rod('Semelles', pierre, (cx, y, Z0 - .2), (cx, y, Z0 + .45), P / 2 + .3, 20)
            m.rod('Pieds_algues', vase, (cx, y, Z0 + .44), (cx, y, Z0 + .75), P / 2 + .02, 20)
        m.box('Semelles', pierre, (cx, W / 2, Z0 + .1), (P + .5, W, .6))
    # deck: asphalt with stone kerbs, fill between parapets
    m.box('Chaussee', route, (total / 2, W / 2, DECK - .05), (total, W - .3, .1))
    for y in (.45, W - .45): m.box('Bordures_trottoir', parapet, (total / 2, y, DECK + .02), (total, .3, .16))
    m.box('Remplissage', pierre, (total / 2, W / 2, (COR + DECK) / 2 - .2), (total, W - .5, DECK - COR - .2))
    # abutments: wing walls with end piers, rubble slopes (rocks) down to the riverbed
    for x, sx in ((0, -1), (total, 1)):
        m.box('Culees_piliers', parapet, (x - sx * .25, -.1, DECK + .75), (.6, .6, 1.5)); m.box('Culees_piliers', parapet, (x - sx * .25, W + .1, DECK + .75), (.6, .6, 1.5))
        for k in range(60):
            rx = x + sx * m.rng.uniform(.2, 6.0); ry = m.rng.uniform(-1.2, W + 1.2); rz = max(Z0, DECK - 1.0 - abs(rx - x) * 1.0) * m.rng.uniform(.6, 1)
            s = m.rng.uniform(.35, .9)
            m.box('Enrochements', roche, (rx, ry, rz), (s, s * .8, s * .6), m.rng.random() * 3)
    for i in range(1, N):                                    # rocks at the pier feet
        cx = spans[i - 1] + S + P / 2
        for k in range(6):
            a = m.rng.random() * math.tau; s = m.rng.uniform(.3, .7)
            m.box('Enrochements', roche, (cx + math.cos(a) * 1.6, (0 if k % 2 else W) + math.sin(a) * 1.6, Z0 + .15), (s, s * .8, s * .5), a)
    m.checks = [{'name': 'arche_ouverte', 'origin': [A + S / 2, -3, 1.0], 'direction': [0, 1, 0], 'max_distance': 2.5, 'expect': 'clear_structure'},
                {'name': 'pile_pleine', 'origin': [A + S + P / 2, -3, 1.0], 'direction': [0, 1, 0], 'max_distance': 3, 'expect': 'hit_structure', 'only_group': 'Avant_becs'}]
    m.features = {'arches': N, 'clear_span_m': S, 'pier_m': P, 'length_m': round(total, 1), 'deck_width_m': W, 'deck_height_m': DECK, 'cutwaters': 'both faces', 'parapet_m': .9}
    return m.export([round(total, 1), W + 2.4, DECK + 2.0], 'Pont ancien à douze arches surbaissées : piles à avant-becs, archivoltes, pilastres, cordon, parapets, voûtes, culées et enrochements.')


# ================================================================== 5. landscaped stairs with leaning fence
def fence_leaning(m, mat, x0, x1, y, z, h=1.5, lean=14, post_every=2.6, group='Cloture_inclinee'):
    """Beige steel fence leaning outward (-Y): rectangular posts, top and bottom rails, bars slanted 12 degrees."""
    a = math.radians(lean); off = Vector((0, -math.sin(a) * h, math.cos(a) * h))
    n = max(1, round((x1 - x0) / post_every)); xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    for x in xs:
        b = Vector((x, y, z)); m.rod(group + '_poteaux', mat, tuple(b), tuple(b + off * 1.05), .06, 4)   # 85 x 85 mm
    for t in (.04, .98): m.rod(group + '_lisses', mat, tuple(Vector((x0, y, z)) + off * t), tuple(Vector((x1, y, z)) + off * t), .04, 4)
    k = int((x1 - x0) / .15)
    for i in range(k + 1):
        x = x0 + (x1 - x0) * i / k; b = Vector((x, y, z)) + off * .04; tp = Vector((x + .22, y, z)) + off * .98
        if tp.x > x1: continue
        m.rod(group + '_barreaux', mat, tuple(b), tuple(tp), .022, 4)   # flat bars ~30 x 30 mm


def escalier():
    """Nine concrete steps (6 m wide, 16 x 35 cm) up to a terrace; a 8.5 m concrete planter wall with a clipped hedge,
    agaves in a gravel strip at its foot; a leaning beige fence along the top; a low wall, a tree and flowering shrubs
    on the left; a concrete bench."""
    m = Model('escalier_cloture_paysager'); p = base_palette(m)
    beton = m.mat('Beton clair', (214, 200, 176), .88, image='beton.jpg'); haie = m.mat('Haie taillee', (60, 96, 34), .9, image='haie.jpg')
    beige = m.mat('Acier laque beige', (186, 166, 128), .45, .55); gravier = m.mat('Gravier', (150, 132, 108), .95); rose = m.mat('Fleurs roses', (214, 110, 150), .7)
    mats4 = (p['leaf'], p['leafdark'], p['trunk'], p['soil'])
    RISE, TREAD, N = .16, .35, 9; TOP = RISE * N; X0, X1 = -1.0, 5.0
    m.box('Dallage', beton, (5.5, -2.5, -.02), (18, 6, .04))
    for i in range(N):                                       # steps with a small nosing shadow line
        y = i * TREAD; z = (i + 1) * RISE
        m.box('Marches', beton, ((X0 + X1) / 2, y + (N * TREAD - y) / 2, z / 2), (X1 - X0, N * TREAD - y, z))
        m.box('Nez_de_marches', p['black'], ((X0 + X1) / 2, y - .003, z - .012), (X1 - X0, .004, .012))
    m.box('Terrasse', beton, (6.5, N * TREAD + 1.5, TOP / 2), (18, 3.0, TOP))
    # planter: front wall 8.5 m at y=0, 2.0 m deep, hedge on top; taller pier at the right end
    m.box('Jardiniere_mur', beton, (9.25, .8, (TOP + .1) / 2), (8.5, 2.0, TOP + .1))
    hedge_block(m, haie, mats4, 5.15, 13.4, .2, 1.6, TOP + .1, .75)
    m.box('Pilier_fin', beton, (13.9, .8, (TOP + .55) / 2), (.9, 2.0, TOP + .55))
    m.box('Bande_gravier', gravier, (9.25, -.55, .02), (8.5, 1.1, .04))
    for i, x in enumerate([5.6, 6.4, 7.3, 8.0, 8.9, 9.6, 10.5, 11.3, 12.2, 12.9]):
        agave(m, p, x, -.5 + .2 * (i % 2), .04, .7 + .35 * ((i * 3) % 4) / 3, 15)
    # left: low wall with tree and flowering shrubs, bench
    m.box('Muret_gauche', beton, (-2.6, .9, .45), (3.0, 2.0, .9))
    tree(m, p, -2.6, 1.0, .9, 4.4, 1.7)
    for (x, y, r) in ((-3.6, -.6, .8), (-2.2, -.7, .7), (-1.4, -.2, .55)):
        leaf_cloud(m, (p['leaf'], p['leafdark']), (x, y, r * .8), (r, r * .8, r * .8), int(900 * r), .1, 'Arbustes_fleuris', rose, .18)
    m.box('Banc_assise', beton, (.6, -2.0, .43), (2.4, .55, .1))
    for x in (-.5, 1.7): m.box('Banc_pieds', beton, (x, -2.0, .2), (.12, .55, .4))
    # leaning fence along the top edge (and above the left wall)
    fence_leaning(m, beige, X0, 14.3, N * TREAD + .2, TOP, 1.5, 14)
    fence_leaning(m, beige, -4.0, X0 - .2, 1.9, .9, 1.5, 14)
    m.checks = [{'name': 'marche_pleine', 'origin': [2, -1, .1], 'direction': [0, 1, 0], 'max_distance': 1.2, 'expect': 'hit_structure', 'only_group': 'Marches'},
                {'name': 'jardiniere', 'origin': [9, -2, .7], 'direction': [0, 1, 0], 'max_distance': 2.5, 'expect': 'hit_structure', 'only_group': 'Jardiniere'}]
    m.features = {'steps': N, 'rise_m': RISE, 'tread_m': TREAD, 'stair_width_m': X1 - X0, 'planter_m': 8.5, 'leaning_fence': True, 'agaves': 10, 'tree': True, 'bench': True}
    return m.export([18.5, 6.0, 4.0], 'Escalier paysager : neuf marches en béton, jardinière avec haie, agaves, clôture beige inclinée, arbre, massifs fleuris et banc.')


# ================================================================== 6. La Gazelle de Babylone entrance
def gazelle():
    """Entrance pavilion (5 x 4 m): flared canopy clad in vertical wood slats with a dark fascia, recessed lights,
    black square bars on the sides, raised script lettering; clipped hedges (1.8 m) enclosing the terrace with red
    parasols and a turquoise lattice arch; a tilted travertine sign on the hedge; Chamaerops clumps; pavers; bench."""
    m = Model('entree_gazelle_babylone'); p = base_palette(m)
    lattes = m.mat('Lattes bois', (128, 74, 44), .6, image='bois_lattes.jpg'); paves = m.mat('Paves beton', (160, 150, 144), .85, image='paves.jpg')
    haie = m.mat('Haie taillee', (60, 96, 34), .9, image='haie.jpg'); trav = m.mat('Travertin', (226, 214, 192), .7, image='travertin.jpg')
    sign = m.mat('Enseigne Gazelle', (255, 255, 255), .6, image='enseigne_gazelle.jpg'); blanc = m.mat('Lettres blanches', (248, 246, 240), .4)
    acier = m.mat('Acier noir', (28, 29, 30), .45, .6); rouge = m.mat('Toile rouge', (196, 34, 32), .8); turq = m.mat('Acier turquoise', (60, 160, 168), .4, .5)
    mats4 = (p['leaf'], p['leafdark'], p['trunk'], p['soil'])
    m.box('Parvis_paves', paves, (2.5, -2.5, -.02), (26, 9, .04)); m.box('Terrasse_paves', paves, (2.5, 6.0, -.02), (24, 8, .04))
    # pavilion: x -2.5..2.5, y 0..4; posts 10 cm, canopy 3.4 m -> 4.5 m flaring out
    X0, X1, Y0, Y1, ZC = -2.5, 2.5, 0.0, 4.0, 3.4
    for y in (Y0 + .05, Y1 - .05):                           # front/back: bars on the outer thirds, open middle
        for i in range(8):
            for xa in (X0 + .05 + i * .19, X1 - .05 - i * .19): m.box('Barreaux_pavillon', acier, (xa, y, ZC / 2), (.09, .09, ZC))
    for x in (X0 + .05, X1 - .05):                           # sides: bars all along
        for i in range(19): m.box('Barreaux_pavillon', acier, (x, Y0 + .1 + i * .21, ZC / 2), (.09, .09, ZC))
    m.box('Ceinture_basse_auvent', acier, (0, (Y0 + Y1) / 2, ZC + .06), (X1 - X0 + .3, Y1 - Y0 + .3, .12))
    b0 = [(X0 - .2, Y0 - .2), (X1 + .2, Y0 - .2), (X1 + .2, Y1 + .2), (X0 - .2, Y1 + .2)]
    b1 = [(X0 - .65, Y0 - .55), (X1 + .65, Y0 - .55), (X1 + .65, Y1 + .55), (X0 - .65, Y1 + .55)]
    v = [(x, y, ZC + .12) for x, y in b0] + [(x, y, ZC + 1.25) for x, y in b1]
    m.mesh('Auvent_lattes', lattes, v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
           uv=[(0, 0), (2.5, 0), (5, 0), (7.5, 0), (0, 1), (2.5, 1), (5, 1), (7.5, 1)])
    m.mesh('Auvent_toit', lattes, [(x, y, ZC + 1.25) for x, y in b1], [(0, 1, 2, 3)])
    m.box('Plafond_auvent', p['black'], (0, (Y0 + Y1) / 2, ZC + .125), (X1 - X0 + .4, Y1 - Y0 + .4, .02))
    for x in (-1.2, 1.2):
        for y in (1.2, 2.8): m.rod('Spots_plafond', p['light'], (x, y, ZC + .11), (x, y, ZC + .1), .06, 12)
    # raised script lettering on the leaning front face (as on the sheet)
    lean = math.atan2(.35, 1.13)
    for txt, font, loc, w, h in (('La Gazelle', SATISFY, (-1.35, Y0 - .5, ZC + .9), 2.1, .48), ('de Babylone', SATISFY, (-1.05, Y0 - .43, ZC + .5), 2.0, .4),
                                 ('Pizzeria', SATISFY, (1.6, Y0 - .45, ZC + .7), 1.3, .36)):
        ob = m.text('Lettrage_auvent', blanc, txt, loc, w, h, .04, font, bevel=0, resolution=3)   # (bevelled: 298 000 triangles)
        ob.rotation_euler[0] = math.pi / 2 - lean
    # hedges: left 7 m, right 12 m, enclosing the terrace (returns + back)
    hedge_block(m, haie, mats4, -9.5, X0 - .1, .2, 1.4, 0, 1.75)
    hedge_block(m, haie, mats4, X1 + .1, 14.5, .2, 1.4, 0, 1.85)
    hedge_block(m, haie, mats4, 13.3, 14.5, 1.4, 10.0, 0, 1.85)
    hedge_block(m, haie, mats4, -9.5, -8.3, 1.4, 10.0, 0, 1.75)
    hedge_block(m, haie, mats4, -9.5, 14.5, 9.0, 10.2, 0, 1.8)
    # travertine sign, leaning back, standing on the hedge
    sx0, sx1, sz0, sz1, tilt = 9.0, 13.4, 1.75, 3.45, math.radians(8)
    yb = .55; dz = sz1 - sz0
    fr = [(sx0, yb - .08, sz0), (sx1, yb - .08, sz0), (sx1, yb - .08 + dz * math.sin(tilt), sz1), (sx0, yb - .08 + dz * math.sin(tilt), sz1)]
    m.mesh('Enseigne_face', sign, fr, [(0, 1, 2, 3)], uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    bk = [(x, y + .16, z) for x, y, z in fr]
    m.mesh('Enseigne_tranche', trav, fr + bk, [(4, 7, 6, 5), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)])
    # Chamaerops clumps along the right hedge and in front of the left one
    for i, (x, y) in enumerate(((3.7, -.2), (5.4, -.15), (7.3, -.3), (8.9, -.2), (11.9, -.25), (13.6, -.2), (-7.6, -.1))):
        fan_palm(m, p, x, y, 0, (1.3 + .3 * (i % 2), 1.9, 1.0 + .2 * (i % 3)), seed=i)
    # terrace: red parasols with tables, turquoise lattice arch
    for (x, y) in ((-6.5, 4.0), (-4.0, 7.0), (4.5, 5.5), (7.5, 4.0), (10.5, 6.8), (6.0, 8.0)):
        m.rod('Parasols_mats', p['dark'], (x, y, 0), (x, y, 2.55), .03, 8)
        for k in range(10):                                  # ten panels, slightly convex canopy
            a0 = k * math.tau / 10; a1 = (k + 1) * math.tau / 10
            m.mesh('Parasols_toiles', rouge, [(x, y, 2.75), (x + 1.4 * math.cos(a0), y + 1.4 * math.sin(a0), 2.3), (x + 1.4 * math.cos(a1), y + 1.4 * math.sin(a1), 2.3)], [(0, 1, 2)])
        m.rod('Tables', p['dark'], (x, y, .72), (x, y, .75), .4, 16)
    cx, cy, R = 6.5, 7.2, 1.8                                # lattice arch: two rings + diagonal lacing
    pts = [(cx + R * math.cos(math.pi * i / 24), cy, 1.5 + R * math.sin(math.pi * i / 24)) for i in range(25)]
    for dy in (-.2, .2):
        for a, b in zip(pts, pts[1:]): m.rod('Arche_treillis', turq, (a[0], a[1] + dy, a[2]), (b[0], b[1] + dy, b[2]), .035, 6)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        m.rod('Arche_treillis', turq, (a[0], a[1] - .2, a[2]), (b[0], b[1] + .2, b[2]), .02, 5)
    for x in (cx - R, cx + R): m.rod('Arche_treillis', turq, (x, cy, 0), (x, cy, 1.5), .05, 8)
    # bench and planters inside the pavilion (rear view)
    m.box('Banc_travertin', trav, (-5.5, -3.0, .45), (2.2, .6, .1))
    for x in (-6.45, -4.55): m.box('Banc_travertin', trav, (x, -3.0, .22), (.12, .6, .44))
    for x in (X0 + .7, X1 - .7):
        m.box('Jardinieres_pavillon', trav, (x, Y1 - .5, .3), (.9, .6, .6)); hedge(m, (x - .4, Y1 - .5, 0), (x + .4, Y1 - .5, 0), .6, .5, .3, mats4)
    m.checks = [{'name': 'passage_ouvert', 'origin': [0, -2, 1.5], 'direction': [0, 1, 0], 'max_distance': 8, 'expect': 'clear_structure', 'only_group': 'Barreaux'},
                {'name': 'barreaux_lateraux', 'origin': [-1.9, -2, 1.5], 'direction': [0, 1, 0], 'max_distance': 3, 'expect': 'hit_structure', 'only_group': 'Barreaux'}]
    m.features = {'pavilion_m': [5, 4], 'canopy': 'flared, vertical wood slats', 'bars': True, 'script_lettering': True, 'hedges_m': 1.8, 'sign': 'travertine, tilted', 'parasols': 6, 'lattice_arch': True, 'fan_palms': 7}
    return m.export([24.5, 14.0, 4.8], 'Entrée de La Gazelle de Babylone : pavillon à auvent évasé en lattes de bois, barreaux noirs, lettrage cursif, haies, enseigne en travertin, palmiers nains, parasols et arche.')

BUILDERS = {'cloture': cloture, 'grillage': grillage, 'mur': mur, 'pont': pont, 'escalier': escalier, 'gazelle': gazelle}

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
    for key, fn in BUILDERS.items():
        if args[0] in ('all', key):
            fn()
