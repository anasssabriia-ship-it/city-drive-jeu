"""Touche Claude — commercial_orange.
Part du GLB V23 (Codex), garde murs/vitrages/huisseries/joints de façade, et remplace
bandeaux, toiture et enseignes par des volumes balayés (corniche chanfreinée à gros débord,
angles en pan coupé, bandeau médian épais retourné, socle interrompu aux portes, retours
d'angle, enseigne hexagonale sur fronton, logo à bord saillant).
blender -b -t 4 --python build.py -- <src.glb> <out.glb> [out.blend]
"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]
BLEND = args[2] if len(args) > 2 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
objs = {o.name: o for o in bpy.context.scene.objects}
for n in ('Bandeaux', 'Toiture', 'Enseignes'):
    bpy.data.objects.remove(objs[n], do_unlink=True)

# Joints : retirer ceux posés sur les anciens bandeaux (y < -4.9), garder les joints de façade.
j = objs['Joints']
bm = bmesh.new(); bm.from_mesh(j.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if (j.matrix_world @ v.co).y < -4.9], context='VERTS')
bm.to_mesh(j.data); bm.free()

# RDC à droite de la porte centrale : on retire mur, vitrages, huisseries et joints d'origine
# (cellules du mur découpées exactement à x = 0,45) pour percer de vraies vitrines.
def strip(name, test):
    o = objs[name]; bm = bmesh.new(); bm.from_mesh(o.data)
    if name == 'Murs':
        dead = [f for f in bm.faces if all(test(o.matrix_world @ v.co) for v in f.verts)]
        bmesh.ops.delete(bm, geom=dead, context='FACES')
    else:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if test(o.matrix_world @ v.co)], context='VERTS')
    bm.to_mesh(o.data); bm.free()
strip('Murs', lambda v: v.x > .449 and v.y < -4.46 and .349 < v.z < 4.621)
for n in ('Vitrages', 'Huisseries', 'Joints'):
    strip(n, lambda v: v.x > .6 and v.y < -4.3 and v.z < 4.5)

M = bpy.data.materials
def srgb(c): return tuple(((x / 255 + .055) / 1.055) ** 2.4 for x in c)
def newmat(name, rgb, rough=.6, metal=0.):
    m = M.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*srgb(rgb), 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
ORANGE = M['Panneaux laque orange']
ORANGE.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb((246, 122, 32)), 1)
ORANGE_CL = newmat('Corniche orange claire', (252, 140, 52), .45)
SOFFIT = M['Sous-face toiture']
CREAM = M['Enduit crème chaud']
CREAM.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb((236, 222, 196)), 1)
DARK = M['Intérieur des enseignes']
METAL = newmat('Cadre enseigne acier', (110, 102, 94), .35, .7)
STEEL = newmat('Lettres enseigne acier clair', (165, 160, 152), .3, .8)
ORANGE_DK = newmat('Joints orange sombre', (196, 84, 18), .6)
ROOF = newmat('Etanchéité toiture', (120, 118, 112), .9)

def make_obj(name, bm, mats, smooth_angle=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if smooth_angle:
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth_angle))
        o.select_set(False)
    return o

# ---------- plan : rectangle à angles coupés/arrondis ----------
X0, X1, Y0, Y1 = -16.0, 16.0, -4.81, 4.57   # nus extérieurs des murs
def rounded_rect(off, r, seg):
    """Contour CCW (vu du dessus) décalé de `off`, angles arrondis de rayon r (seg facettes)."""
    x0, x1, y0, y1 = X0 - off, X1 + off, Y0 - off, Y1 + off
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a))))
    return pts

# Léger pli de la corniche côté droit (comme la référence) : à partir de XF, le nez recule
# progressivement (FOLD_A degrés en plan) ; l'effet s'estompe vers l'arrière.
XF, FOLD_A = 5.5, 3.5
def fold(x): return max(0.0, x - XF) * math.tan(math.radians(FOLD_A))
def folded(pts):
    return [Vector((p.x, p.y + fold(p.x) * min(1.0, max(0.0, 1 - (p.y - Y0) / (Y1 - Y0))))) for p in pts]

def sweep(bm, path, profile, mat_idx_fn=None):
    """Balaye un profil fermé [(n, z)] (n = décalage horizontal vers l'extérieur) le long d'un contour fermé."""
    N = len(path); P = len(profile)
    rings = []
    for i in range(N):
        a, b, c = path[i - 1], path[i], path[(i + 1) % N]
        t1 = (b - a).normalized(); t2 = (c - b).normalized()
        n1 = Vector((t1.y, -t1.x)); n2 = Vector((t2.y, -t2.x))   # extérieur pour contour CCW
        nm = (n1 + n2).normalized(); k = 1 / max(.3, nm.dot(n1))
        rings.append([bm.verts.new((b.x + nm.x * n * k, b.y + nm.y * n * k, z)) for n, z in profile])
    for i in range(N):
        r0, r1 = rings[i], rings[(i + 1) % N]
        for k in range(P):
            f = bm.faces.new((r0[k], r0[(k + 1) % P], r1[(k + 1) % P], r1[k]))
            if mat_idx_fn: f.material_index = mat_idx_fn(k)
    bm.normal_update()

def fix_normals(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

# ---------- corniche haute : gros débord, nez arrondi, face inclinée ----------
# profil (n, z) parcouru dans le sens horaire vu de côté ; n=0 = nu du mur
CORN = [(-0.35, 8.55), (0.75, 8.55), (1.38, 8.60), (1.52, 8.72), (1.56, 8.92), (1.56, 9.50),
        (1.64, 9.56), (1.67, 9.72), (1.60, 9.84),         # larmier arrondi
        (0.62, 11.02), (0.48, 11.10), (0.25, 11.12), (-0.35, 11.12)]
def corn_mat(k):
    if k in (0, 1): return 1            # sous-face
    if 8 <= k <= 10: return 2           # face inclinée, plus claire (prend le ciel)
    return 0
bm = bmesh.new()
sweep(bm, folded(rounded_rect(0, 1.6, 4)), CORN, corn_mat); fix_normals(bm)
make_obj('Toiture', bm, [ORANGE, SOFFIT, ORANGE_CL], 35)

# dalle de toit : contour arrondi rentré dans la corniche (ne perce pas aux angles)
bm = bmesh.new()
bm.faces.new([bm.verts.new((p.x, p.y, 10.98)) for p in folded(rounded_rect(-0.2, 1.4, 4))])
make_obj('Toiture dalle', bm, [ROOF])

# joints des panneaux de corniche (fines lames sur face verticale et inclinée, façade avant)
def bar(bm, a, b, w, d):
    """Barre rectangulaire de a à b ; w largeur (dans le plan), d épaisseur."""
    a, b = Vector(a), Vector(b); ax = (b - a); L = ax.length; ax.normalize()
    up = Vector((0, 0, 1)) if abs(ax.z) < .9 else Vector((1, 0, 0))
    side = ax.cross(up).normalized(); up2 = side.cross(ax)
    m = Matrix((side, up2, ax)).transposed().to_4x4(); m.translation = (a + b) / 2
    bmesh.ops.create_cube(bm, size=1, matrix=m @ Matrix.Diagonal((w, d, L, 1)))
bm = bmesh.new()
yf = Y0
for x in (-12.6, -8.4, -4.2, 0, 4.2, 8.4, 12.6):
    yx = yf + fold(x)
    bar(bm, (x, yx - 1.575, 8.95), (x, yx - 1.575, 9.48), .05, .03)
    bar(bm, (x, yx - 1.585, 9.9), (x, yx - 0.66, 10.98), .05, .03)
make_obj('Joints corniche', bm, [ORANGE_DK])

# ---------- bandeau médian épais, retourné sur les pignons ----------
BAND = [(-0.3, 4.22), (0.72, 4.22), (0.84, 4.26), (0.88, 4.38), (0.88, 5.58), (0.84, 5.68),
        (0.72, 5.72), (-0.3, 5.72)]
bm = bmesh.new(); sweep(bm, rounded_rect(0, 0.55, 3), BAND); fix_normals(bm)
make_obj('Bandeau médian', bm, [ORANGE], 35)
# fins joints verticaux du bandeau (façade)
bm = bmesh.new()
for x in (-12, -8, -4, 0, 4, 8, 12):
    bar(bm, (x, Y0 - .895, 4.38), (x, Y0 - .895, 5.6), .045, .03)
make_obj('Joints bandeau', bm, [ORANGE_DK])

# ---------- socle orange : interrompu aux portes ----------
doors = [(-11.45, -9.45), (-1.05, .45), (4.55, 6.85), (10.35, 12.45)]
bm = bmesh.new()
def box(bm, c, s):
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.LocRotScale(Vector(c), None, Vector(s)))
xs = [X0 - .14]
for a, b in doors: xs += [a - .08, b + .08]
xs.append(X1 + .14)
for a, b in zip(xs[::2], xs[1::2]):
    box(bm, ((a + b) / 2, Y0 - .1, .26), (b - a, .24, .52))
# pignons et arrière
for sx in (-1, 1):
    box(bm, (sx * (X1 + .1), (Y0 + Y1) / 2, .26), (.24, Y1 - Y0 + .2, .52))
box(bm, (0, Y1 + .1, .26), (32.4, .24, .52))
# retours d'angle marqués : blocs orange en L aux angles avant (bas et sous le bandeau)
for sx in (-1, 1):
    xc = sx * (X1 - .55)
    box(bm, (xc, Y0 - .13, .62), (1.38, .30, 1.24))                 # base d'angle haute
    box(bm, (sx * (X1 + .13), Y0 + .55, .62), (.30, 1.38, 1.24))
    box(bm, (xc, Y0 - .13, 3.82), (1.38, .30, .86))                 # chute sous bandeau
    box(bm, (sx * (X1 + .13), Y0 + .55, 3.82), (.30, 1.38, .86))
# panneau orange sous bandeau à gauche (comme sur la référence)
box(bm, (-13.1, Y0 - .1, 3.85), (1.5, .22, .8))
# pilastres orange encadrant la vitrine centrale à l'étage
make_obj('Bandeaux', bm, [ORANGE])

# ---------- fronton central + enseigne hexagonale ----------
CX = -5.15; YS = Y0 - 0.9          # devant la face inclinée
bm = bmesh.new()
def prism(bm, pts, y0, y1):
    """Prisme de section pts [(x,z)] entre y0 et y1 (y0 > y1, y1 vers l'avant)."""
    f = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(f[::-1]); bm.faces.new(b)
    n = len(pts)
    for i in range(n):
        bm.faces.new((f[i], f[(i + 1) % n], b[(i + 1) % n], b[i]))
# fronton : socle surélevé sur la corniche + arche orange
ped = [(CX - 3.3, 10.3), (CX + 3.3, 10.3), (CX + 3.3, 11.3)]
ped += [(CX + 2.9 * math.cos(math.radians(a)), 11.3 + 1.75 * math.sin(math.radians(a))) for a in range(0, 181, 10)]
ped += [(CX - 3.3, 11.3)]
prism(bm, ped, Y0 + 0.2, Y0 - 0.55)
fix_normals(bm)
make_obj('Fronton', bm, [ORANGE], 30)

def hexa(cx, cz, w, h, s=1.0):
    w *= s; h *= s
    return [(cx - w * .5, cz + h * .18), (cx - w * .36, cz + h * .5), (cx + w * .36, cz + h * .5),
            (cx + w * .5, cz + h * .18), (cx + w * .18, cz - h * .5), (cx - w * .18, cz - h * .5)]
HCZ = 11.2
def ring_prism(bm, outer, inner, yb, yf):
    n = len(outer)
    ob = [bm.verts.new((x, yb, z)) for x, z in outer]; of = [bm.verts.new((x, yf, z)) for x, z in outer]
    ib = [bm.verts.new((x, yb, z)) for x, z in inner]; inf = [bm.verts.new((x, yf, z)) for x, z in inner]
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((of[k], of[k2], inf[k2], inf[k]))
        bm.faces.new((ob[k], ob[k2], ib[k2], ib[k]))
        bm.faces.new((ob[k], of[k], of[k2], ob[k2]))
        bm.faces.new((ib[k], inf[k], inf[k2], ib[k2]))
bm = bmesh.new(); ring_prism(bm, hexa(CX, HCZ, 5.2, 3.1), hexa(CX, HCZ, 5.2, 3.1, .85), Y0 - .6, Y0 - 1.95); fix_normals(bm)
make_obj('Enseigne cadre', bm, [METAL])
bm = bmesh.new(); prism(bm, hexa(CX, HCZ, 5.2, 3.1, .9), Y0 - .65, Y0 - 1.75); fix_normals(bm)
make_obj('Enseigne fond', bm, [DARK])
# lettres/ferronnerie en relief (traits épais acier clair)
bm = bmesh.new()
yl = Y0 - 1.8
strokes = [  # treillis en haut (sous l'arche) et lettrage stylisé
    ((-1.3, .62), (0, 1.0)), ((0, 1.0), (1.3, .62)), ((-1.3, .62), (1.3, .62)), ((-.65, .62), (0, 1.0)),
    ((.65, .62), (0, 1.0)), ((0, .62), (0, 1.0)),
    ((-1.55, .35), (-.95, .35)), ((-.95, .35), (-1.55, -.15)), ((-1.55, -.15), (-.95, -.15)),   # Z
    ((-.8, .35), (-.8, -.15)), ((-.8, -.15), (-.4, -.15)), ((-.4, -.15), (-.4, .35)),          # U
    ((-.25, -.15), (0, .35)), ((0, .35), (.25, -.15)), ((-.13, .08), (.13, .08)),            # A
    ((.4, -.15), (.4, .35)), ((.4, .35), (.8, -.15)), ((.8, -.15), (.8, .35)),               # N
    ((1.45, .35), (.95, .35)), ((.95, .35), (.95, .1)), ((.95, .1), (1.45, .1)), ((1.45, .1), (1.45, -.15)), ((1.45, -.15), (.95, -.15)),  # S
    ((-1.0, -.5), (1.0, -.5)), ((-.6, -.75), (.6, -.75)),
]
for (ax, az), (bx, bz) in strokes:
    bar(bm, (CX + ax * 1.2, yl, HCZ + az * 1.2), (CX + bx * 1.2, yl, HCZ + bz * 1.2), .13, .12)
make_obj('Enseigne lettres', bm, [STEEL])

# ---------- logo droit : silhouette orange à bord saillant ----------
LX, LZ = 13.5, 11.45
YL = Y0 + fold(LX)
logo = [(-1.45, -.9), (-1.45, .1), (-1.0, .25), (-.75, .75), (-.35, 1.0), (-.15, 1.45), (.15, 1.45),
        (.35, 1.0), (.75, .75), (1.0, .25), (1.45, .1), (1.45, -.9), (.6, -1.15), (0, -1.0), (-.6, -1.15)]
def scaled(pts, s, dz=0): return [(LX + x * s * 1.6, LZ + z * s * 1.6 + dz) for x, z in pts]
bm = bmesh.new()
prism(bm, scaled(logo, 1.0), YL + .1, YL - 1.3)       # plaque
prism(bm, [(LX - .4, 9.8), (LX + .4, 9.8), (LX + .4, 10.4), (LX - .4, 10.4)], YL + .1, YL - .6)  # support
fix_normals(bm)
make_obj('Logo', bm, [ORANGE], 30)
# bord saillant : anneau entre contour et contour réduit
bm = bmesh.new()
outer = scaled(logo, 1.0); inner = scaled(logo, .74, .06)
n = len(outer)
def ring(y):
    return [bm.verts.new((x, y, z)) for x, z in outer], [bm.verts.new((x, y, z)) for x, z in inner]
o0, i0 = ring(YL - 1.3); o1, i1 = ring(YL - 1.62)
for k in range(n):
    k2 = (k + 1) % n
    bm.faces.new((o1[k], o1[k2], i1[k2], i1[k]))      # face avant de l'anneau
    bm.faces.new((o0[k], o1[k], o1[k2], o0[k2]))      # flanc extérieur
    bm.faces.new((i0[k], i0[k2], i1[k2], i1[k]))      # flanc intérieur
fix_normals(bm)
make_obj('Logo bord', bm, [ORANGE_CL], 30)
# fenêtres étroites des pignons (visibles sur la référence côté gauche)
bm_f = bmesh.new(); bm_g = bmesh.new()
for sx in (-1, 1):
    for yc in (-2.7, -0.5, 1.7):
        for z0, z1 in ((6.15, 8.25), (1.1, 3.7)):
            if z0 < 2 and yc > 1: continue
            box(bm_f, (sx * (X1 + .03), yc, (z0 + z1) / 2), (.08, 1.0, z1 - z0 + .12))
            box(bm_g, (sx * (X1 + .075), yc, (z0 + z1) / 2), (.02, .82, z1 - z0 - .06))
            box(bm_f, (sx * (X1 + .09), yc, z0 + (z1 - z0) * .62), (.02, .82, .06))
make_obj('Pignons huisseries', bm_f, [M['Cadres aluminium anthracite']])
make_obj('Pignons vitrages', bm_g, [M['Vitrage latéral']])

# ---------- RDC droit : vitrines hautes et deux doubles portes vitrées ----------
GLASS = newmat('Vitrine RDC réfléchissante', (30, 42, 54), .08, .35)
FRAME = M['Cadres aluminium anthracite']
SILL = M['Seuil et métal gris']
WF, WB = -4.81, -4.47                 # nus avant/arrière du mur d'origine
ZW0, ZW1, ZTOP = .35, 4.62, 4.0
OPEN = [('S', 1.25, 4.35), ('D', 4.55, 6.85), ('S', 7.05, 10.15), ('D', 10.35, 12.45), ('S', 12.65, 14.6)]
bw = bmesh.new(); bfr = bmesh.new(); bgl = bmesh.new(); bsl = bmesh.new()
def wbox(bm, x0, x1, z0, z1, y0=WF, y1=WB):
    if x1 - x0 > 1e-3 and z1 - z0 > 1e-3:
        box(bm, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))
edges = [.45] + [e for _, a, b in OPEN for e in (a, b)] + [16.0]
for a, b in zip(edges[::2], edges[1::2]):        # trumeaux pleine hauteur
    wbox(bw, a, b, ZW0, ZW1)
YG = -4.60                                        # vitrage en retrait de 21 cm
for kind, a, b in OPEN:
    wbox(bw, a, b, ZTOP, ZW1)                     # linteau
    zb = .55 if kind == 'S' else .42
    if kind == 'S':
        wbox(bw, a, b, ZW0, zb)                   # allège
    else:
        wbox(bsl, a - .05, b + .05, 0, zb, -5.0, WB)   # seuil / marche devant la porte
    fw, fd = .09, .14                             # cadre périmétrique
    yf0, yf1 = YG - fd / 2, YG + fd / 2
    wbox(bfr, a, b, zb, zb + fw, yf0, yf1); wbox(bfr, a, b, ZTOP - fw, ZTOP, yf0, yf1)
    wbox(bfr, a, a + fw, zb, ZTOP, yf0, yf1); wbox(bfr, b - fw, b, zb, ZTOP, yf0, yf1)
    ZT = 3.2                                      # imposte
    wbox(bfr, a, b, ZT - .04, ZT + .04, yf0 - .01, yf1)
    wbox(bgl, a + fw, b - fw, zb + fw, ZTOP - fw, YG - .01, YG + .01)
    if kind == 'S':
        n = max(2, round((b - a) / 1.05))
        for i in range(1, n):
            x = a + (b - a) * i / n
            wbox(bfr, x - .035, x + .035, zb, ZTOP, yf0 - .01, yf1)
    else:
        xm = (a + b) / 2
        for x in (xm,):                           # montants des vantaux
            wbox(bfr, x - .06, x + .06, zb, ZT, yf0 - .015, yf1)
        for x0, x1 in ((a + fw, xm - .06), (xm + .06, b - fw)):
            wbox(bfr, x0, x0 + .07, zb, ZT, yf0 - .012, yf1)          # cadre de vantail
            wbox(bfr, x1 - .07, x1, zb, ZT, yf0 - .012, yf1)
            wbox(bfr, x0, x1, zb, zb + .22, yf0 - .012, yf1)          # plinthe de vantail
        for x in (xm - .22, xm + .14):            # poignées verticales
            wbox(bsl, x, x + .08, 1.0, 2.0, yf0 - .09, yf0 - .03)
make_obj('RDC murs vitrines', bw, [CREAM])
make_obj('RDC menuiseries', bfr, [FRAME])
make_obj('RDC vitrines', bgl, [GLASS])
make_obj('RDC seuils', bsl, [SILL])
# seuil des portes de gauche (vide d'origine sous les portes, 0–0,35 m)
bm = bmesh.new()
for a, b in ((-11.45, -9.45), (-1.05, .45)):
    wbox(bm, a - .05, b + .05, 0, .42, -5.0, WB)
make_obj('Seuils portes gauche', bm, [SILL])

# ---------- export ----------
for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=False, export_apply=True,
                          export_draco_mesh_compression_enable=False, export_yup=True)
if BLEND: bpy.ops.wm.save_as_mainfile(filepath=BLEND)
tri = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')
print('BUILD_OK tri', tri)
