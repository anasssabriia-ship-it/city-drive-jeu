"""The Ain Diab corniche of the user's two pictures
(tools/reality/sources/models9/corniche_ain_diab_1.jpeg, _2.jpeg, Gemini,
2026-10-25) along the road the user marked with palms, from its plan
(tools/plan_corniche_ain_diab.py: the map's sidewalks and the shore):
  - the promenade, from the sea-side sidewalk to the shore: speckled grey
    concrete, ochre bands across it, the ochre paved path winding along it
    (tools/prep_corniche_ain_diab_tex.py's textures), lawn
    islands in its middle (a round one, a rounded square turned like a
    diamond, a smaller round one, then long rounded rectangles, a band of
    slabs across between them; a sandy rim),
    the black and white post lamps each between two stone benches, the
    third picture's railing (tapered beige stone blades, four stainless
    tubes, a drain grate along its foot);
  - below it (3.5 m lower, as in the third picture, corniche_paillotes.jpeg;
    2026-10-29), the beach behind the promenade's stone wall, sloping back up
    to the old level (0.45 m down) at both ends, and at stairs every 110 m the
    beach clubs: a gravel ledge at the promenade's level behind the railing
    with terracotta pots and agaves and its reed fence, the thatched pyramid
    pavilion (the picture's own thatch, its finial), big green corrugated
    roofs with white cables on them, the red cabin with its reed fence and
    stacked orange cones, rows of white loungers and striped umbrellas, the
    tall mast and red flag, a floodlight on its pole;
  - the sea lowered there to stay under that beach (3.6 m at most): its drop,
    in metres, as an image over the area (<out>_sea.png, <out>.sea.json),
    fading out over 200 m offshore and along the beach's ends, read by
    src/ocean.js (addDrop);
  - on the sea-side sidewalk: fan palms in lawn squares, the stainless
    steel balls along the curb, the tall street lamps, litter bins;
  - across the road, on the far sidewalk's back edge: the villas' long wall
    (white and beige stretches, its coping, a garage door now and then),
    their gardens' greenery over it (the retaining wall's plant cut-outs)
    and trees and palms behind (the game's, in <out>.props.json).

    blender -b --python tools/build_corniche_ain_diab.py -- assets/corniche_ain_diab.glb
    CORNICHE_CFG=tools/corniche_ain_diab_sud_cfg.json blender -b --python tools/build_corniche_ain_diab.py -- assets/corniche_ain_diab_sud.glb

The second (2026-11-01): its continuation around the corner toward the hotel Bellevue, from its settings
(CORNICHE_CFG: the plan, the clubs, the beach's ramps; past 'beach_end' no beach: the promenade 'side' m
wide, a low curb and a hedge on its sea edge; nothing where a road crosses: the plan's 'gaps'; a yellow
cycle lane along the sidewalk). Without CORNICHE_CFG the first one, as it was.

Writes <out>.glb (game coordinates: a landmark at the origin), <out>.props.json
(palms and trees: src/main.js extraProps), <out>.json (replace, noTrees:
the map's trees on the promenade and the sea-side sidewalk; cut: the map's
ground under the beach) and the sea's drop (<out>.sea.json, <out>_sea.png).
"""
import sys, os, json, math
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
CFG = json.load(open(os.environ['CORNICHE_CFG'])) if os.environ.get('CORNICHE_CFG') else {}
PLAN = json.load(open(CFG.get('plan', 'tools/corniche_ain_diab_plan.json')))
GAPS = [g for g in PLAN.get('gaps', []) if g[1] > CFG.get('ignore_gaps_before', 0.0)]
BEACH_END = CFG.get('beach_end', 1e9)                       # (past it no beach, no railing: the promenade only)


PROM_END = CFG.get('promenade_end', 1e9)                   # (past it the sidewalk's palms, balls, lamps only)


def in_gap(u, pad=0.0, prom=True):
    return (prom and u > PROM_END) or any(a - pad <= u <= b + pad for a, b in GAPS)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
B = np.array(PLAN['sea_back']); C = np.array(PLAN['curb']); F = np.array(PLAN['far_back']); WD = np.array(PLAN['width'])
N = len(B)
S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))])
L = float(S[-1])
T = np.gradient(B, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
NS = np.c_[-T[:, 1], T[:, 0]]
NS *= np.sign(np.einsum('ij,ij->i', B - C, NS))[:, None]           # (toward the sea: away from the curb)
TF = np.gradient(F, axis=0)
_l = np.linalg.norm(TF, axis=1)
TF = np.where(_l[:, None] > 1e-6, TF / np.maximum(_l, 1e-9)[:, None], T)   # (where its line stands still: the promenade's)
NF = np.c_[-TF[:, 1], TF[:, 0]]
NF *= np.sign(np.einsum('ij,ij->i', C - F, NF))[:, None]           # (toward the road)
rng = np.random.default_rng(CFG.get('seed', 25))
print('CORNICHE %.0f m' % L)


def idx(u):
    u = min(max(u, 0), L)
    i = min(int(np.searchsorted(S, u, side='right') - 1), N - 2)
    return i, (u - S[i]) / max(1e-9, S[i + 1] - S[i])


def lerp(A, u):
    i, f = idx(u)
    return A[i] * (1 - f) + A[i + 1] * f


PROM_CORNER = None

def P(u, v):
    """The promenade's frame: u m along it, v m from the sidewalk's edge toward the sea."""
    n = lerp(NS, u); n /= np.linalg.norm(n)
    return PROM_CORNER(u, v) if PROM_CORNER else lerp(B, u) + n * v


# FAR_SHIFT (env, m): the far side pushed back that much (2026-11-03: the road widened by one lane on that side,
# tools/corniche_elargie); 0 = as built before
FAR_SHIFT = float(os.environ.get('FAR_SHIFT', '0'))


def PF(u, v):
    """The far side: v m from the far sidewalk's back edge toward the road (- behind the wall)."""
    n = lerp(NF, u); n /= np.linalg.norm(n)
    return lerp(F, u) + n * (v - FAR_SHIFT)


def WB(u):
    """From the sidewalk's edge to the shore (the plan)."""
    return float(np.interp(u, S, WD))


PROM = 15.5                                               # (the promenade's width: the beach clubs below it, past it)


# The last north bend is tighter than its 15.5 m inside offset. Keep the
# street edge fixed and repair the outer offset instead of generating folds.
if not CFG:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from corniche_corners.frame import north_frame
    _, PROM_CORNER, _, PROM_CORNER_INFO = north_frame(PLAN)

SIDE = CFG.get('side', PROM)                               # (past the beach's end)


PROM_OVERRIDE = CFG.get('prom_override')                  # (2026-11-09 : le garde-corps sur la ligne rouge de l'utilisateur)


def W(u):
    w = min(WB(u), PROM)
    if PROM_OVERRIDE and PROM_OVERRIDE[0][0] <= u <= PROM_OVERRIDE[-1][0]:
        return max(w, float(np.interp(u, *zip(*PROM_OVERRIDE))))
    if u <= BEACH_END: return w
    side = float(np.interp(u, *zip(*CFG['side_knots']))) if 'side_knots' in CFG else SIDE   # (narrower by a building's corner)
    return w + (side - w) * float(sstep(BEACH_END, BEACH_END + 15.0, u))


# --- How low the beach goes (2026-10-29): DROP under the promenade along the clubs, back up to the old
# beach (ZB0, 0.45 m down, just over the sea's -0.35) over the ends: its foot 3.5 m under the promenade; the sea is let down by up to SEA_DROP
# there (its water 0.6 m under the beach's foot), see the end of this script
DROP, ZB0, SEA_DROP = 3.05, -0.29, 3.6
CLUB_U = CFG.get('club_u', [70.0, 180.0, 290.0, 400.0, 510.0])
# (2026-11-08) the club entrances the user placed in Godot (tools/clubs_corniche/plan.py -> clubs.json 'ouvertures': u spans of
# their terraces over the beach): the railing open there, no reed fence there; a club of ours whose stairs fall in a span
# goes, one running into a span (its things 23.6 m each side of its stairs) moved back along u, clear of it
OUVERTURES, EMPRISES = [], []
if not CFG and os.path.exists('tools/clubs_corniche/clubs.json'):
    OUVERTURES = json.load(open('tools/clubs_corniche/clubs.json'))['ouvertures']
    EMPRISES = json.load(open('tools/clubs_corniche/clubs.json')).get('emprises', [])   # (sous le café : ni lampadaire ni banc)
    _cu = []
    for uc in CLUB_U:
        if any(a - 1.5 <= uc <= b + 1.5 for a, b in OUVERTURES): continue
        for a, b in OUVERTURES:
            if uc < a < uc + 24.0: uc = a - 24.0
            if uc - 24.0 < b < uc: uc = b + 24.0
        _cu.append(uc)
    print('clubs: entrées', OUVERTURES, 'nos clubs', CLUB_U, '->', _cu)
    CLUB_U = _cu
in_ouv = lambda u, pad=0.0: any(a - pad <= u <= b + pad for a, b in OUVERTURES)
LOW = tuple(CFG.get('low', (4.0, 44.0, 536.0, 596.0)))                         # (the ramps at the ends, in u: down from 4 to 44, up from 536 to 596)


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def low(u):
    """0 (old level) .. 1 (DROP under the promenade)."""
    return float(sstep(LOW[0], LOW[1], u) * (1 - sstep(LOW[2], LOW[3], u)))


def V(p, z):
    return Vector((float(p[0]), float(-p[1]), float(z)))


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def material(name, color=None, image=None, rough=0.9, metal=0.0, alpha=False, normal=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if normal:
        nt = m.node_tree.nodes.new('ShaderNodeTexImage'); nt.image = bpy.data.images.load(os.path.abspath(normal))
        nt.image.colorspace_settings.name = 'Non-Color'
        nm = m.node_tree.nodes.new('ShaderNodeNormalMap')
        m.node_tree.links.new(nt.outputs['Color'], nm.inputs['Color']); m.node_tree.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(image))
        src = t.outputs['Color']
        if color:
            mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1.0; mx.inputs['B'].default_value = (*srgb(color), 1)
            m.node_tree.links.new(src, mx.inputs['A']); src = mx.outputs['Result']
        m.node_tree.links.new(src, b.inputs['Base Color'])
        if alpha:
            r = m.node_tree.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
            m.node_tree.links.new(t.outputs['Alpha'], r.inputs[0]); m.node_tree.links.new(r.outputs[0], b.inputs['Alpha'])
            m.use_backface_culling = False
    elif color: b.inputs['Base Color'].default_value = (*srgb(color), 1)
    return m


def obj(name, bm, mats, fix=True):
    if fix: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:                                     # (open sheets: recalc may turn them over; flat ones face up)
        f.normal_update()
        if f.normal.z < -0.9 and f.calc_area() > 0.05 and not name.startswith(('cad_bancs', 'cad_poubelles')): f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    return o


def ribbon(bm, uvl, fn, u0, u1, v0, v1, z, step=1.0, scale=3.0, mi=0, up=True):
    """A flat strip from v0(u) to v1(u) at height z (callables or numbers), world-sized UVs."""
    v0f = v0 if callable(v0) else (lambda u, c=v0: c)
    v1f = v1 if callable(v1) else (lambda u, c=v1: c)
    us = list(np.arange(u0, u1, step)) + [u1]
    for a, b_ in zip(us, us[1:]):
        if in_gap((a + b_) / 2): continue
        q = [fn(a, v0f(a)), fn(b_, v0f(b_)), fn(b_, v1f(b_)), fn(a, v1f(a))]
        f = bm.faces.new([bm.verts.new(V(p, z)) for p in q])
        f.material_index = mi
        for l, p in zip(f.loops, q): l[uvl].uv = (p[0] / scale, p[1] / scale)
        if (f.normal.z < 0) == up: f.normal_flip()


def wall_strip(bm, uvl, fn, u0, u1, v, z0, z1, step=1.0, scale=3.0, mi=0):
    us = list(np.arange(u0, u1, step)) + [u1]
    for a, b_ in zip(us, us[1:]):
        if in_gap((a + b_) / 2): continue
        pa, pb = fn(a, v), fn(b_, v)
        f = bm.faces.new([bm.verts.new(V(pa, z0)), bm.verts.new(V(pb, z0)), bm.verts.new(V(pb, z1)), bm.verts.new(V(pa, z1))])
        f.material_index = mi
        for l, uv in zip(f.loops, [(a, z0), (b_, z0), (b_, z1), (a, z1)]): l[uvl].uv = (uv[0] / scale, uv[1] / scale)


def poly(bm, uvl, ring_uv, fn, z, mi=0, scale=3.0):
    """A flat polygon given in (u, v), mapped, filled."""
    vs = [bm.verts.new(V(fn(u, v), z)) for u, v in ring_uv]
    edges = [bm.edges.new((a, b_)) for a, b_ in zip(vs, vs[1:] + vs[:1])]
    res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    for f in res['geom']:
        if isinstance(f, bmesh.types.BMFace):
            f.material_index = mi
            f.normal_update()
            if f.normal.z < 0: f.normal_flip()
            for l in f.loops: l[uvl].uv = (l.vert.co.x / scale, l.vert.co.y / scale)


def cyl(bm, x, z0, h, r, seg=12, r2=None):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h,
                          matrix=Matrix.Translation(V(x, z0 + h / 2)))


def block(bm, c, t, n, along, across, z0, z1):
    """A box centred on c, its sides along t (length along) and n (across)."""
    corners = [c + t * along / 2 + n * across / 2, c - t * along / 2 + n * across / 2, c - t * along / 2 - n * across / 2, c + t * along / 2 - n * across / 2]
    lo = [bm.verts.new(V(q, z0)) for q in corners]; hi = [bm.verts.new(V(q, z1)) for q in corners]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for k in range(4): bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]))


Z = 0.16                                                  # (the promenade's top, at the sidewalk's)
concrete = material('cad_beton', None, 'assets/models9/corniche/beton.jpg', rough=0.85)     # (tools/prep_corniche_ain_diab_tex.py)
ochre = material('cad_ocre', None, 'assets/models9/corniche/ocre.jpg', rough=0.8)
grass = material('cad_gazon', '#8fc25a', 'assets/textures/road/grass.jpg', rough=0.95)
stone = material('cad_pierre', '#b8ad9c', 'assets/textures/sidewalk/curb_grey.jpg', rough=0.9)

# --- The promenade: slab, its sea edge, ochre bands across, the winding path ------------------------------
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
ribbon(bm, uvl, P, 0, L, 0.0, W, Z, mi=0, scale=4.0)
wall_strip(bm, uvl, P, 0, L, 0, -0.3, Z, mi=1)                              # (its edge on the sidewalk side, if any)
for u0_, u1_ in ((0, 0.0), (L, L)): pass
obj('cad_promenade', bm, [concrete, stone])
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
us = list(np.arange(0, L, 1.0)) + [L]
seawall = material('cad_mur_mer', '#c9bba3', 'assets/models9/corniche/beton.jpg', rough=0.9)
for a, b_ in zip(us, us[1:]):                                              # (the sea wall face, down to the beach and under it)
    if (a + b_) / 2 > BEACH_END or in_gap((a + b_) / 2): continue
    b_ = min(b_, BEACH_END)  # last half-metre must not sample the narrow hotel sidewalk
    pa, pb = P(a, W(a)), P(b_, W(b_))
    za, zb_ = ZB0 - DROP * low(a) - 0.6, ZB0 - DROP * low(b_) - 0.6
    f = bm.faces.new([bm.verts.new(V(pb, zb_)), bm.verts.new(V(pa, za)), bm.verts.new(V(pa, Z)), bm.verts.new(V(pb, Z))])
    for l, uv in zip(f.loops, [(b_, zb_), (a, za), (a, Z), (b_, Z)]): l[uvl].uv = (uv[0] / 3, uv[1] / 3)
    # (its coping: a band of lighter stone 0.25 m under the top, jutting 3 cm)
    pa2, pb2 = P(a, W(a) + 0.03), P(b_, W(b_) + 0.03)
    f = bm.faces.new([bm.verts.new(V(pb2, Z - 0.25)), bm.verts.new(V(pa2, Z - 0.25)), bm.verts.new(V(pa2, Z)), bm.verts.new(V(pb2, Z))])
    f.material_index = 1
    for l, uv in zip(f.loops, [(b_, 0), (a, 0), (a, 0.25), (b_, 0.25)]): l[uvl].uv = (uv[0] / 3, uv[1] / 3)
obj('cad_mur_mer', bm, [seawall, stone], fix=False)
if BEACH_END < L:                                                          # (past the beach: its edge, a curb, a hedge on it)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
    for a, b_ in zip(us, us[1:]):
        if a < BEACH_END or in_gap((a + b_) / 2): continue
        sans_haie = any(x0 <= (a + b_) / 2 <= x1 for x0, x1 in CFG.get('sans_haie', []))   # (2026-11-09 : devant les hôtels Nassa et Bellevue)
        for v0, v1, z0, z1, mi in ((-0.25, 0.0, -0.3, Z + 0.15, 0),) + (() if sans_haie else ((-1.0, -0.25, Z + 0.15, Z + 1.05, 1),)):
            q = [P(a, W(a) + v0), P(b_, W(b_) + v0), P(b_, W(b_) + v1), P(a, W(a) + v1)]
            lo = [bm.verts.new(V(p, z0)) for p in q]; hi = [bm.verts.new(V(p, z1)) for p in q]
            f = bm.faces.new(hi); f.material_index = mi
            for l, p in zip(f.loops, q): l[uvl].uv = (p[0] / 2, p[1] / 2)
            for k in range(4):
                f = bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k])); f.material_index = mi
                for l, uv in zip(f.loops, [(k, z0), (k + 1, z0), (k + 1, z1), (k, z1)]): l[uvl].uv = (uv[0] / 2, uv[1] / 2)
    obj('cad_bordure_haie', bm, [stone, material('cad_haie', '#4f7a3a', 'assets/textures/road/grass.jpg', rough=0.95)])


LO = 3.0 if CFG.get('cycle_lane') else 0.0                  # (the cycle lane along the sidewalk: the rest past it)


def path_v(u):
    value = LO + 0.66 * (W(u) - LO) + 1.7 * math.sin(2 * math.pi * u / 17.0) + 0.8 * math.sin(2 * math.pi * u / 41.0 + 1.0)
    if PROM_CORNER:
        a, b = PROM_CORNER_INFO['u_start'], PROM_CORNER_INFO['u_end']
        k = min(max(0., min(1., (u-a+10.)/10.)), max(0., min(1., (b+10.-u)/10.)))
        value += (0.66*W(u)-value)*k*k*(3-2*k)
    return value


bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
ribbon(bm, uvl, P, 0, L, lambda u: path_v(u) - 1.0, lambda u: path_v(u) + 1.0, Z + 0.012, step=0.5, scale=3.2)
# (bands across, in the gaps between the lawns: see LAWNS below)
PERIOD, LAWNS = 178.0, [('circle', 3.0, 0.44), ('diamond', 18.0, 0.32), ('circle', 28.0, 0.36)] + \
    [('band', a, a + 28.0) for a in (42.0, 76.0, 110.0, 144.0)]
for u0 in np.arange(0.0, L, PERIOD):
    for uc in (38.5, 73.0, 107.0, 141.0, 175.0):
        if u0 + uc + 1.3 < L - 1:
            ribbon(bm, uvl, P, u0 + uc - 0.65, u0 + uc + 0.65, 0.3, lambda uu: W(uu) - 0.4, Z + 0.008, step=1.3, scale=3.2)
obj('cad_ocre', bm, [ochre])
if LO:                                                                     # (the yellow cycle lane, its dashed line)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
    ribbon(bm, uvl, P, 0, L, 0.35, 2.65, Z + 0.016, step=0.5, scale=3.0)
    for u in np.arange(1.0, L - 1, 4.0):
        ribbon(bm, uvl, P, u, u + 2.0, 1.43, 1.57, Z + 0.02, step=1.0, scale=1.0, mi=1)
    obj('cad_piste_cyclable', bm, [material('cad_piste', '#d9b13b', 'assets/textures/road/asphalt.jpg', rough=0.85),
                                   material('cad_piste_ligne', '#f2f0ea', rough=0.7)])

# --- Lawn islands, as in the pictures, each with a thin sandy rim (the pattern: PERIOD, LAWNS above)
sand = material('cad_lisere', '#d8c49a', 'assets/textures/sidewalk/curb_grey.jpg', rough=0.9)


def rounded(corners, rr, k=5):
    """A polygon's corners rounded (rr m), the corners in order."""
    ring = []
    n_ = len(corners)
    for i in range(n_):
        p0, p1, p2 = np.array(corners[i - 1]), np.array(corners[i]), np.array(corners[(i + 1) % n_])
        a_, b_ = (p0 - p1) / np.linalg.norm(p0 - p1), (p2 - p1) / np.linalg.norm(p2 - p1)
        q0, q2 = p1 + a_ * rr, p1 + b_ * rr
        for t in np.linspace(0, 1, k):                                       # (a quadratic curve through the corner)
            ring.append(tuple((1 - t) ** 2 * q0 + 2 * t * (1 - t) * p1 + t * t * q2))
    return ring


def offset(ring, d):
    R = np.array(ring); n_ = len(R)
    area = 0.5 * sum(R[i - 1][0] * R[i][1] - R[i][0] * R[i - 1][1] for i in range(n_))
    out_ = []
    for i in range(n_):
        e0 = R[i] - R[i - 1]; e1 = R[(i + 1) % n_] - R[i]
        n0 = np.array([e0[1], -e0[0]]) / max(1e-9, np.linalg.norm(e0)); n1 = np.array([e1[1], -e1[0]]) / max(1e-9, np.linalg.norm(e1))
        nn = n0 + n1; nn /= max(1e-9, np.linalg.norm(nn))
        out_.append(tuple(R[i] + nn * d * (1 if area < 0 else -1)))
    return out_


bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
ISL = []
# (as in the user's first picture: in the middle of the promenade, about a third of its width: a round
# lawn, a rounded square turned like a diamond, a smaller round one, then long rounded rectangles one
# after the other, a band of slabs across between them; never within 1.3 m of the path)
for u0 in np.arange(0.0, L, PERIOD):
    shapes = []
    for kind, a_, b_ in LAWNS:
        if kind == 'band':
            ua, ub = u0 + a_, u0 + b_
            if ub > L - 2: continue
            wa = W((ua + ub) / 2) - LO
            top = min(min(path_v(x) for x in np.arange(ua, ub, 1.0)) - 1.3 - LO, 0.56 * wa)
            if LO and top - 0.24 * wa < 1.5: continue
            shapes.append(rounded([(ua, 0.24 * wa), (ub, 0.24 * wa), (ub, top), (ua, top)], 1.6))
            continue
        uc = u0 + a_ + b_ * (W(u0 + a_) - LO) / 2
        wc = W(uc) - LO
        if uc > L - 8: continue
        if kind == 'circle':
            r = b_ * wc / 2
            vc = min(0.3 * wc, path_v(uc) - 1.3 - r - LO)
            if LO and vc - r < 0.3: continue
            shapes.append([(uc + r * math.cos(t), vc + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)])
        else:
            s_ = b_ * wc; ang = math.radians(40)
            vc = min(0.33 * wc, path_v(uc) - 1.3 - s_ * 0.7 - LO)
            if LO and vc - s_ * 0.7 < 0.0: continue
            sq = [(uc + x * math.cos(ang) - y * math.sin(ang), vc + x * math.sin(ang) + y * math.cos(ang))
                  for x, y in ((-s_ / 2, -s_ / 2), (s_ / 2, -s_ / 2), (s_ / 2, s_ / 2), (-s_ / 2, s_ / 2))]
            shapes.append(rounded(sq, 1.3))
    for ring in shapes:
        ring = [(q[0], q[1] + LO) for q in ring]
        ru = [q[0] for q in ring]
        if any(in_gap(x, 1.5) for x in np.linspace(min(ru), max(ru), 12)): continue
        poly(bm, uvl, offset(ring, 0.25), P, Z + 0.02, mi=1)
        poly(bm, uvl, ring, P, Z + 0.035, mi=0)
        ISL.append(ring)
obj('cad_gazon', bm, [grass, sand])

# --- Post lamps and benches along the path, the railing on the sea ---------------------------------------
black = material('cad_noir', '#1d1f22', rough=0.5, metal=0.4)
glow = material('cad_blanc_lampe', '#f4f3ee', rough=0.3)
glow.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 0.97, 0.9, 1)
glow.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.6
bm_b = bmesh.new(); bm_w = bmesh.new(); bm_bench = bmesh.new()
# (as in the pictures: a bench, the lamp between, a bench, in a row by the path, every 16 m)
for k, u in enumerate(np.arange(8.0, L - 4, 16.0)):
    if in_gap(u, 3.0) or any(a - 2.5 <= u <= b + 2.5 for a, b in EMPRISES): continue
    v = path_v(u) + 1.55
    if u > BEACH_END: v = min(v, W(u) - 1.6)                               # (clear of the hedge)
    t = P(u + 1, v) - P(u - 1, v); t /= np.linalg.norm(t)
    n = np.array([-t[1], t[0]])
    p = P(u, v)
    cyl(bm_b, p, Z, 3.4, 0.11)
    cyl(bm_w, p, Z + 3.4, 1.0, 0.115)
    for side in (-1, 1):
        c = p + t * side * 1.75
        block(bm_bench, c + t * 0.6, t, n, 0.32, 0.42, Z, Z + 0.42)
        block(bm_bench, c - t * 0.6, t, n, 0.32, 0.42, Z, Z + 0.42)
        block(bm_bench, c, t, n, 1.7, 0.5, Z + 0.42, Z + 0.54)
obj('cad_lampes_poteaux', bm_b, [black]); obj('cad_lampes_tetes', bm_w, [glow]); obj('cad_bancs', bm_bench, [material('cad_banc', '#d7d2c8', rough=0.8)])

steel = material('cad_inox', '#c7c9cc', rough=0.22, metal=1.0)
blade = material('cad_montant', '#f3e2bd', 'assets/textures/sidewalk/curb_grey.jpg', rough=0.75)
grate = material('cad_grille', None, 'assets/models9/corniche/grille.jpg', rough=0.6, metal=0.5)
# --- The railing of the third picture: on a stone curb (0.5 m, 0.28 m high, its top slab jutting), tapered
# beige stone blades every 2.4 m, four stainless tubes through them, the top one thicker; a drain grate
# along its foot on the promenade. Openings where the stairs go down to the beach clubs (STAIRS).
STAIRS = [u for u in CLUB_U]
gap = lambda u: any(abs(u - q) < 1.3 for q in STAIRS) or in_ouv(u)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
for a, b_ in zip(us, us[1:]):
    if gap((a + b_) / 2) or (a + b_) / 2 > BEACH_END: continue
    b_ = min(b_, BEACH_END)
    q = [P(a, W(a) - 0.5), P(b_, W(b_) - 0.5), P(b_, W(b_)), P(a, W(a))]
    lo = [bm.verts.new(V(p, Z)) for p in q]; hi = [bm.verts.new(V(p, Z + 0.28)) for p in q]
    f = bm.faces.new(hi)
    for k in range(4): bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]))
    q2 = [P(a, W(a) - 0.56), P(b_, W(b_) - 0.56), P(b_, W(b_) + 0.04), P(a, W(a) + 0.04)]
    lo = [bm.verts.new(V(p, Z + 0.28)) for p in q2]; hi = [bm.verts.new(V(p, Z + 0.34)) for p in q2]
    bm.faces.new(hi)
    for k in range(4): bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]))
obj('cad_rambarde_muret', bm, [stone])
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
ribbon(bm, uvl, P, 0, min(L, BEACH_END), lambda u: W(u) - 0.85, lambda u: W(u) - 0.56, Z + 0.004, scale=1.0)
obj('cad_caniveau', bm, [grate])
ZR = Z + 0.34
bm_p = bmesh.new(); bm_r = bmesh.new()
posts = [u for u in np.arange(0.6, min(L, BEACH_END), 2.4) if not gap(u)]
for u in posts:
    c = P(u, W(u) - 0.27)
    t = P(u + 0.5, W(u) - 0.27) - P(u - 0.5, W(u) - 0.27); t /= np.linalg.norm(t); n = np.array([-t[1], t[0]])
    # (a blade: 0.13 m thick along the rail, 0.36 m deep at its foot to 0.2 m at its rounded top, 1.12 m)
    prof = [(-0.18, 0.0), (0.18, 0.0), (0.13, 0.85), (0.1, 1.05), (0.03, 1.12), (-0.05, 1.12), (-0.1, 1.05), (-0.1, 0.0)]
    vs = {}
    for side in (-1, 1):
        vs[side] = [bm_p.verts.new(V(c + n * d + t * side * 0.065, ZR + h)) for d, h in prof]
    bm_p.faces.new(vs[-1]); bm_p.faces.new(vs[1][::-1])
    m_ = len(prof)
    for k in range(m_):
        bm_p.faces.new((vs[-1][k], vs[1][k], vs[1][(k + 1) % m_], vs[-1][(k + 1) % m_]))
runs, cur = [], []
for u in posts:
    if cur and u - cur[-1] > 3.0: runs.append(cur); cur = []
    cur.append(u)
runs.append(cur)
for run in runs:
    for a, b_ in zip(run, run[1:]):
        pa, pb = P(a, W(a) - 0.27), P(b_, W(b_) - 0.27)
        t = pb - pa; ln = np.linalg.norm(t); t /= ln; n = np.array([-t[1], t[0]])
        for h, r in ((0.3, 0.022), (0.55, 0.022), (0.8, 0.022), (1.12, 0.04)):
            m_ = (pa + pb) / 2
            bmesh.ops.create_cone(bm_r, cap_ends=False, segments=10, radius1=r, radius2=r, depth=ln + 0.02,
                                  matrix=Matrix.Translation(V(m_, ZR + h)) @ Vector((t[0], -t[1], 0)).to_track_quat('Z', 'X').to_matrix().to_4x4())
obj('cad_rambarde_montants', bm_p, [blade]); obj('cad_rambarde_tubes', bm_r, [steel])

# --- Below it, the beach (2026-10-29: its foot DROP under the old one along the clubs, see low()), from the
# promenade's wall to past the shore (the map's ground cut out there: <out>.json 'cut'), sloping into the water
sandm = material('cad_sable', None, 'assets/models9/corniche/sable.jpg', rough=1.0)
FAR = 30.0
PROF = ((0.0, 0.0), (6.0, -0.1), (12.0, -0.7), (FAR, -2.4))     # (past the old shore + 2 m: d, its fall)


def zbeach(u):
    return ZB0 - DROP * low(u)


def beach_v(u):
    """Where the flat beach starts sloping (v)."""
    return max(WB(u) + 2.0, W(u) + 1.0)


HOOK = CFG.get('hook', 603.0)                                                    # (past it the line turns hard toward the sea)


def PB(u, v):
    """The beach's frame: as P, its normal held past the line's last hook (no folds there)."""
    n = lerp(NS, min(u, HOOK)); n /= np.linalg.norm(n)
    return P(u, W(u)) + n * (v - W(u))


def ground(u, v):
    w0, wb, z0 = W(u), beach_v(u), zbeach(u)
    return float(np.interp(v, [w0] + [wb + d for d, _ in PROF], [z0] + [z0 + dz for _, dz in PROF]))


bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
for a, b_ in zip(us, us[1:]):
    if a >= BEACH_END: continue
    rows = []
    for u in (a, b_):
        w0, wb, z0 = W(u), beach_v(u), zbeach(u)
        rows.append([(PB(u, w0), z0)] + [(PB(u, wb + d), z0 + dz) for d, dz in PROF])
    for k in range(len(rows[0]) - 1):
        q = [rows[0][k], rows[1][k], rows[1][k + 1], rows[0][k + 1]]
        f = bm.faces.new([bm.verts.new(V(p, z)) for p, z in q])
        for l, (p, z) in zip(f.loops, q): l[uvl].uv = (p[0] / 4, p[1] / 4)
obj('cad_plage', bm, [sandm])
BEACH_TOP = {'u': [float(u) for u in us], 'z': [zbeach(u) for u in us]}

# stairs down at each club (2.4 m wide, out from the wall): 9 steps, a landing, 9 steps, the last riser
# onto the sand (20 risers over the 3.5 m), low stone walls on both sides
STAIR_W = 2.4
bm = bmesh.new()
for u in CLUB_U:
    t = P(u + 0.5, W(u)) - P(u - 0.5, W(u)); t /= np.linalg.norm(t); n = np.array([-t[1], t[0]])
    if np.dot(n, P(u, W(u) + 1) - P(u, W(u))) < 0: n = -n
    z0 = zbeach(u) - 0.2
    rise = (Z - zbeach(u)) / 20
    treads = [(0.3 * k, 0.3 * (k + 1), Z - rise * (k + 1)) for k in range(9)]
    treads.append((2.7, 3.9, Z - rise * 10))
    treads += [(3.9 + 0.3 * k, 3.9 + 0.3 * (k + 1), Z - rise * (11 + k)) for k in range(9)]
    for d0, d1, zt in treads:
        c = P(u, W(u)) + n * (d0 + d1) / 2
        block(bm, c, t, n, STAIR_W, d1 - d0, z0, zt)
        for side in (-1, 1):                                                    # (its walls, 0.9 m over the steps)
            if side > 0 and d1 <= 2.8: continue                                   # (there the ledge's side)
            block(bm, c + t * side * (STAIR_W / 2 + 0.1), t, n, 0.2, d1 - d0, z0, zt + 0.9)
obj('cad_escaliers', bm, [stone])

# --- The beach clubs (the third picture), one at each stairs. Right of the stairs (seen from the sea: +u) a
# ledge at the promenade's level behind the railing, white gravel, terracotta pots with agaves, a reed
# fence on its edge (the reeds down its face to the sand); under it the big thatched pavilion (its pyramid
# roof's ridge as high as the railing, the picture's thatch, its finial), the red cabin with its reed fence
# and stacked orange cones, a green corrugated roof over the bar; left of the stairs a big green corrugated
# roof from right under the promenade, white cables lying on it; rows of white loungers and striped
# umbrellas toward the sea; the tall mast and red flag; a floodlight on its pole
# The thatch: « Hut » by elliot (Sketchfab, CC BY 4.0, credited in index.html), its straw tile and normal map,
# 2.4 m a tile (8 courses: 0.3 m each); THATCH=photo for the one cut out of the user's picture (2 m x 1.5 m)
if os.environ.get('THATCH') == 'photo':
    thatch = material('cad_chaume', None, 'assets/models9/corniche/chaume.jpg', rough=1.0); THATCH_TILE = (2.0, 1.5)
else:
    thatch = material('cad_chaume', None, 'assets/models9/corniche/chaume_hut.jpg', rough=0.95,
                      normal='assets/models9/corniche/chaume_hut_normal.jpg'); THATCH_TILE = (2.4, 2.4)
reed = material('cad_roseau', None, 'assets/models9/corniche/roseau.jpg', rough=0.95)
green_sheet = material('cad_tole', '#c8d6c8', 'assets/models9/corniche/tole_verte.jpg', rough=0.55, metal=0.3)
gravel = material('cad_gravier', None, 'assets/models9/corniche/gravier.jpg', rough=1.0)
ledge_m = material('cad_corniche_muret', '#cfc4b2', 'assets/models9/corniche/beton.jpg', rough=0.9)
wood = material('cad_bois', '#5a4330', rough=0.85)
terra = material('cad_terre_cuite', '#c27a4e', rough=0.8)
soil = material('cad_terreau', '#4a3a2c', rough=1.0)
orange = material('cad_pot_orange', '#ec6a1e', rough=0.6)
agave = material('cad_agave', '#7d9a5c', rough=0.7)
red = material('cad_cabane_rouge', '#b5302b', rough=0.7)
white_l = material('cad_transat', '#f3f2ee', rough=0.6)
umb_w = material('cad_parasol', '#eef1f3', rough=0.7)
umb_b = material('cad_parasol_raie', '#56809f', rough=0.7)
mast = material('cad_mat', '#d9d9d9', rough=0.35, metal=0.7)
cable = material('cad_cable', '#f4f4f2', rough=0.5)
dark = material('cad_projecteur', '#24272b', rough=0.4, metal=0.6)
KEYS = {'thatch': [thatch], 'reed': [reed], 'sheet': [green_sheet], 'gravel': [gravel], 'ledge': [ledge_m], 'wood': [wood],
        'terra': [terra], 'soil': [soil], 'orange': [orange], 'agave': [agave], 'red': [red], 'lounger': [white_l],
        'umb': [umb_w, umb_b], 'mast': [mast], 'cable': [cable], 'dark': [dark]}
CL = {k: bmesh.new() for k in KEYS}
UV = {k: CL[k].loops.layers.uv.verify() for k in CL}


def Q(uc, a, d):
    """A club's frame: a m along the promenade from its stairs, d m out from the promenade's wall."""
    return P(uc + a, W(uc + a) + d)


def G(uc, a, d):
    """The sand's height there."""
    return ground(uc + a, W(uc + a) + d)


def quadf(key, pts3, uvs):
    f = CL[key].faces.new([CL[key].verts.new(p) for p in pts3])
    for l, uv in zip(f.loops, uvs): l[UV[key]].uv = uv
    return f


def boxq(key, uc, a0, a1, d0, d1, z0, z1, scale=2.0):
    """A box in the club's frame, world-sized UVs on its sides."""
    c = [Q(uc, a0, d0), Q(uc, a1, d0), Q(uc, a1, d1), Q(uc, a0, d1)]
    lo = [V(p, z0) for p in c]; hi = [V(p, z1) for p in c]
    quadf(key, hi, [(p.x / scale, p.y / scale) for p in hi])
    for k in range(4):
        e = (c[(k + 1) % 4] - c[k]); ln = float(np.linalg.norm(e))
        quadf(key, [lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]], [(0, z0 / scale), (ln / scale, z0 / scale), (ln / scale, z1 / scale), (0, z1 / scale)])


def rod(key, p0, p1, r, seg=6):
    """A thin round bar from p0 to p1 (Vectors)."""
    d = p1 - p0
    bmesh.ops.create_cone(CL[key], cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d.length,
                          matrix=Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), calc_uvs=True)


def frame(uc):
    t = Q(uc, 1, 0) - Q(uc, 0, 0); t /= np.linalg.norm(t)
    n = Q(uc, 0, 1) - Q(uc, 0, 0); n /= np.linalg.norm(n)
    return t, n


def pyramid(uc, ac, dc, side, z_eave, rise):
    """The thatched pavilion's roof: a square pyramid (its eaves jut 0.6 m), the picture's thatch with its
    courses along the eaves and its strands down the slope (2 m x 1.5 m a tile), a 0.25 m thick eave, rolls
    along its hips, the wooden ceiling under it, the finial on top (a bundle of thatch, its collar, its point)."""
    h = side / 2 + 0.6
    cs = [Q(uc, ac - h, dc - h), Q(uc, ac + h, dc - h), Q(uc, ac + h, dc + h), Q(uc, ac - h, dc + h)]
    apex = V(Q(uc, ac, dc), z_eave + rise)
    slope = math.hypot(h, rise)
    T = CL['thatch']; uv = UV['thatch']
    for k in range(4):
        p0, p1 = V(cs[k], z_eave), V(cs[(k + 1) % 4], z_eave)
        f = T.faces.new([T.verts.new(p0), T.verts.new(p1), T.verts.new(apex)])
        tu, tv = THATCH_TILE
        for l, w in zip(f.loops, [(0, 0), (2 * h / tu, 0), (h / tu, slope / tv)]): l[uv].uv = w
        q0, q1 = V(cs[k], z_eave - 0.25), V(cs[(k + 1) % 4], z_eave - 0.25)
        quadf('thatch', [q0, q1, p1, p0], [(0, -0.25 / tv), (2 * h / tu, -0.25 / tv), (2 * h / tu, 0), (0, 0)])
        # (the ceiling, facing down)
        c0, c1, ca = V(cs[k], z_eave - 0.25), V(cs[(k + 1) % 4], z_eave - 0.25), apex - Vector((0, 0, 0.3))
        quadf('wood', [c1, c0, ca], [(0, 0), (1, 0), (0.5, 1)])
        # (the hip's roll)
        rod('thatch', V(cs[k], z_eave + 0.04), apex + Vector((0, 0, 0.06)), 0.13, seg=8)
    bmesh.ops.create_cone(T, cap_ends=True, segments=12, radius1=0.42, radius2=0.2, depth=0.55, calc_uvs=True,
                          matrix=Matrix.Translation(apex + Vector((0, 0, 0.12))))
    bmesh.ops.create_cone(T, cap_ends=True, segments=12, radius1=0.24, radius2=0.24, depth=0.12, calc_uvs=True,
                          matrix=Matrix.Translation(apex + Vector((0, 0, 0.45))))
    bmesh.ops.create_cone(T, cap_ends=True, segments=12, radius1=0.2, radius2=0.02, depth=0.75, calc_uvs=True,
                          matrix=Matrix.Translation(apex + Vector((0, 0, 0.88))))


def lathe(key, c, z0, prof, seg=14):
    """A turned shape (pot): prof = [(radius, height)], its bottom closed."""
    B_ = CL[key]
    rings = [[B_.verts.new(V(c + np.array([math.cos(t), math.sin(t)]) * r, z0 + h))
              for t in np.linspace(0, 2 * math.pi, seg, endpoint=False)] for r, h in prof]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg):
            f = B_.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
            for l, w in zip(f.loops, [(k / seg, 0), ((k + 1) / seg, 0), ((k + 1) / seg, 1), (k / seg, 1)]): l[UV[key]].uv = w
    B_.faces.new(rings[0][::-1])


def pot(c, z0, r, h):
    """A bellied terracotta pot (the picture's), its soil and an agave in it."""
    lathe('terra', c, z0, [(0.55 * r, 0), (0.85 * r, 0.18 * h), (r, 0.5 * h), (0.86 * r, 0.84 * h), (0.78 * r, 0.9 * h), (0.86 * r, 0.93 * h), (0.86 * r, h), (0.78 * r, h)])
    bmesh.ops.create_cone(CL['soil'], cap_ends=True, segments=12, radius1=0.78 * r, radius2=0.78 * r, depth=0.04,
                          matrix=Matrix.Translation(V(c, z0 + h - 0.08)))
    agave_at(c, z0 + h - 0.06, 0.55 + 0.9 * r)


def agave_at(c, z, size):
    """Long pointed leaves in a rosette, some upright, some arching out."""
    A = CL['agave']
    for k in range(16):
        ang = k * 2.39996 + 0.3; tilt = 0.35 + 0.9 * ((k * 7) % 5) / 4
        d = np.array([math.cos(ang), math.sin(ang)])
        ln = size * (0.7 + 0.3 * ((k * 3) % 4) / 3)
        base = V(c, z); mid = V(c + d * ln * 0.5 * math.cos(tilt), z + ln * 0.55 * math.sin(tilt))
        tip = V(c + d * ln * math.cos(tilt * 0.75), z + ln * math.sin(tilt) * 0.8)
        side = Vector((-d[1], -d[0], 0)) * 0.045 * size
        vs = [A.verts.new(base - side), A.verts.new(base + side), A.verts.new(mid + side * 0.8), A.verts.new(mid - side * 0.8)]
        A.faces.new(vs)
        A.faces.new([vs[3], vs[2], A.verts.new(tip)])


def green_roof(uc, a0, a1, d0, d1, z0, z1, posts=True):
    """A roof of green corrugated sheets falling from z0 (d0) to z1 (d1), its waves down the slope, the sheets
    a little uneven, on wooden posts along its low edge and a beam (posts: from the sand)."""
    S_ = CL['sheet']; uv = UV['sheet']
    na, nd = max(2, int((a1 - a0) / 1.0)), max(2, int((d1 - d0) / 1.0))
    grid = []
    for i in range(na + 1):
        a = a0 + (a1 - a0) * i / na
        row = []
        for j in range(nd + 1):
            d = d0 + (d1 - d0) * j / nd
            z = z0 + (z1 - z0) * j / nd + 0.05 * math.sin(a * 0.9 + d * 1.7) * (0 < j < nd) - 0.03 * ((i % 3) == 0)
            row.append((S_.verts.new(V(Q(uc, a, d), z)), (a, d)))
        grid.append(row)
    for i in range(na):
        for j in range(nd):
            q = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]
            f = S_.faces.new([v for v, _ in q])
            for l, (_, (a, d)) in zip(f.loops, q): l[uv].uv = (a / 1.0, d / 1.0)
    # (its edge band)
    for (aa, dd0, dd1) in ((a0, d0, d1), (a1, d0, d1)):
        quadf('sheet', [V(Q(uc, aa, dd0), z0 - 0.15), V(Q(uc, aa, dd1), z1 - 0.15), V(Q(uc, aa, dd1), z1), V(Q(uc, aa, dd0), z0)],
              [(0, 0), (1, 0), (1, 0.15), (0, 0.15)])
    quadf('sheet', [V(Q(uc, a0, d1), z1 - 0.15), V(Q(uc, a1, d1), z1 - 0.15), V(Q(uc, a1, d1), z1), V(Q(uc, a0, d1), z1)],
          [(0, 0), (a1 - a0, 0), (a1 - a0, 0.15), (0, 0.15)])
    if posts:
        for a in np.arange(a0 + 0.3, a1, 3.6):
            for d in sorted({d1 - 0.3} | ({d0 + 0.3} if d0 > 0.5 else set())):
                zz = z0 + (z1 - z0) * (d - d0) / (d1 - d0)
                boxq('wood', uc, a - 0.08, a + 0.08, d - 0.08, d + 0.08, G(uc, a, d) - 0.1, zz - 0.02, 1.0)
        for d in sorted({d1 - 0.3} | ({d0 + 0.3} if d0 > 0.5 else set())):
            zz = z0 + (z1 - z0) * (d - d0) / (d1 - d0)
            boxq('wood', uc, a0 + 0.1, a1 - 0.1, d - 0.07, d + 0.07, zz - 0.22, zz - 0.02, 1.0)


def cables(uc, a0, a1, d0, d1, z0, z1, n_):
    """White cables lying loose on a sloping roof, wandering along it."""
    for k in range(n_):
        dk = d0 + (d1 - d0) * (k + 0.5) / n_
        pts = []
        for a in np.arange(a0, a1 + 0.01, 0.5):
            d = dk + 0.6 * math.sin(a * 0.45 + k * 1.9) + 0.25 * math.sin(a * 1.3 + k)
            d = min(max(d, d0 + 0.2), d1 - 0.2)
            pts.append(V(Q(uc, a, d), z0 + (z1 - z0) * (d - d0) / (d1 - d0) + 0.07))
        for p, q in zip(pts, pts[1:]): rod('cable', p, q, 0.018, seg=4)


def cones(c, z0, count):
    """A stack of orange cones (the picture's, on the cabin)."""
    for k in range(count):
        bmesh.ops.create_cone(CL['orange'], cap_ends=True, segments=10, radius1=0.2, radius2=0.06, depth=0.5,
                              matrix=Matrix.Translation(V(c, z0 + 0.25 + 0.11 * k)))
    bmesh.ops.create_cone(CL['orange'], cap_ends=True, segments=10, radius1=0.25, radius2=0.25, depth=0.04,
                          matrix=Matrix.Translation(V(c, z0 + 0.02)))


def umbrella(c, z0):
    """A parasol: its pole, a striped canopy (white and blue, 12 panels)."""
    bmesh.ops.create_cone(CL['mast'], cap_ends=True, segments=6, radius1=0.03, radius2=0.03, depth=2.4, matrix=Matrix.Translation(V(c, z0 + 1.2)))
    res = bmesh.ops.create_cone(CL['umb'], cap_ends=False, segments=12, radius1=1.45, radius2=0.04, depth=0.5, matrix=Matrix.Translation(V(c, z0 + 2.35)))
    faces = {f for v in res['verts'] for f in v.link_faces}
    cc = V(c, 0)
    for f in faces:
        m_ = f.calc_center_median() - cc
        f.material_index = int((math.atan2(m_.y, m_.x) + math.pi) / (2 * math.pi) * 12) % 2


for i, uc in enumerate(CLUB_U):
    zbot = zbeach(uc)
    depth = min(30.0, max(18.0, WB(uc) + 6.0 - W(uc)))                  # (30: where the shore is far, the loungers near the clubs)
    t, n = frame(uc)
    # the ledge at the promenade's level, its gravel, pots and agaves; its reed fence, the reeds down its face
    LA0, LA1, LD = 1.3, 23.5, 2.8
    boxq('ledge', uc, LA0, LA1, 0.0, LD, zbot - 0.3, Z, 2.0)
    boxq('gravel', uc, LA0 + 0.1, LA1 - 0.1, 0.05, LD - 0.12, Z, Z + 0.03, 1.0)
    for k, a in enumerate(np.arange(3.0, 22.5, 2.3)):
        r = 0.3 + 0.08 * (k % 3 == 1) - 0.06 * (k % 4 == 3)
        pot(Q(uc, a, 1.15 + 0.45 * (k % 2)), Z + 0.03, r, 1.9 * r)
    boxq('reed', uc, LA0, LA1 + 0.1, LD, LD + 0.1, zbot - 0.05, Z + 1.25, 2.0)
    boxq('reed', uc, LA0 - 0.1, LA0, 1.6, LD, Z, Z + 1.25, 2.0)
    # the reed fences of its sides, 2.3 m high, from the wall toward the sea
    for a in (-23.6, 23.6):
        boxq('reed', uc, a - 0.05, a + 0.05, 0.0 if a < 0 else LD + 0.1, depth - 1.0, zbot - 0.05, zbot + 2.3, 2.0)
    # the thatched pavilion: wooden posts, a deck, its pyramid roof (the ridge level with the railing's top)
    side = 11.0
    ac, dc = 7.4, LD + 0.9 + side / 2
    z_eave = Z - 0.75
    boxq('wood', uc, ac - side / 2 - 0.3, ac + side / 2 + 0.3, dc - side / 2 - 0.3, dc + side / 2 + 0.3, zbot - 0.1, zbot + 0.2, 1.0)
    for pa in (-1, 0, 1):
        for pd in (-1, 0, 1):
            if pa == 0 and pd == 0: continue
            boxq('wood', uc, ac + pa * side / 2 - 0.11, ac + pa * side / 2 + 0.11, dc + pd * side / 2 - 0.11, dc + pd * side / 2 + 0.11, zbot + 0.2, z_eave - 0.2, 1.0)
    for pd in (-1, 1):                                                             # (the eave beams)
        boxq('wood', uc, ac - side / 2 - 0.15, ac + side / 2 + 0.15, dc + pd * side / 2 - 0.12, dc + pd * side / 2 + 0.12, z_eave - 0.45, z_eave - 0.2, 1.0)
        boxq('wood', uc, ac + pd * side / 2 - 0.12, ac + pd * side / 2 + 0.12, dc - side / 2 - 0.15, dc + side / 2 + 0.15, z_eave - 0.45, z_eave - 0.2, 1.0)
    pyramid(uc, ac, dc, side, z_eave, 2.9)
    # the bar under it: a counter, stools
    boxq('wood', uc, ac - 2.5, ac + 2.5, dc - 0.4, dc + 0.4, zbot + 0.2, zbot + 1.25, 1.0)
    # the red cabin, its flat roof just under the ledge, its reed fence, the orange cones stacked on it
    CA0, CA1, CD0, CD1 = 14.2, 21.8, LD + 0.3, LD + 4.4
    ztop = Z - 0.3
    boxq('red', uc, CA0, CA1, CD0, CD1, zbot - 0.1, ztop, 2.0)
    boxq('dark', uc, 16.2, 17.6, CD1, CD1 + 0.03, zbot, zbot + 2.2, 1.0)                    # (its door)
    boxq('wood', uc, CA0 - 0.15, CA1 + 0.15, CD0 - 0.15, CD1 + 0.15, ztop, ztop + 0.12, 1.0)
    boxq('reed', uc, CA0 - 0.1, CA1 + 0.1, CD1 + 0.05, CD1 + 0.15, ztop + 0.12, ztop + 1.05, 2.0)
    for a in (CA0 - 0.1, CA1 + 0.05):
        boxq('reed', uc, a, a + 0.05, CD0 - 0.1, CD1 + 0.1, ztop + 0.12, ztop + 1.05, 2.0)
    boxq('reed', uc, CA0 - 1.2, CA0 - 1.1, CD1 - 1.0, CD1 + 3.0, zbot - 0.05, zbot + 2.0, 2.0)      # (its fence by the bar)
    for k, a in enumerate(np.arange(CA0 + 0.5, CA1 - 0.3, 0.65)):
        cones(Q(uc, a, CD1 - 0.45 - 0.5 * (k % 2)), ztop + 0.12, 3 + (k % 3))
    # the green roof over the bar in front of the cabin
    green_roof(uc, 14.0, 23.4, CD1 + 0.3, CD1 + 6.5, zbot + 3.0, zbot + 2.55)
    # left of the stairs, the big green roof from right under the promenade, cables on it
    RA0, RA1, RD1 = -23.4, -1.75, 9.2
    green_roof(uc, RA0, RA1, 0.02, RD1, Z - 0.32, Z - 1.25)
    cables(uc, RA0 + 0.6, RA1 - 0.4, 0.3, RD1 - 0.3, Z - 0.32, Z - 1.25, 5)
    # loungers in rows toward the sea, in pairs, a striped umbrella over each pair
    for row, d in enumerate((depth - 5.6, depth - 2.4)):
        for k, ap in enumerate(np.arange(-21.0, 22.0, 3.0)):
            if d < RD1 + 1.6 and ap < 0.5: continue
            if ap > -0.5 and d < dc + side / 2 + 1.4: continue
            if abs(ap) < 2.5 and d < 8.0: continue
            for a in (ap - 0.5, ap + 0.5):
                z0 = G(uc, a, d)
                boxq('lounger', uc, a - 0.32, a + 0.32, d - 0.95, d + 0.5, z0 - 0.05, z0 + 0.3, 1.0)
                pts = [V(Q(uc, a - 0.32, d + 0.5), z0 + 0.3), V(Q(uc, a + 0.32, d + 0.5), z0 + 0.3),
                       V(Q(uc, a + 0.32, d + 1.0), z0 + 0.95), V(Q(uc, a - 0.32, d + 1.0), z0 + 0.95)]
                quadf('lounger', pts, [(0, 0), (1, 0), (1, 1), (0, 1)])
            umbrella(Q(uc, ap, d - 0.1), G(uc, ap, d - 0.1))
    # the tall mast and its red flag (waving), its bracket
    c = Q(uc, ac + side / 2 + 2.6, dc + side / 2 + 1.0)
    zc = G(uc, ac + side / 2 + 2.6, dc + side / 2 + 1.0)
    bmesh.ops.create_cone(CL['mast'], cap_ends=True, segments=10, radius1=0.09, radius2=0.045, depth=13.0, matrix=Matrix.Translation(V(c, zc + 6.5)))
    boxq('mast', uc, ac + side / 2 + 2.6 - 0.05, ac + side / 2 + 2.6 + 0.05, dc + side / 2 + 1.0, dc + side / 2 + 1.7, zc + 4.2, zc + 4.3, 1.0)
    rod('mast', V(c, zc + 3.6), V(c + n * 0.7, zc + 4.25), 0.03)
    for j in range(6):
        x0_, x1_ = j * 0.42, (j + 1) * 0.42
        w0_, w1_ = 0.18 * math.sin(x0_ * 2.2), 0.18 * math.sin(x1_ * 2.2)
        p0, p1 = c + t * x0_ + n * w0_, c + t * x1_ + n * w1_
        quadf('red', [V(p0, zc + 11.2), V(p1, zc + 11.2), V(p1, zc + 12.85), V(p0, zc + 12.85)], [(j / 6, 0), ((j + 1) / 6, 0), ((j + 1) / 6, 1), (j / 6, 1)])
    # the floodlight on its pole, between the pavilion and the cabin, turned to the sea
    fa, fd = 13.65, LD + 0.6
    c = Q(uc, fa, fd)
    bmesh.ops.create_cone(CL['dark'], cap_ends=True, segments=8, radius1=0.07, radius2=0.05, depth=Z + 1.7 - zbot, matrix=Matrix.Translation(V(c, (Z + 1.7 + zbot) / 2)))
    boxq('dark', uc, fa - 0.3, fa + 0.3, fd + 0.05, fd + 0.35, Z + 1.55, Z + 1.95, 1.0)
    boxq('cable', uc, fa - 0.26, fa + 0.26, fd + 0.35, fd + 0.37, Z + 1.59, Z + 1.91, 1.0)

# the tall reed fences against the wall between the clubs, 2.3 m, where the beach is low
bm_r = CL['reed']
for u0 in np.arange(LOW[1], LOW[2], 2.0):
    u1 = min(u0 + 2.0, LOW[2])
    if any(q - 23.6 < (u0 + u1) / 2 < q + 23.6 for q in CLUB_U) or in_ouv((u0 + u1) / 2, 0.5): continue
    pa, pb = P(u0, W(u0) + 0.12), P(u1, W(u1) + 0.12)
    za, zb_ = zbeach(u0) - 0.05, zbeach(u1) - 0.05
    quadf('reed', [V(pa, za), V(pb, zb_), V(pb, zb_ + 2.3), V(pa, za + 2.3)], [(u0 / 2, 0), (u1 / 2, 0), (u1 / 2, 1.15), (u0 / 2, 1.15)])
for key, mats in KEYS.items():
    o = obj('cad_club_' + key, CL[key], mats, fix=key not in ('agave', 'sheet', 'cable', 'reed', 'thatch', 'umb'))
    if key in ('agave', 'sheet', 'red', 'reed', 'umb', 'terra', 'lounger', 'thatch', 'wood', 'cable'):
        for m in mats: m.use_backface_culling = False
print('CLUBS', len(CLUB_U))

# --- The sea-side sidewalk: palms in lawn squares, steel balls, tall lamps, bins --------------------------------
props = []
SWV = lambda u: -float(np.linalg.norm(lerp(C, u) - lerp(B, u)))          # (the curb, in v)
bm_g = bmesh.new(); uvg = bm_g.loops.layers.uv.verify()
palm_u = list(np.arange(5.0, L - 2, 12.0))
palm_u = [u for u in palm_u if not in_gap(u, 1.5, False)]
for k, u in enumerate(palm_u):
    v = SWV(u) / 2
    p = P(u, v)
    ring = [(u - 0.8, v - 0.8), (u + 0.8, v - 0.8), (u + 0.8, v + 0.8), (u - 0.8, v + 0.8)]
    poly(bm_g, uvg, ring, P, 0.17)
    props.append(['palm_small_free' if k % 4 == 3 else 'palm_free', round(float(p[0]), 2), 0.15, round(float(p[1]), 2), 0.0])
obj('cad_carres_palmiers', bm_g, [grass])
lamp_u = [u for u in np.arange(11.0, L - 2, 30.0) if not in_gap(u, 1.5, False)]
bm_s = bmesh.new()
for u in np.arange(1.5, L - 1, 2.6):
    if any(abs(u - q) < 1.4 for q in palm_u + lamp_u) or in_gap(u, 1.0, False): continue
    c = P(u, SWV(u) + 0.45)
    bmesh.ops.create_uvsphere(bm_s, u_segments=12, v_segments=8, radius=0.23, matrix=Matrix.Translation(V(c, 0.15 + 0.2)))
obj('cad_boules_inox', bm_s, [steel])
pole = material('cad_lampadaire', '#2b2e33', rough=0.45, metal=0.7)
bm_l = bmesh.new()
for u in lamp_u:
    c = P(u, SWV(u) + 0.7)
    cyl(bm_l, c, 0.15, 9.0, 0.11, r2=0.07)
    t = lerp(C, u) - lerp(B, u); t /= np.linalg.norm(t)
    n = np.array([-t[1], t[0]])
    block(bm_l, c + t * 0.8, t, n, 1.7, 0.08, 9.0, 9.08)
    block(bm_l, c + t * 1.6, t, n, 0.6, 0.25, 8.9, 9.05)
obj('cad_lampadaires', bm_l, [pole])
bm_c = bmesh.new()
for u in np.arange(30.0, L - 2, 60.0):
    if in_gap(u, 3.0, False): continue
    c = P(u + 1.5, SWV(u) / 2 + 0.6)
    t = P(u + 1, 0) - P(u - 1, 0); t /= np.linalg.norm(t); n = np.array([-t[1], t[0]])
    block(bm_c, c, t, n, 0.55, 0.45, 0.15, 1.05)
obj('cad_poubelles', bm_c, [material('cad_poubelle', '#5a5d61', rough=0.5, metal=0.6)])

# --- Across the road: the villas' wall, greenery over it, trees and palms behind --------------------------------
WALL = CFG.get('villa_wall', True) and os.environ.get('VILLA_WALL', '1') != '0'
# VILLA_WALL=0 (2026-11-03): no wall nor its greenery here, the trees behind kept (one white wall drawn along the whole
# corniche's land side instead: tools/corniche_elargie/build_mur.py)
TREES = CFG.get('villa_wall', True)
white = material('cad_mur_blanc', '#f0eee8', 'assets/textures/v2/plaster.jpg', rough=0.9)
beige = material('cad_mur_beige', '#dccdb0', 'assets/textures/v2/plaster.jpg', rough=0.9)
door = material('cad_porte', '#7d7468', rough=0.6, metal=0.3)
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
u = 0.0
k = 0
while u < L and WALL:
    ln = float(rng.uniform(18, 34)); u1 = min(L, u + ln)
    h = 3.0 if k % 2 == 0 else 2.6
    mi = k % 2
    wall_strip(bm, uvl, PF, u, u1, -0.2, 0.0, h, mi=mi)
    ribbon(bm, uvl, PF, u, u1, -0.55, -0.2, h, mi=mi)                        # (its top)
    ribbon(bm, uvl, PF, u, u1, -0.25, -0.12, h + 0.12, mi=0, scale=1.0)      # (the coping)
    wall_strip(bm, uvl, PF, u, u1, -0.12, h, h + 0.12, mi=0)
    if k % 3 == 1 and u1 - u > 12:                                           # (a garage door)
        uc = (u + u1) / 2
        wall_strip(bm, uvl, PF, uc - 1.6, uc + 1.6, -0.17, 0.0, 2.3, mi=2, scale=1.0)
    # (its end: the step to the next stretch)
    a, b_ = PF(u1, -0.2), PF(u1, -0.55)
    f = bm.faces.new([bm.verts.new(V(a, 0)), bm.verts.new(V(b_, 0)), bm.verts.new(V(b_, h)), bm.verts.new(V(a, h))])
    u, k = u1, k + 1
if WALL: obj('cad_mur_villas', bm, [white, beige, door])
cards = {'plants_mid': (10.1, 4.5), 'plants_left': (10.6, 5.9)}
cmats = [material('cad_' + n, None, f'assets/models9/mur_soutenement/{n}.png', rough=0.85, alpha=True) for n in cards]
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
u, k = -2.0, 0
while u < L - 2 and WALL:
    name = list(cards)[k % 2]; w, h = cards[name]
    ua, ub = max(0, u), min(L, u + w)
    for dv, sc in ((-1.2, 0.7), (-3.0, 0.9)):
        pa, pb = PF(ua, dv), PF(ub, dv)
        z0 = 2.2
        f = bm.faces.new([bm.verts.new(V(pa, z0)), bm.verts.new(V(pb, z0)), bm.verts.new(V(pb, z0 + h * sc)), bm.verts.new(V(pa, z0 + h * sc))])
        f.material_index = k % 2
        uu0, uu1 = (ua - u) / w, (ub - u) / w
        for l, uv in zip(f.loops, [(uu0, 0), (uu1, 0), (uu1, 1), (uu0, 1)]): l[uvl].uv = uv
    u += w * 0.85; k += 1
if WALL: obj('cad_jardins', bm, cmats, fix=False)
for k, u in enumerate(np.arange(4.0, L - 2, 9.0) if TREES else []):
    p = PF(u, -float(rng.uniform(3.5, 6.5)))
    kind = 'palm_free' if k % 4 == 1 else 'palm_la_free' if k % 7 == 3 else 'ficus_free'
    props.append([kind, round(float(p[0]), 2), 0.0, round(float(p[1]), 2), 0.0])

for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
print('CORNICHE written', out, sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'faces')

base = os.path.splitext(out)[0]
assert all(np.isfinite(v) for q in props for v in q[1:]), 'a prop off the map'
json.dump(props, open(base + '.props.json', 'w'))
polys = []
RSTEP = CFG.get('replace_step', 20.0)
for u0 in np.arange(0, L, RSTEP):
    u1 = min(L, u0 + RSTEP)
    if in_gap((u0 + u1) / 2, prom=False) and RSTEP < 30: continue
    if u0 >= PROM_END: continue
    ring = [P(u0, SWV(u0) + 0.1), P(u1, SWV(u1) + 0.1), P(u1, W(u1) + 0.5), P(u0, W(u0) + 0.5)]
    polys.append([[round(float(x), 2), round(float(z), 2)] for x, z in ring])
cuts = []
for u0 in np.arange(0, min(L, BEACH_END), 10.0):
    u1 = min(L, BEACH_END, u0 + 10.0)
    ring = [P(u0, W(u0) - 0.05), P(u1, W(u1) - 0.05), PB(u1, beach_v(u1) + FAR), PB(u0, beach_v(u0) + FAR)]
    cuts.append([[round(float(x), 2), round(float(z), 2)] for x, z in ring])
json.dump({'_doc': "tools/build_corniche_ain_diab.py: the corniche's promenade and sea-side sidewalk, its beach (the map's buildings and trees there gone); the map's ground cut out under its beach",
           'replace': polys + cuts, 'noTrees': True, 'cut': cuts}, open(base + '.json', 'w'), indent=1)
print('PROPS', len(props), 'ISLANDS', len(ISL))

# --- The sea let down under the low beach (src/ocean.js addDrop): its drop in metres over the area (2 m a
# pixel, rows along +z like assets/map/shore.png, 0..255 = 0..SEA_DROP), from each point's place (u, v) along
# the promenade (the line carried on straight past its ends, short of its last hook): SEA_DROP * the beach's low() along it, full up
# to the beach's far edge (v 70 m) then fading out over 200 m offshore; offshore the ends' ramps widen
# outward (past the ends, under the open sea only), so the coast past the corniche is left as it was.
import zlib, struct
PX, MARGIN, VB, VFADE = 2.0, 360.0, max(70.0, float(WD.max()) + 36.0), 200.0    # (VB: past the beach's far edge)
xmin, zmin = B[:, 0].min() - MARGIN, B[:, 1].min() - MARGIN
nx_, nz_ = int((B[:, 0].max() + MARGIN - xmin) / PX), int((B[:, 1].max() + MARGIN - zmin) / PX)
uu = np.arange(0.0, HOOK, 1.0)                                              # (short of the line's hook seaward at its end)
lineP = np.array([P(u, 0) for u in uu])
lineN = np.array([lerp(NS, u) / np.linalg.norm(lerp(NS, u)) for u in uu])
gx, gz = np.meshgrid(xmin + (np.arange(nx_) + 0.5) * PX, zmin + (np.arange(nz_) + 0.5) * PX)
pts = np.c_[gx.ravel(), gz.ravel()]
ii = np.concatenate([np.argmin(((c[:, None, :] - lineP[None]) ** 2).sum(-1), axis=1) for c in np.array_split(pts, 200)])
uq = uu[ii]
vq = np.einsum('ij,ij->i', pts - lineP[ii], lineN[ii])
for k, sgn in ((0, -1.0), (len(uu) - 1, 1.0)):                             # (past an end: along its tangent)
    m_ = ii == k
    tk = lineP[k] - lineP[k + 1 if k == 0 else k - 1]; tk /= np.linalg.norm(tk)
    uq[m_] = uu[k] + sgn * np.maximum(0, (pts[m_] - lineP[k]) @ tk)
e = np.maximum(0, vq - VB) * 0.7                                           # (the ramps widen offshore)
fu = sstep(LOW[0] - 5 - e, LOW[1] - 5, uq) * (1 - sstep(LOW[2] + 5, LOW[3] + 5 + e, uq))   # (5 m ahead of the sand's)
gv = (1 - sstep(VB, VB + VFADE, vq)) * sstep(-40, -5, vq)                     # (none far inland: under the city)
# (and off the beach's strip, none along the map's coast: only where the shore is 5 m off, all of it from 40 m;
# assets/map/shore.png, 1 grey level = 1 m from the shore, 8 m a pixel)
sh_im = bpy.data.images.load(os.path.abspath('assets/map/shore.png')); sh_im.colorspace_settings.name = 'Non-Color'
SHW, SHH = sh_im.size
MAPI = json.load(open('assets/map/map.json'))
shore = np.array(sh_im.pixels[:], np.float32).reshape(SHH, SHW, -1)[::-1, :, 0] * 255
sx = np.clip(((pts[:, 0] - MAPI['minX']) / MAPI['size'] * SHW - 0.5).astype(int), 0, SHW - 1)
sz = np.clip(((pts[:, 1] - MAPI['minZ']) / MAPI['size'] * SHH - 0.5).astype(int), 0, SHH - 1)
on_beach = (uq >= 0) & (uq <= uu[-1]) & (vq <= VB)
coast = np.where(on_beach, 1.0, sstep(5, 40, shore[sz, sx]))
drop = (SEA_DROP * fu * gv * coast).reshape(nz_, nx_)
for _ in range(2):                                                         # (smoothed: 10 m box, twice)
    for ax in (0, 1):
        drop = sum(np.roll(drop, k, axis=ax) for k in range(-2, 3)) / 5
drop[:2] = drop[-2:] = 0; drop[:, :2] = drop[:, -2:] = 0
print('SEA DROP off the beach, along the map\'s coast (shore < 5 m): at most %.3f m' % float(drop.ravel()[~on_beach & (shore[sz, sx] < 5)].max(initial=0)))
_off = (~on_beach & (shore[sz, sx] < 5)).reshape(nz_, nx_) * drop
if _off.max() > 0.1:
    _j, _i = np.unravel_index(np.argmax(_off), _off.shape)
    print('  (the most at x %.0f z %.0f; off the beach where more than 0.3 m: %d px)' % (xmin + (_i + 0.5) * PX, zmin + (_j + 0.5) * PX, int((_off > 0.3).sum())))
assert np.isfinite(drop).all()

def png_gray(path, a):
    raw = b''.join(b'\x00' + row.tobytes() for row in a)
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', a.shape[1], a.shape[0], 8, 0, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


png_gray(base + '_sea.png', np.clip(np.round(drop / SEA_DROP * 255), 0, 255).astype(np.uint8))
json.dump({'_doc': "tools/build_corniche_ain_diab.py: how far the sea is let down (m) under the corniche's low beach; "
           "the image's pixel (i, j) at x = minX + (i + 0.5) * sizeX / width, z = minZ + (j + 0.5) * sizeZ / height",
           'image': os.path.basename(base) + '_sea.png', 'minX': round(float(xmin), 2), 'minZ': round(float(zmin), 2),
           'sizeX': nx_ * PX, 'sizeZ': nz_ * PX, 'maxDrop': SEA_DROP}, open(base + '.sea.json', 'w'), indent=1)


def water(x, z):
    """The sea's height there, as the GPU reads the image (bilinear)."""
    fx = min(max((x - xmin) / PX - 0.5, 0), nx_ - 1.001); fz = min(max((z - zmin) / PX - 0.5, 0), nz_ - 1.001)
    i, j = int(fx), int(fz); a_, b_ = fx - i, fz - j
    q = np.round(drop / SEA_DROP * 255) / 255 * SEA_DROP
    return -0.35 - (q[j, i] * (1 - a_) * (1 - b_) + q[j, i + 1] * a_ * (1 - b_) + q[j + 1, i] * (1 - a_) * b_ + q[j + 1, i + 1] * a_ * b_)


# (the check: along the beach, how far out the sand goes dry, at least 6 m past the old shore + 2)
worst = 1e9
for u in np.arange(0, min(L, BEACH_END), 2.0):
    dry = 0.0
    for v in np.arange(W(u), beach_v(u) + FAR, 0.25):
        p = PB(u, v)
        if ground(u, v) < water(p[0], p[1]) + 0.05: break
        dry = v
    worst = min(worst, dry - beach_v(u))
    assert dry >= beach_v(u), 'the sea over the beach at u=%.0f' % u
print('SEA DROP', nx_, nz_, 'px; the beach dry at least %.1f m past its flat part' % worst)
if os.environ.get('CORNICHE_PROFILES'):                                    # (for a check: the sand and the sea across the beach)
    json.dump({str(u): [[float(v), ground(u, v), float(water(*PB(u, v)))] for v in np.arange(W(u), beach_v(u) + FAR + 150, 1.0)]
               for u in (2.0, 20.0, 44.0, 180.0, 400.0, 560.0, 590.0)}, open(os.environ['CORNICHE_PROFILES'], 'w'))
