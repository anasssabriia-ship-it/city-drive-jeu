# Hanout de quartier (planche de l'utilisateur tools/hanout/reference.png) — modèle de jeu réutilisable.
# Un seul matériau (assets/hanout/atlas.jpg, fait par prepare.py) -> un seul appel de dessin par copie.
#   blender -b --python tools/hanout/build.py -- assets/hanout/hanout.glb [render_dir]
# Repère : Z haut, façade vers -Y, x le long de la façade (bâtiment x -3,75..3,75, y 0..4,5), z 0 = chaussée,
# dessus du trottoir z 0,18. Cotes lues sur l'élévation de face (170,7 px/m sur l'agrandissement x3).
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = argv[0] if argv else os.path.join(ROOT, 'assets/hanout/hanout.glb')
render_dir = argv[1] if len(argv) > 1 else None
random.seed(5)

AT = json.load(open(os.path.join(HERE, 'atlas.json')))
RECTS, AS = AT['rects'], AT['size']

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bm = bmesh.new(); UV = bm.loops.layers.uv.new('UVMap')

def uv_of(name, s, t):
    x, y, w, h = RECTS[name]; e = 1.5
    s = min(max(s, 0), 1); t = min(max(t, 0), 1)
    return ((x + e + s * (w - 2 * e)) / AS, 1 - (y + e + (1 - t) * (h - 2 * e)) / AS)

def face(pts, name, st=None, smooth=False):
    """pts dans l'ordre anti-horaire vu de l'extérieur ; st = (s,t) par sommet (sinon coin du rect / pastille)."""
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs); f.smooth = smooth
    if st is None:
        st = [(0, 0), (1, 0), (1, 1), (0, 1)] if not name.startswith('sw_') and len(pts) == 4 else [(.5, .5)] * len(pts)
    for l, (s, t) in zip(f.loops, st):
        l[UV].uv = uv_of(name, s, t)
    return f

def quad(p0, p1, p2, p3, name, s0=0, s1=1, t0=0, t1=1):
    return face([p0, p1, p2, p3], name, [(s0, t0), (s1, t0), (s1, t1), (s0, t1)])

def box(x0, x1, y0, y1, z0, z1, spec, bottom=False):
    """spec : nom (toutes les faces) ou dict front/back/left/right/top/bottom -> nom."""
    g = (lambda k: spec.get(k, spec.get('other', 'sw_black'))) if isinstance(spec, dict) else (lambda k: spec)
    P = lambda x, y, z: Vector((x, y, z))
    quad(P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1), g('front'))
    quad(P(x1, y1, z0), P(x0, y1, z0), P(x0, y1, z1), P(x1, y1, z1), g('back'))
    quad(P(x0, y1, z0), P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1), g('left'))
    quad(P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1), g('right'))
    quad(P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1), g('top'))
    if bottom: quad(P(x0, y1, z0), P(x1, y1, z0), P(x1, y0, z0), P(x0, y0, z0), g('bottom'))

def bar(a, b, t, name):
    """Tube carré entre deux points alignés sur un axe."""
    lo = [min(a[i], b[i]) - t / 2 for i in range(3)]; hi = [max(a[i], b[i]) + t / 2 for i in range(3)]
    box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], name, bottom=True)

def cyl(c, r, z0, z1, seg, name, cap=True, axis='z'):
    rings = []
    for z in (z0, z1):
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg; u, v = r * math.cos(a), r * math.sin(a)
            ring.append(Vector((c[0] + u, c[1] + v, z)) if axis == 'z' else
                        Vector((z, c[1] + u, c[2] + v)) if axis == 'x' else Vector((c[0] + u, z, c[2] + v)))
        rings.append(ring)
    for k in range(seg):
        k2 = (k + 1) % seg
        f = face([rings[0][k], rings[0][k2], rings[1][k2], rings[1][k]], name, smooth=True)
        if axis == 'x' or axis == 'y':
            pass
    if cap:
        face(list(reversed(rings[0])), name); face(rings[1], name)

def tube(a, b, r, seg, name):
    a, b = Vector(a), Vector(b); d = (b - a).normalized()
    u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); v = d.cross(u)
    ra = [a + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r for k in range(seg)]
    rb = [p + (b - a) for p in ra]
    for k in range(seg):
        face([ra[k], ra[(k + 1) % seg], rb[(k + 1) % seg], rb[k]], name, smooth=True)

def lathe(o, prof, seg, name_of, yaw=0):
    rings = []
    for r, z in prof:
        rings.append([o + Vector((0, 0, z))] if r == 0 else
                     [o + Vector((r * math.cos(yaw + 2 * math.pi * k / seg), r * math.sin(yaw + 2 * math.pi * k / seg), z)) for k in range(seg)])
    for a in range(len(rings) - 1):
        A, B = rings[a], rings[a + 1]; nm = name_of(a)
        for k in range(seg):
            k2 = (k + 1) % seg
            if len(A) == 1: pts = [A[0], B[k2], B[k]]
            elif len(B) == 1: pts = [A[k], A[k2], B[0]]
            else: pts = [A[k], A[k2], B[k2], B[k]]
            face(pts, nm, smooth=True)

# =====================================================================================================
W2, DEP, ZS = 3.75, 4.5, 0.18       # demi-largeur, profondeur, dessus du trottoir
ZW = 3.95                            # haut des murs (sous la couvertine)
TH = 0.25                            # épaisseur des murs
WH = ZW - ZS                         # hauteur de mur texturée

def wall_uv(u_m, z, span=7.5):
    return (u_m / span, (z - ZS) / 3.67)

# ---------- trottoir (dalle 18 cm, pavés dessus, bordure) ----------
SX0, SX1, SY0, SY1 = -4.66, 3.98, -1.6, 4.8
face([(SX0, SY0, ZS), (SX1, SY0, ZS), (SX1, SY1, ZS), (SX0, SY1, ZS)], 'paving',
     [(0, 0), (1, 0), (1, 1), (0, 1)])
for (a, b) in (((SX0, SY0), (SX1, SY0)), ((SX1, SY0), (SX1, SY1)), ((SX1, SY1), (SX0, SY1)), ((SX0, SY1), (SX0, SY0))):
    L = math.dist(a, b)
    quad(Vector((*a, 0)), Vector((*b, 0)), Vector((*b, ZS)), Vector((*a, ZS)), 'paving', 0, L / 8.4, 0, .03)

# ---------- murs ----------
# façade : grille de cellules, ouvertures sautées
XB = [-W2, -2.14, -0.83, -0.53, 0.54, 0.62, 1.50, 2.01, 3.46, W2]
ZB = [ZS, 1.28, 2.49, 2.76, ZW]
OPEN = [(-2.14, -0.83, 1.28, 2.49), (-0.53, 1.50, ZS, 2.49), (2.01, 3.46, ZS, 2.76)]
def is_open(x0, x1, z0, z1):
    return any(x0 >= a - 1e-6 and x1 <= b + 1e-6 and z0 >= c - 1e-6 and z1 <= d + 1e-6 for a, b, c, d in OPEN)
for i in range(len(XB) - 1):
    for j in range(len(ZB) - 1):
        x0, x1, z0, z1 = XB[i], XB[i + 1], ZB[j], ZB[j + 1]
        if is_open(x0, x1, z0, z1): continue
        s0, t0 = wall_uv(x0 + W2, z0); s1, t1 = wall_uv(x1 + W2, z1)
        quad(Vector((x0, 0, z0)), Vector((x1, 0, z0)), Vector((x1, 0, z1)), Vector((x0, 0, z1)), 'wall', s0, s1, t0, t1)
# tableaux des ouvertures (épaisseur du mur)
for (a, b, c, d) in OPEN:
    for x, sgn in ((a, 1), (b, -1)):
        s, _ = wall_uv(x + W2, c)
        p = [Vector((x, 0, c)), Vector((x, TH, c)), Vector((x, TH, d)), Vector((x, 0, d))]
        if sgn < 0: p = [p[1], p[0], p[3], p[2]]
        face(p, 'wall', [(s, wall_uv(0, c)[1]), (s + .01, wall_uv(0, c)[1]), (s + .01, wall_uv(0, d)[1]), (s, wall_uv(0, d)[1])])
    s0, _ = wall_uv(a + W2, d); s1, _ = wall_uv(b + W2, d)
    quad(Vector((a, TH, d)), Vector((b, TH, d)), Vector((b, 0, d)), Vector((a, 0, d)), 'wall', s0, s1, .6, .62)   # linteau
# côtés et arrière (pleins ; fenêtres posées devant)
def plain_wall(p0, p1, length, s_off):
    quad(Vector((*p0, ZS)), Vector((*p1, ZS)), Vector((*p1, ZW)), Vector((*p0, ZW)), 'wall',
         s_off, s_off + length / 7.5, 0, WH / 3.67)
plain_wall((W2, 0), (W2, DEP), DEP, 0.05)
plain_wall((W2, DEP), (-W2, DEP), 7.5, 0.0)
plain_wall((-W2, DEP), (-W2, 0), DEP, 0.4)
# acrotère : faces intérieures + toit
ZR = ZW - 0.32
for (p0, p1) in (((-W2 + TH, TH), (W2 - TH, TH)), ((W2 - TH, TH), (W2 - TH, DEP - TH)),
                 ((W2 - TH, DEP - TH), (-W2 + TH, DEP - TH)), ((-W2 + TH, DEP - TH), (-W2 + TH, TH))):
    quad(Vector((*p1, ZR)), Vector((*p0, ZR)), Vector((*p0, ZW)), Vector((*p1, ZW)), 'wall', .1, .1 + math.dist(p0, p1) / 7.5, .8, .88)
face([(-W2 + TH, TH, ZR), (W2 - TH, TH, ZR), (W2 - TH, DEP - TH, ZR), (-W2 + TH, DEP - TH, ZR)], 'roof')
# couvertine (débord 4 cm)
o = 0.04
for (x0, x1, y0, y1) in ((-W2 - o, W2 + o, -o, TH), (-W2 - o, W2 + o, DEP - TH, DEP + o),
                         (-W2 - o, -W2 + TH, TH, DEP - TH), (W2 - TH, W2 + o, TH, DEP - TH)):
    box(x0, x1, y0, y1, ZW, ZW + 0.13, {'front': 'cap', 'back': 'cap', 'left': 'cap', 'right': 'cap', 'top': 'cap', 'bottom': 'cap'}, bottom=True)

# ---------- vitrine (gauche) : fond de produits, cadre bleu, comptoir ----------
VX0, VX1, VZ0, VZ1 = -2.14, -0.83, 1.28, 2.49
quad(Vector((VX0, .55, VZ0)), Vector((VX1, .55, VZ0)), Vector((VX1, .55, VZ1)), Vector((VX0, .55, VZ1)), 'window_in')
quad(Vector((VX0, TH, VZ0)), Vector((VX1, TH, VZ0)), Vector((VX1, .55, VZ0)), Vector((VX0, .55, VZ0)), 'sw_shelf')
quad(Vector((VX0, .55, VZ1)), Vector((VX1, .55, VZ1)), Vector((VX1, TH, VZ1)), Vector((VX0, TH, VZ1)), 'sw_interior_dark')
for x, sgn in ((VX0, 1), (VX1, -1)):
    p = [Vector((x, .55, VZ0)), Vector((x, TH, VZ0)), Vector((x, TH, VZ1)), Vector((x, .55, VZ1))]
    if sgn < 0: p = [p[1], p[0], p[3], p[2]]
    face(p, 'blue_wood', [(0, 0), (1, 0), (1, 1), (0, 1)])
for (a, b) in (((VX0, -0.02, VZ1), (VX1, -0.02, VZ1)), ((VX0, -0.02, VZ0), (VX0, -0.02, VZ1)), ((VX1, -0.02, VZ0), (VX1, -0.02, VZ1))):
    bar(a, b, 0.08, 'blue_wood')
box(VX0 - .06, VX1 + .06, -0.34, TH + .3, VZ0 - .05, VZ0, 'sw_shelf', bottom=True)          # comptoir
for x in (VX0 + .15, VX1 - .15):                                                              # équerres
    bar((x, -0.25, VZ0 - .07), (x, 0, VZ0 - .07), .03, 'sw_black'); bar((x, -0.01, VZ0 - .4), (x, -0.01, VZ0 - .07), .03, 'sw_black')
for k, x in enumerate((-2.0, -1.86)):                                                          # bocaux de bonbons
    cyl((x, -0.12), .065, VZ0, VZ0 + .2, 10, 'chips'); cyl((x, -0.12), .07, VZ0 + .2, VZ0 + .24, 10, 'sw_fridge_red')
for k, x in enumerate((-1.62, -1.45, -1.28, -1.1)):                                            # boîtes sur le comptoir
    box(x, x + .14, -0.2, -0.06, VZ0, VZ0 + random.uniform(.08, .16), {'front': 'chips', 'other': 'sw_blue_paint'})

# ---------- porte + frigo : petite pièce intérieure ----------
DX0, DX1, DZ1, BACK = -0.53, 1.50, 2.49, 1.7
quad(Vector((DX0, TH, ZS + .001)), Vector((DX1, TH, ZS + .001)), Vector((DX1, BACK, ZS + .001)), Vector((DX0, BACK, ZS + .001)), 'sw_floor_in')
quad(Vector((DX0, BACK, DZ1)), Vector((DX1, BACK, DZ1)), Vector((DX1, TH, DZ1)), Vector((DX0, TH, DZ1)), 'sw_interior_dark')
quad(Vector((DX0, BACK, ZS)), Vector((0.54, BACK, ZS)), Vector((0.54, BACK, DZ1)), Vector((DX0, BACK, DZ1)), 'door_in')
quad(Vector((0.54, BACK, ZS)), Vector((DX1, BACK, ZS)), Vector((DX1, BACK, DZ1)), Vector((0.54, BACK, DZ1)), 'door_in', 1, 0)
quad(Vector((DX0, BACK, ZS)), Vector((DX0, TH, ZS)), Vector((DX0, TH, DZ1)), Vector((DX0, BACK, DZ1)), 'door_in', .05, .55, 0, 1)
quad(Vector((DX1, TH, ZS)), Vector((DX1, BACK, ZS)), Vector((DX1, BACK, DZ1)), Vector((DX1, TH, DZ1)), 'door_in', .45, .95, 0, 1)
box(-0.05, 0.5, 0.95, 1.4, ZS, 0.75, {'front': 'carton', 'top': 'sw_carton_side', 'other': 'sw_carton_side'})   # sacs / cartons
box(0.1, 0.5, 1.0, 1.4, 0.75, 1.05, {'front': 'carton', 'top': 'sw_carton_side', 'other': 'sw_carton_side'})
box(DX0 + .02, DX0 + .06, TH + .02, TH + 1.0, ZS + .02, DZ1 - .04, 'blue_wood')                # battant ouvert vers l'intérieur
box(-0.25, 0.3, 1.6, 1.64, DZ1 - .06, DZ1 - .02, 'sw_white')                                   # néon
# cadre bleu et poteaux
for (a, b) in (((-0.83, -0.03, ZS), (-0.83, -0.03, DZ1)), ((-0.53, -0.03, ZS), (-0.53, -0.03, DZ1)), ((0.58, -0.03, ZS), (0.58, -0.03, DZ1)),
               ((1.5, -0.03, ZS), (1.5, -0.03, DZ1)), ((-0.83, -0.03, DZ1), (1.5, -0.03, DZ1))):
    bar(a, b, .08, 'blue_wood')
box(-0.81, -0.55, -0.07, -0.02, ZS, DZ1, 'blue_wood')                                          # trumeau bleu entre vitrine et porte
quad(Vector((-0.80, -0.09, 1.45)), Vector((-0.56, -0.09, 1.45)), Vector((-0.56, -0.09, 2.3)), Vector((-0.80, -0.09, 2.3)), 'chips')  # chips suspendues
# frigo
FX0, FX1 = 0.66, 1.44
box(FX0, FX1, -0.08, 0.7, ZS, ZS + 2.17, {'front': 'fridge', 'top': 'sw_black', 'other': 'sw_black'})

# ---------- rideau métallique ----------
RX0, RX1, RZ1 = 2.01, 3.46, 2.76
quad(Vector((RX0, .06, ZS)), Vector((RX1, .06, ZS)), Vector((RX1, .06, RZ1)), Vector((RX0, .06, RZ1)), 'shutter')
for x in (RX0 + .03, RX1 - .03):
    box(x - .03, x + .03, 0.0, .1, ZS, RZ1, 'sw_metal_grey')

# ---------- enseigne ----------
EX0, EX1, EZ0, EZ1 = -3.02, 2.49, 3.07, 3.93
box(EX0, EX1, -0.12, -0.02, EZ0, EZ1, {'front': 'sign', 'other': 'sw_sign_gold'}, bottom=True)
for x in (EX0 + .4, EX1 - .4):
    bar((x, -0.02, EZ0 + .1), (x, 0, EZ0 + .1), .04, 'sw_black'); bar((x, -0.02, EZ1 - .1), (x, 0, EZ1 - .1), .04, 'sw_black')

# ---------- store rayé (pente + lambrequin festonné), dessus et dessous ----------
AX0, AX1, AZT, AZB, AD = -3.22, 1.93, 3.01, 2.62, -1.0
quad(Vector((AX0, AD, AZB)), Vector((AX1, AD, AZB)), Vector((AX1, -0.02, AZT)), Vector((AX0, -0.02, AZT)), 'awning')
quad(Vector((AX1, AD, AZB - .005)), Vector((AX0, AD, AZB - .005)), Vector((AX0, -0.02, AZT - .005)), Vector((AX1, -0.02, AZT - .005)), 'awning', 1, 0)
n = 26; VH, DIP = 0.17, 0.05
for i in range(n):
    xa, xb = AX0 + (AX1 - AX0) * i / n, AX0 + (AX1 - AX0) * (i + 1) / n
    sa, sb = i / n, (i + 1) / n
    pts_b = []
    for k in range(5):
        f = k / 4; pts_b.append((xa + (xb - xa) * f, AZB - VH + DIP * (1 - math.sin(math.pi * f))))
    top = [(xb, AZB), (xa, AZB)]
    poly = [Vector((x, AD, z)) for x, z in pts_b] + [Vector((x, AD, z)) for x, z in top]
    st = [(sa + (sb - sa) * k / 4, (z - (AZB - VH)) / VH) for k, (x, z) in enumerate(pts_b)] + [(sb, 1), (sa, 1)]
    face(poly, 'valance', st)
    face(list(reversed([p + Vector((0, .004, 0)) for p in poly])), 'valance', list(reversed(st)))
for x in (AX0 + .05, AX1 - .05):   # bras
    tube((x, 0, 2.2), (x, AD + .05, AZB - .01), .018, 6, 'sw_black')
    box(x - .04, x + .04, -.02, 0, 2.14, 2.26, 'sw_black')

# ---------- panneau d'affichage ----------
box(1.58, 2.46, -0.1, -0.06, 0.91, 2.26, {'front': 'board', 'other': 'sw_sign_gold'}, bottom=True)

# ---------- lampe col-de-cygne ----------
bar((2.75, 0, 3.3), (2.75, -0.32, 3.3), .03, 'sw_lamp'); box(2.7, 2.8, -0.02, 0, 3.22, 3.38, 'sw_lamp')
lathe(Vector((2.75, -0.36, 3.12)), [(0, 0), (.13, 0.0), (.08, .1), (.03, .18), (0, .19)], 10, lambda a: 'sw_lamp')

# ---------- tuyaux / câbles ----------
cyl((0, -0.04, 3.68), .022, -W2 + .05, -2.95, 6, 'sw_black', cap=False, axis='x')
cyl((0, -0.04, 3.55), .016, 2.55, W2 - .05, 6, 'sw_black', cap=False, axis='x')
cyl((-3.6, -0.04), .022, 0.6, 3.68, 6, 'sw_black', cap=False)
cyl((3.66, -0.04), .016, 2.2, 3.55, 6, 'sw_black', cap=False)

# ---------- climatiseur (mur gauche) ----------
box(-4.08, -W2, 0.35, 1.2, 2.78, 3.38, {'left': 'ac_fan', 'other': 'sw_ac_white'}, bottom=True)
for y in (0.45, 1.1):
    bar((-4.05, y, 2.74), (-W2, y, 2.74), .03, 'sw_black')

# ---------- fenêtres à barreaux ----------
def window(axis_pt, along, normal, w, z0, z1):
    """Fenêtre sur un mur : cadre, vitre sombre en retrait, barreaux. along/normal = vecteurs unitaires (x,y)."""
    c = Vector((*axis_pt, 0)); A = Vector((*along, 0)); N = Vector((*normal, 0))
    P = lambda u, z, d: c + A * u + N * d + Vector((0, 0, z))
    face([P(-w / 2, z0, -0.08), P(w / 2, z0, -0.08), P(w / 2, z1, -0.08), P(-w / 2, z1, -0.08)], 'sw_dark_glass')
    for (u0, u1, za, zb) in ((-w / 2 - .06, w / 2 + .06, z0 - .06, z0), (-w / 2 - .06, w / 2 + .06, z1, z1 + .06),
                             (-w / 2 - .06, -w / 2, z0, z1), (w / 2, w / 2 + .06, z0, z1)):
        face([P(u0, za, .015), P(u1, za, .015), P(u1, zb, .015), P(u0, zb, .015)], 'sw_grille_rust')
    nb = 6
    for k in range(nb):
        u = -w / 2 + w * (k + .5) / nb
        face([P(u - .012, z0, .03), P(u + .012, z0, .03), P(u + .012, z1, .03), P(u - .012, z1, .03)], 'sw_grille_rust')
    for z in (z0 + (z1 - z0) / 3, z0 + 2 * (z1 - z0) / 3):
        face([P(-w / 2, z - .012, .035), P(w / 2, z - .012, .035), P(w / 2, z + .012, .035), P(-w / 2, z + .012, .035)], 'sw_grille_rust')
window((-W2, 1.75), (0, -1), (-1, 0), 0.7, 1.6, 2.6)
window((W2, 2.35), (0, 1), (1, 0), 0.7, 1.6, 2.6)
window((2.05, DEP), (-1, 0), (0, 1), 0.7, 1.6, 2.6)
# grille d'aération arrière
c = (-2.4, DEP)
face([(-2.2, DEP + .01, 3.3), (-2.6, DEP + .01, 3.3), (-2.6, DEP + .01, 3.62), (-2.2, DEP + .01, 3.62)], 'sw_dark_glass')
for k in range(5):
    z = 3.33 + k * .062
    face([(-2.2, DEP + .01, z), (-2.6, DEP + .01, z), (-2.6, DEP + .05, z + .035), (-2.2, DEP + .05, z + .035)], 'sw_grille_rust')
for x in (-2.2, -2.6):
    bar((x, DEP + .02, 3.3), (x, DEP + .02, 3.62), .025, 'sw_grille_rust')

# ---------- toit : antenne, chauffe-eau ----------
bar((-2.9, 0.7, ZR), (-2.9, 0.7, ZR + 1.7), .035, 'sw_metal_grey')
bar((-3.6, 0.7, ZR + 1.55), (-2.2, 0.7, ZR + 1.55), .02, 'sw_metal_grey')
for k in range(7):
    x = -3.5 + k * 0.2; bar((x, 0.55, ZR + 1.55), (x, 0.85, ZR + 1.55), .012, 'sw_metal_grey')
bar((-3.3, 0.7, ZR + 1.3), (-2.5, 0.7, ZR + 1.3), .015, 'sw_metal_grey')
cyl((0, 2.6, ZR + .55), .28, 0.6, 1.6, 12, 'sw_tank', axis='x')
for x in (0.75, 1.45):
    bar((x, 2.4, ZR), (x, 2.4, ZR + .3), .04, 'sw_metal_grey'); bar((x, 2.8, ZR), (x, 2.8, ZR + .3), .04, 'sw_metal_grey')
    bar((x, 2.4, ZR + .3), (x, 2.8, ZR + .3), .04, 'sw_metal_grey')

# =====================================================================================================
# objets devant la boutique
GAS = [(0.0, 0.0), (0.14, 0.0), (0.14, 0.04), (0.15, 0.07), (0.15, 0.40), (0.13, 0.46), (0.08, 0.50), (0.03, 0.52),
       (0.02, 0.56), (0.0, 0.56)]
def gas_bottle(x, y, z, col):
    lathe(Vector((x, y, z)), GAS, 12, lambda a: 'sw_brass' if a >= 7 else col, random.uniform(0, 6.3))
    cyl((x, y), .085, z + .5, z + .58, 10, 'sw_metal_grey', cap=False)

def yellow_cage(x0, x1, y0, y1, z0, h):
    t = .035; Y = 'sw_cage_yellow'
    for x in (x0, x1):
        for y in (y0, y1): bar((x, y, z0), (x, y, z0 + h), t, Y)
    for z in (z0, z0 + h):
        bar((x0, y0, z), (x1, y0, z), t, Y); bar((x0, y1, z), (x1, y1, z), t, Y)
        bar((x0, y0, z), (x0, y1, z), t, Y); bar((x1, y0, z), (x1, y1, z), t, Y)
    bar(((x0 + x1) / 2, y0, z0), ((x0 + x1) / 2, y0, z0 + h), t, Y)
    nb = int((x1 - x0) / .11)
    for k in range(1, nb):
        x = x0 + (x1 - x0) * k / nb
        bar((x, y0, z0), (x, y0, z0 + h), .014, Y); bar((x, y1, z0), (x, y1, z0 + h), .014, Y)
    nb = int((y1 - y0) / .11)
    for k in range(1, nb):
        y = y0 + (y1 - y0) * k / nb
        bar((x0, y, z0), (x0, y, z0 + h), .014, Y); bar((x1, y, z0), (x1, y, z0 + h), .014, Y)
    face([(x0, y0, z0 + .02), (x1, y0, z0 + .02), (x1, y1, z0 + .02), (x0, y1, z0 + .02)], 'sw_metal_grey')
    bar((x0, y0 - .01, z0 + h / 2), (x1, y0 - .01, z0 + h / 2), .02, Y)

CX0, CX1, CY0, CY1 = -4.28, -2.58, -0.82, -0.14
zc = ZS + 0.11
for (x, y) in ((CX0 + .1, CY0 + .1), (CX1 - .1, CY0 + .1), (CX0 + .1, CY1 - .1), (CX1 - .1, CY1 - .1)):   # roulettes
    cyl((0, y, ZS + .055), .055, x - .02, x + .02, 8, 'sw_rubber', axis='x')
    bar((x, y, ZS + .06), (x, y, zc), .02, 'sw_metal_grey')
cols = [['sw_bottle_orange', 'sw_bottle_orange', 'sw_bottle_orange', 'sw_bottle_yellow'],
        ['sw_bottle_orange', 'sw_bottle_orange', 'sw_bottle_green', 'sw_bottle_yellow']]
for tier in range(2):
    z = zc + tier * 0.80
    yellow_cage(CX0, CX1, CY0, CY1, z, 0.78)
    for k in range(4):
        x = CX0 + (CX1 - CX0) * (k + .5) / 4
        gas_bottle(x + random.uniform(-.02, .02), (CY0 + CY1) / 2 - .12, z + .03, cols[tier][k])
        gas_bottle(x + random.uniform(-.02, .02), (CY0 + CY1) / 2 + .16, z + .03, cols[tier][(k + 1) % 4])
box(-3.55, -3.0, -0.7, -0.25, zc + 1.6, zc + 1.88, {'front': 'carton', 'other': 'sw_carton_side'})

def crate(x0, y0, w, d, z0, h, name, fill=None, fill_h=.04):
    sk = {'front': name, 'back': name, 'left': name, 'right': name, 'top': 'sw_black', 'bottom': 'sw_black'}
    t = .02
    box(x0, x0 + w, y0, y0 + t, z0, z0 + h, sk); box(x0, x0 + w, y0 + d - t, y0 + d, z0, z0 + h, sk)
    box(x0, x0 + t, y0, y0 + d, z0, z0 + h, sk); box(x0 + w - t, x0 + w, y0, y0 + d, z0, z0 + h, sk)
    face([(x0 + t, y0 + t, z0 + .03), (x0 + w - t, y0 + t, z0 + .03), (x0 + w - t, y0 + d - t, z0 + .03), (x0 + t, y0 + d - t, z0 + .03)], 'sw_crate' if False else 'sw_interior_dark')
    if fill:
        zf = z0 + h - .03; c = Vector((x0 + w / 2, y0 + d / 2, zf + fill_h))
        q = [Vector((x0 + t, y0 + t, zf)), Vector((x0 + w - t, y0 + t, zf)), Vector((x0 + w - t, y0 + d - t, zf)), Vector((x0 + t, y0 + d - t, zf))]
        st = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for i in range(4):   # petit tas
            face([q[i], q[(i + 1) % 4], c], fill, [st[i], st[(i + 1) % 4], (.5, .5)])

# pile de caisses rouges + carton
crate(-2.55, -0.62, 0.58, 0.42, ZS, 0.3, 'crate_red')
crate(-2.55, -0.62, 0.58, 0.42, ZS + .3, 0.3, 'crate_red')
box(-2.52, -2.0, -0.6, -0.22, ZS + .6, ZS + .86, {'front': 'carton', 'other': 'sw_carton_side'})
crate(-2.55, -0.62, 0.58, 0.42, ZS + .86, 0.3, 'crate_red')
for k in range(6):   # goulots dans la caisse du haut
    for j in range(3):
        cyl((-2.48 + k * .085, -0.55 + j * .13), .025, ZS + 1.0, ZS + 1.22, 6, 'sw_dark_glass')
# caisses de fruits devant la vitrine
crate(-1.9, -0.7, 0.58, 0.42, ZS, 0.3, 'crate_blue', 'oranges', .06)
crate(-1.28, -0.66, 0.55, 0.4, ZS, 0.28, 'crate_blue', 'potatoes', .05)
crate(-0.69, -0.7, 0.58, 0.42, ZS, 0.3, 'crate_yellow', 'pink', .05)
# eau minérale (2 x 4 bouteilles de 1,5 L) + caisse rouge
for i in range(4):
    for j in range(3):
        x, y = 1.56 + i * .105, -0.52 + j * .105
        cyl((x, y), .048, ZS, ZS + .3, 8, 'sw_water'); lathe(Vector((x, y, ZS + .3)), [(.048, 0), (.02, .05), (0, .05)], 8, lambda a: 'sw_water')
        cyl((x, y), .016, ZS + .35, ZS + .38, 6, 'sw_water_cap')
crate(2.02, -0.5, 0.4, 0.32, ZS, 0.3, 'crate_red')
# sac poubelle
o = Vector((-4.5, -0.45, ZS)); r = .2
ico = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
for v in ico['verts']:
    k = random.uniform(.85, 1.12); v.co.x *= k; v.co.y *= k * random.uniform(.9, 1.1)
    v.co.z = v.co.z * 1.2 + r * 1.15
    if v.co.z < .02: v.co.z = 0
    v.co += o
for f in {f for v in ico['verts'] for f in v.link_faces}:
    f.smooth = True
    for l in f.loops: l[UV].uv = uv_of('sw_bag', .5, .5)
lathe(o + Vector((0, 0, r * 2.35)), [(0.0, 0.0), (.05, 0.0), (.02, .1), (.04, .16), (0, .17)], 8, lambda a: 'sw_bag')

# =====================================================================================================
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
me = bpy.data.meshes.new('hanout'); bm.normal_update(); bm.to_mesh(me); bm.free()
M = bpy.data.materials.new('hanout_atlas'); M.use_nodes = True
bsdf = M.node_tree.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.85
tex = M.node_tree.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(os.path.join(ROOT, 'assets/hanout/atlas.jpg'))
M.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
me.materials.append(M)
obj = bpy.data.objects.new('hanout', me); sc.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='JPEG', use_selection=True)
tris = sum(len(p.vertices) - 2 for p in me.polygons)
print('written', out, os.path.getsize(out) // 1024, 'ko', 'tris', tris)

if render_dir:
    os.makedirs(render_dir, exist_ok=True)
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = 1400, 1000
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(40), 0, math.radians(-25))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    views = (('heros', (-8.2, -8.6, 3.6), (-0.4, 0.6, 1.8), 33), ('face', (0, -16, 2.2), (0, 0, 2.1), 30),
             ('arriere', (-5, 13, 3.2), (0, 2.2, 1.9), 30), ('oblique', (6.5, -10.5, 4.2), (0.3, 0.5, 1.6), 30),
             ('aerien', (-9, -10, 10), (0, 1.8, 1.5), 30), ('detail', (-1.2, -3.6, 1.7), (-0.6, 0.3, 1.5), 28))
    for name, eye, look, lens in views:
        cam.location = eye; cam.data.lens = lens
        cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(render_dir, f'hanout_{name}.png'); bpy.ops.render.render(write_still=True)
