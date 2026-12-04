# Café moderne (planche de l'utilisateur tools/cafe_moderne/reference.png) — modèle de jeu réutilisable.
# 3 matériaux : cafe_atlas (opaque), cafe_lumieres (émissif : intérieur éclairé, lettres, spots, appliques),
# cafe_feuillage (découpe alpha). Atlas fait par prepare.py.
#   blender -b --python tools/cafe_moderne/build.py -- assets/cafe_moderne/cafe_moderne.glb [render_dir]
# Repère : Z haut, façade vers -Y, bâtiment x -4,3..4,3, y 0..5 ; z 0 = chaussée, dessus du trottoir 0,18.
# Cotes lues sur la vue de face (59,3 px/m : x = (px - 1242) / 59,3 ; z = 0,18 + (258 - py) / 59,3).
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = argv[0] if argv else os.path.join(ROOT, 'assets/cafe_moderne/cafe_moderne.glb')
render_dir = argv[1] if len(argv) > 1 else None
random.seed(4)
AT = json.load(open(os.path.join(HERE, 'atlas.json'))); RECTS, AS = AT['rects'], AT['size']

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bm = bmesh.new(); UV = bm.loops.layers.uv.new('UVMap')
LIGHT = {'interior', 'sw_cream_light', 'sw_warm_light'}

def uv_of(name, s, t):
    if name == 'fol': return (s, t)
    x, y, w, h = RECTS[name]; e = 1.5
    s = min(max(s, 0), 1); t = min(max(t, 0), 1)
    return ((x + e + s * (w - 2 * e)) / AS, 1 - (y + e + (1 - t) * (h - 2 * e)) / AS)

def face(pts, name, st=None, smooth=False):
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs); f.smooth = smooth
    f.material_index = 2 if name == 'fol' else 1 if name in LIGHT else 0
    if st is None:
        st = [(0, 0), (1, 0), (1, 1), (0, 1)] if not name.startswith('sw_') and len(pts) == 4 else [(.5, .5)] * len(pts)
    for l, (s, t) in zip(f.loops, st): l[UV].uv = uv_of(name, s, t)
    return f

def quad(p0, p1, p2, p3, name, s0=0, s1=1, t0=0, t1=1):
    return face([Vector(p0), Vector(p1), Vector(p2), Vector(p3)], name, [(s0, t0), (s1, t0), (s1, t1), (s0, t1)])

def box(x0, x1, y0, y1, z0, z1, spec, bottom=False, tile=None):
    """tile = mètres par texture (u, v) : UV proportionnels à la taille (sinon rect entier par face)."""
    g = (lambda k: spec.get(k, spec.get('other', 'sw_black'))) if isinstance(spec, dict) else (lambda k: spec)
    def q(p, k, w, h):
        if tile: quad(*p, g(k), 0, w / tile[0], 0, h / tile[1])
        else: quad(*p, g(k))
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    q(((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), 'front', dx, dz)
    q(((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)), 'back', dx, dz)
    q(((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)), 'left', dy, dz)
    q(((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)), 'right', dy, dz)
    q(((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), 'top', dx, dy)
    if bottom: q(((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)), 'bottom', dx, dy)

def bar(a, b, t, name):
    lo = [min(a[i], b[i]) - t / 2 for i in range(3)]; hi = [max(a[i], b[i]) + t / 2 for i in range(3)]
    box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], name, bottom=True)

def tube(a, b, r, seg, name):
    a, b = Vector(a), Vector(b); d = (b - a).normalized()
    u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); v = d.cross(u)
    ra = [a + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r for k in range(seg)]
    for k in range(seg):
        face([ra[k], ra[(k + 1) % seg], ra[(k + 1) % seg] + (b - a), ra[k] + (b - a)], name, smooth=True)

def poly_tube(pts, r, seg, name):
    for a, b in zip(pts, pts[1:]): tube(a, b, r, seg, name)
    for p in pts[1:-1]:   # rotules aux coudes
        ico = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        for v in ico['verts']: v.co += Vector(p)
        for f in {f for v in ico['verts'] for f in v.link_faces}:
            f.smooth = True; f.material_index = 1 if name in LIGHT else 0
            for l in f.loops: l[UV].uv = uv_of(name, .5, .5)

def cyl(c, r, z0, z1, seg, name, top=None, bottom=None):
    ring = lambda z: [Vector((c[0] + r * math.cos(2 * math.pi * k / seg), c[1] + r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)]
    A, B = ring(z0), ring(z1)
    for k in range(seg):
        face([A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]], name, smooth=True)
    if top: face(B, top)
    if bottom: face(list(reversed(A)), bottom)

# =====================================================================================================
ZS = 0.18
W2, DEP = 4.3, 5.0
ZT = ZS + 3.85                       # haut de l'acrotère / du bandeau
ZF = ZS + 2.66                       # dessous du bandeau
ZG = ZS + 2.24                       # haut du vitrage
GY = 0.12                            # plan du vitrage (en retrait)
XG0, XG1 = -3.69, 3.71               # vitrage de façade
BASE = 0.6                           # soubassement anthracite
ST = (6.0, 3.0)                      # rect 'stone' = 6 x 3 m
s = lambda name, **k: name

def stone_wall(p0, p1, z0, z1, u0=0.0):
    """Mur en pierre (u en mètres le long du mur) avec soubassement anthracite."""
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0)); L = (p1 - p0).length
    zb = max(z0, ZS + BASE)
    if z0 < zb:
        quad(p0 + Vector((0, 0, z0)), p1 + Vector((0, 0, z0)), p1 + Vector((0, 0, zb)), p0 + Vector((0, 0, zb)), 'anth', u0 / 4, (u0 + L) / 4, 0, (zb - z0) / 2)
    if z1 > zb:
        quad(p0 + Vector((0, 0, zb)), p1 + Vector((0, 0, zb)), p1 + Vector((0, 0, z1)), p0 + Vector((0, 0, z1)), 'stone',
             (u0 % 6) / 6, (u0 % 6 + L) / 6, (zb - ZS) / 3, (z1 - ZS) / 3)

# ---------- trottoir ----------
SX0, SX1, SY0, SY1 = -6.0, 5.6, -4.4, 5.5
face([(SX0, SY0, ZS), (SX1, SY0, ZS), (SX1, SY1, ZS), (SX0, SY1, ZS)], 'pavers', [(0, 0), (1, 0), (1, .99), (0, .99)])
for a, b in (((SX0, SY0), (SX1, SY0)), ((SX1, SY0), (SX1, SY1)), ((SX1, SY1), (SX0, SY1)), ((SX0, SY1), (SX0, SY0))):
    quad((*a, 0), (*b, 0), (*b, ZS), (*a, ZS), 'pavers', 0, math.dist(a, b) / 11.6, 0, .02)

# ---------- murs ----------
ZC = ZT - 0.3                        # couvertine anthracite (bande haute des côtés / arrière)
# pilastres de façade
for (x0, x1) in ((-W2, XG0), (XG1, W2)):
    stone_wall((x0, 0), (x1, 0), ZS, ZF, x0 + W2)
    for x, sgn in ((x0, -1), (x1, 1)):
        if abs(x) < W2 - .01:        # retour du pilastre vers le vitrage
            p = [(x, 0, ZS), (x, GY, ZS), (x, GY, ZF), (x, 0, ZF)]
            if sgn < 0: p = [p[1], p[0], p[3], p[2]]
            quad(*p, 'stone', 0, .02, 0, .9)
# côtés : retour vitré près de la façade (y 0..0.75) puis pierre
for x, sgn in ((-W2, -1), (W2, 1)):
    a, b = ((x, DEP), (x, 0.75)) if sgn < 0 else ((x, 0.75), (x, DEP))
    stone_wall(a, b, ZS, ZC, 0.0 if sgn < 0 else 1.3)
    zc = [(x, DEP, ZC), (x, 0.6, ZC), (x, 0.6, ZT), (x, DEP, ZT)]
    if sgn > 0: zc = [zc[1], zc[0], zc[3], zc[2]]
    quad(*zc, 'anth', 0, (DEP - .6) / 4, 0, .15)
    # vitrage du retour
    p = [(x, 0.75, ZS), (x, 0.0, ZS), (x, 0.0, ZF), (x, 0.75, ZF)]
    if sgn > 0: p = [p[1], p[0], p[3], p[2]]
    quad(*p, 'sw_glass_dark')
    for y in (0.02, 0.73): bar((x + sgn * .01, y, ZS), (x + sgn * .01, y, ZF), .05, 'sw_black')
    bar((x + sgn * .01, 0.02, ZS + 1.1), (x + sgn * .01, 0.73, ZS + 1.1), .04, 'sw_black')
# arrière
stone_wall((W2, DEP), (-W2, DEP), ZS, ZC, 0.5)
quad((W2, DEP, ZC), (-W2, DEP, ZC), (-W2, DEP, ZT), (W2, DEP, ZT), 'anth', 0, 8.6 / 4, 0, .15)
# acrotère intérieur + toit + couvertine
ZR = ZT - 0.35
for p0, p1 in (((-W2 + .2, .6), (W2 - .2, .6)), ((W2 - .2, .6), (W2 - .2, DEP - .2)), ((W2 - .2, DEP - .2), (-W2 + .2, DEP - .2)), ((-W2 + .2, DEP - .2), (-W2 + .2, .6))):
    quad((*p1, ZR), (*p0, ZR), (*p0, ZT), (*p1, ZT), 'anth', 0, math.dist(p0, p1) / 4, 0, .17)
face([(-W2 + .2, .6, ZR), (W2 - .2, .6, ZR), (W2 - .2, DEP - .2, ZR), (-W2 + .2, DEP - .2, ZR)], 'roof', [(0, 0), (.9, 0), (.9, .5), (0, .5)])
for x0, x1, y0, y1 in ((-W2 - .03, W2 + .03, DEP - .2, DEP + .03), (-W2 - .03, -W2 + .2, .6, DEP - .2), (W2 - .2, W2 + .03, .6, DEP - .2)):
    box(x0, x1, y0, y1, ZT, ZT + .05, 'sw_anth', bottom=True)
box(1.2, 1.6, 3.6, 4.0, ZR, ZR + .7, 'sw_anth'); box(1.15, 1.65, 3.55, 4.05, ZR + .7, ZR + .76, 'sw_anth', bottom=True)   # conduit
box(-3.4, -2.5, 3.6, 4.0, ZR, ZR + .65, {'front': 'ac', 'other': 'sw_white'})                                              # clim de toit

# ---------- bandeau (anthracite + bardage bois), sous-face avec spots ----------
FY0, FY1, FX0, FX1, XW = -0.6, 0.6, -4.5, 4.5, 1.74
quad((FX0, FY0, ZF), (XW, FY0, ZF), (XW, FY0, ZT), (FX0, FY0, ZT), 'anth', 0, (XW - FX0) / 4, 0, (ZT - ZF) / 2)
quad((XW, FY0, ZF), (FX1, FY0, ZF), (FX1, FY0, ZT), (XW, FY0, ZT), 'wood', 0, 1, 0, 1)
quad((FX1, FY0, ZF), (FX1, FY1, ZF), (FX1, FY1, ZT), (FX1, FY0, ZT), 'wood', 0, (FY1 - FY0) / 2.75, 0, 1)
quad((FX0, FY1, ZF), (FX0, FY0, ZF), (FX0, FY0, ZT), (FX0, FY1, ZT), 'anth', 0, .3, 0, .6)
quad((FX0, FY1, ZF), (FX1, FY1, ZF), (FX1, FY0, ZF), (FX0, FY0, ZF), 'sw_anth')                  # sous-face
quad((FX0, FY0, ZT), (FX1, FY0, ZT), (FX1, FY1, ZT), (FX0, FY1, ZT), 'sw_anth')                  # dessus
quad((FX1, FY1, ZF), (FX0, FY1, ZF), (FX0, FY1, ZC), (FX1, FY1, ZC), 'sw_anth')                  # dos (au-dessus du toit)
for x in (-3.4, -1.7, 0.0, 1.7, 3.4):
    c = Vector((x, -0.25, ZF - .002))
    face([c + Vector((.07 * math.cos(a), .07 * math.sin(a), 0)) for a in [-2 * math.pi * k / 10 for k in range(10)]], 'sw_warm_light')
# vitrage haut (imposte) entre vitrage et bandeau
quad((XG0, GY, ZG), (XG1, GY, ZG), (XG1, GY, ZF), (XG0, GY, ZF), 'sw_anth')

# ---------- lettres « Café » et tasse (relief lumineux) ----------
TEXTS = []
def make_text(body, font, box_):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.font = bpy.data.fonts.load(font)
    cu.extrude = 0.025; cu.size = 1.0; cu.align_x = 'LEFT'
    ob = bpy.data.objects.new('txt', cu); sc.collection.objects.link(ob)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target='MESH')
    me = ob.data; xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    bx0, bx1, bz0, bz1 = box_; k = min((bx1 - bx0) / (x1 - x0), (bz1 - bz0) / (y1 - y0))
    for v in me.vertices:   # plan XY du texte -> plan XZ de la façade, extrusion vers -Y
        X, Y, Z = v.co
        v.co = Vector((bx0 + (X - x0) * k, FY0 - 0.03 - Z, bz0 + (Y - y0) * k))
    TEXTS.append(ob)
make_text('Café', '/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf', (-1.2, 0.85, ZS + 2.80, ZS + 3.70))
# tasse dessinée au trait (comme le pictogramme de la planche)
cx, cz, yv, R = -2.0, ZS + 2.86, FY0 - 0.03, .028
P = lambda x, z: (cx + x, yv, cz + z)
poly_tube([P(.27 * math.cos(t), .42 + .36 * math.sin(t)) for t in [math.pi + math.pi * k / 10 for k in range(11)]], R, 6, 'sw_cream_light')
poly_tube([P(-.3, .42), P(.3, .42)], R, 6, 'sw_cream_light')
poly_tube([P(.27 + .1 * math.cos(t), .3 + .1 * math.sin(t)) for t in [-math.pi / 2 + math.pi * k / 6 for k in range(7)]], R, 6, 'sw_cream_light')
poly_tube([P(-.42, .02), P(-.28, -.04), P(.28, -.04), P(.42, .02)], R, 6, 'sw_cream_light')
for x0 in (-.08, .06):
    poly_tube([P(x0 + .05 * math.sin(k * .9), .52 + k * .055) for k in range(8)], R * .8, 6, 'sw_cream_light')

# ---------- vitrage de façade : intérieur éclairé, menuiseries noires, portes ----------
IY = 0.95
quad((XG0, IY, ZS), (XG1, IY, ZS), (XG1, IY, ZG), (XG0, IY, ZG), 'interior')
quad((XG0, GY, ZS + .002), (XG1, GY, ZS + .002), (XG1, IY, ZS + .002), (XG0, IY, ZS + .002), 'sw_wood_floor')
quad((XG0, IY, ZG), (XG1, IY, ZG), (XG1, GY, ZG), (XG0, GY, ZG), 'sw_ceiling')
quad((XG0, IY, ZS), (XG0, GY, ZS), (XG0, GY, ZG), (XG0, IY, ZG), 'wood', 0, .2, 0, 1)
quad((XG1, GY, ZS), (XG1, IY, ZS), (XG1, IY, ZG), (XG1, GY, ZG), 'wood', 0, .2, 0, 1)
MULL = [-3.69, -2.87, -1.97, -0.79, -0.30, 0.19, 0.98, 1.82, 2.75, 3.71]
for x in MULL:
    bar((x, GY, ZS), (x, GY, ZG), .055, 'sw_black')
for z in (ZS + .03, ZG - .03):
    bar((XG0, GY, z), (XG1, GY, z), .06, 'sw_black')
for x in (-0.79, 0.19):
    pass
for x in (-0.40, -0.19):   # poignées inox des portes
    bar((x, GY - .07, ZS + .8), (x, GY - .07, ZS + 1.75), .025, 'sw_steel')
    for z in (ZS + .85, ZS + 1.7): bar((x, GY - .07, z), (x, GY, z), .015, 'sw_steel')

# ---------- store banne bleu ----------
AX0, AX1 = -4.0, 3.98
box(AX0, AX1, FY0 - .14, FY0, ZF - .16, ZF, 'sw_alu', bottom=True)          # coffre
AY, AZ0, AZ1 = -2.55, ZF - .14, ZS + 2.12
quad((AX0, AY, AZ1), (AX1, AY, AZ1), (AX1, FY0 - .14, AZ0), (AX0, FY0 - .14, AZ0), 'awning', 0, 3, 0, 1)
quad((AX1, AY, AZ1 - .005), (AX0, AY, AZ1 - .005), (AX0, FY0 - .14, AZ0 - .005), (AX1, FY0 - .14, AZ0 - .005), 'awning', 0, 3, 0, 1)
quad((AX0, AY, AZ1 - .2), (AX1, AY, AZ1 - .2), (AX1, AY, AZ1), (AX0, AY, AZ1), 'awning', 0, 3, 0, .3)          # lambrequin
quad((AX1, AY + .004, AZ1 - .2), (AX0, AY + .004, AZ1 - .2), (AX0, AY + .004, AZ1), (AX1, AY + .004, AZ1), 'awning', 0, 3, 0, .3)
box(AX0, AX1, AY - .03, AY + .02, AZ1 - .045, AZ1 - .01, 'sw_white', bottom=True)                            # liseré blanc
box(AX0, AX1, AY - .02, AY + .03, AZ1 - .01, AZ1 + .03, 'sw_alu', bottom=True)                               # barre de charge
for x in (-3.6, -1.2, 1.2, 3.6):                                                                            # bras articulés
    tube((x, FY0 - .1, ZF - .62), (x + .25, -1.6, AZ1 + .02), .022, 6, 'sw_alu')
    tube((x + .25, -1.6, AZ1 + .02), (x, AY + .1, AZ1 - .01), .022, 6, 'sw_alu')
    box(x - .05, x + .05, FY0 - .02, FY0, ZF - .7, ZF - .54, 'sw_alu')

# ---------- appliques murales ----------
def applique(c, normal):
    n = Vector((*normal, 0)); p = Vector(c) + n * .08
    cyl((p.x, p.y), .05, p.z - .12, p.z + .12, 10, 'sw_black', top='sw_warm_light', bottom='sw_warm_light')
    tube(Vector(c), Vector(c) + n * .05, .02, 6, 'sw_black')
applique((-4.0, 0.0, ZS + 1.72), (0, -1)); applique((4.0, 0.0, ZS + 1.72), (0, -1))
applique((-W2, 1.45, ZS + 2.15), (-1, 0)); applique((W2, 1.65, ZS + 2.15), (1, 0))

# ---------- clim (côté gauche), ventelles (côté droit), arrière ----------
box(-W2 - .32, -W2, 2.25, 3.25, ZS + 2.75, ZS + 3.4, {'left': 'ac', 'other': 'sw_white'}, bottom=True)
for y in (2.4, 3.1): bar((-W2 - .3, y, ZS + 2.7), (-W2, y, ZS + 2.7), .03, 'sw_black')
quad((W2 + .01, 3.0, ZS + 1.75), (W2 + .01, 4.3, ZS + 1.75), (W2 + .01, 4.3, ZS + 2.5), (W2 + .01, 3.0, ZS + 2.5), 'louvre', 0, 1, 0, 1)
for x in (2.62, 0.91, -0.83):
    quad((x + .73, DEP + .01, ZS + 2.35), (x - .73, DEP + .01, ZS + 2.35), (x - .73, DEP + .01, ZS + 2.9), (x + .73, DEP + .01, ZS + 2.9), 'rear_win')
quad((-2.2, DEP + .01, ZS), (-3.2, DEP + .01, ZS), (-3.2, DEP + .01, ZS + 2.25), (-2.2, DEP + .01, ZS + 2.25), 'door')

# ---------- terrasse : tables bistrot et chaises en rotin ----------
def R(cx, cy, yaw):
    c, s_ = math.cos(yaw), math.sin(yaw)
    return lambda x, y, z: Vector((cx + x * c - y * s_, cy + x * s_ + y * c, z))

def chair(cx, cy, yaw):
    T = R(cx, cy, yaw); h = ZS + .46; w = .22
    pts = [T(-w, -w, h), T(w, -w, h), T(w, w, h), T(-w, w, h)]
    face(pts, 'rattan'); face([p - Vector((0, 0, .03)) for p in reversed(pts)], 'sw_black')
    for (x, y) in ((-w + .02, -w + .02), (w - .02, -w + .02), (w - .02, w - .02), (-w + .02, w - .02)):
        tube(T(x * 1.08, y * 1.08, ZS), T(x, y, h - .03), .012, 5, 'sw_black')
    arc = [(-.26 * math.cos(a), .02 + .2 * math.sin(a) + .02) for a in [math.radians(20 + 140 * k / 6) for k in range(7)]]
    for k in range(6):   # dossier courbe (rotin des deux côtés)
        (x0, y0), (x1, y1) = arc[k], arc[k + 1]
        a, b = T(x0, y0 + .02, h + .1), T(x1, y1 + .02, h + .1)
        face([a, b, b + Vector((0, 0, .38)), a + Vector((0, 0, .38))], 'rattan', [(k / 6, 0), ((k + 1) / 6, 0), ((k + 1) / 6, .6), (k / 6, .6)])
        face([b, a, a + Vector((0, 0, .38)), b + Vector((0, 0, .38))], 'rattan', [(k / 6, 0), ((k + 1) / 6, 0), ((k + 1) / 6, .6), (k / 6, .6)])
    poly_tube([T(x, y + .02, h + .48) for x, y in arc], .012, 5, 'sw_black')
    for x, y in (arc[0], arc[-1]): tube(T(x, y + .02, h - .02), T(x, y + .02, h + .48), .012, 5, 'sw_black')

def table(cx, cy):
    cyl((cx, cy), .34, ZS + .72, ZS + .75, 16, 'sw_black', top='marble')
    cyl((cx, cy), .03, ZS + .03, ZS + .72, 6, 'sw_black')
    for a in (0, math.pi / 2):
        bar((cx - .25 * math.cos(a), cy - .25 * math.sin(a), ZS + .015), (cx + .25 * math.cos(a), cy + .25 * math.sin(a), ZS + .015), .03, 'sw_black')
    box(cx - .04, cx + .04, cy - .02, cy + .02, ZS + .75, ZS + .85, 'sw_white')
    box(cx + .05, cx + .11, cy - .005, cy + .005, ZS + .75, ZS + .88, 'sw_menu')

TY = -1.45
for tx in (-2.73, 0.81, 3.0):
    table(tx, TY)
    chair(tx - .58, TY, -math.pi / 2 + random.uniform(-.25, .25))
    chair(tx + .58, TY, math.pi / 2 + random.uniform(-.25, .25))

# ---------- jardinières (pot anthracite + touffe en cartes croisées) ----------
def planter(cx, cy, w, h, bush):
    box(cx - w / 2, cx + w / 2, cy - w / 2, cy + w / 2, ZS, ZS + h, {'top': 'sw_soil', 'other': 'sw_pot'})
    box(cx - w / 2 - .02, cx + w / 2 + .02, cy - w / 2 - .02, cy + w / 2 + .02, ZS + h - .04, ZS + h, 'sw_pot', bottom=True)
    z0 = ZS + h - .15
    for k in range(3):
        a = math.pi * k / 3 + .3; d = Vector((math.cos(a), math.sin(a), 0)) * bush / 2
        c = Vector((cx, cy, 0))
        face([c - d + Vector((0, 0, z0)), c + d + Vector((0, 0, z0)), c + d + Vector((0, 0, z0 + bush)), c - d + Vector((0, 0, z0 + bush))], 'fol',
             [(0, 0), (1, 0), (1, 1), (0, 1)])
    hz = z0 + bush * .45
    face([Vector((cx - bush * .45, cy - bush * .45, hz)), Vector((cx + bush * .45, cy - bush * .45, hz)),
          Vector((cx + bush * .45, cy + bush * .45, hz)), Vector((cx - bush * .45, cy + bush * .45, hz))], 'fol',
         [(0, 0), (1, 0), (1, 1), (0, 1)])
planter(-4.05, -0.55, .6, .78, 1.0); planter(4.0, -0.55, .6, .78, 1.0)
planter(-4.9, 0.45, .45, .55, .75); planter(4.85, 0.45, .45, .55, .75)

# =====================================================================================================
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
me = bpy.data.meshes.new('cafe_moderne'); bm.normal_update(); bm.to_mesh(me); bm.free()

img = bpy.data.images.load(os.path.join(ROOT, 'assets/cafe_moderne/atlas.jpg'))
def material(name, emissive=False, foliage=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.join(ROOT, 'assets/cafe_moderne/feuillage.png')) if foliage else img
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .7
    if emissive:
        nt.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
    if foliage:
        r = nt.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
        nt.links.new(t.outputs['Alpha'], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Alpha'])
        m.surface_render_method = 'DITHERED'
    return m
MATS = [material('cafe_atlas'), material('cafe_lumieres', emissive=True), material('cafe_feuillage', foliage=True)]
for m in MATS: me.materials.append(m)
obj = bpy.data.objects.new('cafe_moderne', me); sc.collection.objects.link(obj)

for t in TEXTS:   # lettres : matériau lumineux, UV sur la pastille crème
    t.data.materials.clear()
    for m in MATS: t.data.materials.append(m)
    while t.data.uv_layers: t.data.uv_layers.remove(t.data.uv_layers[0])
    uvl = t.data.uv_layers.new(name='UVMap')
    u = uv_of('sw_cream_light', .5, .5)
    for l in uvl.data: l.uv = u
    for p in t.data.polygons: p.material_index = 1
bpy.ops.object.select_all(action='DESELECT')
for o in [obj] + TEXTS: o.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.object.join()
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='AUTO', use_selection=True)
me = obj.data
print('written', out, os.path.getsize(out) // 1024, 'ko', 'tris', sum(len(p.vertices) - 2 for p in me.polygons), 'mats', len(me.materials))

if render_dir:
    os.makedirs(render_dir, exist_ok=True)
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = 1400, 1000
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(40), 0, math.radians(-25))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    views = (('heros', (-9.5, -10.5, 3.6), (-0.5, 0.8, 2.0), 33), ('face', (0, -19, 2.3), (0, 0, 2.2), 30),
             ('arriere', (-2, 17, 3.0), (0, 2.5, 2.0), 30), ('oblique', (9, -12, 4.5), (0.5, 0.5, 1.8), 30),
             ('aerien', (-11, -12, 12), (0, 1.5, 1.5), 30), ('detail', (-1.0, -5.0, 1.9), (-0.6, 0.3, 1.8), 30))
    for name, eye, look, lens in views:
        cam.location = eye; cam.data.lens = lens
        cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(render_dir, f'cafe_{name}.png'); bpy.ops.render.render(write_still=True)
