"""Résidence aux toits rouges — « touche Claude ».
Reprend le rez-de-chaussée V2.3 de Codex (baies mesurées, portail, clôture) et refait tout ce qui est
au-dessus : étage continu en retrait, pavillons en avancée sous de vrais toits à quatre pans avec débord,
planche de rive, chevrons et génoise, auvents dorés inclinés, attiques à couverture dorée, entablement
et pilastres du rez-de-chaussée, acrotère plein + garde-corps vitré.
blender -b -t 4 --python build.py -- <dossier_tmp>
"""
import os, sys, math, json, random
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
TMP = Path(sys.argv[sys.argv.index('--') + 1])
os.environ['BUILDING_V2_OUTPUT_ROOT'] = str(TMP)
sys.path.insert(0, str(ROOT / 'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building

SRC = ROOT / 'assets/all_new_models_v23/residence_toits_rouges'
T = SRC / 'textures'
ann = json.loads((SRC / 'facade_annotations.json').read_text()); S = ann['metres_per_pixel']
b = Building('residence_toits_rouges')
def xr(p): return (p - 20) * S
def zr(p): return (355 - p) * S
def lin(rgb): return tuple((v/255/12.92 if v/255 <= .04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name, rgb, rough=.8, metal=0): return b.mat(name, lin(rgb), rough, metal)
def spec(m):
    m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .12; return m

white = b.mat('Enduit ivoire photo', (1, 1, 1), .9, image=T / 'enduit.jpg')
trim = mat('Pierre creme', (214, 206, 188)); bright = mat('Moulure blanc casse', (232, 226, 212), .85)
steel = mat('Metal gris bronze', (71, 75, 70), .45, .45); black = mat('Portail anthracite', (48, 49, 47), .65)
grey = mat('Pierre grise du porche', (75, 76, 73), .8); floor = mat('Dallage creme', (170, 164, 147), .9)
roofdeck = mat('Terrasse etancheite', (157, 148, 132), .95); wood = mat('Chevrons bois', (122, 84, 50), .8)
gold = mat('Auvent dore', (214, 150, 52), .6); orange = mat('Rive orangee', (196, 96, 44), .7)
glass = b.mat('Verre garde corps', (0.2, .35, .37), .25, .1, alpha=.22)
upper = spec(b.mat('Vitrage des logements', (1, 1, 1), .4, image=T / 'baie_etage.jpg'))
door = spec(b.mat('Porte entree photo', (1, 1, 1), .68, image=T / 'porte_entree.jpg'))
floral = spec(b.mat('Vitrage fleuri', (1, 1, 1), .58, .02, image=T / 'baie_fleurie.jpg'))
tilemats = [mat('Tuile terre cuite ' + str(i), rgb, .9) for i, rgb in
            enumerate([(171, 64, 36), (185, 72, 40), (153, 51, 30), (192, 80, 46), (171, 58, 32)])]
rng = random.Random(22)

# ---------------------------------------------------------------- Rez-de-chaussée (repris de V2.3)
W, D, H = 44, 21, 4.77
b.box('Dalle basse', (22, 10.5, .08), (44, 21, .16), floor, 'Planchers')
front = []
for i, (a, top, c, bottom) in enumerate(ann['windows']):
    lo, hi = xr(a), xr(c); front.append((lo, hi, .72, 3.98))
    g = spec(b.mat('Vitrage source individuel ' + str(i), (1, 1, 1), .6, .02, image=T / ('baie_mesuree_' + str(i) + '.jpg')))
    b.window('Grande baie mesuree', 'X', 0, lo, hi, .72, 3.98, steel, g, -1)
    b.painted_uv(b.groups['Vitrages'][-1], 'X', lo, hi, .72, 3.98)
front.append((xr(716), xr(879), .15, 4.65))
b.wall('X', .15, 0, 44, .15, H, front, white)
for x, sgn in ((0, -1), (44, 1)):
    holes = []
    for y in (1.1, 4.8, 8.5, 12.2, 15.9):
        holes.append((y, y + 2.8, .72, 3.98)); b.window('Baie laterale', 'Y', x, y, y + 2.8, .72, 3.98, steel, floral, sgn)
        b.painted_uv(b.groups['Vitrages'][-1], 'Y', y, y + 2.8, .72, 3.98)
    b.wall('Y', x - sgn * .15, .3, D, .15, H, holes, white)
rear = []
for x in range(2, 43, 3):
    rear.append((x, x + 1.15, 1.5, 3.15)); b.window('Fenetre arriere', 'X', D, x, x + 1.15, 1.5, 3.15, steel, upper, 1)
b.wall('X', D - .15, .3, 43.7, .15, H, rear, white)
b.box('Dalle terrasse', (22, 10.5, 4.66), (44.0, 21.0, .22), roofdeck, 'Toitures_terrasses')

# Pilastres entre les grandes baies (rythme vertical de la planche) + soubassement.
outer = ann['portal']['outer']; inner = ann['portal']['inner']
left, right = xr(outer[0]), xr(outer[2]); il, ir = xr(inner[0]), xr(inner[2]); height = max(zr(outer[1]), 6.0); clear = zr(inner[1]); cx = (left + right) / 2
spans = [(xr(a), xr(c)) for a, _, c, _ in ann['windows']]
piers = [(-.1, spans[0][0] - .06)] + [(spans[i][1] + .06, spans[i+1][0] - .06) for i in range(len(spans) - 1)] + [(spans[-1][1] + .06, 44.1)]
for lo, hi in piers:
    if hi - lo < .25 or (lo < right and hi > left):
        if lo < left and hi > right: continue
        if lo < left < hi: hi = left - .02
        elif lo < right < hi: lo = right + .02
        else: continue
    if hi - lo < .25: continue
    m = (lo + hi) / 2; w = hi - lo
    b.box('Pilastre', (m, -.06, 2.2), (w, .16, 3.8), bright, 'Pilastres')
    b.box('Base pilastre', (m, -.1, .27), (w + .08, .24, .54), trim, 'Pilastres')
    b.box('Chapiteau pilastre', (m, -.11, 4.18), (w + .1, .26, .16), trim, 'Pilastres')
for x, sgn in ((0, -1), (44, 1)):
    for y in (.45, 4.45, 8.15, 11.85, 15.55, 19.25):
        b.box('Pilastre lateral', (x + sgn * .08, y, 2.2), (.16, .6, 3.8), bright, 'Pilastres')
        b.box('Base pilastre', (x + sgn * .12, y, .27), (.24, .68, .54), trim, 'Pilastres')
for (a, c) in ((-.15, left - .02), (right + .02, 44.15)):
    b.box('Soubassement', ((a + c) / 2, -.03, .27), (c - a, .1, .54), trim, 'Soubassement')

# Entablement : bandeau, corniche saillante à profil étagé, acrotère plein, couvertine, garde-corps vitré.
def ring(name, z, h, out, mat, group, spans_front=((-.2, 44.2),)):
    """Profil horizontal autour des quatre faces, débordant de `out` au-delà du nu des murs."""
    for a, c in spans_front: b.box(name, ((a + c) / 2, .02 - out / 2, z), (c - a, out + .02, h), mat, group)
    b.box(name, (22, 20.98 + out / 2, z), (44 + 2 * out, out + .02, h), mat, group)
    for x, sgn in ((0, -1), (44, 1)): b.box(name, (x + sgn * out / 2, 10.5, z), (out + .02, 21 + 2 * out, h), mat, group)
fs = ((-.2, left - .02), (right + .02, 44.2))
ring('Bandeau entablement', 4.12, .26, .1, bright, 'Corniches', fs)
ring('Corniche filet', 4.31, .12, .2, trim, 'Corniches', fs)
ring('Corniche larmier', 4.47, .22, .38, bright, 'Corniches', fs)
for (a, c) in fs:
    b.box('Acrotere avant', ((a + c) / 2, .12, 4.91), (c - a, .26, .62), white, 'Acroteres')
    b.box('Couvertine acrotere', ((a + c) / 2, .1, 5.26), (c - a + .08, .38, .1), trim, 'Acroteres')
for x in (.12, 43.88):
    b.box('Acrotere lateral', (x, 10.5, 4.91), (.26, 20.8, .62), white, 'Acroteres'); b.box('Couvertine acrotere', (x, 10.5, 5.26), (.38, 21.0, .1), trim, 'Acroteres')
b.box('Acrotere arriere', (22, 20.88, 4.91), (43.5, .26, .62), white, 'Acroteres'); b.box('Couvertine acrotere', (22, 20.9, 5.26), (43.5, .38, .1), trim, 'Acroteres')
def glass_rail(a, c, base, h=.55):
    a, c = Vector((*a, base)), Vector((*c, base)); n = max(1, math.ceil((c - a).length / 1.9))
    for i in range(n):
        p, q = a.lerp(c, i / n), a.lerp(c, (i + 1) / n)
        b.mesh('Verre garde corps', [tuple(p), tuple(q), tuple(q + Vector((0, 0, h))), tuple(p + Vector((0, 0, h)))], [(0, 1, 2, 3)], glass, 'Garde_corps_vitres', .012)
    for i in range(n + 1):
        p = a.lerp(c, i / n); b.rod('Poteau garde corps', p, p + Vector((0, 0, h + .05)), .025, steel, 'Garde_corps')
    b.rod('Main courante', a + Vector((0, 0, h + .05)), c + Vector((0, 0, h + .05)), .03, steel, 'Garde_corps')
for (a, c) in fs: glass_rail((a + .1, .12), (c - .1, .12), 5.31)
glass_rail((.12, .3), (.12, 20.7), 5.31); glass_rail((43.88, .3), (43.88, 20.7), 5.31); glass_rail((.3, 20.88), (43.7, 20.88), 5.31)

# ---------------------------------------------------------------- Portail (repris de V2.3)
b.box('Jambage portail gauche', ((left + il) / 2, -.5, height / 2), (il - left, 1.25, height), grey, 'Porche')
b.box('Jambage portail droit', ((ir + right) / 2, -.5, height / 2), (right - ir, 1.25, height), grey, 'Porche')
b.box('Linteau portail', (cx, -.5, (height + clear) / 2), (right - left, 1.25, height - clear), grey, 'Porche')
b.box('Corps portail haut', (cx, 2.3, (4.6 + height) / 2), (right - left, 4.4, height - 4.6), grey, 'Porche')
b.box('Plafond porche', ((il + ir) / 2, 1.15, clear - .1), (ir - il, 3.1, .18), grey, 'Porche')
b.box('Mur fond porche', ((il + ir) / 2, 2.75, 2.5), (ir - il, .22, 5), black, 'Fond_porche')
b.window('Porte principale', 'X', 2.6, il + .1, ir - .1, .8, 3.8, steel, door, -1); b.painted_uv(b.groups['Vitrages'][-1], 'X', il + .1, ir - .1, .8, 3.8)
for x in (cx - .12, cx + .12): b.rod('Poignee portail', (x, 2.35, 1.8), (x, 2.35, 2.5), .022, steel, 'Poignees')
for z in [3.95 + i * .09 for i in range(8)]: b.box('Lame grille porche', (cx, 2.4, z), (ir - il, .09, .055), steel, 'Lames_porche')
for i in range(6): b.box('Marche entree', (cx, -2.15 + i * .38, .07 + i * .15), (ir - il + .4, .4, .14), trim, 'Escalier')
b.box('Corniche portail', (cx, -.55, height - .08), (right - left + .3, 1.55, .16), grey, 'Porche')

# ---------------------------------------------------------------- Toits à quatre pans avec débord
def hip_roof(x0, x1, y0, y1, z, pitch=33, over=.7, genoise=True):
    """Toit à croupes sur le rectangle mur (x0..x1, y0..y1), égout à z, débord `over`."""
    X0, X1, Y0, Y1 = x0 - over, x1 + over, y0 - over, y1 + over
    w, d = X1 - X0, Y1 - Y0; rise = math.tan(math.radians(pitch)) * min(w, d) / 2; zt = z + rise
    if w >= d: r0, r1 = Vector((X0 + d / 2, (Y0 + Y1) / 2, zt)), Vector((X1 - d / 2, (Y0 + Y1) / 2, zt))
    else: r0, r1 = Vector(((X0 + X1) / 2, Y0 + w / 2, zt)), Vector(((X0 + X1) / 2, Y1 - w / 2, zt))
    c = [Vector((X0, Y0, z)), Vector((X1, Y0, z)), Vector((X1, Y1, z)), Vector((X0, Y1, z))]
    if w >= d: tops = [(r0, r1), (r1, r1), (r1, r0), (r0, r0)]
    else: tops = [(r0, r0), (r0, r1), (r1, r1), (r1, r0)]
    # Volume support fermé (sous-face = plafond du débord).
    vs = [tuple(p) for p in c] + [tuple(r0), tuple(r1)]
    if w >= d: fs_ = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (3, 2, 1, 0)]
    else: fs_ = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5), (3, 2, 1, 0)]
    b.mesh('Support toiture tuiles', vs, fs_, tilemats[2], 'Supports_toitures', .08)
    b.mesh('Sous face debord', [(X0, Y0, z - .085), (X1, Y0, z - .085), (X1, Y1, z - .085), (X0, Y1, z - .085)], [(3, 2, 1, 0)], bright, 'Sous_faces', .02)
    verts, faces, idx = [], [], []
    for fi in range(4):
        A, B = c[fi], c[(fi + 1) % 4]; C, Dd = tops[fi]
        n = (B - A).cross((C if (C - A).length > .01 else Dd) - A).normalized()
        slope = ((A + B) / 2 - (C + Dd) / 2).length; rows = max(6, int(slope / .27))
        for row in range(rows):
            t0 = row / rows; t1 = min(.995, (row + 1.12) / rows)
            L0 = A.lerp(C, t0); R0 = B.lerp(Dd, t0); cols = max(1, round((R0 - L0).length / .23))
            for col in range(cols):
                u0, u1 = col / cols, (col + 1) / cols; off = len(verts)
                for t in (t0, t1):
                    L = A.lerp(C, t); R = B.lerp(Dd, t)
                    for k in range(5):
                        u = u0 + (u1 - u0) * k / 4; verts.append(tuple(L.lerp(R, u) + n * (.03 + .05 * math.sin(math.pi * k / 4))))
                s_ = rng.randrange(len(tilemats))
                for k in range(4): faces.append((off + k, off + k + 1, off + 6 + k, off + 5 + k)); idx.append(s_)
    ob = b.mesh('Tuiles galbees individuelles', verts, faces, tilemats[0], 'Tuiles_3D')
    for m in tilemats[1:]: ob.data.materials.append(m)
    for f, i in zip(ob.data.polygons, idx): f.material_index = i
    lift = Vector((0, 0, .1))
    for k in range(4): b.rod('Arete arretier', c[k] + lift, (tops[k][0]) + lift, .07, tilemats[1], 'Faitieres', 8)
    if (r1 - r0).length > .01: b.rod('Faitage', r0 + lift, r1 + lift, .08, tilemats[1], 'Faitieres', 8)
    # Planche de rive en bout de débord.
    for k in range(4):
        A, B = c[k], c[(k + 1) % 4]; m_ = (A + B) / 2; L = (B - A).length
        horiz = abs(B.x - A.x) > .01
        b.box('Planche de rive', (m_.x, m_.y, z - .02), (L + .08, .07, .2) if horiz else (.07, L + .08, .2), bright, 'Rives')
    # Chevrons apparents sous le débord, du nu du mur jusqu'à la rive.
    for (fx, a0, a1, fy0, fy1) in (('x', x0, x1, Y0, y0), ('x', x0, x1, y1, Y1), ('y', y0, y1, X0, x0), ('y', y0, y1, x1, X1)):
        n_ = max(2, int((a1 - a0) / .55))
        for i in range(n_ + 1):
            a = a0 + (a1 - a0) * i / n_
            loc = (a, (fy0 + fy1) / 2, z - .17) if fx == 'x' else ((fy0 + fy1) / 2, a, z - .17)
            dims = (.08, abs(fy1 - fy0), .12) if fx == 'x' else (abs(fy1 - fy0), .08, .12)
            b.box('Chevron', loc, dims, wood, 'Chevrons')
    if genoise:
        # Génoise : deux rangs de tuiles canal en encorbellement sous l'égout, contre le mur.
        gv, gf = [], []
        def tile_end(p, outward, along, r, ln):
            o = len(gv); sides = 4
            for e in (0, ln):
                for s in range(sides + 1):
                    a = math.pi * s / sides; q = p + outward * e + along * (r * math.cos(a)) + Vector((0, 0, r * math.sin(a) - r))
                    gv.append(tuple(q))
            for s in range(sides): gf.append((o + s, o + s + 1, o + sides + 2 + s, o + sides + 1 + s))
        for k, (A, B, outw) in enumerate((((x0, y0), (x1, y0), Vector((0, -1, 0))), ((x1, y0), (x1, y1), Vector((1, 0, 0))),
                                          ((x1, y1), (x0, y1), Vector((0, 1, 0))), ((x0, y1), (x0, y0), Vector((-1, 0, 0))))):
            A, B = Vector((*A, 0)), Vector((*B, 0)); along = (B - A).normalized()
            m_ = (A + B) / 2 + outw * .1; L = (B - A).length + .2
            b.box('Rang genoise enduit', (m_.x, m_.y, z - .47), (L, .2, .1) if abs(outw.y) > .5 else (.2, L, .1), bright, 'Genoises')
            for row, (zz, r, ln) in enumerate(((z - .31, .075, .32),)):
                n_ = int((B - A).length / .19)
                for i in range(n_):
                    p = A.lerp(B, (i + .5 + .5 * row) / (n_ + row)); p.z = zz
                    tile_end(p, outw, along, r, ln)
        b.mesh('Genoise tuiles', gv, gf, tilemats[3], 'Genoises')
    return zt

def skirt(xa, xb, y_wall, z, out=1.0, drop=.38, axis='X', sgn=-1):
    """Auvent doré incliné au-dessus des baies (« jupe » sous le grand toit)."""
    if axis == 'X':
        v = [(xa, y_wall, z), (xb, y_wall, z), (xb, y_wall + sgn * out, z - drop), (xa, y_wall + sgn * out, z - drop)]
        fr = ((xa + xb) / 2, y_wall + sgn * out, z - drop - .04, (xb - xa, .05, .1))
    else:
        v = [(y_wall, xa, z), (y_wall, xb, z), (y_wall + sgn * out, xb, z - drop), (y_wall + sgn * out, xa, z - drop)]
        fr = (y_wall + sgn * out, (xa + xb) / 2, z - drop - .04, (.05, xb - xa, .1))
    b.mesh('Auvent dore incline', v, [(0, 1, 2, 3) if sgn < 0 else (3, 2, 1, 0)], gold, 'Auvents', .06)
    b.box('Lambrequin auvent', fr[:3], fr[3], orange, 'Auvents')

# ---------------------------------------------------------------- Étage en retrait (continu)
Z1 = 4.77
def block(x0, x1, y0, y1, z0, z1, win_w=1.9, pitch=2.7, sill=.55, head=.5, sides='nsew', group='Etage'):
    t = .24
    for axis, fixed, a0, a1, out, key in (('X', y0 + t / 2, x0, x1, -1, 's'), ('X', y1 - t / 2, x0, x1, 1, 'n'),
                                          ('Y', x0 + t / 2, y0 + t, y1 - t, -1, 'w'), ('Y', x1 - t / 2, y0 + t, y1 - t, 1, 'e')):
        holes = []
        if key in sides:
            n = int((a1 - a0 - .6) // pitch)
            for i in range(n):
                m = a0 + (a1 - a0) * (i + .5) / n; holes.append((m - win_w / 2, m + win_w / 2, z0 + sill, z1 - head))
        b.wall(axis, fixed, a0, a1, z0, z1, holes, white, t, group)
        for h in holes:
            b.window('Baie logement', axis, fixed - out * t / 2, h[0], h[1], h[2], h[3], steel, upper, out)
            b.painted_uv(b.groups['Vitrages'][-1], axis, h[0], h[1], h[2], h[3])
    return
COVER = []          # rectangles (x0,x1,y0,y1) qui masquent les garde-corps d'étage
def free_parts(p, q):
    """Découpe l'arête p-q (axis-alignée) en parties hors des volumes de COVER."""
    p, q = Vector((*p, 0)), Vector((*q, 0)); n = max(2, int((q - p).length / .1)); parts = []; cur = None
    for i in range(n + 1):
        r = p.lerp(q, i / n)
        hid = any(a - .2 < r.x < c + .2 and bb - .2 < r.y < d + .2 for a, c, bb, d in COVER)
        if not hid and cur is None: cur = r
        if (hid or i == n) and cur is not None:
            end = r if not hid else p.lerp(q, (i - 1) / n)
            if (end - cur).length > .6: parts.append(((cur.x, cur.y), (end.x, end.y)))
            cur = None
    return parts
def free_parts_excl(p, q, me):
    global COVER
    keep = COVER; COVER = [r for r in keep if r is not me]
    try: return free_parts(p, q)
    finally: COVER = keep
def flat_top(x0, x1, y0, y1, z, rails=True, skip=(), me=None):
    b.box('Dalle etage', ((x0 + x1) / 2, (y0 + y1) / 2, z + .1), (x1 - x0, y1 - y0, .2), roofdeck, 'Toitures_terrasses')
    b.box('Corniche etage', ((x0 + x1) / 2, (y0 + y1) / 2, z + .08), (x1 - x0 + .5, y1 - y0 + .5, .16), bright, 'Corniches')
    b.box('Bandeau etage', ((x0 + x1) / 2, (y0 + y1) / 2, z - .12), (x1 - x0 + .22, y1 - y0 + .22, .2), trim, 'Corniches')
    if rails:
        for k, (p, q) in enumerate((((x0 + .1, y0 + .1), (x1 - .1, y0 + .1)), ((x1 - .1, y0 + .1), (x1 - .1, y1 - .1)),
                                     ((x1 - .1, y1 - .1), (x0 + .1, y1 - .1)), ((x0 + .1, y1 - .1), (x0 + .1, y0 + .1)))):
            if k in skip: continue
            for p2, q2 in free_parts(p, q) if me is None else free_parts_excl(p, q, me):
                b.box('Muret etage', ((p2[0] + q2[0]) / 2, (p2[1] + q2[1]) / 2, z + .35), (abs(q2[0] - p2[0]) + .2, abs(q2[1] - p2[1]) + .2, .3), white, 'Acroteres')
                glass_rail(p2, q2, z + .5, .5)

Z2 = 7.55                                        # haut de l'étage courant
wings = [(.9, 15.6, 2.2, 9.2), (24.0, 43.1, 2.2, 9.2), (15.6, 24.0, 5.0, 12.4), (.9, 43.1, 12.4, 19.6)]
ZP = 7.95
pavilions = [(7.6, 14.4, 1.25, 7.6, 'S'), (26.3, 32.3, 1.25, 7.3, 'S'), (36.9, 42.7, 1.25, 7.3, 'S'),
             (4.0, 10.4, 13.2, 20.1, 'N'), (19.0, 25.2, 12.6, 18.8, 'N'), (31.6, 38.0, 13.2, 20.1, 'N')]
OV = .72
CONN = [(.9, 4.0, 9.2, 12.4), (40.0, 43.1, 9.2, 12.4)]
COVER += [tuple(w) for w in wings] + CONN + [(x0 - OV, x1 + OV, y0 - OV, y1 + OV) for x0, x1, y0, y1, _ in pavilions]
for i, (x0, x1, y0, y1) in enumerate(wings):
    block(x0, x1, y0, y1, Z1, Z2, sides='swe' if i == 2 else 'nswe')
    flat_top(x0, x1, y0, y1, Z2 + .004 * i, rails=True, me=COVER[i])
# Raccord entre l'ailes avant et l'aile arrière (paliers hauts couverts).
for x0, x1, y0, y1 in CONN:
    block(x0, x1, y0, y1, Z1, Z2, sides='we'); flat_top(x0, x1, y0, y1, Z2 + .016, rails=False)

# Pavillons en avancée (avant) et en saillie (arrière), coiffés des grands toits rouges.
for x0, x1, y0, y1, face in pavilions:
    block(x0, x1, y0, y1, Z1, ZP, win_w=1.6, pitch=2.1, sill=.5, head=.95, sides='s' if face == 'S' else 'n', group='Pavillons_etage')
    b.box('Bandeau pavillon', ((x0 + x1) / 2, (y0 + y1) / 2, ZP - .1), (x1 - x0 + .14, y1 - y0 + .14, .18), trim, 'Corniches')
    b.box('Plancher pavillon', ((x0 + x1) / 2, (y0 + y1) / 2, Z1 + .05), (x1 - x0 - .3, y1 - y0 - .3, .1), floor, 'Planchers')
    if face == 'S': skirt(x0 + .15, x1 - .15, y0, ZP - .62, 1.05, .42, 'X', -1)
    else: skirt(x0 + .15, x1 - .15, y1, ZP - .62, 1.05, .42, 'X', 1)
    hip_roof(x0, x1, y0, y1, ZP, pitch=34, over=OV)
# Toit du portail : même système avec débord.
hip_roof(left, right, -1.125, 4.5, height + .02, pitch=40, over=.45)

# Attiques (3e niveau) en retrait, couvertures plates dorées sur poteaux (vues haute et avant).
for x0, x1, y0, y1 in ((1.6, 6.2, 3.6, 8.4), (17.6, 22.0, 7.0, 11.0), (13.0, 17.8, 13.4, 17.6), (26.0, 30.4, 13.4, 17.8)):
    zt = Z2 + .2 + 2.45
    block(x0, x1, y0, y1, Z2 + .2, zt, win_w=1.5, pitch=2.0, sill=.3, head=.45, sides='swen', group='Attiques')
    b.box('Couverture doree attique', ((x0 + x1) / 2, (y0 + y1) / 2 - .2, zt + .1), (x1 - x0 + 1.2, y1 - y0 + 1.6, .14), gold, 'Auvents')
    b.box('Rive couverture attique', ((x0 + x1) / 2, y0 - 1.0, zt + .06), (x1 - x0 + 1.25, .08, .26), orange, 'Auvents')
    for xx in (x0 - .5, x1 + .5): b.rod('Poteau auvent', (xx, y0 - .9, Z2 + .2), (xx, y0 - .9, zt + .03), .05, steel, 'Auvents')

# Pergolas dorées sur les terrasses de l'étage et équipements arrière.
for x, y, z in ((9.5, 10.8, Z1), (28.5, 10.8, Z1), (40.5, 16.5, Z2 + .2)):
    for dx in (-1.4, 1.4):
        for dy in (-1.0, 1.0): b.box('Poteau pergola', (x + dx, y + dy, z + 1.1), (.09, .09, 2.2), wood, 'Pergolas')
    for j in range(8): b.box('Traverse pergola', (x - 1.4 + j * 2.8 / 7, y, z + 2.25), (.09, 2.4, .08), gold, 'Pergolas')
for x, y in ((41.5, 13.2), (28.5, 18.9), (2.5, 15.5)):
    b.box('Groupe climatisation', (x, y, Z2 + .51), (1, .65, .62), trim, 'Climatisation')
    for k in range(7): b.box('Grille groupe climatisation', (x - .4 + k * .13, y - .34, Z2 + .51), (.045, .035, .43), steel, 'Climatisation')
for x in (3, 9, 16, 29, 36, 41):
    b.box('Climatisation murale', (x, 21.2, 1.1), (.72, .38, .55), trim, 'Climatisation')
    for j in range(5): b.box('Lame climatisation', (x, 21.41, .9 + j * .09), (.59, .025, .025), steel, 'Climatisation')

# ---------------------------------------------------------------- Clôture (reprise V2.3)
lantern = mat('Verre lanterne', (181, 162, 115), .4)
for a, c, n in [(.1, 16.5, 4), (23.9, 43.9, 5)]:
    b.box('Socle cloture', ((a + c) / 2, -2.7, .15), (c - a, .55, .3), trim, 'Cloture')
    step = (c - a) / n
    for i in range(n + 1):
        x = a + i * step; b.box('Pilier cloture', (x, -2.7, .8), (.58, .62, 1.6), white, 'Piliers'); b.box('Chaperon pilier', (x, -2.7, 1.63), (.7, .74, .12), trim, 'Piliers')
        b.box('Lanterne', (x, -2.7, 1.91), (.18, .18, .32), lantern, 'Lanternes'); b.box('Chapeau lanterne', (x, -2.7, 2.1), (.25, .25, .08), steel, 'Lanternes')
    for i in range(n):
        lo = a + i * step + .3; hi = a + (i + 1) * step - .3
        for z in (.42, 1.37): b.rod('Lisse cloture', (lo, -2.7, z), (hi, -2.7, z), .036, steel, 'Ferronnerie')
        k = max(2, int((hi - lo) / .18))
        for j in range(k):
            x = lo + (hi - lo) * (j + .5) / k; b.rod('Balustre cloture', (x, -2.7, .44), (x, -2.7, 1.35), .026, steel, 'Ferronnerie', 6)
            b.mesh('Ornement fer forge', [(x - .07, -2.7, .83), (x, -2.7, 1.09), (x + .07, -2.7, .83), (x, -2.7, .63)], [(0, 1, 2, 3)], steel, 'Ferronnerie', .022)

b.checks = [dict(name='grande_baie_percee', origin=[(xr(48) + xr(114)) / 2, -1, 2], direction=[0, 1, 0], length=2, hit=False),
            dict(name='trumeau_solide', origin=[.1, -1, 2], direction=[0, 1, 0], length=2, hit=True)]
b.export([44, 24, 10.6], {}, 'Residence aux toits rouges, touche Claude: etage continu en retrait, pavillons en avancee sous toits a croupes avec debord, chevrons et genoise, auvents dores, entablement et pilastres.')
