"""Anfa Place sunk 12 m with its block (the user's marks and answers of 2026-10-31; prep.py writes
region.json, block.npy, grown.npy, the sea's dry mask): the meshes and the game's zone data.

- the pit's floor: the city's grey paving where flat (-12 m), grass on the slope that starts at the
  yellow circle (0 m on its south-west limit, -12 m 35 m on), running 1.5 m on under the walls;
- the retaining walls round it (grey concrete, coping), 0.5 m thick outside its edge: along the
  corniche's sidewalk, along the sea (a quay, up to +0.5 m), and under the white railing that stays
  on the north-east (the McDonald's beach railing and the user's lines: no balustrade of ours there);
- white balustrades (posts, two rails, as the user's photo of the north-east side) on the walls by
  the corniche and the sea, on the ramp's open side and by the stairs;
- the ramp of the red circle: from the corniche through the user's railing (that piece removed:
  zone.json mcdoClear), 80 m north-east along it down to the floor, 6.5 m wide;
- the stairs by the mall's entrance on the corniche: along the wall, 3 m wide, 72 steps of 1/6 m,
  landings every 24;
- the green line along the corniche (the user's mark of 2026-10-31 over Codex's try, after the reference
  board of the mall's street front): no wall nor balustrade of ours there, a garden frontage instead
  (facade_prep.py -> facade.json; facade_textures.py): sidewalk with stainless bollards ringed blue,
  light stone planter, hedge, cycads and grasses, lawn, palms (facade.props.json), a parapet of the
  mall's perforated bronze, the pit's face clad with it; its width the room left before the mall's
  models (7.2 m at most, down to a planter by the mall's corner); by the stairs, a low wall with a hedge;
  ANFA PLACE in letters at the user's pink mark; exported apart (facade_jardin.glb);
- the green mark across the corniche: closed by the cemetery's wall with the user's vegetal wall
  outside, as the Cascade's lot (tools/touche_claude/cascade_amenagement/build.py);
- zone.json: the map's ground cut out (the outline in triangles), its trees and street props off,
  its roads closed, the map's buildings and the Godot models on the flat sunk (sink).

    blender -b --python tools/touche_claude/anfa_place_enterre/build.py
"""
import json, math
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'assets/anfa_place_enterre'
OUT.mkdir(exist_ok=True)
REG = json.loads((HERE / 'region.json').read_text())
Z = json.loads((HERE / 'zones.json').read_text())
GROWN = np.load(HERE / 'grown.npy')
G = REG['grid']; X0, Z0, RES = G['x0'], G['z0'], G['res']
DEPTH = REG['depth']
Y = np.array(REG['yellow']); SW_N = np.array(REG['sw_n']); SLOPE = REG['slope']
RP = REG['ramp']; RA = np.array(RP['a']); RT = np.array(RP['t']); RN = np.array(RP['n']); RL = RP['length']; RW = RP['width']
TOPS = {'road': 0.25, 'sea': 0.5, 'rail': 0.05}
SIDEWALK = 0.2
RNG = np.random.default_rng(20261031)

bpy.ops.wm.read_factory_settings(use_empty=True)


def W(x, z, y=0.0):
    return Vector((float(x), -float(z), float(y)))       # game (x, y, z) -> Blender


def e2(v):
    return Vector((float(v[0]), -float(v[1]), 0.0))      # game (x, z) direction -> Blender


def mat(name, color=(1, 1, 1), rough=.9, metal=0., tex=None, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha: m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    return m


MATS = {
    'pave': mat('apf_pave', tex=ROOT / 'assets/textures/sidewalk/paving_grey.jpg'),
    'grass': mat('apf_grass', tex=ROOT / 'assets/textures/road/grass.jpg'),
    'concrete': mat('apf_concrete', (0.66, 0.66, 0.64), .92),          # (smooth grey, as the user's photo of the entrance)
    'asphalt': mat('apf_asphalt', tex=ROOT / 'assets/textures/road/asphalt.jpg'),
    'white': mat('apf_white', (0.92, 0.92, 0.90), .6),
    'step': mat('apf_step', (0.78, 0.77, 0.74), .85),
    'cwall': mat('apf_cwall', tex=ROOT / 'assets/cemetery_parts/wall.png'),
    'coping': mat('apf_coping', tex=ROOT / 'assets/cemetery_parts/coping.png'),
    'vegetal': mat('apf_vegetal', rough=.95, tex=ROOT / 'assets/cascade_amenagement/mur_vegetal.jpg'),
    # the garden frontage (facade_jardin.glb)
    'stone': mat('apf_pierre', rough=.85, tex=OUT / 'tex/pierre.jpg'),
    'fpave': mat('apf_trottoir', rough=.9, tex=ROOT / 'assets/textures/sidewalk/paving_grey.jpg'),
    'lawn': mat('apf_pelouse', rough=.95, tex=ROOT / 'assets/textures/road/grass.jpg'),
    'bronze': mat('apf_bronze_ajoure', rough=.55, metal=.5, tex=OUT / 'tex/bronze_ajoure.png', alpha=True),
    'clad': mat('apf_bronze_bardage', rough=.6, metal=.4, tex=OUT / 'tex/bronze_bardage.jpg'),
    'hedge': mat('apf_haie', rough=.95, tex=OUT / 'tex/haie.jpg'),
    'frond': mat('apf_cycas', rough=.8, tex=ROOT / 'assets/cabestan_leaflet.png', alpha=True),
    'tuft': mat('apf_graminees', rough=.9, tex=ROOT / 'assets/cabestan_leaves_bamboo.png', alpha=True),
    'inox': mat('apf_inox', (0.72, 0.74, 0.75), .3, .9),
    'blue': mat('apf_bague_bleue', (0.0, 0.16, 0.55), .4, .2),
    'letters': mat('apf_lettres', (0.93, 0.93, 0.92), .35, .3),
    'bench': mat('apf_banc_beton', (0.80, 0.79, 0.76), .85),
}
meshes = {k: bmesh.new() for k in MATS}
UVS = {k: bm.loops.layers.uv.new() for k, bm in meshes.items()}


def quad(key, vs, uvs):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(v) for v in vs])
    for l, uv in zip(f.loops, uvs): l[UVS[key]].uv = uv
    return f


def box(key, o, a, b, c, uv=1.0):
    """Box at o with edges a, b, c (Blender vectors), outward faces, UVs planar per uv metres."""
    bm = meshes[key]
    vs = [bm.verts.new(o + a * i + b * j + c * k) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    mid = o + (a + b + c) / 2
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        face = bm.faces.new([vs[i] for i in f]); face.normal_update()
        cen = sum((v.co for v in face.verts), Vector()) / 4
        if face.normal.dot(cen - mid) < 0: face.normal_flip()
        n = face.normal
        for l in face.loops:
            co = l.vert.co
            l[UVS[key]].uv = (co.x / uv, co.y / uv) if abs(n.z) > 0.7 else ((co.x * -n.y + co.y * n.x) / uv, co.z / uv)


# --- the corniche's dip (route_pente.json, as src/groundWarp.js): the walls by the road follow it ---
RW_ = json.loads((OUT / 'route_pente.json').read_text())
_LP = np.array(RW_['line'], float); _SEG = np.diff(_LP, axis=0); _SL = np.linalg.norm(_SEG, axis=1)
_SU = np.r_[0, np.cumsum(_SL)[:-1]]; _LT = float(_SL.sum()); _REACH = RW_['full'] + RW_['fade']


def _ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def warp(x, z):
    p = np.array([x, z], float)
    t = np.clip(((p - _LP[:-1]) * _SEG).sum(1) / _SL, 0, _SL)
    foot = _LP[:-1] + _SEG / _SL[:, None] * t[:, None]
    d = np.linalg.norm(foot - p, axis=1); k = int(np.argmin(d))
    if d[k] >= _REACH: return 0.0
    u = _SU[k] + t[k]
    return float(RW_['dip'] * _ss(0, RW_['ramp'], u) * _ss(0, RW_['ramp'], _LT - u) * (1 - _ss(RW_['full'], _REACH, d[k])))


# --- heights -------------------------------------------------------------------------------------
def depth_at(x, z):
    s = (x - Y[0]) * SW_N[0] + (z - Y[1]) * SW_N[1]
    t = np.clip(s / SLOPE, 0, 1)
    return DEPTH * (t * t * (3 - 2 * t) * 0.35 + t * 0.65)


def floor_y(x, z):
    return -np.maximum(depth_at(x, z), 0.05)


def ramp_uv(x, z):
    return (x - RA[0]) * RT[0] + (z - RA[1]) * RT[1], (x - RA[0]) * RN[0] + (z - RA[1]) * RN[1]


RAMP_TOP = SIDEWALK - warp(*RA)


def ramp_y(u):
    return RAMP_TOP - (DEPTH + RAMP_TOP) * np.clip(u / RL, 0, 1)


def on_ramp(x, z):
    u, v = ramp_uv(x, z)
    return (u >= -6) & (u <= RL) & (v >= -1.0) & (v <= RW)


def surface_y(x, z):
    """The ground at the pit's edge: the ramp's top on its band, the floor elsewhere."""
    u, _ = ramp_uv(x, z)
    return np.where(on_ramp(x, z), np.maximum(ramp_y(u), floor_y(x, z)), floor_y(x, z))


# --- the floor: a 1 m grid on the block grown 1.5 m (on under the walls) --------------------------
STEP = 1.0
ii, jj = np.nonzero(GROWN)
x_lo, x_hi = X0 + jj.min() * RES - 2, X0 + jj.max() * RES + 2
z_lo, z_hi = Z0 + ii.min() * RES - 2, Z0 + ii.max() * RES + 2
gx = np.arange(x_lo, x_hi + STEP, STEP); gz = np.arange(z_lo, z_hi + STEP, STEP)
GXX, GZZ = np.meshgrid(gx, gz)
gi = np.clip(((GZZ - Z0) / RES).astype(int), 0, GROWN.shape[0] - 1)
gj = np.clip(((GXX - X0) / RES).astype(int), 0, GROWN.shape[1] - 1)
inside = GROWN[gi, gj]
cell = inside[:-1, :-1] | inside[1:, :-1] | inside[:-1, 1:] | inside[1:, 1:]
use = np.zeros_like(inside); use[:-1, :-1] |= cell; use[1:, :-1] |= cell; use[:-1, 1:] |= cell; use[1:, 1:] |= cell
FY = floor_y(GXX, GZZ)
vid = -np.ones(inside.shape, int)
for key in ('pave', 'grass'):
    pass
# one mesh, two materials by the slope: paving where flat, grass on the slope
bmf = meshes['pave']; uvf = UVS['pave']
verts = {}
def fv(i, j):
    if (i, j) not in verts: verts[(i, j)] = bmf.verts.new(W(GXX[i, j], GZZ[i, j], FY[i, j]))
    return verts[(i, j)]
grass_faces = []
for i, j in zip(*np.nonzero(cell)):
    f = bmf.faces.new([fv(i, j), fv(i + 1, j), fv(i + 1, j + 1), fv(i, j + 1)])
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    for l in f.loops: l[uvf].uv = (l.vert.co.x / 3.0, l.vert.co.y / 3.09)
    d = -FY[i:i + 2, j:j + 2]
    if d.max() < DEPTH - 0.3 and d.max() > 0.3: grass_faces.append(f)
# (the grass faces moved to their own mesh: their texture repeats every 4 m)
bmg = meshes['grass']; uvg = UVS['grass']
for f in grass_faces:
    nf = bmg.faces.new([bmg.verts.new(v.co) for v in f.verts])
    for l in nf.loops: l[uvg].uv = (l.vert.co.x / 4.0, l.vert.co.y / 4.0)
for f in grass_faces: bmf.faces.remove(f)
bmesh.ops.delete(bmf, geom=[v for v in bmf.verts if not v.link_faces], context='VERTS')
print('floor', len(bmf.faces), 'paving cells,', len(grass_faces), 'grass cells')
# (the flat paving in big faces: its UVs are world-planar, nothing lost; triangulated, no ngon left)
bmesh.ops.dissolve_limit(bmf, angle_limit=math.radians(0.5), verts=list(bmf.verts), edges=list(bmf.edges))
bmesh.ops.triangulate(bmf, faces=list(bmf.faces), quad_method='BEAUTY', ngon_method='EAR_CLIP')
for f in bmf.faces:
    for l in f.loops: l[uvf].uv = (l.vert.co.x / 3.0, l.vert.co.y / 3.09)
print('floor after merging flat cells:', len(bmf.faces), 'triangles')


# --- balustrade: white posts every 2 m, a plinth, two rails, following the given heights ----------
def balustrade(a, b, ya, yb, gap=None, key='white'):
    """From (x, z) a to b, its base at ya .. yb (m)."""
    a, b = np.array(a, float), np.array(b, float)
    t = b - a; L = float(np.linalg.norm(t))
    if L < 0.3: return
    t /= L; n = np.array([-t[1], t[0]])
    yaw_len = e2(t * L)
    # plinth: 0.2 high, 0.22 wide, sloped with the base
    p0 = a - n * 0.11; p1 = a + n * 0.11
    q0 = b - n * 0.11; q1 = b + n * 0.11
    for (u0, u1) in ((p0, q0), (q1, p1)):
        pass
    bm = meshes[key]; uv = UVS[key]
    def face(vs):
        f = bm.faces.new([bm.verts.new(v) for v in vs])
        for l in f.loops: l[uv].uv = (0, 0)
    face([W(*p0, ya), W(*q0, yb), W(*q0, yb + .2), W(*p0, ya + .2)])
    face([W(*q1, yb), W(*p1, ya), W(*p1, ya + .2), W(*q1, yb + .2)])
    face([W(*p0, ya + .2), W(*q0, yb + .2), W(*q1, yb + .2), W(*p1, ya + .2)])
    n_posts = max(1, int(round(L / 2.0)))
    for k in range(n_posts + 1):
        s = k / n_posts; p = a + t * L * s; y = ya + (yb - ya) * s
        box(key, W(*(p - t * .07 - n * .07), y), e2(t * .14), e2(n * .14), Vector((0, 0, 1.05)), uv=.5)
    for hgt, th in ((1.0, .09), (0.55, .05)):
        face([W(*(a - n * th), ya + hgt), W(*(b - n * th), yb + hgt), W(*(b + n * th), yb + hgt), W(*(a + n * th), ya + hgt)])
        face([W(*(a - n * th), ya + hgt - .06), W(*(b - n * th), yb + hgt - .06), W(*(b - n * th), yb + hgt), W(*(a - n * th), ya + hgt)])
        face([W(*(b + n * th), yb + hgt - .06), W(*(a + n * th), ya + hgt - .06), W(*(a + n * th), ya + hgt), W(*(b + n * th), yb + hgt)])


# --- the stairs: head on the wall, along it ----------------------------------------------------------
ST = REG['stair']; S_TOP = np.array(ST['top']); S_AL = np.array(ST['along']); S_IN = np.array(ST['in'])
S_W, RISE, TREAD, LAND = 3.0, 1 / 6, 0.30, 1.6
S_HEAD = 2.0                                           # (the head landing, at the sidewalk's level)
S_LEVEL = SIDEWALK - warp(*S_TOP)                      # (the sidewalk there, let down with the corniche)
pos = S_HEAD
fl = float(floor_y(*(S_TOP + S_IN * 2)))
n_steps = int(round((S_LEVEL - fl) / RISE))
o0 = S_TOP + S_IN * 0.02
box('step', W(*o0, fl - .3), e2(S_AL * S_HEAD), e2(S_IN * S_W), Vector((0, 0, S_LEVEL - fl + .3)), uv=1.0)
rail_pts = [(o0 + S_IN * S_W, S_LEVEL), (o0 + S_AL * S_HEAD + S_IN * S_W, S_LEVEL)]
for k in range(n_steps):
    top = S_LEVEL - (k + 1) * RISE
    if top < fl + 0.01: break
    run = LAND if (k + 1) % 24 == 0 and k + 1 < n_steps else TREAD
    box('step', W(*(o0 + S_AL * pos), fl - .3), e2(S_AL * run), e2(S_IN * S_W), Vector((0, 0, top - fl + .3)), uv=1.0)
    pos += run
    rail_pts.append((o0 + S_AL * pos + S_IN * S_W, top))
STAIR_LEN = pos
for (p, ya), (q, yb2) in zip(rail_pts[:-1], rail_pts[1:]):
    balustrade(p, q, ya, yb2, key='inox')       # (stainless, as the frontage's bollards)
print('stairs', n_steps, 'steps, %.1f m long' % STAIR_LEN)
STAIR_HEAD = (S_TOP - S_AL * 0.3, S_TOP + S_AL * (S_HEAD + 0.3))


# --- the walls ------------------------------------------------------------------------------------------
def along(a, b, p):
    t = b - a; L = np.linalg.norm(t); return float((p - a) @ t / L / L)


WALL_T = 0.5
n_bal = 0
FAC = json.loads((HERE / 'facade.json').read_text())
for i_wall, sg in enumerate(REG['walls']):
    if FAC['walls'][0] <= i_wall <= FAC['walls'][1]: continue      # (the green line: the garden frontage below)
    a, b = np.array(sg['a']), np.array(sg['b']); kind = sg['kind']
    t = b - a; L = float(np.linalg.norm(t)); t /= L
    out = np.array([t[1], -t[0]])                       # (counter-clockwise outline: outside on the right)
    # its bottom: the ground just inside (the ramp's top on its band)
    ins_a, ins_b = a - out * 0.6, b - out * 0.6
    ya, yb = float(surface_y(*ins_a)), float(surface_y(*ins_b))
    ta, tb = TOPS[kind] - warp(*a), TOPS[kind] - warp(*b)          # (by the road: down with its dip)
    if -ya < 0.12 and -yb < 0.12: continue             # (the slope's start: level with the ground)
    oa, ob = a + out * WALL_T, b + out * WALL_T
    y0a, y0b = ya - .3, yb - .3
    ua, ub = 0.0, L / 4.0
    quad('concrete', [W(*a, y0a), W(*b, y0b), W(*b, tb), W(*a, ta)], [(ua, 0), (ub, 0), (ub, (tb - y0b) / 4), (ua, (ta - y0a) / 4)])   # pit face
    low = -1.2 if kind == 'sea' else -0.4
    quad('concrete', [W(*ob, low + tb - TOPS[kind]), W(*oa, low + ta - TOPS[kind]), W(*oa, ta), W(*ob, tb)], [(ub, 0), (ua, 0), (ua, .3), (ub, .3)])  # outer face (down with the dip too)
    # coping: 6 cm over on both sides, 12 cm thick
    ca, cb = a - out * .06, b - out * .06; da, db = oa + out * .06, ob + out * .06
    quad('concrete', [W(*ca, ta + .12), W(*cb, tb + .12), W(*db, tb + .12), W(*da, ta + .12)], [(ua, 0), (ub, 0), (ub, .14), (ua, .14)])
    quad('concrete', [W(*ca, ta), W(*cb, tb), W(*cb, tb + .12), W(*ca, ta + .12)], [(ua, 0), (ub, 0), (ub, .03), (ua, .03)])
    quad('concrete', [W(*db, tb), W(*da, ta), W(*da, ta + .12), W(*db, tb + .12)], [(ub, 0), (ua, 0), (ua, .03), (ub, .03)])
    # the balustrade on it (not where the white railing stays, nor at the stairs' head, nor where the
    # drop is under 1 m, nor across the ramp's mouth)
    if kind == 'rail': continue
    mid = (a + b) / 2
    if min(-ya, -yb) < 1.0: continue
    if on_ramp(*(mid - out * 0.6)) and ramp_uv(*mid)[0] < 3: continue
    s0, s1 = along(a, b, STAIR_HEAD[0]), along(a, b, STAIR_HEAD[1])
    lo, hi = min(s0, s1), max(s0, s1)
    d_line = abs(float((STAIR_HEAD[0] - a) @ out))
    cuts = [(0.0, 1.0)]
    if d_line < 1.0 and hi > 0 and lo < 1:
        cuts = [(0.0, max(0.0, lo)), (min(1.0, hi), 1.0)]
    for c0, c1 in cuts:
        if c1 - c0 <= 1e-3: continue
        p, q = a + (b - a) * c0 + out * WALL_T / 2, a + (b - a) * c1 + out * WALL_T / 2
        balustrade(p, q, ta + (tb - ta) * c0 + .12, ta + (tb - ta) * c1 + .12); n_bal += 1

# --- the ramp: its top from the corniche (through the railing's gap) down to the floor -------------
bmr = meshes['asphalt']; uvr = UVS['asphalt']
U0 = -6.0
us = np.linspace(U0, RL, int((RL - U0) / 2) + 1)
prev = None
for u in us:
    y = float(ramp_y(u)) if u > 0 else RAMP_TOP
    p_out = RA + RT * u - RN * 1.0; p_in = RA + RT * u + RN * RW
    fl_in = float(floor_y(*p_in))
    vs = (bmr.verts.new(W(*p_out, y)), bmr.verts.new(W(*p_in, y)))
    if prev:
        f = bmr.faces.new([prev[0], vs[0], vs[1], prev[1]]); f.normal_update()
        if f.normal.z < 0: f.normal_flip()
        for l in f.loops: l[uvr].uv = (l.vert.co.x / 4, l.vert.co.y / 4)
        # its open side: a concrete wall down to the floor, the balustrade on it where it drops 1 m
        pa, ya_, fa = prev[2], prev[3], prev[4]
        quad('concrete', [W(*pa, fa - .3), W(*p_in, fl_in - .3), W(*p_in, y), W(*pa, ya_)],
             [(0, 0), (.5, 0), (.5, (y - fl_in) / 4), (0, (ya_ - fa) / 4)])
        if ya_ - fa > 1.0:
            balustrade(pa - RN * .15, p_in - RN * .15, ya_, y)
    prev = (vs[0], vs[1], p_in, y, fl_in)
print('ramp %.0f m, %.0f %%' % (RL, 100 * DEPTH / RL), 'balustrade runs', n_bal)

# --- the green mark: the cemetery's wall, the vegetal wall outside ------------------------------------
def ccw(P):
    P = np.array(P, float)
    a = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return P if a > 0 else P[::-1]


def offset(ring, d):
    n = len(ring); out = []
    for i in range(n):
        p, a, b = ring[i], ring[i - 1], ring[(i + 1) % n]
        t1 = (p - a) / np.linalg.norm(p - a); t2 = (b - p) / np.linalg.norm(b - p)
        n1 = np.array([-t1[1], t1[0]]); n2 = np.array([-t2[1], t2[0]])
        m = n1 + n2; m /= np.linalg.norm(m)
        out.append(p + m * d / max(.35, float(m @ n1)))
    return np.array(out)


CW_T, CW_H = 0.45, 4.4
LOT = ccw(Z['green'])
FACE = offset(LOT, 1.0); BACK = offset(LOT, 1.0 + CW_T)
VEG_H = CW_H - 0.25; VEG_L = VEG_H * 2216 / 416
s = 0.0
for i in range(len(FACE)):
    f1, f2 = FACE[i], FACE[(i + 1) % len(FACE)]; b1, b2 = BACK[i], BACK[(i + 1) % len(FACE)]
    L = float(np.linalg.norm(f2 - f1))
    y0, y1, yc = -0.3, CW_H, CW_H + 0.18
    u1, u2 = s / 9.0, (s + L) / 9.0
    quad('cwall', [W(*f1, y0), W(*f2, y0), W(*f2, y1), W(*f1, y1)], [(u1, -0.07), (u2, -0.07), (u2, 1), (u1, 1)])
    quad('cwall', [W(*b2, y0), W(*b1, y0), W(*b1, y1), W(*b2, y1)], [(u2, -0.07), (u1, -0.07), (u1, 1), (u2, 1)])
    fo = f1 + (f1 - b1) / CW_T * .08; fo2 = f2 + (f2 - b2) / CW_T * .08
    bo = b1 + (b1 - f1) / CW_T * .08; bo2 = b2 + (b2 - f2) / CW_T * .08
    quad('coping', [W(*fo, y1), W(*fo2, y1), W(*fo2, yc), W(*fo, yc)], [(u1, 0), (u2, 0), (u2, 1), (u1, 1)])
    quad('coping', [W(*bo2, y1), W(*bo, y1), W(*bo, yc), W(*bo2, yc)], [(u2, 0), (u1, 0), (u1, 1), (u2, 1)])
    quad('coping', [W(*fo, yc), W(*fo2, yc), W(*bo2, yc), W(*bo, yc)], [(u1, 0), (u2, 0), (u2, 1), (u1, 1)])
    quad('coping', [W(*fo, y1), W(*bo, y1), W(*bo2, y1), W(*fo2, y1)], [(u1, 0), (u1, 1), (u2, 1), (u2, 0)])
    g1 = f1 + (f1 - b1) / CW_T * .04; g2 = f2 + (f2 - b2) / CW_T * .04
    v1, v2 = s / VEG_L, (s + L) / VEG_L
    quad('vegetal', [W(*g1, 0.0), W(*g2, 0.0), W(*g2, VEG_H), W(*g1, VEG_H)], [(v1, 0), (v2, 0), (v2, 1), (v1, 1)])
    s += L
print('vegetal wall %.0f m' % s)


# --- the green line: the garden frontage (facade.json), as the reference board of the mall's street front ----
FP = np.array(FAC['p']); FO = np.array(FAC['out']); FU = np.array(FAC['u']); FWID = np.array(FAC['w'])
FTAPER = np.array(FAC.get('taper', [0] * len(FAC['u'])));
FDEEP = np.array(FAC['deep']); FSTAIR = np.array(FAC['stair']); STAIR_U = FAC['stair_u'][0]
NS = len(FP)
FT = np.c_[-FO[:, 1], FO[:, 0]]                                  # (along the line, u growing)
GL = np.array([SIDEWALK - warp(*p) for p in FP])                # the sidewalk's level, with the corniche's dip
HEAD = (STAIR_U - 0.3, STAIR_U + S_HEAD + 0.3)                  # the stairs' head: open to the street


def at(i, d):
    return FP[i] - FO[i] * d                                    # d metres in from the line


SCREEN_H = 6.0     # the wall at the garden's back over the street (the user: « qu'on ne voit plus rien derrière »)


def prof_garden(i):
    """The cross-section at sample i, from the street in: [(d, y, key of the face up to the next point)]."""
    w, g = FWID[i], GL[i]
    SCREEN_H = 6.0 * (1 - FTAPER[i]) + 3.2 * FTAPER[i]           # (down to the Megarama railing's garden wall)
    sw = float(np.clip(w - 3.2, 0, 2.0)); a, b = sw, sw + 0.4
    c = max(b, w - 0.35); e = max(c, w)
    bot = float(surface_y(*at(i, e + 0.6))) - 0.3 if FDEEP[i] else g - 1.2
    return [(0, g - .6, 'stone'), (0, g, 'fpave'), (a, g, 'stone'), (a, g + .55, 'stone'), (b, g + .55, 'stone'),
            (b, g + .42, 'lawn'), (c, g + .42, 'stone'), (c, g + .8, 'clad'), (c, g + SCREEN_H, 'stone'),
            (e, g + SCREEN_H, 'clad'),
            (e, bot, 'concrete'), (0, bot, 'concrete'), (0, g - .6, None)]


def prof_stair(i):
    """By the stairs: the old wall's place (0.5 m out), as high as the garden's wall; open at the head."""
    g = GL[i]; top = g if HEAD[0] < FU[i] < HEAD[1] else g + SCREEN_H
    bot = float(surface_y(*at(i, 0.6))) - 0.3
    return [(-.5, g - .6, 'stone' if top - g < 1 else 'clad'), (-.5, top, 'stone'), (0, top, 'clad'), (0, bot, 'concrete'), (-.5, bot, 'concrete'), (-.5, g - .6, None)]


def ribbon(i, j, PI, PJ, uscale=1.2):
    """Faces between the cross-sections PI (sample i) and PJ (sample j), same count of points."""
    area = sum(PI[k][0] * PI[(k + 1) % len(PI)][1] - PI[(k + 1) % len(PI)][0] * PI[k][1] for k in range(len(PI)))
    orient = 1.0 if area > 0 else -1.0
    for k in range(len(PI) - 1):
        key = PI[k][2]
        if key is None: continue
        (d0, y0, _), (d1, y1, _) = PI[k], PI[k + 1]; (e0, z0, _), (e1, z1, _) = PJ[k], PJ[k + 1]
        if abs(d1 - d0) + abs(y1 - y0) < .01 and abs(e1 - e0) + abs(z1 - z0) < .01: continue
        sc = {'clad': 1.5, 'fpave': 3.0, 'lawn': 3.0, 'concrete': 4.0}.get(key, uscale)
        vert = abs(d1 - d0) < abs(y1 - y0)
        v0, v1 = (y0 / sc, y1 / sc) if vert else (d0 / sc, d1 / sc)
        w0, w1 = (z0 / sc, z1 / sc) if vert else (e0 / sc, e1 / sc)
        f = quad(key, [W(*at(i, d0), y0), W(*at(j, e0), z0), W(*at(j, e1), z1), W(*at(i, d1), y1)],
                 [(FU[i] / sc, v0), (FU[j] / sc, w0), (FU[j] / sc, w1), (FU[i] / sc, v1)])
        # facing out of the section (the game draws one side): its outward normal in (d, y)
        nd, ny = (y1 - y0) * orient, -(d1 - d0) * orient
        want = e2(-FO[i]) * nd + Vector((0, 0, ny))
        f.normal_update()
        if f.normal.dot(want) < 0: f.normal_flip()


def cap(i, P, sign):
    """Closes a run's end: the cross-section as one face (stone), facing along the line by sign."""
    bm = meshes['stone']
    pts = [W(*at(i, d), y) for d, y, _ in P[:-1]]
    clean = [v for k, v in enumerate(pts) if (v - pts[k - 1]).length > .005]
    if len(clean) < 3: return
    f = bm.faces.new([bm.verts.new(v) for v in clean])
    f.normal_update()
    if f.normal.dot(e2(FT[i] * sign)) < 0: f.normal_flip()
    for l in f.loops: l[UVS['stone']].uv = (l.vert.co.x / 1.2 + l.vert.co.y / 1.2, l.vert.co.z / 1.2)


def hedge_prof(i, mode):
    w, g = FWID[i], GL[i]
    sw = float(np.clip(w - 3.2, 0, 2.0)); b = sw + 0.4; c = max(b, w - 0.35)
    if mode == 'stair': h0, h1, base, top = -.45, -.05, g + .55, g + 1.05
    elif mode == 'garden': h0 = b + .15; h1 = h0 + min(1.0, c - b - .3); base, top = g + .42, g + 1.27
    else: h0, h1, base, top = .05, b - .05, g + .55, g + 1.1                 # (on the planter: no room behind)
    r = min(.12, (h1 - h0) / 3)
    return [(h0, base, 'hedge'), (h0, top - .15, 'hedge'), (h0 + r, top, 'hedge'), (h1 - r, top, 'hedge'),
            (h1 - .0, top - .15, 'hedge'), (h1, base, None)]


def hedge_mode(i):
    if FSTAIR[i]: return None                                       # (the high wall there)
    w = FWID[i]; sw = float(np.clip(w - 3.2, 0, 2.0)); b = sw + 0.4; c = max(b, w - 0.35)
    return 'garden' if c - b >= .7 else 'planter'


def section(i):
    return ('stair' + ('_head' if HEAD[0] < FU[i] < HEAD[1] else '')) if FSTAIR[i] else 'garden'


for i in range(NS - 1):
    j = i + 1
    si, sj = section(i), section(j)
    PI = prof_stair(i) if FSTAIR[i] else prof_garden(i)
    if si == sj:
        ribbon(i, j, PI, prof_stair(j) if FSTAIR[j] else prof_garden(j))
    else:
        cap(i, PI, 1); cap(j, prof_stair(j) if FSTAIR[j] else prof_garden(j), -1)
    hi, hj = hedge_mode(i), hedge_mode(j)
    if hi and hi == hj: ribbon(i, j, hedge_prof(i, hi), hedge_prof(j, hj), uscale=1.0)
cap(0, prof_garden(0), -1); cap(NS - 1, prof_garden(NS - 1), 1)

# hedge ends: closed with their own section's face
for i in range(NS):
    m = hedge_mode(i)
    if not m: continue
    if i == 0 or hedge_mode(i - 1) != m or i == NS - 1 or hedge_mode(i + 1) != m:
        P = hedge_prof(i, m); bm = meshes['hedge']
        f = bm.faces.new([bm.verts.new(W(*at(i, d), y)) for d, y, _ in P])
        f.normal_update()
        if f.normal.dot(e2(FT[i] * (-1 if i == 0 or hedge_mode(i - 1) != m else 1))) < 0: f.normal_flip()
        for l in f.loops: l[UVS['hedge']].uv = (l.vert.co.x, l.vert.co.z)

def garden_band(i):
    """(b, c): the planted strip's edges at sample i, its level."""
    w = FWID[i]; sw = float(np.clip(w - 3.2, 0, 2.0)); b = sw + .4
    return sw, b, max(b, w - .35), GL[i] + .42


def sample(u):
    return int(np.clip(np.searchsorted(FU, u), 0, NS - 1))


# palms (the game's own, facade.props.json), on the strips 2.6 m wide or more, every 10 m
PALMS = []
props = []
for k, u in enumerate(np.arange(6.0, FU[-1] - 3, 10.0)):
    i = sample(u)
    if FSTAIR[i]: continue
    sw, b, c, y = garden_band(i)
    if c - b < 2.6: continue
    d = min(c - 1.0, b + 1.15 + (c - b - 1.15) * .55)
    x, z = at(i, d)
    props.append(['palm_tall_free' if k % 3 == 1 else 'palm_free', round(float(x), 2), round(SIDEWALK + .42, 2), round(float(z), 2), round(float(RNG.uniform(0, 6.28)), 3)])
    PALMS.append(u)


def frond_rosette(p, y, n, length, rise):
    """Cycad-like: n fronds out and down from the heart (cabestan_leaflet.png), each bent once."""
    bm = meshes['frond']; uv = UVS['frond']
    a0 = RNG.uniform(0, 6.28)
    for k in range(n):
        ang = a0 + 6.2832 * k / n + RNG.uniform(-.2, .2)
        dirv = np.array([math.cos(ang), math.sin(ang)]); side = np.array([-dirv[1], dirv[0]]) * .17
        L = length * RNG.uniform(.8, 1.1); el = rise * RNG.uniform(.8, 1.2)
        mid = p + dirv * L * .55; tip = p + dirv * L
        ym, yt = y + L * el, y + L * el * .55
        rows = [(p, y + .05, 1.0, .25), (mid, ym, .45, 1.0), (tip, yt, 0.0, .1)]
        verts = []
        for q, yy, v, wd in rows:
            verts.append((bm.verts.new(W(*(q - side * wd), yy)), bm.verts.new(W(*(q + side * wd), yy)), v))
        for (a1, b1, v1), (a2, b2, v2) in zip(verts[:-1], verts[1:]):
            f = bm.faces.new([a1, b1, b2, a2])
            for l, t in zip(f.loops, [(0, v1), (1, v1), (1, v2), (0, v2)]): l[uv].uv = t


def tuft(p, y, size):
    """Grasses and shrubs: three crossed cards (cabestan_leaves_bamboo.png)."""
    bm = meshes['tuft']; uv = UVS['tuft']
    a0 = RNG.uniform(0, 3.14)
    for k in range(3):
        ang = a0 + k * 1.047; dv = np.array([math.cos(ang), math.sin(ang)]) * size / 2
        f = bm.faces.new([bm.verts.new(W(*(p - dv), y - .05)), bm.verts.new(W(*(p + dv), y - .05)),
                          bm.verts.new(W(*(p + dv), y + size * .9)), bm.verts.new(W(*(p - dv), y + size * .9))])
        for l, t in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]): l[uv].uv = t


n_plants = 0
for u in np.arange(2.0, FU[-1] - 1, 1.6):
    i = sample(u)
    if FSTAIR[i]: continue
    sw, b, c, y = garden_band(i)
    if c - b < 2.0: continue
    hedge_back = b + .15 + min(1.0, c - b - .3)
    near_palm = min([abs(u - pu) for pu in PALMS] + [99]) < 1.3
    k = int(round(u / 1.6))
    if k % 3 == 0 and not near_palm:
        frond_rosette(at(i, hedge_back + .75 + RNG.uniform(-.15, .15)), y, 11, RNG.uniform(1.0, 1.4), .45); n_plants += 1
    elif c - hedge_back > 1.6:
        tuft(at(i, min(c - .45, hedge_back + 1.3 + RNG.uniform(0, .5))), y, RNG.uniform(.8, 1.15)); n_plants += 1

# bollards (stainless, two blue rings), on the sidewalks 0.9 m wide or more, every 3.5 m
n_boll = 0
SEGS = 12
def cylinder(key, p, y0, y1, r):
    bm = meshes[key]; uvl = UVS[key]
    ring0 = [bm.verts.new(W(p[0] + r * math.cos(t), p[1] + r * math.sin(t), y0)) for t in np.linspace(0, 6.2832, SEGS, endpoint=False)]
    ring1 = [bm.verts.new(W(p[0] + r * math.cos(t), p[1] + r * math.sin(t), y1)) for t in np.linspace(0, 6.2832, SEGS, endpoint=False)]
    for k in range(SEGS):
        f = bm.faces.new([ring0[k], ring0[(k + 1) % SEGS], ring1[(k + 1) % SEGS], ring1[k]])
        for l in f.loops: l[uvl].uv = (0, 0)
    f = bm.faces.new(ring1)
    for l in f.loops: l[uvl].uv = (0, 0)
for u in np.arange(1.5, FU[-1] - 1, 3.5):
    i = sample(u)
    if FSTAIR[i]: continue
    sw = float(np.clip(FWID[i] - 3.2, 0, 2.0))
    if sw < .9: continue
    p = at(i, .4); g = GL[i]
    cylinder('inox', p, g - .05, g + .62, .075); cylinder('blue', p, g + .62, g + .70, .077)
    cylinder('inox', p, g + .70, g + .76, .075); cylinder('blue', p, g + .76, g + .82, .077)
    cylinder('inox', p, g + .82, g + .9, .075)
    n_boll += 1

# concrete benches against the planters, every 40 m where the sidewalk is 1.8 m
n_bench = 0
for u in np.arange(18.0, FU[-1] - 3, 40.0):
    i = sample(u)
    if FSTAIR[i]: continue
    sw = float(np.clip(FWID[i] - 3.2, 0, 2.0))
    if sw < 1.8: continue
    t, n = FT[i], -FO[i]; c0 = at(i, sw - .5); g = GL[i]
    box('bench', W(*(c0 - t * .9 - n * .25), g + .33), e2(t * 1.8), e2(n * .5), Vector((0, 0, .14)), uv=.5)
    for s_ in (-.7, .5):
        box('bench', W(*(c0 + t * s_ - n * .2), g), e2(t * .2), e2(n * .4), Vector((0, 0, .33)), uv=.5)
    n_bench += 1

# streetlights (the game's, facade.props.json): on the sidewalk, the arm over the corniche, every 30 m
for u in np.arange(12.0, FU[-1] - 3, 30.0):
    i = sample(u)
    if FSTAIR[i] or np.clip(FWID[i] - 3.2, 0, 2.0) < 1.5: continue
    x, z = at(i, .45); o = FO[i]
    props.append(['streetlight_free', round(float(x), 2), SIDEWALK, round(float(z), 2), round(float(math.atan2(o[0], o[1])), 4)])

# ANFA PLACE in white letters at the user's pink mark, behind the hedge, facing the street
PINK = np.array([-2849.0, 725.0])
i = int(np.linalg.norm(FP - PINK, axis=1).argmin())
sw, b, c, y = garden_band(i)
bpy.ops.object.text_add(); txt = bpy.context.object
txt.data.body = 'ANFA PLACE'; txt.data.size = 1.45; txt.data.extrude = .07; txt.data.align_x = 'CENTER'
txt.data.font = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(txt.evaluated_get(dg))
o_b = e2(FO[i]); yaw = math.atan2(o_b.y, o_b.x) - math.atan2(-1, 0)
from mathutils import Matrix
pos = W(*at(i, min(c - .6, b + 1.75)), y + .25)
cap_h = max(v.co.y for v in me.vertices) - min(v.co.y for v in me.vertices)
Mx = Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Scale(1.1 / cap_h, 4)   # (letters 1.1 m high)
tmp = bmesh.new(); tmp.from_mesh(me); bmesh.ops.transform(tmp, matrix=Mx, verts=tmp.verts)
bmesh.ops.triangulate(tmp, faces=tmp.faces[:])
lb = meshes['letters']
vmap = {v: lb.verts.new(v.co) for v in tmp.verts}
for f in tmp.faces:
    nf = lb.faces.new([vmap[v] for v in f.verts])
    for l in nf.loops: l[UVS['letters']].uv = (0, 0)
tmp.free(); bpy.data.objects.remove(txt)
# (its plinth: a stone strip under the letters)
L_W = 10.5
t = FT[i]; pc = at(i, min(c - .6, b + 1.75))
box('stone', W(*(pc - t * L_W / 2 - FO[i] * -.25), y), e2(t * L_W), e2(FO[i] * -.5), Vector((0, 0, .25)), uv=1.2)

json.dump(props, open(OUT / 'facade.props.json', 'w'))
print('frontage: %.0f m, palms %d, plants %d, bollards %d, benches %d, lights %d' % (
    FU[-1], len(PALMS), n_plants, n_boll, n_bench, sum(p[0] == 'streetlight_free' for p in props)))


def export(keys, path, name, auto=False):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    coll = bpy.context.scene.collection
    for key in keys:
        bm = meshes[key]
        if not bm.faces: continue
        me = bpy.data.meshes.new(name + '_' + key); bm.normal_update(); bm.to_mesh(me)
        me.materials.append(MATS[key])
        coll.objects.link(bpy.data.objects.new(name + '_' + key, me))
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_apply=True,
                              export_image_format='AUTO' if auto else 'JPEG', export_jpeg_quality=88)
    if auto: patch_gltf(path)
    print('written', path, path.stat().st_size // 1024, 'ko')


def patch_gltf(path):
    """The frontage: every material double-sided (its sections face either way), the cut-out ones masked."""
    import struct
    raw = path.read_bytes(); n = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20 + n]); binary = raw[20 + n:]
    for m in doc.get('materials', []):
        m['doubleSided'] = True
        if m['name'] in ('apf_bronze_ajoure', 'apf_cycas', 'apf_graminees'): m['alphaMode'] = 'MASK'; m['alphaCutoff'] = .5
        elif 'alphaMode' in m: del m['alphaMode']
    j = json.dumps(doc, separators=(',', ':')).encode(); j += b' ' * ((-len(j)) % 4)
    path.write_bytes(struct.pack('<4sII', b'glTF', 2, 20 + len(j) + len(binary)) + struct.pack('<II', len(j), 0x4E4F534A) + j + binary)


export(['pave', 'grass', 'concrete', 'asphalt', 'white', 'step'], OUT / 'fosse.glb', 'fosse')
export(['cwall', 'coping', 'vegetal'], OUT / 'mur_vegetal.glb', 'mur_vegetal')
export(['stone', 'fpave', 'lawn', 'bronze', 'clad', 'hedge', 'frond', 'tuft', 'inox', 'blue', 'letters', 'bench'],
       OUT / 'facade_jardin.glb', 'facade', auto=True)

# (the trees cleared off the block but the frontage's palms: its inner edge instead of the green line)
TREE_RING = ([REG['walls'][k]['a'] for k in range(FAC['walls'][0])]
             + [[round(float(x), 2) for x in at(i, FWID[i] + .3)] for i in range(NS)]
             + [REG['walls'][k]['a'] for k in range(FAC['walls'][1] + 1, len(REG['walls']))])

# --- the zone ----------------------------------------------------------------------------------------------
json.dump({
    '_doc': 'tools/touche_claude/anfa_place_enterre: Anfa Place and its block sunk %g m: the map\'s ground cut out '
            '(cut), its trees and street props off, its roads closed; the map buildings and the Godot models '
            'standing on the flat part sunk (sink, src/main.js and src/city.js); mcdoClear: the user\'s railing '
            'piece across the ramp\'s mouth (CORNICHE_MCDO clearZones)' % DEPTH,
    'cut': REG['cut'], 'clearTrees': [TREE_RING], 'clearProps': [REG['outline']], 'closedRoads': [REG['outline']],
    'sink': [{'zone': z, 'depth': DEPTH} for z in REG['sink']],
    'sinkModels': [{**m, 'depth': DEPTH} for m in REG['sinkModels']],
    'mcdoClear': [RP['mouth']],
}, open(OUT / 'zone.json', 'w'))
