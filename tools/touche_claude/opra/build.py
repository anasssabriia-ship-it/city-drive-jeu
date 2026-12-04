"""Touche Claude — opra (modèle Hi3D).
Part du GLB V23 (Codex) et ajoute de la géométrie nette par-dessus le scan :
acrotères à arêtes vives sur les 3 volumes, cornières d'angle, parement de pierre en relief
(mur à chevron/diagonale du volume gauche + soubassement du volume droit, ouvertures avec tableaux),
bardage noir plan avec joints, lettres dorées plus épaisses, cadre/bandeau doré de l'entrée,
appliques lumineuses.
blender -b -t 4 --python build.py -- <src.glb> <tex_dir> <out.glb>
"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
SRC, TEX, OUT = args[0], args[1], args[2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene
objs = {o.name: o for o in sc.objects}
scan = [o for o in sc.objects if o.name.startswith('3DGenerator')][0]

# ---------- relevés sur le scan seul (raycast) ----------
for o in sc.objects:
    if o is not scan and o.type == 'MESH': o.hide_viewport = True
dg = bpy.context.evaluated_depsgraph_get()
def front_x(Y, z):
    r = sc.ray_cast(dg, Vector((20, Y, z)), Vector((-1, 0, 0)))
    return r[1].x if r[0] else None
# bords de l'entrée en retrait (x < 3 à z = 3)
rec = [k / 20 for k in range(-40, 240) if (front_x(k / 20, 3.0) or 9) < 3]
ENT0, ENT1 = min(rec), max(rec)
# fenêtres du volume droit (x < 4.8 dans le soubassement)
cols = [k / 20 for k in range(222, 470) if (front_x(k / 20, 3.5) or 9) < 4.8]
runs = []
for y in cols:
    if runs and y - runs[-1][1] < .11: runs[-1][1] = y
    else: runs.append([y, y])
RWIN = []
for a, b in runs:
    if b - a < .3: continue
    yc = (a + b) / 2
    zs = [k / 20 for k in range(4, 100) if (front_x(yc, k / 20) or 9) < 4.8]
    RWIN.append((a - .02, b + .02, min(zs) - .02, max(zs) + .02))
print('ENTREE', ENT0, ENT1, 'FENETRES DROITE', RWIN)
for o in sc.objects: o.hide_viewport = False

M = bpy.data.materials
def srgb(c): return tuple(((x / 255 + .055) / 1.055) ** 2.4 for x in c)
def newmat(name, rgb, rough=.6, metal=0., emit=None):
    m = M.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*srgb(rgb), 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*srgb(emit[0]), 1)
        b.inputs['Emission Strength'].default_value = emit[1]
    return m
PANEL = newmat('Claude bardage noir', (30, 31, 33), .42, .15)
CAP = newmat('Claude acrotere noir', (22, 22, 24), .35, .3)
JOINT = newmat('Claude joints bardage', (58, 58, 60), .5, .3)
GOLD = newmat('Claude laiton doré', (214, 168, 92), .26, 1.0)
LAMP = newmat('Claude applique lumineuse', (255, 214, 150), .4, 0., ((255, 196, 120), 6.0))
LAMPBOX = newmat('Claude boitier applique', (26, 26, 28), .4, .6)
STONE = M.new('Claude pierre de parement'); STONE.use_nodes = True
nt = STONE.node_tree; b = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexImage'); tc.image = bpy.data.images.load(f'{TEX}/opra_pierre_color.jpg')
nt.links.new(tc.outputs['Color'], b.inputs['Base Color'])
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(f'{TEX}/opra_pierre_normal.png')
tn.image.colorspace_settings.name = 'Non-Color'
nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
b.inputs['Roughness'].default_value = .82

# lettres dorées : métal doré franc et relief ×3 (vers l'avant, depuis leur dos)
for n in ('V23 lettres en relief enseigne_opra', 'V23 lettres en relief enseigne_arabe'):
    o = objs[n]; me = o.data
    xs = [(o.matrix_world @ v.co).x for v in me.vertices]; xb = min(xs)
    inv = o.matrix_world.inverted()
    for v in me.vertices:
        w = o.matrix_world @ v.co; w.x = xb + (w.x - xb) * 3.2; v.co = inv @ w
    me.materials[0] = GOLD

def box(bm, c, s):
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.LocRotScale(Vector(c), None, Vector(s)))
def boxr(bm, x0, x1, y0, y1, z0, z1):
    if x1 - x0 > 1e-4 and y1 - y0 > 1e-4 and z1 - z0 > 1e-4:
        box(bm, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))
def prism_yz(bm, pts, x0, x1):
    """Prisme de section pts [(Y, z)] (CCW vu de +X) entre x0 (arrière) et x1 (avant)."""
    bk = [bm.verts.new((x0, y, z)) for y, z in pts]; fr = [bm.verts.new((x1, y, z)) for y, z in pts]
    bm.faces.new(fr); bm.faces.new(bk[::-1]); n = len(pts)
    for i in range(n):
        bm.faces.new((bk[i], bk[(i + 1) % n], fr[(i + 1) % n], fr[i]))
def make_obj(name, bm, mats, uv_scale=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if uv_scale:
        uv = bm.loops.layers.uv.new()
        for f in bm.faces:
            nx, ny, nz = (abs(c) for c in f.normal)
            for l in f.loops:
                p = l.vert.co
                if nx >= ny and nx >= nz: u, v = p.y, p.z
                elif ny >= nz: u, v = p.x, p.z
                else: u, v = p.y, p.x
                l[uv].uv = (u / uv_scale, v / uv_scale)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o

# ---------- volumes (relevés) ----------
XB = -7.45                                   # nu arrière
BLK = [  # (Y0, Y1, x_front, z_toit, z_haut_acrotere)
    (-23.12, -0.58, 6.10, 13.0, 13.62),     # gauche « Opra »
    (-0.58, 11.75, 5.81, 11.87, 12.22),     # centre (entrée)
    (11.75, 23.98, 5.14, 10.82, 11.12),     # droite
]

# ---------- acrotères : couvertine débordante + relevé intérieur, arêtes vives ----------
bm_c = bmesh.new(); bm_j = bmesh.new()
for i, (y0, y1, xf, zr, zt) in enumerate(BLK):
    o = .14; t = .32                          # débord, épaisseur du relevé
    zc = zt - .16                             # dessous de couvertine
    # relevé (sous la couvertine) : avant, arrière, côtés libres
    boxr(bm_c, xf - t, xf + .02, y0, y1, zr - .4, zc)
    boxr(bm_c, XB - .02, XB + t, y0, y1, zr - .4, zc)
    sides = [y0, y1]
    if i == 1: sides = []                      # côtés du centre adossés aux volumes voisins
    if i == 2: sides = [y1]
    if i == 0: sides = [y0, y1]
    for ys in sides:
        a, b2 = (ys - .02, ys + t) if ys == y0 else (ys - t, ys + .02)
        boxr(bm_c, XB, xf, a, b2, zr - .4, zc)
    # couvertine
    ya = y0 - (o if y0 in sides else 0); yb = y1 + (o if y1 in sides else 0)
    boxr(bm_c, xf - t - .05, xf + o, ya, yb, zc, zt)            # avant
    boxr(bm_c, XB - o, XB + t + .05, ya, yb, zc, zt)            # arrière
    for ys in sides:
        a, b2 = (ys - o, ys + t + .05) if ys == y0 else (ys - t - .05, ys + o)
        boxr(bm_c, XB - o, xf + o, a, b2, zc, zt)
    # filet clair sous la couvertine (lecture de l'arête)
    boxr(bm_j, xf + .02, xf + .05, y0, y1, zc - .05, zc - .02)
    # cornières verticales aux angles avant
    for ys in (y0, y1):
        if (i, ys) in ((0, -0.58), (1, -0.58), (1, 11.75), (2, 11.75)): continue
        boxr(bm_c, xf - .05, xf + .1, ys - .08, ys + .08, 0, zc)
# séparation centre/gauche : cornière dans le rentrant
boxr(bm_c, 5.70, 5.95, -0.66, -0.50, 0, 11.9)
boxr(bm_c, 5.00, 5.25, 11.66, 11.82, 0, 10.9)
# bandeau d'acrotère du volume droit (masque le bombé du scan en haut de façade)
boxr(bm_c, 4.9, 5.36, 11.82, 23.98, 9.75, 10.97)
make_obj('Claude acroteres et cornieres', bm_c, [CAP])

# ---------- bardage noir plan au-dessus de la diagonale (volume gauche) ----------
YS0, YS1, ZS = -21.7, -12.4, 7.45        # diagonale : (YS0, 0) -> (YS1, ZS)
bm = bmesh.new()
prism_yz(bm, [(-23.1, 0.0), (YS0, 0.0), (YS1, ZS), (-23.1, ZS)], 5.9, 6.09)
# pignon gauche : bardage plan
boxr(bm, XB, 6.09, -23.20, -23.08, 0.0, 13.0)
# pignon droit : bardage plan
boxr(bm, XB, 5.14, 23.98, 24.10, 0.0, 10.82)
make_obj('Claude bardage plan', bm, [PANEL])

# joints de bardage (fins couvre-joints saillants)
def jline(bm, x, ya, yb, za, zb, w=.035):
    if abs(ya - yb) < 1e-6: boxr(bm, x, x + .025, ya - w / 2, ya + w / 2, za, zb)
    else: boxr(bm, x, x + .025, ya, yb, za - w / 2, za + w / 2)
for z in (10.25,):                          # horizontal haut, derrière l'enseigne
    jline(bm_j, 6.09, -23.1, -0.6, z, z)
for y in (-19.9, -16.7):
    jline(bm_j, 6.09, y, y, ZS + .02, 13.42)
for y in (-3.3,):
    jline(bm_j, 6.09, y, y, ZS + .02, 13.42)
# triangle bas-gauche : joints coupés par la diagonale
for z in (2.5, 5.0):
    yd = YS0 + (YS1 - YS0) * z / ZS
    jline(bm_j, 6.09, -23.1, yd - .02, z, z)
jline(bm_j, 6.09, -19.9, -19.9, (-19.9 - YS0) / (YS1 - YS0) * ZS + .05 if -19.9 > YS0 else 0, ZS)
# centre et droite
jline(bm_j, 5.81, -0.5, 11.7, 9.3, 9.3)
for y in (14.9, 18.0, 21.1):
    jline(bm_j, 5.14, y, y, 4.47, 10.45)
jline(bm_j, 5.14, 11.8, 23.9, 7.45, 7.45)
# pignon gauche : joints
for z in (4.4, 8.8):
    boxr(bm_j, XB, 6.09, -23.225, -23.20, z - .02, z + .02)
for z in (3.6, 7.2):
    boxr(bm_j, XB, 5.14, 24.10, 24.125, z - .02, z + .02)
make_obj('Claude joints bardage', bm_j, [JOINT])

# ---------- parement pierre en relief ----------
XS0, XS1 = 5.72, 6.16                      # dos (dans le scan) / nu de la pierre
fentes = []
for k in range(4):
    vs = []
    for n in [f'V23 cadre fente_{k}'] + [f'V23 cadre fente_{k}.00{j}' for j in (1, 2, 3)]:
        ob = objs[n]; vs += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    fentes.append((min(v.y for v in vs), max(v.y for v in vs), min(v.z for v in vs), max(v.z for v in vs)))
fentes.sort()
bm = bmesh.new()
# partie diagonale (triangle + trapèze jusqu'à la 1re fente)
yA = fentes[0][0]
prism_yz(bm, [(YS0, 0.0), (yA, 0.0), (yA, ZS), (YS1, ZS)], XS0, XS1)
# bandes entre fentes, allèges et linteaux
edges = [yA] + [e for f in fentes for e in (f[0], f[1])] + [-0.66]
for a, b2 in zip(edges[::2], edges[1::2]):
    boxr(bm, XS0, XS1, a, b2, 0.0, ZS)
for (a, b2, z0, z1) in fentes:
    boxr(bm, XS0, XS1, a, b2, 0.0, z0)
    boxr(bm, XS0, XS1, a, b2, z1, ZS)
# soubassement du volume droit
bm2 = bmesh.new()
RX0, RX1, RZ = 4.95, 5.24, 4.47
redges = [11.82] + [e for w in RWIN for e in (w[0], w[1])] + [23.95]
for a, b2 in zip(redges[::2], redges[1::2]):
    boxr(bm2, RX0, RX1, a, b2, 0.0, RZ)
for (a, b2, z0, z1) in RWIN:
    boxr(bm2, RX0, RX1, a, b2, 0.0, z0)
    if z1 < RZ: boxr(bm2, RX0, RX1, a, b2, z1, RZ)
tmp = bpy.data.meshes.new('tmp'); bm2.to_mesh(tmp); bm2.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
make_obj('Claude parement pierre', bm, [STONE], uv_scale=2.0)

# arête de la diagonale : fin profil noir (couvre-joint incliné) + listel horizontal
bm = bmesh.new()
d = Vector((0, YS1 - YS0, ZS)).normalized()
nrm = Vector((0, -d.z, d.y))                 # normale vers le haut-gauche dans le plan YZ
p0 = Vector((0, YS0, 0)); p1 = Vector((0, YS1, ZS))
w = .09
quad = [p0, p1, p1 + nrm * w, p0 + nrm * w]
prism_yz(bm, [(q.y, q.z) for q in quad], 6.05, XS1 + .03)
boxr(bm, 6.05, XS1 + .03, YS1 - .05, -0.66, ZS, ZS + w)
boxr(bm, RX0, RX1 + .03, 11.82, 23.95, RZ, RZ + .08)
make_obj('Claude listels pierre', bm, [CAP])

# ---------- entrée : cadre et bandeau dorés, appliques ----------
bm = bmesh.new()
ZE = 6.42                                    # sous-face du bandeau d'enseigne centrale
boxr(bm, 5.60, 5.92, ENT0 - .35, ENT1 + .35, ZE - .22, ZE)           # bandeau doré
for y in (ENT0 - .2, ENT1 + .2):                                       # jambages dorés
    boxr(bm, 5.55, 5.88, y - .15, y + .15, 0, ZE - .2)
# cadre doré fin autour de l'enseigne arabe
sa = objs['V23 enseigne_arabe']; vs = [sa.matrix_world @ Vector(c) for c in sa.bound_box]
ay0, ay1 = min(v.y for v in vs), max(v.y for v in vs); az0, az1 = min(v.z for v in vs), max(v.z for v in vs)
ax = max(v.x for v in vs)
fw = .07
boxr(bm, ax - .1, ax + .05, ay0 - fw, ay1 + fw, az0 - fw, az0)
boxr(bm, ax - .1, ax + .05, ay0 - fw, ay1 + fw, az1, az1 + fw)
boxr(bm, ax - .1, ax + .05, ay0 - fw, ay0, az0, az1)
boxr(bm, ax - .1, ax + .05, ay1, ay1 + fw, az0, az1)
make_obj('Claude laiton entree', bm, [GOLD])
# downlights sous le bandeau + appliques murales
bm_l = bmesh.new(); bm_b = bmesh.new()
n = 5
for k in range(n):
    y = ENT0 + (ENT1 - ENT0) * (k + .5) / n
    boxr(bm_l, 5.64, 5.86, y - .12, y + .12, ZE - .24, ZE - .215)
for (y, z) in ((-22.75, 3.0), (-22.75, 6.0), (-1.05, 3.0), (11.15, 3.0)):
    xf = 6.09 if y < 0 else 5.81
    if y < -20: xf = 6.10
    if 11 < y: xf = 5.81
    boxr(bm_b, xf, xf + .14, y - .09, y + .09, z - .22, z + .22)
    boxr(bm_l, xf + .14, xf + .16, y - .06, y + .06, z - .18, z + .18)
# appliques du pignon gauche (comme la référence)
for xx in (3.5, -1.5):
    for z in (3.0, 6.0):
        boxr(bm_b, xx - .09, xx + .09, -23.36, -23.2, z - .22, z + .22)
        boxr(bm_l, xx - .06, xx + .06, -23.38, -23.36, z - .18, z + .18)
make_obj('Claude appliques boitiers', bm_b, [LAMPBOX])
make_obj('Claude appliques lumiere', bm_l, [LAMP])

# ---------- export ----------
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=True,
                          export_draco_mesh_compression_enable=False, export_yup=True)
tri = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in sc.objects if o.type == 'MESH')
print('BUILD_OK tri', tri)
