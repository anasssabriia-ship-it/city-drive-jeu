"""Touche Claude — Aksal Mall.

Part du GLB V2.3 (Codex) et remplace : tambour elliptique (rouge/blanc plus haut, anneau complet
au-dessus du toit, corniches saillantes), verrières bombées, étoiles marocaines, tour totem
(plus haute et plus fine, cabine dorée, couronne). Ajoute des équipements de toiture et éclaircit
les teintes pierre/toiture. Coordonnées = repère Blender après import (Z haut, façade avant -Y).

blender -b -t 4 --python tools/touche_claude/aksal_mall/build.py
"""
import bpy, bmesh, math, random
from pathlib import Path
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'assets/all_new_models_v23/aksal_mall/aksal_mall_3d_v2.glb'
OUT = ROOT / 'assets/models_touche_claude/aksal_mall'
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(29)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
objs = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}

# ---------------------------------------------------------------- suppression
REPLACE = ['Facade_rouge', 'Facade_courbe', 'Corniches_courbes', 'Etoiles_marocaines',
           'Verrieres_bombees', 'Ossature_verrieres', 'Tour_structure', 'Vitrages_tour',
           'Joints_tour', 'Tour_sommet', 'Enseignes']
for n in REPLACE:
    bpy.data.objects.remove(objs.pop(n), do_unlink=True)

CX, CY, RX, RY = 50, 14, 30, 17       # ellipse du tambour (inchangée)
# Joints verticaux de l'ancien tambour (z 6..23) : retirés, refaits sur la nouvelle hauteur.
jo = objs['Joints_facade']
bm = bmesh.new(); bm.from_mesh(jo.data)
mw = jo.matrix_world
dead = []
for v in bm.verts:
    w = mw @ v.co
    e = ((w.x - CX) / RX) ** 2 + ((w.y - CY) / RY) ** 2
    if abs(e - 1) < .03 and w.y < 14.5 and w.z > 5.5:
        dead.append(v)
bmesh.ops.delete(bm, geom=dead, context='VERTS')
bm.to_mesh(jo.data); bm.free()

# ---------------------------------------------------------------- matériaux
M = bpy.data.materials
def lin(c): return tuple((v / 255 / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c)
def newmat(name, rgb, rough=.7, metal=0.):
    m = M.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*lin(rgb), 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    return m
NEW = dict(
    white=newmat('Bandeau blanc tambour', (232, 232, 228), .55),
    gold=newmat('Vitrage dore cabine', (214, 168, 60), .3, .7),
    signdark=newmat('Panneau enseigne sombre', (38, 42, 46), .5, .3),
    grey=newmat('Equipement toiture gris', (168, 172, 174), .8),
    greyd=newmat('Equipement toiture fonce', (120, 126, 130), .7, .2),
)
def MAT(n):
    return NEW[n] if n in NEW else M[n]

def retint(mname, sat, gain, target=None):
    """Désature/éclaircit la texture d'un matériau importé (nouvelle image empaquetée)."""
    mat = M[mname]
    tex = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
    img = tex.image; w, h = img.size
    px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4)
    lum = (px[:, :3] @ np.array([.2126, .7152, .0722], np.float32))[:, None]
    rgb = lum + (px[:, :3] - lum) * sat
    if target is not None:
        rgb = rgb * (np.array(target, np.float32) / max(lum.mean(), 1e-3))
    rgb = np.clip(rgb * gain, 0, 1)
    px[:, :3] = rgb
    new = bpy.data.images.new(img.name + '_claude', w, h)
    new.pixels.foreach_set(px.ravel()); new.pack()
    tex.image = new
retint('Pierre creme', .25, 1.07)                       # crème -> blanc cassé (réf.)
retint('Toiture gravier', .15, 1.0, target=(.52, .53, .54))  # toit gris clair
for n, c in (('Equipement toiture', (176, 179, 180)), ('Couvertines claires', (205, 206, 204))):
    M[n].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin(c), 1)

# ---------------------------------------------------------------- builder
G = {}
def add(group, verts, faces, mat):
    d = G.setdefault(group, dict(v=[], f=[], m=[]))
    o = len(d['v']); d['v'] += [tuple(p) for p in verts]
    d['f'] += [tuple(i + o for i in f) for f in faces]; d['m'] += [mat] * len(faces)

def loft(group, rings, mat, closed=True, cap=False):
    """rings: liste de boucles (même nb de points). Normale = tangente boucle x direction profil."""
    n = len(rings[0]); verts = [p for r in rings for p in r]; faces = []
    for i in range(len(rings) - 1):
        for j in range(n if closed else n - 1):
            a = i * n + j; b = i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    if cap:
        faces.append(tuple(reversed(range(n)))); last = (len(rings) - 1) * n
        faces.append(tuple(range(last, last + n)))
    add(group, verts, faces, mat)

def box(group, c, d, mat, rz=0.):
    cx, cy, cz = c; hx, hy, hz = d[0] / 2, d[1] / 2, d[2] / 2
    cs, sn = math.cos(rz), math.sin(rz)
    def P(x, y, z): return (cx + x * cs - y * sn, cy + x * sn + y * cs, cz + z)
    v = [P(-hx, -hy, -hz), P(hx, -hy, -hz), P(hx, hy, -hz), P(-hx, hy, -hz),
         P(-hx, -hy, hz), P(hx, -hy, hz), P(hx, hy, hz), P(-hx, hy, hz)]
    f = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    add(group, v, f, mat)

def rod(group, a, b, r, mat, sides=6):
    a, b = Vector(a), Vector(b); d = (b - a).normalized()
    u = d.orthogonal().normalized(); v = d.cross(u)
    ring = lambda c: [c + (u * math.cos(k * math.tau / sides) + v * math.sin(k * math.tau / sides)) * r for k in range(sides)]
    loft(group, [ring(a), ring(b)], mat)

def ell(t, o=0., z=0., cx=CX, cy=CY, rx=RX, ry=RY):
    return Vector((cx + (rx + o) * math.cos(t), cy + (ry + o) * math.sin(t), z))

def ring_wall(group, t0, t1, n, z0, z1, oo, oi, mat, **k):
    """Mur annulaire elliptique épais (profil fermé). Arc ouvert sauf si t1-t0 = tau."""
    full = abs((t1 - t0) - math.tau) < 1e-6
    ts = [t0 + (t1 - t0) * i / n for i in range(n if full else n + 1)]
    prof = [(oo, z0), (oo, z1), (oi, z1), (oi, z0)]
    # profil = anneaux successifs ; chemin = t croissant (CCW) -> normales extérieures
    rings = [[ell(t, o, z, **k) for t in ts] for o, z in prof + [prof[0]]]
    loft(group, rings, mat, closed=full)

def panel(group, c, n, w, h, mat, up=Vector((0, 0, 1))):
    n = Vector(n).normalized(); r = up.cross(n).normalized(); u = n.cross(r)
    c = Vector(c)
    add(group, [c - r * w / 2 - u * h / 2, c + r * w / 2 - u * h / 2, c + r * w / 2 + u * h / 2, c - r * w / 2 + u * h / 2], [(0, 1, 2, 3)], mat)

def text(group, body, loc, size, mat, rx=math.pi / 2, rz=0., extrude=.06):
    bpy.ops.object.text_add(location=loc, rotation=(rx, 0, rz))
    ob = bpy.context.object; ob.data.body = body; ob.data.size = size
    ob.data.align_x = 'CENTER'; ob.data.align_y = 'CENTER'; ob.data.extrude = extrude
    bpy.ops.object.convert(target='MESH')
    me = ob.data; mw = ob.matrix_world
    add(group, [mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons], mat)
    bpy.data.objects.remove(ob, do_unlink=True)

# ================================================================ 1. tambour
PI = math.pi; TAU = math.tau; N = 64
Z_RED0, Z_RED1, Z_TOP = 6.3, 18.0, 29.0
# avant (demi-ellipse) : bandeau rouge et blanc, mur épais 0.45 m
ring_wall('Facade_rouge', PI, TAU, N, Z_RED0, Z_RED1, .05, -.40, 'Bandeau rouge marocain')
ring_wall('Facade_courbe', PI, TAU, N, Z_RED1 + .5, 23.0, 0., -.45, 'Bandeau blanc tambour')
# au-dessus du toit (z 23) l'anneau est complet : le tambour émerge du volume commercial
ring_wall('Facade_courbe', 0, TAU, 96, 23.0, Z_TOP, 0., -.45, 'Bandeau blanc tambour')
# corniches/bandeaux saillants (avant)
ring_wall('Corniches_courbes', PI, TAU, N, 5.8, Z_RED0, .55, -.40, 'Couvertines claires')
ring_wall('Corniches_courbes', PI, TAU, N, Z_RED1, Z_RED1 + .5, .50, -.40, 'Couvertines claires')
for z in (21.3, 25.6):   # rainures sombres du bandeau blanc
    ring_wall('Corniches_courbes', PI if z < 23 else 0, TAU, N if z < 23 else 96, z, z + .14, .04, -.1, 'Joints fonces')
# corniche haute en double anneau (réf. : deux anneaux clairs au sommet)
ring_wall('Corniches_courbes', 0, TAU, 96, Z_TOP, Z_TOP + .9, .75, -1.7, 'Couvertines claires')
ring_wall('Facade_courbe', 0, TAU, 96, Z_TOP + .9, Z_TOP + 2.0, -1.0, -1.7, 'Bandeau blanc tambour')
ring_wall('Corniches_courbes', 0, TAU, 96, Z_TOP + 2.0, Z_TOP + 2.45, -.75, -1.7, 'Couvertines claires')
DOME_Z = Z_TOP + 2.45
# joints verticaux du bandeau blanc (panneaux)
for i in range(0, 96, 2):
    t = TAU * i / 96
    z0 = Z_RED1 + .5 if math.sin(t) < -0.02 else 23.0
    rod('Joints_facade', ell(t, .03, z0), ell(t, .03, Z_TOP), .035, 'Joints fonces', 4)
# étoiles marocaines vertes, plus grandes et épaisses
for tc in (PI * 1.25, PI * 1.75):
    pts = []
    for k in range(5):
        u = k * TAU / 5 + PI / 2; R = 3.3
        pts.append((tc + R * math.cos(u) / RX, 12.15 + R * math.sin(u)))
    for k in range(5):
        (ta, za), (tb, zb) = pts[k], pts[(k + 2) % 5]
        rod('Etoiles_marocaines', ell(ta, .18, za), ell(tb, .18, zb), .2, 'Etoiles vertes', 6)

# ================================================================ 2. verrières bombées
def dome(cx, cy, rx, ry, z, rise, rings, segs):
    def pt(t, a, lift=0.):
        return Vector((cx + rx * math.cos(t) * math.cos(a), cy + ry * math.cos(t) * math.sin(a), z + rise * math.sin(t) + lift))
    T = [(PI / 2 - .004) * j / rings for j in range(rings + 1)]
    loft('Verrieres_bombees', [[pt(t, TAU * i / segs) for i in range(segs)] for t in T], 'Verre bleu verriere')
    add('Verrieres_bombees', [(cx, cy, z + rise)] + [tuple(pt(T[-1], TAU * i / segs)) for i in range(segs)],
        [(0, i + 1, (i + 1) % segs + 1) for i in range(segs)], 'Verre bleu verriere')
    for j in range(1, rings, 2):
        for i in range(segs):
            rod('Ossature_verrieres', pt(T[j], TAU * i / segs, .07), pt(T[j], TAU * (i + 1) / segs, .07), .07, 'Aluminium clair', 4)
    for i in range(0, segs, 3):
        a = TAU * i / segs
        for j in range(rings):
            rod('Ossature_verrieres', pt(T[j], a, .08), pt(T[j + 1], a, .08), .08, 'Aluminium clair', 4)
    # anneau lanterneau sommital
    ring_wall('Ossature_verrieres', 0, TAU, 32, z + rise * .985, z + rise + .35, 0., -2.4, 'Couvertines claires',
              cx=cx, cy=cy, rx=rx * math.cos(1.33), ry=ry * math.cos(1.33))
dome(CX, CY, RX - 1.7, RY - 1.7, DOME_Z, 9.0, 14, 96)
# verrière arrière : posée sur un tambour bas blanc
RCX, RCY, RRX, RRY = 78, 132, 27, 24
ring_wall('Facade_courbe', 0, TAU, 72, 23.0, 25.2, 0., -.5, 'Bandeau blanc tambour', cx=RCX, cy=RCY, rx=RRX, ry=RRY)
ring_wall('Corniches_courbes', 0, TAU, 72, 25.2, 25.7, .5, -.6, 'Couvertines claires', cx=RCX, cy=RCY, rx=RRX, ry=RRY)
dome(RCX, RCY, RRX - .6, RRY - .6, 25.7, 8.0, 12, 72)

# ================================================================ 3. tour totem
TX, TY = -7, -25
LV = [(0, 15.0), (34, 6.2), (43, 12.6)]
def sq(w, z, o=0.): return [Vector((TX + dx * (w / 2 + o), TY + dy * (w / 2 + o), z)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
loft('Tour_structure', [sq(w, z) for z, w in LV], 'Tour panneaux anthracite', cap=True)
# arêtes métalliques claires le long du fût (lecture de la silhouette)
for k in range(4):
    for (z0, w0), (z1, w1) in zip(LV, LV[1:]):
        rod('Joints_tour', sq(w0, z0, .03)[k], sq(w1, z1, .03)[k], .14, 'Aluminium clair', 5)
for z in range(3, 43, 3):  # joints horizontaux qui suivent le fruit
    w = 15 + (6.2 - 15) * z / 34 if z <= 34 else 6.2 + (12.6 - 6.2) * (z - 34) / 9
    loft('Joints_tour', [sq(w, z - .06, .02), sq(w, z + .06, .02)], 'Joints fonces')
# cabine dorée
box('Tour_sommet', (TX, TY, 43.5), (13.6, 13.6, 1.0), 'Acier anthracite')
# cabine évasée (réf. : la lanterne s'élargit vers le haut)
loft('Tour_structure', [sq(12.6, 44.0), sq(14.2, 53.0)], 'Tour panneaux anthracite', cap=True)
for n in ((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0)):
    nv = Vector(n); r = Vector((0, 0, 1)).cross(nv)
    uf = (Vector((0, 0, 9.0)) + nv * .8).normalized()          # montée le long de la face évasée
    c0 = Vector((TX, TY, 48.5)) + nv * (6.3 + .8 * 4.5 / 9 + .07)
    for s in (-1, 1):
        c = c0 + r * s * 3.15
        w, h = 5.4, 7.6
        add('Vitrages_tour', [c - r * w / 2 - uf * h / 2, c + r * w / 2 - uf * h / 2, c + r * w / 2 + uf * h / 2, c - r * w / 2 + uf * h / 2], [(0, 1, 2, 3)], 'Vitrage dore cabine')
        for e in (-1, 1):  # montants
            rod('Vitrages_tour', c + r * e * 2.75 - uf * 3.85 + nv * .05, c + r * e * 2.75 + uf * 3.85 + nv * .05, .17, 'Acier anthracite', 4)
        rod('Vitrages_tour', c + nv * .08 - uf * .8 - r * 2.7, c + nv * .08 - uf * .8 + r * 2.7, .07, 'Acier anthracite', 4)
box('Tour_sommet', (TX, TY, 53.45), (16.0, 16.0, .9), 'Acier anthracite')
# couronne : bandeau enseigne + garde-corps doré + arche
box('Tour_sommet', (TX, TY, 55.6), (12.0, 12.0, 3.4), 'Panneau enseigne sombre')
for z in (53.95, 57.45):
    loft('Tour_sommet', [sq(12.4, z), sq(12.4, z + .25)], 'Metal dore tour')
c4 = sq(15.4, 54.0)
for k in range(4):
    a, b = c4[k], c4[(k + 1) % 4]
    rod('Tour_sommet', a + Vector((0, 0, 1.1)), b + Vector((0, 0, 1.1)), .08, 'Metal dore tour', 5)
    for f in range(9):
        p = a.lerp(b, f / 8); rod('Tour_sommet', p, p + Vector((0, 0, 1.15)), .06, 'Metal dore tour', 4)
for i in range(28):
    a, b = PI * i / 28, PI * (i + 1) / 28
    for dy in (-6.0,):
        rod('Tour_sommet', (TX + 5.6 * math.cos(a), TY + dy, 57.7 + 3.4 * math.sin(a)), (TX + 5.6 * math.cos(b), TY + dy, 57.7 + 3.4 * math.sin(b)), .16, 'Metal dore tour', 6)
rod('Tour_sommet', (TX, TY - 6.0, 61.1), (TX, TY - 6.0, 62.6), .12, 'Metal dore tour', 6)
text('Enseignes', 'Morocco Mall', (TX, TY - 6.05, 55.6), 1.7, 'Lettrage clair')
# textes du fût, posés sur la face avant inclinée
th = math.atan((15 - 6.2) / 2 / 34)
def face_y(z, off=.07): return TY - (15 + (6.2 - 15) * z / 34) / 2 - off
text('Enseignes', 'AKSAL', (TX, face_y(19.5), 19.5), 2.1, 'Lettrage clair', rx=PI / 2 - th)
text('Enseignes', 'NESK', (TX, face_y(14.6), 14.6), 1.6, 'Lettrage clair', rx=PI / 2 - th)
for z0, z1, w in ((13.2, 16.0, 5.2),):  # cadre de NESK
    for (xa, za), (xb, zb) in (((-w / 2, z0), (w / 2, z0)), ((w / 2, z0), (w / 2, z1)), ((w / 2, z1), (-w / 2, z1)), ((-w / 2, z1), (-w / 2, z0))):
        rod('Enseignes', (TX + xa, face_y(za, .05), za), (TX + xb, face_y(zb, .05), zb), .07, 'Lettrage clair', 4)
for i in range(18):  # goutte (emblème)
    def drop(u): z = 23.6 + 1.9 * math.cos(u); return (TX + 1.15 * math.sin(u) * (1 - .45 * math.cos(u)), face_y(z, .08), z)
    rod('Enseignes', drop(i * TAU / 18), drop((i + 1) * TAU / 18), .09, 'Lettrage clair', 5)

# ================================================================ 4. toiture plus dense
occupied = []
for x in range(9, 145, 17):
    for y in range(50, 178, 17):
        occupied.append((x - 3.5, x + 5.5, y - 3, y + 3))
for y in (64, 101, 164): occupied.append((26, 124, y - 3.5, y + 3.5))
def free(x0, x1, y0, y1, pad=1.0):
    if x0 < 2.5 or x1 > 147.5 or y0 < 14 or y1 > 182: return False
    for cx, cy, rx, ry in ((CX, CY, RX + 3, RY + 3), (RCX, RCY, RRX + 2, RRY + 2)):
        for px in (x0, x1, (x0 + x1) / 2):
            for py in (y0, y1, (y0 + y1) / 2):
                if ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2 < 1: return False
    for ccy, rx, ry in ((82, 54, 23), (144, 55, 29)):   # coursives courbes existantes
        for px in (x0, x1):
            for py in (y0, y1):
                e = math.hypot((px - 76) / rx, (py - ccy) / ry)
                if abs(e - 1) < .08: return False
    for a in occupied:
        if x0 < a[1] + pad and x1 > a[0] - pad and y0 < a[3] + pad and y1 > a[2] - pad: return False
    return True
placed = 0
for _ in range(9000):  # volumes techniques (édicules)
    if placed >= 16: break
    w, d, h = rng.uniform(8, 16), rng.uniform(6, 11), rng.uniform(2.5, 4.5)
    x, y = rng.uniform(4, 146), rng.uniform(16, 180)
    if not free(x - w / 2, x + w / 2, y - d / 2, y + d / 2, 2): continue
    occupied.append((x - w / 2, x + w / 2, y - d / 2, y + d / 2)); placed += 1
    box('Volumes_toiture', (x, y, 23 + h / 2), (w, d, h), 'Pierre creme')
    box('Volumes_toiture', (x, y, 23 + h + .15), (w + .4, d + .4, .3), 'Couvertines claires')
    box('Volumes_toiture', (x - w / 2 - .02, y, 23 + 1.3), (.06, 1.8, 2.4), 'Acier anthracite')  # porte
placed = 0
for _ in range(30000):  # petites centrales / condenseurs
    if placed >= 260: break
    w, d, h = rng.uniform(1.6, 3.6), rng.uniform(1.4, 2.6), rng.uniform(.9, 1.9)
    x, y = rng.uniform(4, 146), rng.uniform(16, 180)
    if not free(x - w / 2, x + w / 2, y - d / 2, y + d / 2, .8): continue
    occupied.append((x - w / 2, x + w / 2, y - d / 2, y + d / 2)); placed += 1
    m = 'Equipement toiture gris' if rng.random() < .6 else 'Equipement toiture fonce'
    box('Centrales_air', (x, y, 23 + h / 2), (w, d, h), m)
    if rng.random() < .5:
        box('Ventilateurs', (x, y, 23 + h + .06), (min(w, d) * .7, min(w, d) * .7, .12), 'Grilles ventilation')
print('ROOF placed', placed)

# ---------------------------------------------------------------- création des objets
SCALE = {'Pierre creme': 6., 'Tour panneaux anthracite': 6., 'Toiture gravier': 20.}
for g, d in G.items():
    name = g + '_claude' if g in objs else g
    me = bpy.data.meshes.new(name); me.from_pydata(d['v'], [], d['f']); me.update()
    mats = list(dict.fromkeys(d['m']))
    for m in mats: me.materials.append(MAT(m))
    idx = {m: i for i, m in enumerate(mats)}
    me.polygons.foreach_set('material_index', [idx[m] for m in d['m']])
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i])); s = SCALE.get(d['m'][p.index], 8.)
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            a, b = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            uv.data[li].uv = (a / s, b / s)
    if g in ('Verrieres_bombees',):
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.validate(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)

# ---------------------------------------------------------------- export
bpy.ops.object.select_all(action='SELECT')
glb = OUT / 'aksal_mall_claude.glb'
bpy.ops.export_scene.gltf(filepath=str(glb), export_format='GLB', use_selection=False,
                          export_image_format='JPEG', export_jpeg_quality=90, export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'aksal_mall_claude.blend'), compress=True)
print('EXPORTED', glb, glb.stat().st_size)
