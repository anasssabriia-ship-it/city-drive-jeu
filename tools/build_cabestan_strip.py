"""The Cabestan's frontage carried on along the user's red line (the user's
marked view tools/reality/sources/cabestan/strip_map.png): the west side of
rue Ras El Hank from the Cabestan's entrance (tools/build_cabestan.py, its
own landmark) south to the corner garden, then the north side of boulevard
de la Corniche south-west of it: green walls (ivy masses, bamboo, fan palms,
traveller's palms) in the Cabestan's style, two more of its gates (three in
all, in the dark bronze the user asked for), planters before them; the
blue triangle a car park, the green corner a small garden with palms.
All laid behind the sidewalks (the street mask assets/cabestan_strip_mask.npz,
tools/street_mask.py kinds), in game coordinates (a landmark at the origin).

    blender -b --python tools/build_cabestan_strip.py -- assets/cabestan_strip.glb

Writes <out>.glb, <out>.collision.glb, <out>.json (replace, noTrees),
<out>.props.json (the garden's palms).
"""
import sys, os, json, math
import numpy as np

# the Cabestan's makers (materials, foliage, palms, gate pieces), its own
# build left out: everything up to its gate
SRC = open('tools/build_cabestan.py').read()
exec(SRC[:SRC.index('# --- The corten gate ---')])
from mathutils import Vector, Matrix
import bpy, bmesh

out = sys.argv[sys.argv.index('--') + 1]
BUSH_DENSITY = 1.4        # (a long frontage: lighter foliage than the Cabestan's own)
# (lighter palms than the Cabestan's own: 22 leaflets a leaf, the frontage is long)
_fan_leaf = fan_leaf
def fan_leaf(base, d, L, dark=False, n=14):
    return _fan_leaf(base, d, L, dark, n)
RNG = np.random.default_rng(12)
MK = np.load('assets/cabestan_strip_mask.npz')
GRID, (MX0, MZ0) = MK['grid'], MK['origin']


def cls(x, z):
    i, j = int(z - MZ0), int(x - MX0)
    return GRID[i, j] if 0 <= i < GRID.shape[0] and 0 <= j < GRID.shape[1] else 0


# --- The base lines (the back of the sidewalks), game (x, z) -----------------------------------------
def ras_line():
    """Rue Ras El Hank's west side, south to north (from the garden to the Cabestan)."""
    pts = []
    for z in np.arange(-350, -422.9, -1.0):              # (down to the corniche's corner)
        j = int(z - MZ0); r = GRID[j]
        xs = np.nonzero(r == 1)[0]; xs = xs[(xs + MX0 > -2110) & (xs + MX0 < -2020)]
        i = xs.min()
        while i > 0 and r[i - 1] in (2, 4): i -= 1
        pts.append((MX0 + i - 0.4, z))
    return pts


def corniche_line():
    """Boulevard de la Corniche's north-west side, south-west to north-east."""
    pts = []
    for x in np.arange(-2252, -2137.9, 1.0):          # (from the building west of the junction to it)
        c = GRID[:, int(x - MX0)]
        zs = np.nonzero(c == 1)[0]; zs = zs[(zs + MZ0 > -360) & (zs + MZ0 < 0)]
        i = zs.min()
        while i > 0 and c[i - 1] in (2, 3, 4): i -= 1
        pts.append((x, MZ0 + i - 0.4))
    return pts


def smooth(pts, k=6):
    P = np.array(pts, float)
    Q = P.copy()
    for i in range(len(P)):
        a, b = max(0, i - k), min(len(P), i + k + 1)
        Q[i] = P[a:b].mean(0)
    Q[0], Q[-1] = P[0], P[-1]
    return Q


def along(P, s):
    """The point at arc length s on a polyline, and its direction."""
    for a, b in zip(P, P[1:]):
        L = float(np.linalg.norm(b - a))
        if s <= L: return a + (b - a) * s / L, (b - a) / L
        s -= L
    return P[-1], (P[-1] - P[-2]) / np.linalg.norm(P[-1] - P[-2])


def length(P):
    return float(sum(np.linalg.norm(b - a) for a, b in zip(P, P[1:])))


def frame(P, s0, L):
    """The module's frame from s0 to s0 + L: Blender matrix (x along, y back from the street)."""
    a, _ = along(P, s0); b, _ = along(P, s0 + L)
    t = (b - a) / np.linalg.norm(b - a)
    w = np.array([t[1], -t[0]])                     # (back: away from the road, see ras / corniche order)
    # game (x, z) -> Blender (x, -z): x along t, y along w
    T3 = Vector((t[0], -t[1], 0)); W3 = Vector((w[0], -w[1], 0))
    M = Matrix((T3, W3, Vector((0, 0, 1)))).transposed().to_4x4()
    M.translation = Vector((a[0], -a[1], 0))
    return M


COLLIDE = []      # (matrix, box)


def solid(x0, x1, y0, y1, z0, z1):
    COLLIDE.append((XF.copy(), (x0, x1, y0, y1, z0, z1)))


# --- The modules (x along, y back from the sidewalk's back, z up) ------------------------------------------
def gate_module():
    """A gate as the Cabestan's (8.2 m): its dark bronze frame and slanted plate, planters before it."""
    GX0, GX1, GY, GD, GH, BEAM, POST = 0.8, 7.4, 1.35, 0.42, 4.4, 0.62, 0.4
    box('corten', GX0, GX0 + POST, GY, GY + GD, 0, GH - BEAM, tile=1.6)
    box('corten', GX1 - POST, GX1, GY, GY + GD, 0, GH - BEAM, tile=1.6)
    box('corten', GX0 - 0.15, GX1 + 0.15, GY, GY + GD, GH - BEAM, GH, tile=1.6)
    PX0, PX1, PZ0, PZ1 = GX0 + POST + 0.12, GX1 - POST - 0.12, 0.15, GH - BEAM - 0.15
    lean = lambda x, z: GY + 0.05 + (z - PZ0) * 0.08 + (x - PX0) * 0.03
    q = [Vector((PX0, lean(PX0, PZ0), PZ0)), Vector((PX1, lean(PX1, PZ0), PZ0)), Vector((PX1, lean(PX1, PZ1), PZ1)), Vector((PX0, lean(PX0, PZ1), PZ1))]
    face('panel', q, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], want=Vector((0, -1, 0)))
    face('corten', [p + Vector((0, 0.03, 0)) for p in q][::-1], tile=1.6, want=Vector((0, 1, 0)))
    for x0, x1 in ((0.9, 3.15), (3.25, 5.55)):
        box('black', x0, x1, 0.15, 1.0, 0, 0.95, tile=1.0)
        box('soil', x0 + 0.05, x1 - 0.05, 0.2, 0.95, 0.9, 0.92)
    bush('hedge', 0.6, 5.8, 0.05, 1.1, 0.9, 1.5, r=(0.25, 0.4))
    bush('hedge', 5.6, 7.6, 0.2, 1.3, 0.0, 1.3, r=(0.3, 0.5))
    bush('ivy', 0.6, 7.6, 2.1, 3.8, 3.2, 5.0, r=(0.5, 0.85))
    ravenala(3.0, 2.8, 0.0, 4.4, 10, 0.1)
    ravenala(5.6, 3.2, 0.0, 3.8, 8, -0.2)
    solid(GX0, GX1, GY, GY + 0.45, 0, GH); solid(0.9, 5.55, 0.15, 1.0, 0, 1.5); solid(5.6, 7.6, 0.2, 1.3, 0, 1.3)


def green_module(L, kind):
    """A stretch of green wall, L m: ivy masses in two layers, and by kind fan palms
    before it, a bamboo clump, a traveller's palm behind."""
    h = RNG.uniform(2.6, 4.0)
    bush('ivy', 0, L, 0.2, 2.0, 0, h, r=(0.5, 0.85))
    if kind != 'plain':                                            # (a second, taller layer behind)
        bush('ivy', 0.4, L - 0.4, 1.8, 3.4, 1.0, h + RNG.uniform(0.8, 1.8), r=(0.55, 0.95))
    solid(0, L, 0.2, 3.4, 0, h)
    if kind == 'palms':
        for x in (L * 0.3, L * 0.72):
            hh = RNG.uniform(3.3, 3.9)
            trunk(x, 0.0, hh); fan_crown(x, 0.0, hh, 12, RNG.uniform(1.2, 1.4))
            solid(x - 0.25, x + 0.25, -0.25, 0.25, 0, hh)
    elif kind == 'bamboo':
        a = RNG.uniform(1.0, L - 4.0)
        for k in range(22):
            x, y = RNG.uniform(a, a + 3.0), RNG.uniform(0.1, 1.2)
            hb = RNG.uniform(4.4, 6.2)
            bar('culm', Vector((x, y, 0)), Vector((x + RNG.uniform(-0.2, 0.2), y + RNG.uniform(-0.15, 0.1), hb)), RNG.uniform(0.014, 0.024), 6)
        bush('bamboo', a, a + 3.0, 0.0, 1.4, 1.4, 6.2, r=(0.45, 0.8), crown=True)
    elif kind == 'ravenala':
        ravenala(L * 0.5, 2.6, 0.0, RNG.uniform(3.8, 4.8), 10, RNG.uniform(-0.3, 0.3))


def fill(P, kinds, gate_at=None, closed=False):
    """Modules all along a line, no gap: as many as fit, stretched to its length;
    kinds in turn, a gate at module gate_at."""
    total = length(P)
    n = max(1, round(total / 8.15))
    L = total / n - 0.15
    plan = [('gate' if k == gate_at else 'green:' + kinds[k % len(kinds)], L) for k in range(n)]
    return lay(P, plan, slack=1.0)


def lay(P, plan, slack=0.5):
    """Modules along a base line: plan = [('gate' | 'green:<kind>', length)]."""
    global XF
    s = 0.0
    total = length(P)
    for name, L in plan:
        if s + L > total + slack: break
        XF = frame(P, s, L)
        if name == 'gate': gate_module()
        else: green_module(L, name.split(':')[1])
        s += L + 0.15
    XF = Matrix.Identity(4)
    return s


RAS = smooth(ras_line())
CORN = smooth(corniche_line())
print('lines: rue Ras El Hank %.0f m, the corniche %.0f m' % (length(RAS), length(CORN)))
fill(RAS, ['bamboo', 'palms', 'ravenala', 'palms'], gate_at=4)
fill(CORN[::-1], ['palms', 'bamboo', 'ravenala', 'palms'])          # (from the junction west: its back toward the sea)
# the closed garden (the user's blue triangle): its green wall all round, facing out
TRI = [np.array(p, float) for p in json.load(open('tools/cabestan_triangle.json'))['loop']]


def inside_poly(poly, p):
    x, z = p; r = False
    for (x1, z1), (x2, z2) in zip(poly, poly[1:] + poly[:1]):
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1: r = not r
    return r


loop = TRI + [TRI[0]]
a, b = loop[0], loop[1]; t = (b - a) / np.linalg.norm(b - a)
if not inside_poly([list(p) for p in TRI], (a + b) / 2 + np.array([t[1], -t[0]]) * 3): loop = loop[::-1]
fill(np.array(loop), ['plain', 'plain', 'palms', 'plain', 'ravenala', 'plain', 'bamboo'])      # (lighter: mostly the green wall itself)
# (the corniche's side: no green wall there, the user's word: only rue Ras El Hank)

# --- The car park (blue) and the corner garden (green) ---------------------------------------------------------
RES = 0.5
H, W = GRID.shape[0] * 2, GRID.shape[1] * 2
import importlib
def raster(poly):
    m = np.zeros((H, W), np.uint8)
    pts = np.array([[(x - MX0) / RES, (z - MZ0) / RES] for x, z in poly], np.int32)
    _fill(m, pts)
    return m.astype(bool)


def _fill(m, pts):
    # (scanline fill: Blender's Python has no cv2)
    ys = pts[:, 1]
    for y in range(max(0, ys.min()), min(m.shape[0], ys.max() + 1)):
        xs = []
        n = len(pts)
        for i in range(n):
            (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            m[y, max(0, int(a)):min(m.shape[1], int(b) + 1)] = 1


g2 = np.kron(GRID, np.ones((2, 2), np.uint8))
streets = (g2 == 1) | (g2 == 2) | (g2 == 4)
from_streets = streets.copy()
for _ in range(2):                                    # (1 m off them)
    f = from_streets.copy()
    f[1:] |= from_streets[:-1]; f[:-1] |= from_streets[1:]; f[:, 1:] |= from_streets[:, :-1]; f[:, :-1] |= from_streets[:, 1:]
    from_streets = f


def cells_poly(mask, key, y, tile, uvfun=None):
    """A mask's cells as flat quads (merged along rows) at height y."""
    bm = bm_of(key); lay_ = bm.loops.layers.uv.verify()
    for i in range(mask.shape[0]):
        row = mask[i]; j = 0
        while j < len(row):
            if not row[j]: j += 1; continue
            k = j
            while k < len(row) and row[k]: k += 1
            x0, x1 = MX0 + j * RES, MX0 + k * RES
            z0, z1 = MZ0 + i * RES, MZ0 + (i + 1) * RES
            vs = [bm.verts.new((x, -z, y)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
            f = bm.faces.new(vs); f.normal_update()
            if f.normal.z < 0: f.normal_flip()
            for l in f.loops:
                l[lay_].uv = uvfun(l.vert.co) if uvfun else (l.vert.co.x / tile, l.vert.co.y / tile)
            j = k


# the triangle's inside: a lawn, palms (the user's: no car park, a garden closed by the green wall)
inner = raster([list(p) for p in TRI])
for _ in range(10):                                        # (5 m in from the wall: behind its plants)
    f = inner.copy()
    f[1:] &= inner[:-1]; f[:-1] &= inner[1:]; f[:, 1:] &= inner[:, :-1]; f[:, :-1] &= inner[:, 1:]
    inner = f
MATS['lawn'] = mat('cab_lawn', (1, 1, 1), 0.95, tex=load(os.path.abspath('assets/textures/road/grass.jpg')))
cells_poly(raster([list(p) for p in TRI]), 'lawn', 0.30, 4.0)
props = []
zs, xs = np.nonzero(inner)
for _ in range(3000):
    k = RNG.integers(len(xs)); x, z = MX0 + (xs[k] + 0.5) * RES, MZ0 + (zs[k] + 0.5) * RES
    if any(math.dist((x, z), (p[1], p[3])) < 9.0 for p in props): continue
    props.append(['palm_free' if RNG.random() < 0.6 else 'palm_tall_free', round(x, 2), 0.0, round(z, 2), 0.0])
    if len(props) >= 40: break
print('garden %d m2, %d palms' % (raster([list(p) for p in TRI]).sum() * RES * RES, len(props)))

# --- Export -------------------------------------------------------------------------------------------------
for key, bm in meshes.items():
    me = bpy.data.meshes.new('cabs_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('cabs_' + key, me))
for o in coll.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
nf = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
for o in list(coll.objects): bpy.data.objects.remove(o)
cbm = bmesh.new()
for M, (x0, x1, y0, y1, z0, z1) in COLLIDE:
    r = bmesh.ops.create_cube(cbm, size=1.0)
    bmesh.ops.scale(cbm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=r['verts'])
    bmesh.ops.translate(cbm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=r['verts'])
    bmesh.ops.transform(cbm, matrix=M, verts=r['verts'])
cme = bpy.data.meshes.new('cabs_collision'); cbm.to_mesh(cme); cbm.free()
cob = bpy.data.objects.new('cabs_collision', cme); coll.objects.link(cob); cob.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.splitext(out)[0] + '.collision.glb', export_format='GLB', use_selection=True)
# what it replaces: the map's buildings along the strip (to the sea behind it), its trees
foot = []
for P, DEPTH in ((RAS, 70.0), (CORN, 12.0)):              # (the map's buildings along the red line, up to the sea: all replaced)
    w = lambda a, b: np.array([(b - a)[1], -(b - a)[0]]) / np.linalg.norm(b - a)
    front = [P[i] for i in range(0, len(P) - 2, 4)] + [P[-1]]        # (no two points the same: their normal is NaN)
    back = [p + w(front[max(0, k - 1)], front[min(len(front) - 1, k + 1)]) * DEPTH for k, p in enumerate(front)]
    foot.append([[round(float(x), 2), round(float(z), 2)] for x, z in front + back[::-1]])
# (and the map's buildings at the corniche's corner, west of the street: the user's red arrow)
CORNER = [(-2075, -326), (-2150, -326), (-2150, -390), (-2075, -390)]
json.dump({'_doc': 'tools/build_cabestan_strip.py: the Cabestan frontage along rue Ras El Hank, its car park and garden',
           'replace': foot + [[list(map(float, p)) for p in TRI], CORNER], 'noTrees': True,
           'closedRoads': [[list(map(float, p)) for p in TRI]]}, open(os.path.splitext(out)[0] + '.json', 'w'), indent=1)
json.dump(props, open(os.path.splitext(out)[0] + '.props.json', 'w'))
print('written', out, nf, 'faces,', len(COLLIDE), 'collision boxes')
