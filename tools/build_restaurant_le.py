"""The « Restaurant le » and the row behind it, from the user's picture
tools/reality/sources/models8/restaurant_le.jpeg (textures:
tools/prep_restaurant_le_tex.py), at real size:
  - the white restaurant: the glazed front (dark glass, white aluminium
    frames, a sill band over a low base), the canopy over it whose fascia's
    lower edge is cut in onion (ogee) arches, one per bay — along the front,
    along the wing's side coming toward the street and along the wing's
    front —, its soffit and roof; the sign box set back on the roof with
    « Restaurant le » in navy 3D letters, its five spot lamps and the CCTV
    dome on its arm; the wing's blank walls, the upper box, the tall white
    block at the right end; the small concrete steps by the wing;
  - further left (and further back: the street bends away there): the low
    white bank on its stone platform (scalloped fascia, its front = the
    picture's blue glass and posters, the beige stone entrance, wooden
    steps, the signal box), the ochre brick gate (two towers and the middle
    with merlons, horseshoe arches as real openings, its stair with
    railings), the low ochre wall with its arches, a white post, the
    billboard (a generic poster, no person) and the sign stand on the walk;
  - the sidewalk as a thin slab with its curb, under all of it.
Model frame (Blender, z up, metres): the restaurant's glazed front along +x
at y = 0, its left corner's foot at the origin; the street toward -y. The
picture's camera (derived from it: horizon, the canopy's height ~3.4 m, an
eye at 1.6 m) stands at (5.3, -22.7, 1.6), looking along +y.

    blender -b --python tools/build_restaurant_le.py -- <out.glb> [--render <dir>]
    python3 tools/build_restaurant_le.py --compose <dir> <sheet.png>
--render: <dir>/rl_pic.png (the picture's camera), rl_air.png (3/4 aerial),
rl_close.png (the scalloped canopy close up); --compose: those, and a 50/50
blend with the picture, on one sheet.
"""
import sys, os, math

PIC = 'tools/reality/sources/models8/restaurant_le.jpeg'
try:
    import bpy, bmesh
except ImportError:                      # --compose (plain python, PIL)
    from PIL import Image, ImageDraw
    d, sheet = sys.argv[sys.argv.index('--compose') + 1:][:2]
    pic = Image.open(PIC).convert('RGB')
    shot = Image.open(os.path.join(d, 'rl_pic.png')).convert('RGB').resize(pic.size)
    blend = Image.blend(pic, shot, 0.5)
    tiles = [pic, shot, blend, Image.open(os.path.join(d, 'rl_air.png')).convert('RGB'),
             Image.open(os.path.join(d, 'rl_close.png')).convert('RGB')]
    W, H = 1376, 768
    out = Image.new('RGB', (W * 2, H * 3), 'white')
    for i, (t, name) in enumerate(zip(tiles, ('picture', 'model, picture camera', '50/50 blend', '3/4 aerial', 'canopy close up'))):
        t = t.resize((W, H))
        ImageDraw.Draw(t).text((12, 10), name, fill=(200, 0, 0))
        out.paste(t, ((i % 2) * W, (i // 2) * H))
    out.save(sheet)
    print('sheet', sheet)
    sys.exit(0)

from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
TEX = os.path.abspath('assets/models8/restaurant_le')
UP = Vector((0, 0, 1))
CAM = Vector((5.3, -22.7, 1.6))

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection


def load(name):
    img = bpy.data.images.load(os.path.join(TEX, name)); img.pack()
    return img


MATS, TILE = {}, {}


def mat(key, color=(1, 1, 1), rough=0.85, metal=0.0, tex=None, normal=None, nstr=0.6, tile=(1, 1), emit=None):
    m = bpy.data.materials.new('rl_' + key); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = load(tex)
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if normal:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = load(normal); t.image.colorspace_settings.name = 'Non-Color'
        nm = m.node_tree.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
        m.node_tree.links.new(t.outputs['Color'], nm.inputs['Color'])
        m.node_tree.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 2.0
    MATS[key] = m; TILE[key] = tile


mat('white', tex='white.jpg', normal='white_n.jpg', nstr=0.5, tile=(5, 10), rough=0.9)
mat('ochre', tex='ochre.jpg', normal='ochre_n.jpg', nstr=0.8, tile=(2, 2), rough=0.92)
mat('beige', tex='beige.jpg', normal='white_n.jpg', nstr=0.4, tile=(2, 2), rough=0.85)
mat('slabs', tex='slabs.jpg', tile=(4, 4), rough=0.45)
mat('curb', tex='curb.jpg', tile=(2, 0.5), rough=0.8)
mat('glass', (0.015, 0.018, 0.022), rough=0.05, metal=0.0)
mat('frame', (0.88, 0.88, 0.86), rough=0.35, metal=0.3)
mat('navy', (0.045, 0.06, 0.20), rough=0.45)
mat('metal', (0.55, 0.56, 0.57), rough=0.4, metal=0.7)
mat('dark', (0.03, 0.03, 0.03), rough=0.6)
mat('iron', (0.05, 0.05, 0.05), rough=0.5, metal=0.6)
mat('wood', (0.55, 0.38, 0.22), rough=0.7)
mat('woodstand', (0.25, 0.14, 0.08), rough=0.6)
mat('concrete', (0.66, 0.65, 0.62), rough=0.9, normal='white_n.jpg', nstr=0.5, tile=(3, 3))
mat('blue', (0.05, 0.22, 0.62), rough=0.4)
mat('red', (0.9, 0.06, 0.04), rough=0.4, emit=(1.0, 0.1, 0.05))
mat('bank_front', tex='bank_front.jpg', rough=0.5)
mat('bank_door', tex='bank_door.jpg', rough=0.6)
mat('poster', tex='billboard.jpg', rough=0.5)

meshes = {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs=None, want=None):
    bm = bm_of(key)
    vs = [bm.verts.new(Vector(p)) for p in pts]
    f = bm.faces.new(vs); f.normal_update()
    if want is not None and f.normal.dot(Vector(want)) < 0: f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    tu, tv = TILE[key]
    n = f.normal
    for l in f.loops:
        c = l.vert.co
        if uvs is not None:
            l[lay].uv = uvs[vs.index(l.vert)]
        elif abs(n.z) > 0.7:
            l[lay].uv = (c.x / tu, c.y / tv)
        else:
            t = Vector((-n.y, n.x, 0)).normalized()
            l[lay].uv = (c.dot(t) / tu, c.z / tv)
    return f


def area2(L):
    return sum(L[i][0] * L[(i + 1) % len(L)][1] - L[(i + 1) % len(L)][0] * L[i][1] for i in range(len(L))) / 2


def prism(key, outer, o, A, B, depth, holes=(), back=True, side_key=None):
    """A slab: the polygon outer (with holes) in the plane o + A u + B v, its front facing
    A x B, extruded back by depth; its sides (the arches' reveals too)."""
    o, A, B = Vector(o), Vector(A), Vector(B)
    n = A.cross(B).normalized()
    P = lambda uv, d=0.0: o + A * uv[0] + B * uv[1] - n * d
    loops = [list(outer)] + [list(h) for h in holes]
    flat = [p for L in loops for p in L]
    tris = tessellate_polygon([[Vector((u, v, 0)) for u, v in L] for L in loops])
    for t in tris:
        face(key, [P(flat[i]) for i in t], want=n)
        if back: face(key, [P(flat[i], depth) for i in t], want=-n)
    for k, L in enumerate(loops):
        s = (1 if area2(L) > 0 else -1) * (1 if k == 0 else -1)
        for i in range(len(L)):
            a, b = L[i], L[(i + 1) % len(L)]
            du, dv = b[0] - a[0], b[1] - a[1]
            if abs(du) + abs(dv) < 1e-6: continue
            w = (A * dv - B * du) * s
            face(side_key or key, [P(a), P(b), P(b, depth), P(a, depth)], want=w)


def vprism(key, foot, z0, z1, skip=(), top=True, bottom=False, top_key=None):
    """A vertical block on a footprint (x, y)...; skip: indices of walls left out."""
    s = 1 if area2(foot) > 0 else -1
    for i in range(len(foot)):
        if i in skip: continue
        a, b = foot[i], foot[(i + 1) % len(foot)]
        w = Vector((b[1] - a[1], -(b[0] - a[0]), 0)) * s
        face(key, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], want=w)
    tris = tessellate_polygon([[Vector((x, y, 0)) for x, y in foot]])
    for t in tris:
        if top: face(top_key or key, [(foot[i][0], foot[i][1], z1) for i in t], want=UP)
        if bottom: face(key, [(foot[i][0], foot[i][1], z0) for i in t], want=-UP)


def box(key, x0, x1, y0, y1, z0, z1, skip=()):
    vprism(key, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, skip=skip, bottom=True)


def decal(key, x0, x1, y, z0, z1):
    """A picture on a wall facing -y (u left to right)."""
    face(key, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=(0, -1, 0))


def cyl(key, a, b, r, seg=10, caps=True):
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    s = ax.cross(UP if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized(); t = s.cross(ax)
    ring = lambda c, k: c + (s * math.cos(2 * math.pi * k / seg) + t * math.sin(2 * math.pi * k / seg)) * r
    for k in range(seg):
        q = [ring(a, k), ring(a, k + 1), ring(b, k + 1), ring(b, k)]
        face(key, q, want=(q[0] + q[1]) / 2 - a)
    if caps:
        face(key, [ring(a, k) for k in range(seg)], want=-ax)
        face(key, [ring(b, k) for k in range(seg)], want=ax)


def sphere(key, c, r, seg=12, lower_only=False):
    c = Vector(c)
    rows = seg // 2
    r0 = rows // 2 if lower_only else 0
    for i in range(r0, rows):
        a0, a1 = math.pi * i / rows - math.pi / 2, math.pi * (i + 1) / rows - math.pi / 2
        if lower_only: a0, a1 = -math.pi / 2 + (a0 + math.pi / 2) - math.pi / 2 * 0, a1
        for k in range(seg):
            b0, b1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
            P = lambda a, b: c + Vector((math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a))) * r
            q = [P(a0, b0), P(a0, b1), P(a1, b1), P(a1, b0)]
            face(key, q, want=sum(q, Vector()) / 4 - c)


# --- Arches -------------------------------------------------------------------------------------------
def onion(c, w, z0, H, n=14):
    """An onion arch's opening edge from its left foot (c - w, z0) over the apex (c, z0 + H)
    to its right foot: upright sides, a dome, then a concave flick to the point."""
    def half(t):
        if t < 0.3: return w
        if t < 0.85:
            s = (t - 0.3) / 0.55
            return w * math.sqrt(max(0.0, 1 - s * s * (1 - 0.09)))
        u = (t - 0.85) / 0.15
        return 0.3 * w * (1 - u) ** 2
    ts = [i / n for i in range(n + 1)]
    left = [(c - half(t), z0 + t * H) for t in ts]
    right = [(c + half(t), z0 + t * H) for t in reversed(ts[:-1])]
    return left + right


def horseshoe(c, w, z0, apex, k=1.15, n=16):
    """A horseshoe arch's opening edge: jambs, then a circle wider than the opening."""
    R = w * k
    zc = apex - R
    zj = zc - math.sqrt(R * R - w * w)
    al = math.asin(math.sqrt(R * R - w * w) / R)
    pts = [(c - w, z0), (c - w, zj)]
    for i in range(1, n):
        phi = math.pi + al - (math.pi + 2 * al) * i / n
        pts.append((c + R * math.cos(phi), zc + R * math.sin(phi)))
    pts += [(c + w, zj), (c + w, z0)]
    return pts


def scalloped_fascia(key, a, b, z_cusp, H, z_top, thick, bay=1.6, end=0.3, n=None, pend=0.27):
    """The canopy's fascia from plan point a to b (its outer face toward the left of a->b
    seen from above... i.e. A x Z), its lower edge cut in onion arches."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    L = (b - a).length
    A = (b - a) / L
    n = n or max(1, round((L - 2 * end) / bay))
    sp = (L - 2 * end) / n
    w = sp / 2 - pend / 2
    outline = [(0, z_top), (0, z_cusp)]
    for k in range(n):
        c = end + sp * (k + 0.5)
        outline += onion(c, w, z_cusp, H)
    outline += [(L, z_cusp), (L, z_top)]
    outline.reverse()                       # (any orientation: prism sorts it out)
    prism(key, outline, a, A, UP, thick)
    return A


# ====================================================================================================
# The restaurant
# ====================================================================================================
ZC, ZA, ZT, ZS = 3.4, 4.25, 5.2, 4.35          # canopy: cusps, apexes, top, soffit
GX = 8.75                                       # the glazed front's right end
# glazed block (its front at y = 0 left open for the glass)
vprism('white', [(0, 0), (GX, 0), (GX, 12), (0, 12)], 0, ZT, skip=(0,))
face('white', [(0, 0, 0), (GX, 0, 0), (GX, 0, 0.53), (0, 0, 0.53)], want=(0, -1, 0))        # base wall
face('white', [(0, 0, ZS), (GX, 0, ZS), (GX, 0, ZT), (0, 0, ZT)], want=(0, -1, 0))          # over the glass
box('white', -0.25, GX, -0.16, 0.0, 0.53, 1.07)                                              # the sill band
face('glass', [(0, 0.07, 1.07), (GX, 0.07, 1.07), (GX, 0.07, ZS), (0, 0.07, ZS)], want=(0, -1, 0))
for x in (0.0, 1.87, 3.64, 5.37, 7.1, 7.43, 8.68):
    box('frame', x - 0.05, x + 0.05, -0.03, 0.07, 1.07, ZS)
box('frame', 0, GX, -0.03, 0.07, 1.77, 1.9)
box('frame', 0, GX, -0.03, 0.07, 1.07, 1.13)
# the wing: its side toward the glazed front, its front toward the street
WING = [(GX, 6), (GX, 0), (8.8, -7.8), (13.2, -7.8), (13.2, 6)]
vprism('white', WING, 0, ZT, skip=(3,))
vprism('white', [(9.2, -6), (13.2, -6), (13.2, 6), (9.2, 6)], ZT, 6.7)                       # upper box
# the tall right block: its left face from y -5.7 forward (the wing's fascia runs into it), lower behind
vprism('white', [(13.2, -11.5), (22, -11.5), (22, -5.7), (13.2, -5.7)], 0, 6.7)
vprism('white', [(13.2, -5.7), (22, -5.7), (22, 6), (13.2, 6)], 0, ZT)
# the canopy: fascias with onion arches (front, the wing's side, the wing's front), soffit, roof
scalloped_fascia('white', (-0.3, -0.6), (7.3, -0.6), ZC, ZA - ZC, ZT, 0.12, n=4, end=0.6)
scalloped_fascia('white', (7.3, -0.6), (8.2, -8.4), ZC, ZA - ZC, ZT, 0.12, n=5, end=0.2)
scalloped_fascia('white', (8.2, -8.4), (13.2, -8.4), ZC + 0.05, ZA - ZC, ZT, 0.12, n=3, end=0.35)
CANOPY = [(-0.3, -0.6), (7.3, -0.6), (8.2, -8.4), (13.2, -8.4), (13.2, -7.8), (8.8, -7.8), (GX, 0), (-0.3, 0)]
for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in CANOPY]]):
    face('white', [(CANOPY[i][0], CANOPY[i][1], ZS) for i in t], want=-UP)
    face('white', [(CANOPY[i][0], CANOPY[i][1], ZT) for i in t], want=UP)
face('white', [(-0.3, -0.6, ZS), (-0.3, 0, ZS), (-0.3, 0, ZT), (-0.3, -0.6, ZT)], want=(-1, 0, 0))
# the sign box on the roof, its letters, lamps and the CCTV dome
box('white', 0.9, 8.9, 3.25, 8.5, ZT, 6.65)
box('white', 0.95, 8.85, 3.3, 8.5, 6.65, 8.45)


def letters():
    bpy.ops.object.text_add(location=(0, 0, 0))
    t = bpy.context.object
    t.data.body = 'Restaurant le'
    t.data.shear = 0.2
    t.data.extrude = 0.045
    t.data.bevel_depth = 0.01
    t.data.size = 1.0
    bpy.ops.object.convert(target='MESH')
    t = bpy.context.object
    xs = [v.co.x for v in t.data.vertices]; ys = [v.co.y for v in t.data.vertices]
    w = max(xs) - min(xs)
    s = 5.3 / w
    me = t.data
    bm = bmesh.new(); bm.from_mesh(me)
    lay = bm.loops.layers.uv.verify()
    dst = bm_of('navy')
    vmap = {}
    for v in bm.verts:
        x, y, z = v.co
        vmap[v] = dst.verts.new(Vector((1.3 + (x - min(xs)) * s, 3.3 - 0.06 - z, 7.12 + y * s)))
    dl = dst.loops.layers.uv.verify()
    for f in bm.faces:
        try:
            nf = dst.faces.new([vmap[v] for v in f.verts])
        except ValueError:
            continue
    bm.free()
    bpy.data.objects.remove(t)


letters()
for x in (1.9, 3.0, 4.2, 5.3, 6.4):
    box('metal', x - 0.07, x + 0.07, 3.36, 3.5, 8.45, 8.55)
    cyl('metal', (x, 3.43, 8.55), (x, 3.25, 8.78), 0.025, seg=6)
    cyl('metal', (x, 3.2, 8.8), (x, 3.05, 8.68), 0.07, seg=10)
cyl('metal', (0.95, 3.45, 7.12), (-0.25, 3.45, 7.12), 0.025, seg=6)
cyl('metal', (-0.25, 3.45, 7.12), (-0.25, 3.45, 6.98), 0.025, seg=6)
cyl('frame', (-0.25, 3.45, 6.99), (-0.25, 3.45, 6.92), 0.12, seg=14)
sphere('dark', (-0.25, 3.45, 6.92), 0.11, seg=14)
# the small concrete steps by the wing (rising toward it)
for i in range(4):
    box('concrete', 7.3 + 0.4 * i, 8.8, -9.1, -7.8, 0, 0.19 * (i + 1))

# ====================================================================================================
# The row behind (further back to the left: the picture's street bends away)
# ====================================================================================================
# the bank on its stone platform
box('beige', -11.9, -4.2, 17.8, 24, 0, 1.05)
vprism('white', [(-11.6, 18.3), (-6.4, 18.3), (-6.4, 24), (-11.6, 24)], 1.05, 4.2, skip=(0,))
decal('bank_front', -11.6, -6.4, 18.3, 1.02, 4.1)
vprism('beige', [(-6.4, 18.3), (-4.2, 18.3), (-4.2, 24), (-6.4, 24)], 1.05, 4.2, skip=(0,))
decal('bank_door', -6.4, -4.2, 18.29, 1.05, 4.2)
box('white', -11.6, -4.2, 18.3, 24, 4.1, 4.2)
box('white', -10.8, -4.4, 18.6, 23, 4.2, 5.1)
scalloped_fascia('white', (-11.75, 17.9), (-6.4, 17.9), 2.9, 0.53, 4.2, 0.1, n=3, end=0.35)
for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in [(-11.75, 17.9), (-6.4, 17.9), (-6.4, 18.3), (-11.75, 18.3)]]]):
    pass
face('white', [(-11.75, 17.9, 3.45), (-6.4, 17.9, 3.45), (-6.4, 18.3, 3.45), (-11.75, 18.3, 3.45)], want=-UP)
box('dark', -12.05, -11.65, 17.75, 18.05, 2.95, 4.0)                 # the signal box
cyl('red', (-11.85, 17.74, 3.75), (-11.85, 17.7, 3.75), 0.09, seg=12)
box('blue', -12.0, -11.7, 17.75, 17.8, 2.6, 2.9)
for i in range(5):                                                     # wooden steps
    box('wood', -9.2, -3.9, 15.8 + 0.4 * i, 17.8, 0, 0.21 * (i + 1))

# the ochre gate: two towers and the middle, merlons, horseshoe arches, a stair with railings
GY = 29.3
box('ochre', -21.0, -12.8, 28.4, 33.5, 0, 0.68)


def merlons(x0, x1, y0, y1, z, w=0.32, gap=0.26, h=0.38, d=0.3):
    x = x0
    while x + w <= x1 + 1e-6:
        box('ochre', x, x + w, y0, y0 + d, z, z + h)
        x += w + gap


for (x0, x1, top, front, arches) in ((-20.2, -18.3, 7.0, GY, [('h', -19.5, 0.3, 3.5)]),
                                      (-18.3, -15.5, 6.7, GY + 0.3, [('h', -17.05, 0.85, 4.8)]),
                                      (-15.5, -13.4, 7.0, GY, [])):
    outer = [(x0, 0.68)]
    for kind, c, w, ap in arches:
        outer += horseshoe(c, w, 0.68, ap)
    outer += [(x1, 0.68), (x1, top), (x0, top)]
    prism('ochre', outer, (0, front, 0), (1, 0, 0), UP, 0.7)
    vprism('ochre', [(x0, front + 0.7), (x1, front + 0.7), (x1, 33.5), (x0, 33.5)], 0.68, top, skip=(0,))
    for kind, c, w, ap in arches:                                     # the dark doors at the back
        face('dark', [(c - w, front + 0.69, 0.68), (c + w, front + 0.69, 0.68), (c + w, front + 0.69, ap), (c - w, front + 0.69, ap)], want=(0, -1, 0))
    merlons(x0 + 0.05, x1, front, front + 0.3, top)
# the frame round the big arch
for (a, b, c, d) in ((-18.15, -17.95, 0.68, 5.4), (-16.15, -15.95, 0.68, 5.4), (-18.15, -15.95, 5.25, 5.45)):
    box('ochre', a, b, GY + 0.15, GY + 0.3, c, d)
# the low ochre wall to the left, its arches, the white post
for (x0, x1, top, arch) in ((-24.4, -23.1, 4.3, (-23.75, 0.25, 2.2)), (-23.1, -21.7, 3.9, (-22.4, 0.5, 3.0))):
    outer = [(x0, 0.4)] + horseshoe(arch[0], arch[1], 0.4, arch[2]) + [(x1, 0.4), (x1, top), (x0, top)]
    prism('ochre', outer, (0, 32, 0), (1, 0, 0), UP, 0.6)
    vprism('ochre', [(x0, 32.6), (x1, 32.6), (x1, 36), (x0, 36)], 0.4, top, skip=(0,))
    face('dark', [(arch[0] - arch[1], 32.59, 0.4), (arch[0] + arch[1], 32.59, 0.4), (arch[0] + arch[1], 32.59, arch[2]), (arch[0] - arch[1], 32.59, arch[2])], want=(0, -1, 0))
box('ochre', -24.6, -21.5, 31.6, 36, 0, 0.4)
box('white', -21.7, -21.4, 30.6, 30.9, 0, 4.9)
box('white', -21.8, -21.3, 30.5, 31.0, 4.9, 5.2)
# the stair up to the gate, its white side walls and railings
for i in range(4):
    box('concrete', -19.3, -15.0, 26.8 + 0.55 * i, 29.0, 0, 0.17 * (i + 1))
for x in (-19.5, -15.0):
    box('white', x, x + 0.2, 26.8, 29.0, 0, 0.9)
for x in (-19.1, -17.3, -15.25):
    for y, z in ((26.9, 0.0), (28.9, 0.68)):
        cyl('iron', (x, y, z), (x, y, z + 0.95), 0.025, seg=6)
    cyl('iron', (x, 26.9, 0.95), (x, 28.9, 1.63), 0.03, seg=6)
    cyl('iron', (x, 26.9, 0.5), (x, 28.9, 1.18), 0.02, seg=6)

# the billboard (generic poster) on its white frame
box('white', -28.85, -25.85, 35.3, 35.6, 0.0, 0.47)
box('white', -28.85, -25.85, 35.3, 35.6, 0.47, 4.35, skip=())
decal('poster', -28.7, -26.0, 35.29, 0.6, 4.2)

# the sign stand on the walk
for x in (-2.35, -1.45):
    box('woodstand', x - 0.04, x + 0.04, -0.84, -0.76, 0, 2.1)
    box('woodstand', x - 0.04, x + 0.04, -1.1, -0.5, 0, 0.06)
box('frame', -2.25, -1.55, -0.83, -0.79, 1.08, 1.78)
box('blue', -2.3, -1.5, -0.84, -0.78, 1.8, 2.1)

# ====================================================================================================
# The sidewalk slab and its curb
# ====================================================================================================
CURB = [(-31.0, 37.0), (-26.7, 31.7), (0.9, -4.1), (7.15, -12.2), (9.6, -15.35), (13.0, -19.7)]
SLAB = CURB + [(24.0, -19.7), (24.0, 14.0), (-31.0, 44.0)]
for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in SLAB]]):
    face('slabs', [(SLAB[i][0], SLAB[i][1], 0.0) for i in t], want=UP)
for i in range(len(CURB) - 1):
    a, b = Vector((*CURB[i], 0)), Vector((*CURB[i + 1], 0))
    d = (b - a).normalized(); n = Vector((d.y, -d.x, 0))            # (toward the street)
    if n.dot(Vector((1, -1, 0))) < 0: n = -n
    a2, b2 = a - n * 0.3, b - n * 0.3
    face('curb', [(a.x, a.y, 0.03), (b.x, b.y, 0.03), (b2.x, b2.y, 0.03), (a2.x, a2.y, 0.03)], want=UP)
    face('curb', [(a.x, a.y, -0.15), (b.x, b.y, -0.15), (b.x, b.y, 0.03), (a.x, a.y, 0.03)], want=n)

# ====================================================================================================
# Objects, export
# ====================================================================================================
root = bpy.data.objects.new('restaurant_le', None); coll.objects.link(root)
nf = 0
for key, bm in meshes.items():
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new('rl_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    o = bpy.data.objects.new('rl_' + key, me); coll.objects.link(o); o.parent = root
    nf += len(me.polygons)
bpy.ops.object.select_all(action='DESELECT')
for o in [root, *root.children]: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='JPEG')
print('written', out, nf, 'faces,', os.path.getsize(out) // 1000, 'kB')

if RENDER:
    os.makedirs(RENDER, exist_ok=True)
    sc = bpy.context.scene
    names = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in names else 'BLENDER_EEVEE'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.55
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 4.5; sun.data.angle = 0.02
    sun.rotation_euler = Vector((0.55, 0.45, -0.7)).to_track_quat('-Z', 'Y').to_euler()
    sc.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera = cam
    shot = lambda name: (setattr(sc.render, 'filepath', os.path.join(RENDER, name)), bpy.ops.render.render(write_still=True))
    # the picture's camera: f = 1700 px on a 2000 px wide picture, horizon at 660 px (centre 558)
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.lens = 1700 / 2000 * 36
    cam.data.shift_y = (660 - 558) / 2000
    cam.location = CAM; cam.rotation_euler = (math.pi / 2, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = 1376, 768
    shot('rl_pic.png')
    cam.data.shift_y = 0; cam.data.lens = 24
    for name, eye, tgt in (('rl_air.png', (-30, -45, 32), (-6, 6, 2)), ('rl_close.png', (2.5, -11, 1.9), (9.0, -6.5, 4.0))):
        cam.location = eye; cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        shot(name)
    print('rendered', RENDER)
