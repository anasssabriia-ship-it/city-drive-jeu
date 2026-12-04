"""A McDonald's on the block by the police station at Ain Diab's corner, as the user's map asks (2026-11-02:
red the McDonald's, green the green wall round the block, blue the police station left alone, pink the
corniche's pergolas and benches, yellow the steel balls on the sidewalk in front of the hedge), from
tools/plan_aindiab_mcdo.py's plan (tools/aindiab_mcdo_plan.json):
  - the McDonald's: the model placed in Godot by the Cascade (assets/godot/mcdonalds_cities_skylines_ii.glb),
    its size, turned square with the block, in its middle (src/main.js AINDIAB_MCDO: its matrix in <out>/zone.json);
  - the green wall: the corniche's high hedge pieces (src/props.js hedge_high: tools/build_hedge_ixora.py) along
    the plan's hedge line, one every 1.9 m, turned with it (<out>/haie.props.json);
  - the steel balls on the sidewalk along the diagonal street (as along the Ain Diab corniche);
  - its terrace (the Anfa Place McDonald's: tiles, picnic sets, shade sails, planters) in the user's red area:
    tools/build_mcdo_terrace.py with MCDO_SITE=<out>/terrasse_site.json -> <out>/terrasse.glb.

    blender -b --python tools/build_aindiab_mcdo.py -- assets/aindiab_mcdo
    MCDO_SITE=assets/aindiab_mcdo/terrasse_site.json blender -b --python tools/build_mcdo_terrace.py -- assets/aindiab_mcdo/terrasse.glb
"""
import sys, os, json, math
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
os.makedirs(out, exist_ok=True)
PLAN = json.load(open('tools/aindiab_mcdo_plan.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
Z = 0.16


def V(p, z): return Vector((float(p[0]), float(-p[1]), float(z)))


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def material(name, color=None, image=None, rough=0.9, metal=0.0, cull=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(image))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    elif color: b.inputs['Base Color'].default_value = (*srgb(color), 1)
    m.use_backface_culling = cull
    return m


M = {'metal_blanc': material('am_pergola', '#f2f2ee', rough=0.4, metal=0.3, cull=False),
     'banc': material('am_banc', image='assets/villas/tex/white.jpg', rough=0.8, cull=False),
     'paves': material('am_paves', image='assets/corniche_mall/paves.jpg', rough=0.85),
     'bordure': material('am_bordure', image='assets/textures/sidewalk/curb_grey.jpg', rough=0.85),
     'inox': material('am_inox', '#c7c9cc', rough=0.22, metal=1.0),
     'parasol': material('am_parasol', '#f3efe6', rough=0.7, cull=False),
     'teck': material('am_teck', '#9a6a3c', rough=0.6),
     'metal_noir': material('am_metal_noir', '#222428', rough=0.4, metal=0.7),
     'gazon': material('am_gazon', image='assets/textures/road/grass.jpg', rough=0.95),
     'trottoir': material('am_trottoir', image='assets/textures/sidewalk/paving_grey.jpg', rough=0.85)}
BM = {k: bmesh.new() for k in M}
for bm in BM.values(): bm.loops.layers.uv.verify()


def face(key, pts, uvs=None, scale=2.4):
    bm = BM[key]; uvl = bm.loops.layers.uv.active
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    for l, p, i in zip(f.loops, pts, range(len(pts))): l[uvl].uv = uvs[i] if uvs else (p.x / scale, p.y / scale)
    return f


def box(key, c, t, n, along, across, z0, z1):
    cs = [c + t * along / 2 + n * across / 2, c - t * along / 2 + n * across / 2, c - t * along / 2 - n * across / 2, c + t * along / 2 - n * across / 2]
    lo = [V(q, z0) for q in cs]; hi = [V(q, z1) for q in cs]
    face(key, lo[::-1]); face(key, hi)
    for k in range(4):
        a, b = k, (k + 1) % 4
        w = float(np.linalg.norm(cs[b] - cs[a]))
        face(key, [lo[a], lo[b], hi[b], hi[a]], [(0, z0), (w, z0), (w, z1), (0, z1)])


# --- the pergolas (tools/build_corniche_mall.py's: an elliptic arch along its length, slats across, posts) ---------
def pergola(c, t, span=16.0, rise=3.5, width=5.6, benches=3):
    t = np.array(t, float); t /= np.linalg.norm(t); n = np.array([-t[1], t[0]])
    h = lambda x: rise * math.sqrt(max(0.0, 1 - (x / (span / 2)) ** 2))
    # its paved pad, 1.2 m round it, a kerb round the pad
    L_, W_ = span + 2.4, width + 2.4
    cs = [c + t * L_ / 2 + n * W_ / 2, c - t * L_ / 2 + n * W_ / 2, c - t * L_ / 2 - n * W_ / 2, c + t * L_ / 2 - n * W_ / 2]
    face('paves', [V(q, Z + 0.06) for q in cs][::-1])
    for k in range(4):
        a, b = cs[k], cs[(k + 1) % 4]
        d = b - a; ln = float(np.linalg.norm(d)); box('bordure', (a + b) / 2, d / ln, np.array([-d[1], d[0]]) / ln, ln, 0.12, Z - 0.1, Z + 0.06)
    for s_ in (-1, 1):
        prev = None
        for x in np.linspace(-span / 2, span / 2, 33):
            p = c + t * x + n * s_ * width / 2
            q = (p, Z + h(x))
            if prev:
                (a, za), (b, zb) = prev, q
                face('metal_blanc', [V(a - n * 0.04, za), V(b - n * 0.04, zb), V(b - n * 0.04, zb + 0.18), V(a - n * 0.04, za + 0.18)])
                face('metal_blanc', [V(b + n * 0.04, zb), V(a + n * 0.04, za), V(a + n * 0.04, za + 0.18), V(b + n * 0.04, zb + 0.18)])
                face('metal_blanc', [V(a - n * 0.04, za + 0.18), V(b - n * 0.04, zb + 0.18), V(b + n * 0.04, zb + 0.18), V(a + n * 0.04, za + 0.18)])
            prev = q
    for x in np.arange(-span / 2 + 0.6, span / 2 - 0.3, 0.45):
        z = Z + h(x) + 0.18
        box('metal_blanc', c + t * x, t, n, 0.12, width + 0.6, z, z + 0.04)
    posts = (-span * 0.29, 0.0, span * 0.29)
    for x in posts:
        for s_ in (-1, 1):
            box('metal_blanc', c + t * x + n * s_ * width / 2, t, n, 0.12, 0.12, Z, Z + h(x) + 0.05)
    for x in np.linspace(-span * 0.31, span * 0.31, benches):
        box('banc', c + t * x, t, n, 2.0, 0.6, Z + 0.03, Z + 0.48)


# --- the ground of the zone the user circled (2026-11-02: its little roads gone: the map's ground and roads cut out
# there, <out>/zone.json 'cut'): a lawn, the McDonald's forecourt paved round it (3 m), the sidewalk carried over
# the loop road's old mouth on the diagonal street
ZONE_P = [np.array(q) for q in PLAN['zone']]


LAWN_TRIS = []


def poly_fill(key, ring, z, scale=3.0, keep=None):
    bm = BM[key]; uvl = bm.loops.layers.uv.active
    vs = [bm.verts.new(V(q, z)) for q in ring]
    edges = [bm.edges.new((a, b)) for a, b in zip(vs, vs[1:] + vs[:1])]
    res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    for f in res['geom']:
        if isinstance(f, bmesh.types.BMFace):
            f.normal_update()
            if f.normal.z < 0: f.normal_flip()
            for l in f.loops: l[uvl].uv = (l.vert.co.x / scale, l.vert.co.y / scale)
            if keep is not None: keep.append([[round(v.co.x, 2), round(-v.co.y, 2)] for v in f.verts])


# (its triangles: the ground's cut, src/city.js cuts with convex polygons only)
poly_fill('gazon', ZONE_P, Z + 0.03, keep=LAWN_TRIS)                          # (over the old little roads' sidewalks)
for a, b in PLAN['mouth']:                                       # (the sidewalk over the old mouth, 1 m pieces)
    a, b = np.array(a), np.array(b)
    d = b - a; ln = float(np.linalg.norm(d))
    if ln < 0.1: continue
    box('trottoir', (a + b) / 2, d / ln, np.array([-d[1], d[0]]) / ln, ln, 1.1, Z - 0.1, Z - 0.005)
# (where the user drew them, in pink: the long one along the street by the sea, a shorter one at the block's west)
PERGOLAS = [((-4126.0, 937.5), (1.0, 0.12), 16.0, 3), ((-4167.0, 946.5), (0.77, -0.63), 10.0, 2)]
# (2026-11-02, the user: no pergolas here — the Anfa Place McDonald's terrace instead, in the red area:
# tools/build_mcdo_terrace.py with MCDO_SITE=<out>/terrasse_site.json, written below)

# the McDonald's forecourt: its building (31 x 21 m) and 3 m round it, paved (its frame as below)
_xd = np.array([0.66, -0.75]); _xd /= np.linalg.norm(_xd); _zd = np.array([-_xd[1], _xd[0]])
_c = np.array(PLAN['site'])
_q = [_c + _xd * a * 18.6 + _zd * b * 13.5 for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
poly_fill('paves', _q, Z + 0.05, 2.4)
# --- café tables and chairs (2026-11-02, the user's red box: between the terrace's tip and the police station),
# on the terrace's tiles (extended there): a square teak table on a black post, four teak chairs round it
ZT = 0.17 + 0.04                                                 # (the terrace's floor: its anchor + its tiles)
CAFE = np.array([[-4100.0, 933.6], [-4092.6, 932.4], [-4091.9, 946.8]])


def in_tri(p, T_):
    s_ = [np.cross(T_[(i + 1) % 3] - T_[i], p - T_[i]) for i in range(3)]
    return all(x >= 0 for x in s_) or all(x <= 0 for x in s_)


def edge_d(p, T_):
    return min(np.linalg.norm(p - (a + np.clip(np.dot(p - a, b - a) / np.dot(b - a, b - a), 0, 1) * (b - a))) for a, b in zip(T_, np.roll(T_, -1, 0)))


tx_ = np.array([0.66, -0.75]); tx_ /= np.linalg.norm(tx_); nx_ = np.array([-tx_[1], tx_[0]])
n_cafe = 0
for a in np.arange(-15, 15, 2.6):
    for b in np.arange(-15, 15, 2.6):
        c = CAFE.mean(0) + tx_ * a + nx_ * b
        if not in_tri(c, CAFE) or edge_d(c, CAFE) < 1.3: continue
        n_cafe += 1
        box('metal_noir', c, tx_, nx_, 0.08, 0.08, ZT, ZT + 0.72)
        box('metal_noir', c, tx_, nx_, 0.5, 0.5, ZT, ZT + 0.03)
        box('teck', c, tx_, nx_, 0.8, 0.8, ZT + 0.72, ZT + 0.76)
        # its parasol: a white pole through the table, an eight-sided canopy (2.6 m across), its valance
        bmesh.ops.create_cone(BM['parasol'], cap_ends=True, segments=8, radius1=0.025, radius2=0.025, depth=2.5, matrix=Matrix.Translation(V(c, ZT + 1.25)))
        bmesh.ops.create_cone(BM['parasol'], cap_ends=False, segments=8, radius1=1.3, radius2=0.04, depth=0.5, matrix=Matrix.Translation(V(c, ZT + 2.3)))
        bmesh.ops.create_cone(BM['parasol'], cap_ends=False, segments=8, radius1=1.3, radius2=1.3, depth=0.18, matrix=Matrix.Translation(V(c, ZT + 1.96)))
        for k in range(4):
            d = [tx_, nx_, -tx_, -nx_][k]; side = np.array([-d[1], d[0]])
            q = c + d * 0.72
            box('teck', q, side, d, 0.44, 0.42, ZT + 0.44, ZT + 0.48)                 # (its seat)
            box('teck', q + d * 0.2, side, d, 0.44, 0.04, ZT + 0.48, ZT + 0.92)       # (its back, away from the table)
            for sa in (-1, 1):
                for sb in (-1, 1):
                    box('metal_noir', q + side * sa * 0.19 + d * sb * 0.18, side, d, 0.035, 0.035, ZT, ZT + 0.44)
print('CAFE tables', n_cafe)
# --- the steel balls (as on the Ain Diab corniche's sidewalk) -------------------------------------------------------
for x, z in PLAN['balls']:
    bmesh.ops.create_uvsphere(BM['inox'], u_segments=12, v_segments=8, radius=0.23, matrix=Matrix.Translation(V((x, z), Z + 0.2)))

objs = []
for key, bm in BM.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('am_' + key); bm.to_mesh(me); bm.free(); me.materials.append(M[key])
    o = bpy.data.objects.new('am_' + key, me); scene.collection.objects.link(o); objs.append(o)
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'site.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
print('SITE written', sum(len(o.data.polygons) for o in objs), 'faces')

# --- the green wall: hedge pieces along the plan's line ------------------------------------------------------------
H = np.array(PLAN['hedge'])
props = []
run = []
def flush(run):
    if len(run) < 3: return
    P = np.array([[h[0], h[1]] for h in run])
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for s in np.arange(0.95, S[-1] - 0.5, 1.9):
        p = np.array([np.interp(s, S, P[:, 0]), np.interp(s, S, P[:, 1])])
        a = np.array([np.interp(min(S[-1], s + 1), S, P[:, 0]), np.interp(min(S[-1], s + 1), S, P[:, 1])])
        b = np.array([np.interp(max(0, s - 1), S, P[:, 0]), np.interp(max(0, s - 1), S, P[:, 1])])
        t = a - b; t /= np.linalg.norm(t)
        p = p - np.array([np.interp(s, S, [h[2] for h in run]), np.interp(s, S, [h[3] for h in run])]) * 0.0
        props.append(['hedge_high_free', round(float(p[0]), 2), Z, round(float(p[1]), 2), round(float(math.atan2(-t[1], t[0])), 4)])
for i, h in enumerate(H):
    if h[4] and (not run or np.linalg.norm(h[:2] - run[-1][:2]) < 3.0): run.append(h)
    else:
        flush(run); run = [h] if h[4] else []
flush(run)
# (only along the zone's edge: the pieces left along the little roads now gone, inside the lawn, dropped)
ZP = np.array(PLAN['zone'])


def edge_dist(p):
    best = 1e9
    for a, b in zip(ZP, np.roll(ZP, -1, 0)):
        t = np.clip(np.dot(p - a, b - a) / max(1e-9, np.dot(b - a, b - a)), 0, 1)
        best = min(best, float(np.linalg.norm(p - (a + t * (b - a)))))
    return best


def inside_zone(p):
    x, z = p; c = False
    for (x1, z1), (x2, z2) in zip(ZP, np.roll(ZP, -1, 0)):
        if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1): c = not c
    return c


# (2026-11-02, the user's green arrow: closed up to the police station: from its south corner to the hedge's end)
P0, P1 = np.array([-4079.6, 943.0]), np.array([-4072.6, 942.4])
for s_ in np.arange(0.95, np.linalg.norm(P1 - P0), 1.9):
    t = (P1 - P0) / np.linalg.norm(P1 - P0); q = P0 + t * s_
    props.append(['hedge_high_free', round(float(q[0]), 2), Z, round(float(q[1]), 2), round(float(math.atan2(-t[1], t[0])), 4)])
props = [q for q in props if not inside_zone(np.array([q[1], q[3]])) or edge_dist(np.array([q[1], q[3]])) < 2.5]
json.dump(props, open(os.path.join(out, 'haie.props.json'), 'w'))
print('HEDGE pieces', len(props))

# --- the McDonald's: the Godot one's size (its scale per axis), turned square with the block, in its middle ----------
G = [-16.181, 0.0, 20.351, 0, 0.0, 37.375, 0.0, 0, -29.455, 0.0, -23.42, 0, -2618.372, -0.182, 333.066, 1]
sx = math.hypot(G[0], G[2]); sy = G[5]; sz = math.hypot(G[8], G[10])
xd = np.array([0.66, -0.75]); xd /= np.linalg.norm(xd)          # (its long side along the block, toward the police station)
zd = np.array([-xd[1], xd[0]])                                  # (as the Godot one: z = x turned the same way)
if np.sign(G[0] * G[10] - G[2] * G[8]) != np.sign(xd[0] * zd[1] - xd[1] * zd[0]): zd = -zd
site = np.array(PLAN['site'])
mid_model = -0.07                                               # (the building's middle along its x, in model units)
org = site - xd * mid_model * sx
matrix = [xd[0] * sx, 0, xd[1] * sx, 0, 0, sy, 0, 0, zd[0] * sz, 0, zd[1] * sz, 0, round(float(org[0]), 3), -0.182, round(float(org[1]), 3), 1]
# --- what it replaces: the map's buildings and trees on the block (its outline)
outline = PLAN['outline']
json.dump({'_doc': "tools/build_aindiab_mcdo.py: the McDonald's block at Ain Diab's corner (the map's buildings and trees on it gone)",
           'replace': [outline, PLAN['zone']], 'noTrees': True, 'cut': LAWN_TRIS, 'closedRoads': [PLAN['zone']],
           'mcdonalds': {'url': 'assets/godot/mcdonalds_cities_skylines_ii.glb', 'matrix': matrix}}, open(os.path.join(out, 'zone.json'), 'w'), indent=1)
print('MCDO matrix', [round(v, 2) for v in matrix])
# the terrace's site for tools/build_mcdo_terrace.py: this McDonald's, the user's red area (convex, between the
# building's pole side, the hedges and the police station)
TERRACE = [[-4145.0, 935.2], [-4137.8, 931.3], [-4092.6, 932.4], [-4091.8, 948.2], [-4122.0, 963.3],
           [-4136.0, 958.9], [-4148.4, 948.0]]          # (and back to the building's pole-side wall, as at Anfa Place)


def rounded_poly(P, r=3.0, k=8):
    """(2026-11-02, the user: no sharp corners on the floor) each corner an arc, up to r m (less on short sides)."""
    P = np.array(P, float); out_ = []
    for i in range(len(P)):
        a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        ang = math.acos(np.clip(np.dot(u, v), -1, 1))
        if ang > math.radians(175): out_.append(b); continue
        rr = min(r, 0.45 * np.linalg.norm(a - b) * math.tan(ang / 2), 0.45 * np.linalg.norm(c - b) * math.tan(ang / 2))
        dd = rr / math.tan(ang / 2)
        p0, p1 = b + u * dd, b + v * dd
        cen = b + (u + v) / np.linalg.norm(u + v) * rr / math.sin(ang / 2)
        a0, a1 = math.atan2(*(p0 - cen)[::-1]), math.atan2(*(p1 - cen)[::-1])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for t in np.linspace(0, 1, k): out_.append(cen + rr * np.array([math.cos(a0 + da * t), math.sin(a0 + da * t)]))
    return [[round(float(x), 2), round(float(z), 2)] for x, z in out_]


TERRACE = rounded_poly(TERRACE)
json.dump({'_doc': 'tools/build_aindiab_mcdo.py: the Ain Diab McDonald\'s terrace site (tools/build_mcdo_terrace.py MCDO_SITE)',
           'matrix': matrix, 'terrace': TERRACE}, open(os.path.join(out, 'terrasse_site.json'), 'w'), indent=1)

