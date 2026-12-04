"""EuroLUX « touche Claude » : reconstruction procédurale plus fidèle à la référence.

Repart de build_eurolux() (tools/build_other_buildings_3d_v2.py) avec le même repère
(x 0..24 façade avant à y=0 tournée vers -Y, côté droit x=24 avec l'enseigne, sol z=0,
même parvis 27.5 x 22.5) mais :
  * plan à pan coupé large côté gauche (façade pliée de la référence) et angle droit arrondi ;
  * peau de lames continue, détachée de la façade (0.33..0.67 m), lames épaisses gris clair,
    balayées le long du plan (elles suivent le pan coupé et l'arrondi) ;
  * rez-de-chaussée haut (4.6 m) vitré en retrait de 0.8 m, piliers blancs, sous-face,
    bande de lisses basses devant les piliers, mur béton aveugle sous le pan coupé ;
  * enseigne EUROLUX sombre en relief + filet clair + logo circulaire, sur le côté droit ;
  * local de toiture et auvent à pan coupé, garde-corps vitré qui suit le nouveau plan.
blender -b -t 4 --python build.py -- <dossier_sortie>
"""
import sys
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
import building_3d_common as bc  # noqa: E402

OUT = Path(sys.argv[sys.argv.index('--') + 1])
bc.OUTPUT_ROOT = OUT          # n'écrit jamais dans les dossiers existants
SRC = ROOT / 'assets/all_new_models_v23/eurolux'

b = bc.Building('eurolux_claude')


def mat(name, color, rough=.75, metal=0, image=None, alpha=1):
    return b.mat(name, color, rough, metal, image=image, alpha=alpha)


def tint(mt, color):
    """Multiply the base-colour texture by a factor (exported as glTF baseColorFactor)."""
    nt = mt.node_tree; bsdf = nt.nodes['Principled BSDF']
    tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1
    mix.inputs['B'].default_value = (*color, 1)
    nt.links.new(tex.outputs['Color'], mix.inputs['A']); nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    return mt


m = dict(
    alu=mat('Lames aluminium clair', (.40, .41, .42), .45, .10),
    rail=mat('Aluminium satine', (.50, .51, .51), .45, .15),
    white=mat('Enduit blanc', (.80, .80, .78), .85, image=SRC / 'eurolux_3d_v3_eurolux_enduit.jpg'),
    trim=mat('Beton peint clair', (.86, .86, .84), .8),
    concrete=mat('Beton brut', (.55, .55, .53), .9, image=SRC / 'eurolux_3d_v3_eurolux_beton.jpg'),
    steel=mat('Acier peint fonce', (.035, .04, .045), .45, .4),
    letters=mat('Lettres anthracite', (.03, .032, .036), .35, .5),
    glass=mat('Vitrage fume', (.028, .042, .052), .12, .25),
    spandrel=mat('Allege grise', (.20, .21, .22), .7),
    clear=mat('Verre de garde corps', (.38, .60, .65), .18, .10, alpha=.32),
    roof=mat('Etancheite grise', (.25, .26, .25), .95),
    paving=mat('Beton du parvis', (.43, .42, .39), .92),
    soil=mat('Terre des bacs', (.08, .06, .04), .95),
    leaf=mat('Feuillage', (.05, .16, .04), .8),
)
tint(m['concrete'], (.62, .62, .60))


# ---------------------------------------------------------------- plan helpers
def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def normals(pts, closed):
    """Miter vectors (outward = right-hand side of travel) for each vertex."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    def edge_n(i, j):
        d = (pts[j] - pts[i]).normalized()
        return Vector((d.y, -d.x))
    out = []
    for i in range(n):
        prev_n = edge_n(i - 1, i) if (i > 0 or closed) else None
        next_n = edge_n(i, (i + 1) % n) if (i < n - 1 or closed) else None
        if prev_n is None:
            out.append(next_n)
        elif next_n is None:
            out.append(prev_n)
        else:
            out.append((prev_n + next_n) / (1 + prev_n.dot(next_n)))
    return out


def offset(pts, d, closed=False):
    return [tuple(Vector(p) + mv * d) for p, mv in zip(pts, normals(pts, closed))]


def lengths(pts):
    s = [0.0]
    for a, c in zip(pts, pts[1:]):
        s.append(s[-1] + (Vector(c) - Vector(a)).length)
    return s


def finish(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    return ob


def sweep(name, pts, profile, mat_, group, closed=False, z=0.0, caps=True):
    """Sweep a closed (offset, dz) profile along a plan polyline."""
    mv = normals(pts, closed)
    s = lengths(pts + ([pts[0]] if closed else []))
    verts, uvs, faces = [], [], []
    k = len(profile)
    for i, (p, n) in enumerate(zip(pts, mv)):
        for off, dz in profile:
            verts.append((p[0] + n.x * off, p[1] + n.y * off, z + dz))
            uvs.append((s[i] / 3, (z + dz + off) / 3))
    rows = len(pts)
    for i in range(rows if closed else rows - 1):
        a, c = i * k, ((i + 1) % rows) * k
        for j in range(k):
            faces.append((a + j, a + (j + 1) % k, c + (j + 1) % k, c + j))
    if caps and not closed:
        faces.append(tuple(range(k)))
        faces.append(tuple(range((rows - 1) * k, rows * k)))
    return finish(b.mesh(name, verts, faces, mat_, group, uv=uvs))


def band(name, pts, o0, o1, z0, z1, mat_, group, closed=False):
    return sweep(name, pts, [(o0, z0), (o1, z0), (o1, z1), (o0, z1)], mat_, group, closed)


def ribbon(name, pts, off, z0, z1, mat_, group, closed=False):
    """Single vertical surface following the plan (glass, spandrels)."""
    q = offset(pts, off, closed)
    s = lengths(q + ([q[0]] if closed else []))
    verts, uvs, faces = [], [], []
    for i, p in enumerate(q):
        verts += [(p[0], p[1], z0), (p[0], p[1], z1)]
        uvs += [(s[i] / 3, z0 / 3), (s[i] / 3, z1 / 3)]
    n = len(q)
    for i in range(n if closed else n - 1):
        a, c = 2 * i, 2 * ((i + 1) % n)
        faces.append((a, c, c + 1, a + 1))   # CCW seen from outside (right-hand side)
    return b.mesh(name, verts, faces, mat_, group, uv=uvs)


def prism(name, poly, z0, z1, mat_, group):
    n = len(poly)
    verts = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    uvs = [(x / 3, y / 3) for x, y, _ in verts]
    return finish(b.mesh(name, verts, faces, mat_, group, uv=uvs))


def samples(pts, step, start=0.0, end=None):
    """Points and tangent angle every `step` metres along a polyline."""
    s = lengths(pts)
    end = s[-1] if end is None else end
    out, t = [], start
    while t <= end + 1e-6:
        i = max(0, min(len(pts) - 2, next((k for k in range(len(s) - 1) if s[k + 1] >= t), len(s) - 2)))
        a, c = Vector(pts[i]), Vector(pts[i + 1])
        f = (t - s[i]) / max(1e-9, s[i + 1] - s[i])
        d = c - a
        out.append((a.lerp(c, f), math.atan2(d.y, d.x)))
        t += step
    return out


# ---------------------------------------------------------------- plan
CH_Y, CH_X = 2.4, 7.5                  # folded front: left part turned back by ~18 deg
CORNER = arc(23.82, .18, .18, -90, 0, 5)  # tight rounded right corner (skin radius ~0.85 m)
S = [(0, CH_Y), (CH_X, 0)] + CORNER + [(24, 19)]          # facade carrying the fins
GF = [(CH_X, 0)] + CORNER + [(24, 19)]                     # skin part above the glazed ground floor
GFG = [(CH_X + .2, .8), (23.2, .8), (23.2, 19)]           # recessed ground-floor glass line
G = [(0, 19)] + S                                          # closed footprint (CCW)

GF_TOP, F1, F2, F3, ROOF = 4.62, 4.80, 8.10, 11.40, 14.72
FIN_IN, FIN_OUT = .33, .67

# Parvis : identical to the Codex model (same footprint/bounds).
b.box('Parvis horizontal', (12, 9, -.08), (27.5, 22.5, .16), m['paving'], 'Parvis')

# ---------------------------------------------------------------- ground floor
ribbon('Vitrage rez de chaussee en retrait', GFG, 0, .18, GF_TOP, m['glass'], 'Vitrages')
for z0, z1 in ((.18, .30), (2.98, 3.06), (GF_TOP - .10, GF_TOP)):
    band('Traverse vitrage rdc', GFG, -.02, .06, z0, z1, m['rail'], 'Huisseries')
for p, ang in samples(GFG, 1.25, .6):
    b.box('Meneau vitrage rdc', (p.x, p.y, (.18 + GF_TOP) / 2), (.05, .10, GF_TOP - .18), m['rail'], 'Huisseries', angle=ang)
# Soffit under the overhanging skin + white floor edge.
prism('Sous face de la peau', offset(S, FIN_OUT + .05) + [(.13, 18.87), (.13, CH_Y)], GF_TOP, F1, m['trim'], 'Structure')
# White pillars in front of the recessed glass.
pillars = [(7.95, -.05), (11.9, -.05), (15.85, -.05), (19.8, -.05),
           (24.05, 4.5), (24.05, 8.0), (24.05, 11.6), (24.05, 15.2), (24.05, 18.7)]
for x, y in pillars:
    front = y < 1
    b.box('Pilier blanc rdc', (x, y + .27, GF_TOP / 2) if front else (x - .27, y, GF_TOP / 2),
          (.55, .55, GF_TOP), m['trim'], 'Structure', bevel=.02)
cx, cy = 23.76, .24
b.rod('Colonne d angle ronde', (cx, cy, 0), (cx, cy, GF_TOP), .29, m['trim'], 'Structure', 20)
# Low horizontal rails in front of the pillars, upper half of the ground floor.
for i in range(8):
    z = 2.55 + i * .26
    sweep('Lisse basse', GF, [(.42, -.03), (.58, -.03), (.58, .03), (.42, .03)], m['alu'], 'Lames_basses', z=z)
for x, y in pillars:
    loc = (x, y - .2, 3.45) if y < 1 else (x + .2, y, 3.45)
    dims = (.06, .6, 1.95) if y < 1 else (.6, .06, 1.95)
    b.box('Patte des lisses', loc, dims, m['steel'], 'Lames_basses')
# Entrance doors on the right elevation (in front of the recessed glazing).
for y in (9.1, 10.0):
    b.box('Porte entree', (23.25, y, 1.75), (.05, .86, 3.15), m['glass'], 'Portes')
    b.rod('Poignee entree', (23.31, y - .05, 1.2), (23.31, y - .05, 2.1), .018, m['rail'], 'Portes')
b.box('Cadre porte entree', (23.24, 9.55, 3.38), (.08, 1.9, .12), m['rail'], 'Portes')
# Blind concrete wall under the cut corner (left of the reference).
band('Mur beton pan coupe', [(0, CH_Y), (CH_X, 0)], .05, .45, 0, F1, m['concrete'], 'Murs')
b.box('Retour beton vers vitrage', (CH_X + .05, .1, F1 / 2), (.3, 1.4, F1), m['concrete'], 'Murs')

# ---------------------------------------------------------------- office floors behind the skin
for k, f in enumerate((F1, F2, F3)):
    lo = f if k == 0 else f - .2
    ribbon('Allege etage', S, .01, lo, f + .9, m['spandrel'], 'Murs')
    ribbon('Vitrage etage', S, 0, f + .9, f + 3.1, m['glass'], 'Vitrages')
ribbon('Allege haute', S, .01, ROOF - .2, ROOF + .05, m['spandrel'], 'Murs')
for p, ang in samples(S, 1.5, .4):
    b.box('Meneau etage', (p.x, p.y, (F1 + ROOF) / 2), (.05, .08, ROOF - F1), m['steel'], 'Huisseries', angle=ang)
for f in (F2, F3):
    band('Nez de dalle', S, -.05, .12, f - .2, f, m['trim'], 'Planchers')

# ---------------------------------------------------------------- sun-shading skin (signature)
fin = [(FIN_IN, -.01), (FIN_IN + .03, .03), (FIN_OUT - .03, .03), (FIN_OUT, .01), (FIN_OUT - .03, -.025), (FIN_IN + .03, -.035)]
z = F1 + .17
while z < ROOF - .1:
    sweep('Lame brise soleil', S, fin, m['alu'], 'Lames_brise_soleil', z=z)
    z += .235
band('Bandeau bas de peau', S, FIN_IN - .05, FIN_OUT + .05, F1 - .06, F1 + .06, m['alu'], 'Lames_brise_soleil')
for p, ang in samples(offset(S, FIN_IN - .04), 2.9, .3):
    b.box('Support vertical des lames', (p.x, p.y, (F1 + ROOF) / 2), (.07, .06, ROOF - F1), m['steel'], 'Supports_brise_soleil', angle=ang)
# End plates where the skin stops (left of the cut corner, rear right corner).
for a_, c_ in ((S[1], S[0]), (S[-2], S[-1])):
    d = (Vector(a_) - Vector(c_)).normalized()
    nrm = Vector((d.y, -d.x)) if a_ == S[1] else Vector((-d.y, d.x))
    p0 = Vector(c_)
    q = [p0 - nrm * .05, p0 + nrm * (FIN_OUT + .06)]
    poly = [tuple(q[0]), tuple(q[1]), tuple(q[1] + d * .12), tuple(q[0] + d * .12)]
    prism('Joue de fin de peau', poly, GF_TOP if a_ != S[1] else 0, ROOF + .28, m['alu'], 'Structure')

# ---------------------------------------------------------------- left side and rear (kept from Codex, adapted)
left_holes = [(10, 12, 1, 3)] + [(5 + i * 3.4, 7 + i * 3.4, 5.7 + j * 3.3, 7.6 + j * 3.3) for j in range(3) for i in range(4)]
b.wall('Y', .13, CH_Y, 18.74, .18, ROOF + .02, left_holes, m['white'])
for a_, c_, z0, z1 in left_holes:
    b.window('Fenetre gauche', 'Y', 0, a_, c_, z0, z1, m['rail'], m['glass'], outward=-1)
holes = []
for f in range(4):
    zz = .18 + f * 3.65
    for i in range(6):
        x = 1.0 + i * 3.6
        holes.append((x, x + 1.65, zz + .9, zz + 2.30))
        b.window('Fenetre arriere', 'X', 19, x, x + 1.65, zz + .9, zz + 2.30, m['steel'], m['glass'], outward=1)
b.wall('X', 18.87, .26, 23.74, .18, ROOF + .02, holes, m['white'])
b.box('Poteau angle arriere', (23.87, 18.87, ROOF / 2), (.3, .3, ROOF), m['white'], 'Murs')

# ---------------------------------------------------------------- roof
prism('Dalle de terrasse', offset(G, .15, True), ROOF, ROOF + .24, m['trim'], 'Toiture')
prism('Etancheite terrasse', offset(G, -.35, True), ROOF + .24, ROOF + .265, m['roof'], 'Toiture')
band('Acrotere', G, -.10, .15, ROOF + .02, ROOF + .29, m['trim'], 'Structure', closed=True)
band('Couronnement de la peau', S, -.05, FIN_OUT + .08, ROOF + .02, ROOF + .30, m['trim'], 'Structure')
RAIL = offset(G, -.05, True)
for a_, c_ in zip(RAIL, RAIL[1:] + RAIL[:1]):
    a_, c_ = Vector(a_), Vector(c_)
    n = max(1, math.ceil((c_ - a_).length / 1.6))
    for i in range(n):
        p, q = a_.lerp(c_, i / n), a_.lerp(c_, (i + 1) / n)
        b.mesh('Panneau de garde corps vitre', [(p.x, p.y, ROOF + .30), (q.x, q.y, ROOF + .30), (q.x, q.y, ROOF + 1.36), (p.x, p.y, ROOF + 1.36)],
               [(0, 1, 2, 3)], m['clear'], 'Garde_corps_vitres', .012)
        if (q - p).length > .5 or i == 0:
            b.rod('Montant garde corps', (p.x, p.y, ROOF + .28), (p.x, p.y, ROOF + 1.40), .018, m['rail'], 'Garde_corps_vitres')
sweep('Main courante', RAIL, [(-.025, -.02), (.025, -.02), (.025, .02), (-.025, .02)], m['rail'], 'Garde_corps_vitres', closed=True, z=ROOF + 1.40)

# Roof pavilion with a cut corner (reference: white box + thin overhanging canopy).
RT = ROOF + .265
PAV = [(2.0, 11.4), (2.0, 5.4), (4.6, 3.0), (10.3, 3.0), (10.3, 11.4)]
prism('Local de toiture', PAV, RT, RT + 2.5, m['white'], 'Local_toiture')
ribbon('Bandeau vitre local', [PAV[1], PAV[2], PAV[3]], .02, RT + .35, RT + 2.2, m['glass'], 'Local_toiture')
for p, ang in samples(offset([PAV[1], PAV[2], PAV[3]], .04), 1.2, .0):
    b.box('Meneau local', (p.x, p.y, RT + 1.27), (.05, .06, 1.85), m['rail'], 'Local_toiture', angle=ang)
prism('Auvent du local toiture', offset(PAV, .65, True), RT + 2.5, RT + 2.78, m['trim'], 'Local_toiture')
for x in (11.3, 16.3, 21.3):
    for y in (4.8, 12.8):
        top = RT + 2.2 - math.tan(math.radians(5)) * (y - 8.8) - .05
        b.box('Poteau pergola terrasse', (x, y, (RT + top) / 2), (.10, .10, top - RT), m['rail'], 'Pergola_toiture')
pergola = b.box('Toit pergola terrasse', (16.3, 8.8, RT + 2.2), (10.4, 8.6, .10), m['trim'], 'Pergola_toiture')
pergola.rotation_euler.x = math.radians(-5)
for y in (4.9, 6.5, 8.1, 9.7, 11.3, 12.7):
    b.box('Traverse pergola', (16.3, y, RT + 2.2 - math.tan(math.radians(5)) * (y - 8.8) - .11), (10.2, .08, .12), m['rail'], 'Pergola_toiture')

# ---------------------------------------------------------------- EUROLUX sign (right elevation)
SX = 24 + FIN_OUT + .14       # letters stand off the fins
SZ = 7.3
def text3d(name, body, loc, size, mat_, depth):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, math.pi / 2))
    ob = bpy.context.object
    ob.data.body = body; ob.data.size = size
    ob.data.align_x = 'CENTER'; ob.data.align_y = 'CENTER'
    ob.data.extrude = depth; ob.data.bevel_depth = .006; ob.data.bevel_resolution = 1
    ob.data.resolution_u = 6
    bpy.ops.object.convert(target='MESH')
    return b.add(bpy.context.object, name, mat_, 'Enseignes')


txt = text3d('Lettres EUROLUX en relief', 'EUROLUX', (SX, 13.9, SZ + .15), 1.75, m['letters'], .04)
bpy.context.view_layer.update()
ys = [(txt.matrix_world @ v.co).y for v in txt.data.vertices]
y0, y1 = min(ys), max(ys)
print('ENSEIGNE y', round(y0, 2), round(y1, 2))
b.box('Filet clair sous enseigne', (SX - .02, (y0 + y1) / 2, SZ - .80), (.05, y1 - y0, .14), m['trim'], 'Enseignes')
for zz in (SZ - .3, SZ + .3):
    b.box('Rail de fixation enseigne', (24 + FIN_OUT + .05, (y0 + y1) / 2, zz), (.06, y1 - y0 - .4, .05), m['steel'], 'Enseignes')
LY = y0 - .85
ring = [(math.cos(math.tau * i / 40), math.sin(math.tau * i / 40)) for i in range(40)]
verts, faces = [], []
for x_ in (SX - .04, SX + .02):
    for r in (.66, .54):
        verts += [(x_, LY + r * c, SZ + r * s) for c, s in ring]
o = {(xi, ri): (xi * 2 + ri) * 40 for xi in (0, 1) for ri in (0, 1)}
for i in range(40):
    j = (i + 1) % 40
    for a_, c_ in (((1, 0), (1, 1)), ((0, 0), (1, 0)), ((0, 1), (1, 1))):
        faces.append((o[a_] + i, o[a_] + j, o[c_] + j, o[c_] + i))
finish(b.mesh('Anneau du logo', verts, faces, m['trim'], 'Enseignes'))
b.rod('Disque du logo', (SX - .05, LY, SZ), (SX - .01, LY, SZ), .54, m['letters'], 'Enseignes', 40)
text3d('Monogramme logo', 'E', (SX + .02, LY, SZ), .7, m['trim'], .015)

# ---------------------------------------------------------------- planters (reference: small palms in pots)
def planter(x, y):
    b.box('Bac plante', (x, y, .3), (.75, .8, .6), m['trim'], 'Jardinieres', .035)
    b.box('Terre bac', (x, y, .61), (.65, .7, .02), m['soil'], 'Jardinieres')
    for i in range(9):
        a_ = math.tau * i / 9
        b.mesh('Feuille jardiniere', [(x, y, .62), (x + .42 * math.cos(a_ - .18), y + .42 * math.sin(a_ - .18), 1.05),
                                      (x + .55 * math.cos(a_), y + .55 * math.sin(a_), .95),
                                      (x + .42 * math.cos(a_ + .18), y + .42 * math.sin(a_ + .18), 1.05)],
               [(0, 1, 2, 3)], m['leaf'], 'Jardinieres', .01)
for y in (5.5, 12.5, 17):
    planter(25.15, y)
for x in (12.6, 21.0):
    planter(x, -1.25)

b.export([24.8, 20.4, 17.9], dict(direction=[1, -1.3, .1]),
         'EuroLUX touche Claude : pan coupe, angle arrondi, peau de lames detachee, RDC vitre en retrait, enseigne.')
