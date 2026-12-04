"""Touche Claude — Anfa Place Mall.

Part du GLB V2.3 (Codex) et ajoute/remplace (repère Blender après import : Z haut, façade longue
vitrée côté -Y, entrée sur le petit côté est x=144) :
  * porche monumental est : cadre de pierre saillant de 5,5 m, monté 1,8 m au-dessus de l'acrotère,
    sous-face sombre avec spots, couronnement ; rampe PMR déplacée le long du mur (l'ancienne
    traversait le porche) ;
  * lettres ANFA PLACE MALL en vrai relief (0,45 m d'épaisseur, ~3 m de haut) posées sur l'acrotère ;
  * verrière cintrée à ossature acier derrière l'acrotère est (visible de la rue, comme sur la
    référence) ; les équipements de toiture dans cette zone sont retirés ;
  * attique : le bloc aveugle d'angle sud-ouest monte de 1,65 m (chevrons prolongés) → ressaut ;
  * façade vitrée sud : casquettes sombres en haut de chaque baie + bandeau d'étage saillant ;
    couronnement clair continu sur l'acrotère ;
  * contraste : chevrons teintés par panneau (alternance clair/foncé comme les grands pans de la
    référence), teintes pierre échantillonnées sur la référence (plus brunes et plus sombres).

blender -b -t 4 --python tools/touche_claude/anfa_place/build.py
"""
import bpy, bmesh, math, random
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'assets/all_new_models_v23/anfa_place/anfa_place_3d_v2.glb'
OUT = ROOT / 'assets/models_touche_claude/anfa_place'
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(4207)
W, D, H = 144.0, 82.0, 13.5          # emprise du bâtiment (pipeline Codex)
PAR = 14.2                           # dessus de l'acrotère

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
objs = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}
M = bpy.data.materials

def lin(c): return tuple((v / 255 / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c)
def newmat(name, rgb, rough=.7, metal=0.):
    m = M.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*lin(rgb), 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    return m

stone = M['Pierre ocre sable']; granite = M['Granit service']; steel = M['Acier technique']
roofglass = M['Verriere bleu petrole']; pave = M['Dallage calcaire']
bronze = newmat('Bronze casquette', (52, 44, 36), .45, .5)
soffit = newmat('Sous-face porche', (58, 44, 32), .6)
coping = newmat('Couronnement pierre claire', (206, 184, 150), .7)
letter = newmat('Lettres relief alu blanc', (236, 236, 232), .3, .6)
spot = newmat('Spots porche', (250, 240, 215), .3)
spot.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, .93, .78, 1)
spot.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.0

# ------------------------------------------------------------ teintes (contraste)
# Pierre : référence ≈ (140,100,70) en moyenne, très variable par panneau.
for m in M:
    if m.name.startswith('Pierre chevrons'):
        k = int(m.name.split()[-1])
        rgb = [(122, 86, 56), (168, 126, 84), (98, 69, 46), (145, 105, 70), (190, 150, 106)][k]
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*lin(rgb), 1)
img = next(n.image for n in stone.node_tree.nodes if n.type == 'TEX_IMAGE')
px = list(img.pixels); f = (.86, .82, .85)
for i in range(0, len(px), 4):
    px[i] *= f[0] ** 2.2; px[i + 1] *= f[1] ** 2.2; px[i + 2] *= f[2] ** 2.2
img.pixels = px; img.update(); img.pack()

# ------------------------------------------------------------ outils géométrie
parts = {}
def add_part(group, verts, faces, mat):
    g = parts.setdefault(group, dict(v=[], f=[], m=[], mats=[]))
    if mat not in g['mats']: g['mats'].append(mat)
    o = len(g['v']); g['v'].extend(verts); g['f'].extend(tuple(o + i for i in q) for q in faces)
    g['m'].extend([g['mats'].index(mat)] * len(faces))
BOXF = [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
def box(group, x0, x1, y0, y1, z0, z1, mat):
    add_part(group, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                     (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], BOXF, mat)
def rod(group, a, b, r, mat, n=6):
    a, b = Vector(a), Vector(b); d = (b - a).normalized()
    u = d.orthogonal().normalized(); v = d.cross(u)
    vs = [tuple(p + r * (math.cos(t) * u + math.sin(t) * v)) for p in (a, b)
          for t in (k * math.tau / n for k in range(n))]
    fs = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    fs += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    add_part(group, vs, fs, mat)

def islands(me):
    """Union-find des sommets → liste d'îlots (indices de polygones)."""
    parent = list(range(len(me.vertices)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for p in me.polygons:
        vs = p.vertices; r0 = find(vs[0])
        for v in vs[1:]:
            r = find(v)
            if r != r0: parent[r] = r0
    out = {}
    for p in me.polygons: out.setdefault(find(p.vertices[0]), []).append(p.index)
    return list(out.values())

def delete_islands(ob, test):
    me = ob.data; mw = ob.matrix_world
    dead = set()
    for isl in islands(me):
        pts = [mw @ me.vertices[v].co for i in isl for v in me.polygons[i].vertices]
        lo = Vector([min(p[k] for p in pts) for k in range(3)]); hi = Vector([max(p[k] for p in pts) for k in range(3)])
        if test(lo, hi): dead.update(isl)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context='FACES')
    bm.to_mesh(me); bm.free()
    return len(dead)

# ------------------------------------------------------------ nettoyage
for n in ('Enseignes', 'Rampe', 'Rampe_garde_corps'):
    bpy.data.objects.remove(objs.pop(n), do_unlink=True)
# zone de la verrière est + éléments flottants hors toiture (anneaux de ventilateurs aberrants)
VX0, VX1, VY0, VY1 = 132.2, 142.2, 7.0, 77.0
def in_skylight(lo, hi): return hi.x > VX0 and lo.y < VY1 and hi.y > VY0 and lo.z > 13.3
def outside(lo, hi): return lo.z > 13.3 and (lo.x < -.5 or hi.x > W + .5 or lo.y < -.5 or hi.y > D + .5)
for n in ('HVAC', 'Grilles_HVAC', 'Ventilateurs', 'Petits_equipements', 'Lanterneaux'):
    k = delete_islands(objs[n], lambda lo, hi: in_skylight(lo, hi) or outside(lo, hi))
    print('NETTOYAGE', n, k, 'faces', flush=True)

# ------------------------------------------------------------ chevrons : teinte par panneau
SEGMENTS = [('X', 0, 30), ('X', 130, 144), ('Ye', .4, 43), ('Ye', 72, 81.6), ('Yw', .5, 15), ('Yw', 72, 81.5)]
ORDER = [2, 0, 3, 1, 4]          # du plus foncé au plus clair
colshade = {}
def column_shade(key):
    if key not in colshade:
        prev = colshade.get((key[0], key[1] - 1))
        while True:
            s = rng.choice(ORDER)
            if prev is None or abs(ORDER.index(s) - ORDER.index(prev)) >= 2: break
        colshade[key] = s
    return colshade[key]

attic_src = []                    # barres à recopier au-dessus (attique sud-ouest)
for name in ('Chevrons_X', 'Chevrons_Y'):
    ob = objs[name]; me = ob.data; mw = ob.matrix_world
    for isl in islands(me):
        pts = [mw @ me.vertices[v].co for i in isl for v in me.polygons[i].vertices]
        c = sum(pts, Vector()) / len(pts)
        zmin = min(p.z for p in pts); zmax = max(p.z for p in pts)
        if name == 'Chevrons_X':
            if c.y < -.6:                       # relief sur les ailettes : panneau unique
                shade = column_shade(('fin', round(c.x)))
            else:
                si, s0 = (0, 0) if c.x < 31 else (1, 130)
                shade = column_shade((si, int((c.x - s0) // 2.1)))
                if si == 0 and zmin > 11.0: attic_src.append((ob, isl))
        else:
            if c.x > 100: si, s0 = (2, .4) if c.y < 44 else (3, 72)
            else: si, s0 = (4, .5) if c.y < 16 else (5, 72)
            shade = column_shade((si, int((c.y - s0) // 2.1)))
            if si == 4 and zmin > 11.0: attic_src.append((ob, isl))
        if rng.random() < .18: shade = rng.choice(ORDER)
        for i in isl: me.polygons[i].material_index = shade

# ------------------------------------------------------------ attique sud-ouest (ressaut +1,65 m)
DZ = 10 * .165; ATOP = PAR + 1.0     # 15.2
existing = set()
for ob in (objs['Chevrons_X'], objs['Chevrons_Y']):
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co; existing.add((round(p.x, 2), round(p.y, 2), round(p.z, 2)))
dup = 0
for ob, isl in attic_src:
    me = ob.data; mw = ob.matrix_world
    vids = sorted({v for i in isl for v in me.polygons[i].vertices})
    pts = [mw @ me.vertices[v].co for v in vids]
    if max(p.z for p in pts) + DZ > ATOP - .08: continue
    p0 = pts[0]
    if (round(p0.x, 2), round(p0.y, 2), round(p0.z + DZ, 2)) in existing: continue
    remap = {v: k for k, v in enumerate(vids)}
    faces = [tuple(remap[v] for v in me.polygons[i].vertices) for i in isl]
    add_part('Chevrons_attique', [(p.x, p.y, p.z + DZ) for p in pts], faces,
             ob.material_slots[me.polygons[isl[0]].material_index].material)
    dup += 1
print('ATTIQUE barres', dup, flush=True)
box('Attique', 0, 30.0, 0, .7, PAR, ATOP, stone)
box('Attique', 0, .7, .7, 15.0, PAR, ATOP, stone)
box('Attique', -.35, 30.35, -.35, .95, ATOP, ATOP + .22, coping)
box('Attique', -.35, .95, .95, 15.35, ATOP, ATOP + .22, coping)

# ------------------------------------------------------------ couronnement clair continu
CZ0, CZ1 = PAR, PAR + .16
box('Couronnement', 30.35, W + .3, -.3, .75, CZ0, CZ1, coping)            # sud
box('Couronnement', -.3, W + .3, D - .75, D + .3, CZ0, CZ1, coping)       # nord
box('Couronnement', W - .75, W + .3, .75, 45.1, CZ0, CZ1, coping)         # est, avant porche
box('Couronnement', W - .75, W + .3, 70.9, D - .75, CZ0, CZ1, coping)     # est, après porche
box('Couronnement', -.3, .75, 15.35, D - .75, CZ0, CZ1, coping)           # ouest

# ------------------------------------------------------------ façade vitrée sud : casquettes
import json
ann = json.loads((ROOT / 'assets/all_new_models_v23/anfa_place/facade_annotations.json').read_text())
rngs = ann['world_ranges']
for i, (a, c) in enumerate(rngs):
    x0 = a - .225
    x1 = min(c + .45, rngs[i + 1][0] - .775) if i + 1 < len(rngs) else c + .45
    box('Casquettes', x0, x1, -1.2, .0, 11.92, 12.26, bronze)               # casquette haute
    box('Casquettes', x0, x1, -1.14, -1.08, 11.6, 11.92, bronze)            # retombée
    box('Casquettes', x0, x1, -.78, -.17, 5.52, 5.98, bronze)               # bandeau d'étage

# ------------------------------------------------------------ porche monumental est
PX0, PX1 = W - .4, W + 5.5           # 143.6 → 149.5
YL0, YL1, YR0, YR1 = 45.1, 46.7, 69.3, 70.9
PTOP = PAR + 1.8                     # 16.0
SZ = 12.4                            # sous-face
box('Porche_monumental', PX0, PX1, YL0, YL1, 0, SZ, stone)                 # jouée gauche
box('Porche_monumental', PX0, PX1, YR0, YR1, 0, SZ, stone)                 # jouée droite
box('Porche_monumental', PX0, PX1, YL0, YR1, SZ, PTOP, stone)              # linteau
box('Porche_monumental', PX0 - .2, PX1 + .25, YL0 - .25, YR1 + .25, PTOP, PTOP + .25, coping)
box('Porche_monumental', W + .15, PX1 - .1, YL1, YR0, SZ - .1, SZ, soffit)  # sous-face
# filet bronze sous le linteau et aux arêtes intérieures des jouées
box('Porche_monumental', PX1 - .05, PX1 + .06, YL1, YR0, SZ - .45, SZ, bronze)
for y0, y1 in ((YL1, YL1 + .1), (YR0 - .1, YR0)):
    box('Porche_monumental', PX1 - .5, PX1 - .4, y0, y1, 0, SZ, bronze)
# joints creux horizontaux sur la face avant (rythme des pierres)
for z in (3.1, 6.2, 9.3):
    for y0, y1 in ((YL0, YL1), (YR0, YR1)):
        box('Porche_monumental', PX1, PX1 + .03, y0, y1, z, z + .06, bronze)
for z in (13.6, 14.8):
    box('Porche_monumental', PX1, PX1 + .03, YL0, YR1, z, z + .06, bronze)
# spots encastrés
for x in (145.6, 147.8):
    for y in range(49, 69, 3):
        box('Porche_monumental', x - .22, x + .22, y - .22, y + .22, SZ - .14, SZ - .1, spot)

# ------------------------------------------------------------ rampe PMR le long de la façade
RY0, RY1, RX0, RX1 = 28.8, YL0 - .05, W + .3, W + 1.9
verts = [(RX0, RY0, .2), (RX1, RY0, .2), (RX1, RY1, .2), (RX0, RY1, .2),
         (RX0, RY0, .2), (RX1, RY0, .2), (RX1, RY1, .8), (RX0, RY1, .8)]
add_part('Rampe', verts, [(0, 3, 2, 1), (4, 5, 6, 7), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], pave)
xr = RX1 - .05
for j in range(7):
    t = j / 6; y = RY0 + (RY1 - RY0) * t; z = .2 + .6 * t
    rod('Rampe_garde_corps', (xr, y, z), (xr, y, z + 1.0), .03, steel)
for dz in (.5, 1.0):
    rod('Rampe_garde_corps', (xr, RY0, .2 + dz), (xr, RY1, .8 + dz), .025, steel)

# ------------------------------------------------------------ verrière cintrée est
CX, RX, RISE, ZB = (VX0 + VX1) / 2 + .2, 4.4, 2.5, PAR + .05
box('Verriere_est_ossature', CX - RX - .25, CX + RX + .25, VY0 + .3, VY1 - .3, H, ZB, granite)   # costière
ny = 24; nseg = 12; Y0, Y1 = VY0 + .5, VY1 - .5
gv = []; gf = []
for j in range(ny + 1):
    y = Y0 + (Y1 - Y0) * j / ny
    for k in range(nseg + 1):
        t = math.pi * k / nseg; gv.append((CX - RX * math.cos(t), y, ZB + RISE * math.sin(t)))
for j in range(ny):
    for k in range(nseg):
        i = j * (nseg + 1) + k; gf.append((i, i + 1, i + nseg + 2, i + nseg + 1))
add_part('Verriere_est', gv, gf, roofglass)
for y in (Y0, Y1):
    v = [(CX, y, ZB)] + [(CX - RX * math.cos(math.pi * k / nseg), y, ZB + RISE * math.sin(math.pi * k / nseg)) for k in range(nseg + 1)]
    add_part('Verriere_est', v, [(0, k + 1, k + 2) for k in range(nseg)], roofglass)
for j in range(ny + 1):
    for k in range(nseg):
        a = gv[j * (nseg + 1) + k]; b = gv[j * (nseg + 1) + k + 1]
        a = (a[0], a[1], a[2] + .06); b = (b[0], b[1], b[2] + .06)
        rod('Verriere_est_ossature', a, b, .07 if j % 3 == 0 else .04, steel)
for k in range(0, nseg + 1, 2):
    a = gv[k]; b = gv[ny * (nseg + 1) + k]
    rod('Verriere_est_ossature', (a[0], a[1], a[2] + .07), (b[0], b[1], b[2] + .07), .045, steel)
# fermes treillis apparentes tous les 3 pas
for j in range(0, ny + 1, 3):
    y = Y0 + (Y1 - Y0) * j / ny
    for k in range(0, nseg, 2):
        a = gv[j * (nseg + 1) + k]; b = gv[j * (nseg + 1) + k + 2]
        m = ((a[0] + b[0]) / 2, y, (a[2] + b[2]) / 2 + .55)
        rod('Verriere_est_ossature', (a[0], y, a[2] + .07), m, .035, steel)
        rod('Verriere_est_ossature', m, (b[0], y, b[2] + .07), .035, steel)

# ------------------------------------------------------------ lettres ANFA PLACE MALL en relief
font = None
for fp in ('/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf',
           '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'):
    if Path(fp).exists(): font = bpy.data.fonts.load(fp); break
bpy.ops.object.text_add(location=(0, 0, 0))
t = bpy.context.object; t.data.body = 'ANFA PLACE MALL'
if font: t.data.font = font
t.data.size = 5.4; t.data.align_x = 'CENTER'; t.data.extrude = .22
t.data.bevel_depth = .025; t.data.bevel_resolution = 0; t.data.resolution_u = 4
t.rotation_euler = (math.pi / 2, 0, math.pi / 2)
bpy.context.view_layer.update()
bpy.ops.object.convert(target='MESH'); t = bpy.context.object
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
co = [v.co for v in t.data.vertices]
lo = Vector([min(c[k] for c in co) for k in range(3)]); hi = Vector([max(c[k] for c in co) for k in range(3)])
L = hi.y - lo.y; s = min(1.0, 31.0 / L)          # tient entre y≈9 et y≈40
for v in t.data.vertices:
    v.co.y = (v.co.y - (lo.y + hi.y) / 2) * s + 24.5
    v.co.z = (v.co.z - lo.z) * s + PAR + .32
    v.co.x = (v.co.x - (lo.x + hi.x) / 2) + (W - .45)
t.name = 'Enseignes'; t.data.materials.clear(); t.data.materials.append(letter)
print('LETTRES longueur', round(L * s, 1), 'hauteur', round((hi.z - lo.z) * s, 2), flush=True)
# rail de pose + platines
ymin = 24.5 - L * s / 2 - .3; ymax = 24.5 + L * s / 2 + .3
box('Enseignes_support', W - .75, W - .15, ymin, ymax, PAR + .16, PAR + .32, steel)
for y in range(int(ymin) + 1, int(ymax), 3):
    rod('Enseignes_support', (W - 1.2, y, PAR + .3), (W - 2.6, y, H + .05), .04, steel)

# ------------------------------------------------------------ création des objets
for g, d in parts.items():
    me = bpy.data.meshes.new(g); me.from_pydata(d['v'], [], d['f']); me.update()
    for m in d['mats']: me.materials.append(m)
    for p, mi in zip(me.polygons, d['m']): p.material_index = mi
    ob = bpy.data.objects.new(g, me); bpy.context.collection.objects.link(ob)
    me.validate(); me.update()

meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
print('TRIANGLES', tris, 'BOUNDS', [round(min(p[k] for p in pts), 2) for k in range(3)],
      [round(max(p[k] for p in pts), 2) for k in range(3)], flush=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(OUT / 'anfa_place_claude.glb'), export_format='GLB',
                          use_selection=True, export_apply=True, export_yup=True)
print('EXPORTED', flush=True)
