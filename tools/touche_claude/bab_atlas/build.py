"""Touche Claude — bab_atlas (modèle Hi3D scanné).
Part du GLB V23 (Codex) et remplace en géométrie nette les parties molles du scan :
auvent rouge à larmier, corniche d'acrotère, nez de dalle du balcon, garde-corps à barreaux,
structure treillis du panneau publicitaire (poteaux, croix de Saint-André, jambes de force,
lisses arrière) et cadre du panneau.
blender -b -t 4 --python build.py -- <src.glb> <out.glb> [out.blend]
"""
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]
BLEND = args[2] if len(args) > 2 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scan = [o for o in bpy.context.scene.objects if o.name.startswith('3DGenerator')][0]

# ---------- panneau : plan mesuré (model_info.json, repère monde Z haut) ----------
DZ = 11.49
TL = Vector((1.6066, -8.4045, 11.3336 + DZ)); TR = Vector((1.6319, 7.7095, 11.2165 + DZ))
BR = Vector((3.1941, 7.8938, 2.9473 + DZ)); BL = Vector((3.1520, -8.5984, 3.1529 + DZ))
N = Vector((0.98262, -0.00019, 0.18563)).normalized()

# ---------- nettoyage du scan ----------
def board_d(p): return (p - TL).dot(N)
def kill(p_list):
    zs = [p.z for p in p_list]; xs = [p.x for p in p_list]; ys = [p.y for p in p_list]
    # treillis scanné sous/derrière le panneau (on garde la face aplanie du panneau)
    if max(zs) > 12.5 and min(zs) > 12.25 and -9.8 < min(ys) and max(ys) < 9.3 and min(xs) > -1.6 \
            and not (min(zs) > 14.3 and all(abs(board_d(p)) < .25 for p in p_list)):
        return True
    # montant scanné au-dessus de l'auvent, côté droit
    if min(zs) > 10.7 and max(xs) > 4.8 and min(xs) > 4.4 and 4.0 < min(ys) and max(ys) < 9.0:
        return True
    # garde-corps scanné (remplacé par un garde-corps à barreaux)
    if min(zs) > 6.06 and max(zs) < 7.16 and (min(xs) > 5.3 or (min(xs) > 4.62 and min(abs(y) for y in ys) > 10.85)):
        return True
    return False
mw = scan.matrix_world
bm = bmesh.new(); bm.from_mesh(scan.data)
dead = [f for f in bm.faces if kill([mw @ v.co for v in f.verts])]
print('faces scan supprimées', len(dead))
bmesh.ops.delete(bm, geom=dead, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.to_mesh(scan.data); bm.free()

# ---------- matériaux ----------
M = bpy.data.materials
def srgb(c): return tuple(((x / 255 + .055) / 1.055) ** 2.4 for x in c)
def newmat(name, rgb, rough=.6, metal=0.):
    m = M.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*srgb(rgb), 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
MATS = dict(
    red=newmat('Claude enduit rouge', (176, 40, 34), .7),
    red_dk=newmat('Claude rouge sombre', (128, 26, 24), .65),
    soffit=newmat('Claude sous-face', (150, 44, 38), .8),
    conc=newmat('Claude béton clair', (196, 194, 186), .8),
    rail=newmat('Claude garde-corps acier', (172, 175, 178), .35, .8),
    truss=newmat('Claude treillis acier', (118, 121, 126), .45, .7),
    frame=newmat('Claude cadre panneau', (38, 38, 40), .5, .5),
)
GEO = {k: [] for k in MATS}   # listes de polygones (listes de Vector)

def add_solid(key, verts, faces):
    tb = bmesh.new(); vs = [tb.verts.new(v) for v in verts]
    for f in faces:
        try: tb.faces.new([vs[i] for i in f])
        except ValueError: pass
    bmesh.ops.recalc_face_normals(tb, faces=tb.faces)
    GEO[key] += [[v.co.copy() for v in f.verts] for f in tb.faces]; tb.free()

def sweep(key, path, profile, cap0=True, cap1=True):
    """Profil fermé (u = débord vers l'extérieur, z) balayé le long d'une polyligne plane, onglets aux angles."""
    P = [Vector((x, y)) for x, y in path]
    nrm = []
    for a, b in zip(P[:-1], P[1:]):
        d = (b - a).normalized(); nrm.append(Vector((d.y, -d.x)))
    offs = [nrm[0]]
    for i in range(1, len(P) - 1):
        m = (nrm[i - 1] + nrm[i]).normalized(); offs.append(m / m.dot(nrm[i]))
    offs.append(nrm[-1])
    k = len(profile); verts = []
    for p, o in zip(P, offs):
        for u, z in profile:
            q = p + o * u; verts.append(Vector((q.x, q.y, z)))
    faces = []
    for i in range(len(P) - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            faces.append((a, b, b + k, a + k))
    if cap0: faces.append(tuple(range(k)))
    if cap1: faces.append(tuple(range((len(P) - 1) * k, len(P) * k)))
    add_solid(key, verts, faces)

def beam(key, p, q, w, h=None, sides=4, up=Vector((0, 0, 1))):
    """Barre de section w×h (sides=4) ou tube (sides>4) de p à q, extrémités fermées."""
    p, q = Vector(p), Vector(q); h = h or w
    d = (q - p).normalized()
    a = up.cross(d)
    if a.length < 1e-4: a = Vector((1, 0, 0)).cross(d)
    a.normalize(); b = d.cross(a)
    ring = []
    for i in range(sides):
        t = 2 * math.pi * (i + .5) / sides
        ring.append(a * (math.cos(t) * w / 2 / (math.cos(math.pi / sides) if sides == 4 else 1))
                    + b * (math.sin(t) * h / 2 / (math.cos(math.pi / sides) if sides == 4 else 1)))
    verts = [p + r for r in ring] + [q + r for r in ring]
    faces = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)]
    faces += [tuple(range(sides)), tuple(range(sides, 2 * sides))]
    add_solid(key, verts, faces)

def box(key, x0, x1, y0, y1, z0, z1):
    sweep(key, [(x1, y0), (x1, y1)], [(0, z0), (0, z1), (x0 - x1, z1), (x0 - x1, z0)][::-1])

# ---------- auvent rouge de l'étage (larmier, retour à droite) ----------
WALL = 4.55; YL, YR = -11.45, 11.39; XB = -6.9
can = [(-.05, 9.66), (1.94, 9.66), (2.02, 9.72), (2.02, 10.58), (1.96, 10.66), (-.05, 11.02)]
sweep('red', [(WALL, YL), (WALL, YR + .06)], can)
# bande sombre en sous-face du nez (ombre portée nette) + sous-face
sweep('red_dk', [(WALL, YL), (WALL, YR + .06)], [(1.6, 9.62), (2.05, 9.62), (2.05, 9.70), (1.6, 9.70)])
sweep('soffit', [(WALL, YL), (WALL, YR + .06)], [(-.05, 9.63), (1.6, 9.63), (1.6, 9.67), (-.05, 9.67)])

# ---------- corniche d'acrotère (couronnement du bloc rouge) ----------
cap = [(-.06, 11.74), (.40, 11.74), (.46, 11.80), (.46, 12.24), (.40, 12.30), (-.06, 12.30)]
sweep('red_dk', [(WALL, -9.6), (WALL, YR + .06)], cap)

# ---------- nez de dalle du balcon (gris clair, chanfreiné) ----------
slab = [(0, 5.46), (1.47, 5.46), (1.53, 5.52), (1.53, 5.97), (1.47, 6.03), (0, 6.03)]
sweep('conc', [(5.55, -11.52), (5.55, 11.52)], slab)
sweep('red_dk', [(5.55, -11.52), (5.55, 11.52)], [(1.25, 5.40), (1.50, 5.40), (1.50, 5.47), (1.25, 5.47)])

# ---------- garde-corps à barreaux (avant + retours latéraux) ----------
XR = 5.98
def railing(p0, p1, post_step=1.9, bal_step=.13):
    p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length; d = (p1 - p0) / L
    beam('rail', p0.to_3d() + Vector((0, 0, 7.06)), p1.to_3d() + Vector((0, 0, 7.06)), .07, sides=8)
    for z in (6.16, 6.62):
        beam('rail', p0.to_3d() + Vector((0, 0, z)), p1.to_3d() + Vector((0, 0, z)), .035)
    n = max(1, round(L / post_step))
    for i in range(n + 1):
        c = p0 + d * (L * i / n)
        beam('rail', (c.x, c.y, 6.03), (c.x, c.y, 7.04), .07)
    m = int(L / bal_step)
    for i in range(1, m):
        c = p0 + d * (L * i / m)
        beam('rail', (c.x, c.y, 6.16), (c.x, c.y, 7.03), .022)
railing((XR, -11.30), (XR, 11.30))
railing((4.62, -11.30), (XR, -11.30))
railing((4.62, 11.30), (XR, 11.30))

# ---------- panneau : cadre et treillis ----------
BB = .14   # épaisseur dos du panneau
def on_board(s, t, back=0.):
    """s : 0 gauche → 1 droite ; t : 0 bas → 1 haut ; back : recul derrière la face."""
    bot = BL.lerp(BR, s); top = TL.lerp(TR, s)
    return bot.lerp(top, t) - N * back
up_b = (TL - BL).normalized()
# cadre périphérique sombre
for a, b in ((BL, BR), (BR, TR), (TR, TL), (TL, BL)):
    e = (b - a).normalized()
    beam('frame', a - e * .1 - N * .05, b + e * .1 - N * .05, .2, .26, up=N)
# lisses et montants au dos
for t in (.04, .35, .66, .96):
    beam('truss', on_board(-.005, t, BB + .08), on_board(1.005, t, BB + .08), .12, up=N)
YS = [i / 6 for i in range(7)]
for s in YS:
    beam('truss', on_board(s, -.01, BB + .2), on_board(s, 1.0, BB + .2), .14, up=N)
# treillis bas : poteaux, croix, lisses
ZR = 12.22
feet_f, feet_b, tops = [], [], []
for s in YS:
    top = on_board(s, 0, BB + .2); tops.append(top)
    ff = Vector((3.05, top.y, ZR)); fb = Vector((-.35, top.y, ZR))
    feet_f.append(ff); feet_b.append(fb)
    beam('truss', ff, top + Vector((0, 0, .05)), .16)                       # poteau avant
    beam('truss', fb, on_board(s, .58, BB + .2), .15)                       # jambe de force
    beam('truss', fb, ff, .12)                                              # semelle
    beam('truss', fb.lerp(on_board(s, .58, BB + .2), .45), top, .08)         # bracon
    beam('truss', fb + Vector((0, 0, .02)), fb + Vector((0, 0, .25)), .32, .32)  # platine
    beam('truss', ff + Vector((0, 0, .02)), ff + Vector((0, 0, .25)), .32, .32)
for L in (feet_f, feet_b):
    beam('truss', L[0] + Vector((0, 0, .1)), L[-1] + Vector((0, 0, .1)), .12)
beam('truss', Vector((3.05, tops[0].y, 13.35)), Vector((3.05, tops[-1].y, 13.35)), .1)
for i in range(6):
    a, b = feet_f[i], feet_f[i + 1]
    beam('truss', a + Vector((0, 0, .1)), tops[i + 1] - Vector((0, 0, .1)), .07)
    beam('truss', b + Vector((0, 0, .1)), tops[i] - Vector((0, 0, .1)), .07)
# passerelle (caillebotis) en pied de panneau
for s0, s1 in zip(YS[:-1], YS[1:]):
    a = on_board(s0, 0, -.15); b = on_board(s1, 0, -.15)
    beam('frame', a + Vector((.35, 0, -.08)), b + Vector((.35, 0, -.08)), .7, .05)

# ---------- objets ----------
added = 0
for key, polys in GEO.items():
    if not polys: continue
    tb = bmesh.new(); cache = {}
    def gv(v):
        k = (round(v.x, 5), round(v.y, 5), round(v.z, 5))
        if k not in cache: cache[k] = tb.verts.new(v)
        return cache[k]
    for poly in polys:
        try: tb.faces.new([gv(v) for v in poly])
        except ValueError: pass
    me = bpy.data.meshes.new('Claude ' + key); tb.to_mesh(me); tb.free()
    me.materials.append(MATS[key])
    o = bpy.data.objects.new('Claude ' + key, me); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35)); o.select_set(False)
    added += sum(len(p.vertices) - 2 for p in me.polygons)
print('triangles ajoutés', added)

tot = 0; lo = Vector((1e9,) * 3); hi = -lo
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    tot += sum(len(p.vertices) - 2 for p in o.data.polygons)
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
print('TOTAL tris', tot, 'bounds', tuple(round(x, 2) for x in lo), tuple(round(x, 2) for x in hi))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True)
if BLEND: bpy.ops.wm.save_as_mainfile(filepath=BLEND)
