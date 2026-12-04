"""The El Hank point, on its plan (tools/plan_hank_point.py,
tools/hank_point.json) and the user's models and pictures
(tools/reality/sources/hank_point/; textures: tools/prep_hank_point_tex.py):
  - its land out to the moved coast, sandy (sand.jpg), its edge dropping
    into the sea;
  - the waste ground inside the track: bare earth (earth.jpg, the user's
    « ground vegetation » scan);
  - the track round the point: light concrete slabs (piste.png), 7 m wide,
    its tall lamps (props);
  - rocks along the sea, here and along the seafront garden's coast: the
    user's « Concarneau beach rock formation » (~/Téléchargements/
    concarneau_beach_rock_formation.glb), turned and sized at random;
  - the ground rising from the user's mauve point on the track (north-west)
    to the cliff over the west coast, 7 m high (tools/hank_point_height.npz),
    its face the rock model stood up, rocks at its foot, no railing;
  - the El Hank lighthouse: the user's « Phare de Ouistreham lowpoly »
    (~/Téléchargements/phare_de_ouistreham_lowpoly.glb) painted the real
    one's cream (lighthouse.png), 51 m tall, on a paved round, no wall;
  - the semaphore beside it (the user's video frame): its white walled base,
    the watch room, the round tower and its red and white lattice mast, the
    radar turning (spin_radar), the flag, the annex and gate, a steel fence;
  - the street workout ground: rubber floor, pull-up bars, parallel bars,
    monkey bars, wall bars, sit-up benches.

    blender -b --python tools/build_hank_point.py -- assets/hank_point.glb

Writes <out>.glb (game coordinates: a landmark anchored at the origin),
<out>.props.json and <out>.json (replace, noTrees).
"""
import sys, os, json, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

out = sys.argv[sys.argv.index('--') + 1]
PLAN = json.load(open('tools/hank_point.json'))
GARDEN = json.load(open('tools/hank_garden.json'))
TEX = os.path.abspath('assets/hank_point')
DL = os.path.expanduser('~/Téléchargements')
ROCK_GLB = os.path.join(DL, 'concarneau_beach_rock_formation.glb')
LIGHT_GLB = os.path.join(DL, 'phare_de_ouistreham_lowpoly.glb')
RNG = np.random.default_rng(29)
UP = Vector((0, 0, 1))
Y_LAND, Y_SOIL, Y_TRACK, Y_PAD = 0.12, 0.13, 0.16, 0.18
LIGHT_H = 51.0

bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection


def G(x, z, y=0.0):
    return Vector((x, -z, y))


def load(path):
    img = bpy.data.images.load(path); img.pack()
    return img


_tints = {}


def tinted(img, color):
    """A copy of an image whose average is the color (its detail kept)."""
    key = (img.name, tuple(round(c, 3) for c in color))
    if key not in _tints:
        w, h = img.size
        px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)
        mean = px[:, :, :3].reshape(-1, 3).mean(0)
        px[:, :, :3] = np.clip(px[:, :, :3] / np.maximum(mean, 1e-3) * np.array(color, np.float32), 0, 1)
        t = bpy.data.images.new(img.name + '_%02x%02x%02x' % tuple(int(c * 255) for c in color), w, h)
        t.pixels.foreach_set(px.ravel())
        if w > 1024: t.scale(1024, 1024 * h // w)
        t.pack()
        _tints[key] = t
    return _tints[key]


def mat(name, color=(1, 1, 1), rough=0.8, metal=0.0, tex=None, cull=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.use_backface_culling = cull
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = tinted(tex, color) if tuple(color) != (1, 1, 1) else tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


meshes, MATS = {}, {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs=None, tile=1.0, want=None):
    bm = bm_of(key)
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.normal_update()
    if want is not None and f.normal.dot(want) < 0:
        f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    if uvs is None:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) > 0.7: uv = (c.x, c.y)
            else:
                h = Vector((n.x, n.y, 0)).normalized() if (n.x or n.y) else Vector((1, 0, 0))
                uv = (c.x * -h.y + c.y * h.x, c.z)
            l[lay].uv = (uv[0] / tile, uv[1] / tile)
    else:
        at = dict(zip(vs, uvs))
        for l in f.loops: l[lay].uv = at[l.vert]
    return f


def flat(key, poly, y, tile):
    bm = bm_of(key)
    f = bm.faces.new([bm.verts.new(G(x, z, y)) for x, z in poly])
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    lay = bm.loops.layers.uv.verify()
    for l in f.loops: l[lay].uv = (l.vert.co.x / tile, l.vert.co.y / tile)
    return f


def box(key, c, sx, sy, sz, rot=0.0, tile=1.0):
    R = Matrix.Rotation(rot, 4, 'Z')
    vs = [c + R @ Vector(((i - 0.5) * sx, (j - 0.5) * sy, k * sz)) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        face(key, [vs[i] for i in f], tile=tile)


def bar(key, a, b, r=0.03, seg=8):
    """A round bar from a to b."""
    ax = (b - a); L = ax.length; ax.normalize()
    side = ax.cross(UP); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    up = side.cross(ax).normalized()
    ring = lambda c: [c + (side * math.cos(2 * math.pi * i / seg) + up * math.sin(2 * math.pi * i / seg)) * r for i in range(seg)]
    r0, r1 = ring(a), ring(b)
    for i in range(seg):
        j = (i + 1) % seg
        face(key, [r0[i], r0[j], r1[j], r1[i]], tile=1.0, want=(r0[i] + r0[j]) / 2 - a)


def inside(poly, p):
    x, z = p; r = False
    for (x1, z1), (x2, z2) in zip(poly, poly[1:] + poly[:1]):
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1: r = not r
    return r


def resample(line, step):
    """Points every step meters along a polyline."""
    pts = [np.array(p, float) for p in line]
    out_, carry = [], 0.0
    for a, b in zip(pts, pts[1:]):
        L = np.linalg.norm(b - a); s = carry
        while s < L:
            out_.append((a + (b - a) * s / L, (b - a) / L)); s += step
        carry = s - L
    return out_


# --- Materials -----------------------------------------------------------------------------------
MATS['sand'] = mat('hp_sand', (1, 1, 1), 0.95, tex=load(os.path.join(TEX, 'sand.jpg')))
MATS['earth'] = mat('hp_earth', (1, 1, 1), 0.95, tex=load(os.path.join(TEX, 'earth.jpg')))
MATS['track'] = mat('hp_track', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'track.jpg')))
concrete = load(os.path.abspath('assets/textures/concrete/concrete.jpg'))
MATS['edge'] = mat('hp_edge', (0.42, 0.39, 0.34), 0.95, tex=concrete)
smooth = load(os.path.abspath('assets/textures/sidewalk/paving_grey.jpg'))
MATS['rail'] = mat('hp_rail', (0.72, 0.73, 0.74), 0.45, 0.7, cull=False)
MATS['steel'] = mat('hp_steel', (0.62, 0.64, 0.66), 0.35, 0.8, cull=False)
MATS['frame'] = mat('hp_frame', (0.05, 0.16, 0.09), 0.5, 0.3, cull=False)          # the workout machines' green posts
MATS['bench'] = mat('hp_bench', (0.12, 0.12, 0.13), 0.6)
rubber = np.ones((64, 64, 3)) * np.array([0.13, 0.15, 0.14]) * (1 + 0.10 * (RNG.random((64, 64)) - 0.5))[..., None]
img = bpy.data.images.new('hp_rubber', 64, 64); px = np.ones((64, 64, 4), np.float32); px[..., :3] = rubber
img.pixels.foreach_set(px.ravel()); img.pack()
MATS['rubber'] = mat('hp_rubber', (1, 1, 1), 0.95, tex=img)

# --- The ground's height (tools/plan_hank_point.py: flat, rising from the user's mauve point to
# the cliff over the west coast, back to the streets' level near the kept roads) -------------------
HG = np.load('tools/hank_point_height.npz')
HGT, (HX0, HZ0) = HG['height'], HG['origin']


def h(x, z):
    """The ground's rise at game (x, z), bilinear."""
    fx, fz = x - HX0 - 0.5, z - HZ0 - 0.5
    i0, j0 = int(np.clip(math.floor(fz), 0, HGT.shape[0] - 2)), int(np.clip(math.floor(fx), 0, HGT.shape[1] - 2))
    a, b = min(max(fz - i0, 0), 1), min(max(fx - j0, 0), 1)
    q = HGT[i0:i0 + 2, j0:j0 + 2]
    return float(q[0, 0] * (1 - a) * (1 - b) + q[0, 1] * (1 - a) * b + q[1, 0] * a * (1 - b) + q[1, 1] * a * b)


def drape(key, step=4.0, below=None):
    """A flat mesh cut in step-meter cells and laid on the ground's rise
    (below: vertices under it stay, the sea wall's foot)."""
    bm = meshes[key]
    for axis in ((1, 0, 0), (0, 1, 0)):
        k = 0 if axis[0] else 1
        vals = [v.co[k] for v in bm.verts]
        c = math.floor(min(vals) / step) * step
        while c < max(vals):
            c += step
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector(axis) * c, plane_no=Vector(axis))
    for v in bm.verts:
        if below is not None and v.co.z < below: continue
        v.co.z += h(v.co.x, -v.co.y)


# --- The land, the earth, the track --------------------------------------------------------------
LAND = PLAN['land']
flat('sand', LAND, Y_LAND, 8.0)
for p in PLAN['soil']: flat('earth', p, Y_SOIL, 8.0)
COAST = PLAN['coast']


def near_coast(p, d):
    p = np.array(p)
    for a, b in zip(map(np.array, COAST), map(np.array, COAST[1:])):
        ab = b - a; t = np.clip(np.dot(p - a, ab) / np.dot(ab, ab), 0, 1)
        if np.linalg.norm(a + t * ab - p) < d: return True
    return False


# the land's edge on the sea: down into the water; where it is high, the cliff
ring = LAND + [LAND[0]]
cliff_edges = []
for (x0, z0), (x1, z1) in zip(ring, ring[1:]):
    if not near_coast(((x0 + x1) / 2, (z0 + z1) / 2), 25.0): continue
    for k in (1, -1):
        q = [G(x0, z0, Y_LAND), G(x1, z1, Y_LAND), G(x1, z1, -1.8), G(x0, z0, -1.8)]
        face('edge', q if k > 0 else q[::-1], tile=3.0)
    L = math.hypot(x1 - x0, z1 - z0)
    for k in range(max(1, round(L / 4.5))):
        n_ = max(1, round(L / 4.5))
        a = (x0 + (x1 - x0) * k / n_, z0 + (z1 - z0) * k / n_); b = (x0 + (x1 - x0) * (k + 1) / n_, z0 + (z1 - z0) * (k + 1) / n_)
        if h((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) > 1.5: cliff_edges.append((a, b))

# the track: 7 m, its slabs along it (uv: across 0..1.75 = two slabs of 4 m, along in 4 m)
TR = [np.array(p, float) for p in PLAN['track']]
W2 = PLAN['track_width'] / 2
norms = []
for i in range(len(TR)):
    d0 = TR[i] - TR[i - 1] if i > 0 else TR[1] - TR[0]
    d1 = TR[i + 1] - TR[i] if i < len(TR) - 1 else d0
    t0, t1 = d0 / np.linalg.norm(d0), d1 / np.linalg.norm(d1)
    n0, n1 = np.array([-t0[1], t0[0]]), np.array([-t1[1], t1[0]])
    m = n0 + n1; m /= np.linalg.norm(m)
    norms.append(m / max(0.5, float(np.dot(m, n1))))          # (mitre)
dist = [0.0]
for a, b in zip(TR, TR[1:]): dist.append(dist[-1] + float(np.linalg.norm(b - a)))
for i in range(len(TR) - 1):
    l0, r0 = TR[i] + norms[i] * W2, TR[i] - norms[i] * W2
    l1, r1 = TR[i + 1] + norms[i + 1] * W2, TR[i + 1] - norms[i + 1] * W2
    face('track', [G(*l0, Y_TRACK), G(*r0, Y_TRACK), G(*r1, Y_TRACK), G(*l1, Y_TRACK)],
         uvs=[(0, dist[i] / 4), (W2 * 2 / 4, dist[i] / 4), (W2 * 2 / 4, dist[i + 1] / 4), (0, dist[i + 1] / 4)], want=UP)
    for a, b in ((l0, l1), (r1, r0)):                                     # its edges: a low step down to the ground
        face('step', [G(*a, Y_TRACK), G(*b, Y_TRACK), G(*b, Y_LAND - 0.02), G(*a, Y_LAND - 0.02)], tile=2.0, want=None)
# its lamps, every 26 m on its inner side (toward the earth)
soil_c = np.mean(np.array(PLAN['soil'][0]), 0)
props = []
for p, t_ in resample(PLAN['track'], 26.0):
    n_ = np.array([-t_[1], t_[0]])
    if np.dot(soil_c - p, n_) < 0: n_ = -n_
    q = p + n_ * (W2 + 0.7)
    props.append(['streetlight_free', round(float(q[0]), 2), round(h(q[0], q[1]), 2), round(float(q[1]), 2), float(math.atan2(-n_[0], -n_[1]))])

# --- The rocks along the sea (the user's model) --------------------------------------------------
bpy.ops.import_scene.gltf(filepath=ROCK_GLB)
src = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
rock_me = src.data.copy(); rock_me.transform(src.matrix_world)
for o in list(bpy.context.scene.objects): bpy.data.objects.remove(o)
rock_me.name = 'hp_rock'
rock_mat = rock_me.materials[0]
rocks = []
garden_land = GARDEN['land']


def on_land(p):
    return inside(LAND, p) or inside(garden_land, p)


def rock_line(line, step, off, scale, y):
    for p, t_ in resample(line, step):
        n_ = np.array([t_[1], -t_[0]])
        if on_land(p + n_ * 6): n_ = -n_                                 # (outward: into the sea)
        if on_land(p + n_ * 6): continue
        q = p + n_ * (off + RNG.uniform(-1.0, 1.0)) + t_ * RNG.uniform(-1.5, 1.5)
        s = RNG.uniform(*scale)
        rocks.append((q, s, RNG.uniform(0, 2 * math.pi), y))


rock_line(COAST, 7.5, 3.5, (0.45, 0.8), -0.35)
rock_line(GARDEN['shore'], 7.5, 3.5, (0.45, 0.8), -0.35)

# --- The cliff: the rock model stood up along the high coast (a rock face, no railing:
# the user's word), more rocks at its foot ---------------------------------------------------------------
land_c = np.mean(np.array(LAND), 0)
face_rocks = []
for a, b in cliff_edges:
    a_, b_ = np.array(a), np.array(b)
    L = float(np.linalg.norm(b_ - a_)); t_ = (b_ - a_) / L
    n_ = np.array([t_[1], -t_[0]])
    if on_land((a_ + b_) / 2 + n_ * 3): n_ = -n_
    p = (a_ + b_) / 2
    hh = h(*p)
    T3, N3 = Vector((t_[0], -t_[1], 0)), Vector((n_[0], -n_[1], 0))
    X, Y, Z = T3, UP.copy(), N3                                          # model x along the edge, y up, its relief outward
    if X.cross(Y).dot(Z) < 0: X = -X
    R = Matrix((X, Y, Z)).transposed().to_4x4() @ Matrix.Rotation(RNG.uniform(0, 2 * math.pi), 4, 'Z')
    # (as tall as the cliff and a little more: model y ~11.6 m, x ~9.4 m, its relief z)
    sx_, sy_ = RNG.uniform(0.42, 0.75), (hh + 2.6) / 11.6 * RNG.uniform(1.0, 1.25)
    face_rocks.append(Matrix.Translation(G(p[0], p[1], (hh - 1.8) / 2 + RNG.uniform(-0.3, 0.5)) + N3 * RNG.uniform(-0.2, 0.8)
                                         + T3 * RNG.uniform(-1.0, 1.0)) @ R @ Matrix.Diagonal((sx_, sy_, 0.6, 1)))
    if RNG.random() < 0.6: rocks.append((p + n_ * RNG.uniform(2.5, 5.0), RNG.uniform(0.35, 0.6), RNG.uniform(0, 6.28), -0.6))

# --- The lighthouse: the user's model in the real one's cream, 51 m, on a paved round ------------------
bpy.ops.import_scene.gltf(filepath=LIGHT_GLB)
parts = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in parts:
    o.data = o.data.copy(); o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.parent = None
lt_me = parts[0].data
for o in list(bpy.context.scene.objects): bpy.data.objects.remove(o)
zs = [v.co.z for v in lt_me.vertices]
s = LIGHT_H / (max(zs) - min(zs))
lt_me.transform(Matrix.Translation((0, 0, -min(zs))))
lt_me.transform(Matrix.Scale(s, 4))
lt_me.name = 'hp_lighthouse'
# its paint: the white and grey made the real one's cream, its red band a darker ochre
# (the user's picture lighthouse.png; the light's glass and dark parts kept)
for m in lt_me.materials:
    for nd in m.node_tree.nodes:
        if nd.type != 'TEX_IMAGE' or not nd.image: continue
        linked = [l.to_socket.name for l in m.node_tree.links if l.from_node == nd]
        if 'Base Color' not in linked: continue
        im = nd.image; w, h_ = im.size
        px_ = np.array(im.pixels[:], np.float32).reshape(h_, w, 4)
        rgb = px_[..., :3]; mx_ = rgb.max(2); mn_ = rgb.min(2)
        sat = (mx_ - mn_) / np.maximum(mx_, 1e-3)
        lum = rgb.mean(2)
        k = np.clip((0.35 - sat) / 0.15, 0, 1) * np.clip((lum - 0.25) / 0.2, 0, 1)         # light and unsaturated: the paint
        cream = lum[..., None] * np.array([1.12, 1.04, 0.80])
        px_[..., :3] = rgb * (1 - k[..., None]) + np.clip(cream, 0, 1) * k[..., None]
        red = (rgb[..., 0] > rgb[..., 1] * 1.5) & (rgb[..., 0] > rgb[..., 2] * 1.5)
        px_[red, :3] = np.clip(rgb[red, 0:1] * np.array([1.0, 0.88, 0.62]), 0, 1)
        im2 = bpy.data.images.new('hp_lighthouse_paint', w, h_, alpha=True)
        im2.pixels.foreach_set(px_.ravel()); im2.pack(); nd.image = im2
LX, LZ = PLAN['lighthouse']
LY = h(LX, LZ)
lt = bpy.data.objects.new('hp_lighthouse', lt_me); coll.objects.link(lt)
lt.location = G(LX, LZ, Y_LAND + LY)
# the paved round at its foot (map_west.png: ~44 m across)
R0 = 21.0
bm = bm_of('pad_light')
cvs = [bm.verts.new(G(LX + R0 * math.cos(a), LZ + R0 * math.sin(a), Y_TRACK)) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
fc = bm.faces.new(cvs); fc.normal_update()
if fc.normal.z < 0: fc.normal_flip()
lay = bm.loops.layers.uv.verify()
for l in fc.loops: l[lay].uv = (l.vert.co.x / 4, l.vert.co.y / 4)
MATS['pad_light'] = MATS['track']

# --- The semaphore (yellow; the user's video frame semaphore.png): a long white walled
# base, a railing along its top, the watch room on it (white, its flat dark roof jutting
# out), the round white tower beside it, a red and white lattice mast on the tower, the
# radar's bar turning on its frame (node spin_radar: turned by the game, tiles.js), the
# flag; at one end a low annex and the gate; a steel fence round the yard ---------------------------------
SC = np.array(PLAN['semaphore']['center']); SYAW = math.radians(PLAN['semaphore']['yaw'])
# never over the track (the user's word): its yard's side along the track, 1 m off its
# edge, on the sea's side; its length along the track
_best = None
for a, b in zip(TR, TR[1:]):
    ab = b - a; t = np.clip(np.dot(SC - a, ab) / np.dot(ab, ab), 0, 1)
    d = float(np.linalg.norm(a + t * ab - SC))
    if _best is None or d < _best[0]: _best = (d, a + t * ab, ab / np.linalg.norm(ab))
_, _foot, _tan = _best
_nrm = np.array([-_tan[1], _tan[0]])
if np.dot(_nrm, soil_c - _foot) > 0: _nrm = -_nrm                      # (away from the earth: toward the sea)
SYAW = math.atan2(_tan[1], _tan[0])
YARD_HALF_W = (14.0 + 18.0) / 2
SC = _foot + _nrm * (W2 + 1.0 + YARD_HALF_W)
print('semaphore moved to', SC.round(1), 'on land:', all(inside(LAND, SC + _tan * a + _nrm * b) for a in (-28, 28) for b in (-16, 16)))
SY = Y_LAND + h(*SC) - 0.3
# (the lighthouse's own weathered render, white: assets/hank_point/sem_white.jpg, cut from its tower's wall)
MATS['sem_wall'] = mat('hp_sem_wall', (1, 1, 1), 0.85, tex=load(os.path.join(TEX, 'sem_white.jpg')))
MATS['sem_dark'] = mat('hp_sem_dark', (0.16, 0.17, 0.18), 0.7)
MATS['sem_glass'] = mat('hp_sem_glass', (0.12, 0.15, 0.17), 0.15, 0.3)
MATS['mast_red'] = mat('hp_mast_red', (0.72, 0.10, 0.08), 0.5, 0.3, cull=False)
MATS['mast_white'] = mat('hp_mast_white', (0.88, 0.88, 0.88), 0.5, 0.3, cull=False)
MATS['radar'] = mat('hp_radar', (0.30, 0.55, 0.42), 0.4, 0.3, cull=False)
MATS['flag'] = mat('hp_flag', (0.72, 0.06, 0.07), 0.8, cull=False)
rotS = -SYAW


def SP3(a, b, y):
    """a along the semaphore's length, b across it (meters from its center), y height."""
    ca, sa = math.cos(SYAW), math.sin(SYAW)
    return G(SC[0] + a * ca - b * sa, SC[1] + a * sa + b * ca, y)


BASE_L, BASE_W, BASE_H = 30.0, 14.0, 3.2
box('sem_wall', SP3(0, 0, SY), BASE_L, BASE_W, BASE_H, rotS, tile=3.0)        # the walled base
TOP = SY + BASE_H
for a, b, a2, b2 in ((-BASE_L / 2, -BASE_W / 2, BASE_L / 2, -BASE_W / 2), (BASE_L / 2, -BASE_W / 2, BASE_L / 2, BASE_W / 2),
                     (BASE_L / 2, BASE_W / 2, -BASE_L / 2, BASE_W / 2), (-BASE_L / 2, BASE_W / 2, -BASE_L / 2, -BASE_W / 2)):
    A_, B_ = SP3(a, b, TOP + 1.0), SP3(a2, b2, TOP + 1.0)
    bar('rail', A_, B_, 0.03); bar('rail', A_ - UP * 0.5, B_ - UP * 0.5, 0.02)
    n_ = max(2, round((B_ - A_).length / 1.5))
    for t in np.linspace(0, 1, n_ + 1): bar('rail', A_ + (B_ - A_) * t - UP * 1.0, A_ + (B_ - A_) * t, 0.025)
# the watch room on the base, its dark roof slab jutting out, its windows
box('sem_wall', SP3(2.0, 0, TOP), 9.0, 7.0, 3.0, rotS, tile=3.0)
box('sem_dark', SP3(2.0, 0, TOP + 3.0), 10.4, 8.4, 0.3, rotS)
for k in range(3): box('sem_glass', SP3(-0.6 + k * 1.6, -3.52, TOP + 0.9), 1.0, 0.05, 1.5, rotS)
box('sem_dark', SP3(4.2, -3.52, TOP), 1.0, 0.05, 2.2, rotS)                 # its door
# the ladder up to its roof
for side in (-0.25, 0.25):
    bar('rail', SP3(-2.6, -3.6 + side, TOP), SP3(-2.6, -3.6 + side, TOP + 4.2), 0.025)
for hb in np.arange(0.3, 4.2, 0.3): bar('rail', SP3(-2.6, -3.85, TOP + hb), SP3(-2.6, -3.35, TOP + hb), 0.018)
# the round tower beside it, a dark rim under its top
TX = 8.6
for y0, y1, r_, key in ((TOP, TOP + 6.5, 2.6, 'sem_wall'), (TOP + 4.6, TOP + 4.9, 2.95, 'sem_dark'), (TOP + 6.5, TOP + 6.8, 2.8, 'sem_wall')):
    bm = bm_of(key)
    c = SP3(TX, 0, y0)
    ring0 = [bm.verts.new(c + Vector((r_ * math.cos(a), r_ * math.sin(a), 0))) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    ring1 = [bm.verts.new(c + Vector((r_ * math.cos(a), r_ * math.sin(a), y1 - y0))) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    lay = bm.loops.layers.uv.verify()
    for k in range(24):
        f = bm.faces.new([ring0[k], ring0[(k + 1) % 24], ring1[(k + 1) % 24], ring1[k]])
        for l, (u, v) in zip(f.loops, ((k / 6, 0), ((k + 1) / 6, 0), ((k + 1) / 6, (y1 - y0) / 3), (k / 6, (y1 - y0) / 3))): l[lay].uv = (u, v)
    f = bm.faces.new(ring1)
    for l in f.loops: l[lay].uv = (l.vert.co.x / 3, l.vert.co.y / 3)
box('sem_glass', SP3(TX, -2.62, TOP + 2.2), 0.8, 0.08, 1.2, rotS)
# the lattice mast on the tower: red and white, two platforms, an antenna
MB = TOP + 6.8
for k in range(6):
    y0, y1 = MB + k * 1.4, MB + (k + 1) * 1.4
    w0, w1 = 0.7 - 0.35 * k / 6, 0.7 - 0.35 * (k + 1) / 6
    key = 'mast_red' if k % 2 == 0 else 'mast_white'
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        bar(key, SP3(TX + a * w0, b * w0, y0), SP3(TX + a * w1, b * w1, y1), 0.05)
    bar(key, SP3(TX - w0, -w0, y0), SP3(TX + w1, w1, y1), 0.025)
    bar(key, SP3(TX + w0, -w0, y0), SP3(TX - w1, w1, y1), 0.025)
for yp in (MB + 2.8, MB + 5.6):
    box('mast_white', SP3(TX, 0, yp), 2.2, 2.2, 0.08, rotS)
bar('mast_white', SP3(TX, 0, MB + 8.4), SP3(TX, 0, MB + 12.0), 0.04)
# the radar: its frame on the base's roof by the tower, its bar turning (spin_radar)
RX = 4.5
for a, b in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
    bar('mast_white', SP3(RX + 0.9 + a, 2.2 + b, TOP + 3.3), SP3(RX + 0.9 + a * 0.3, 2.2 + b * 0.3, TOP + 6.0), 0.04)
RADAR_AT = SP3(RX + 0.9, 2.2, TOP + 6.0)
radar_me = bpy.data.meshes.new('hp_radar_bar')
bmr = bmesh.new()
bmesh.ops.create_cube(bmr, size=1.0)
bmesh.ops.scale(bmr, vec=(4.8, 0.25, 0.45), verts=bmr.verts)
bmesh.ops.translate(bmr, vec=(0, 0, 0.45), verts=bmr.verts)
bmr.loops.layers.uv.verify(); bmr.to_mesh(radar_me); bmr.free()
radar_me.materials.append(MATS['radar'])
radar_ob = bpy.data.objects.new('spin_radar', radar_me); coll.objects.link(radar_ob)
radar_ob.location = RADAR_AT
# the flag on its pole
FP = SP3(-4.5, 2.5, TOP)
bar('rail', FP, FP + UP * 7.0, 0.04)
face('flag', [FP + UP * 6.9, FP + UP * 5.6, SP3(-4.5 + 1.5, 2.5 + 1.2, TOP + 5.7), SP3(-4.5 + 1.6, 2.5 + 1.2, TOP + 6.8)], tile=1.0)
# the annex at its east end, its gate
box('sem_wall', SP3(BASE_L / 2 + 6.0, 0, SY), 8.0, 7.0, 3.0, rotS, tile=3.0)
box('sem_dark', SP3(BASE_L / 2 + 6.0, 0, SY + 3.0), 8.8, 7.8, 0.25, rotS)
box('sem_dark', SP3(BASE_L / 2 + 1.0, -2.0, SY), 2.0, 0.3, 2.6, rotS)        # the gate
# the yard's fence: a white concrete wall (1.5 m) with a steel railing on it (as the base's,
# the user's picture), its entrance on the track's side (the user's red line), lawn either
# side of the entrance inside
FL, FW = BASE_L + 26.0, BASE_W + 18.0
corners_ = [(-FL / 2, -FW / 2), (FL / 2, -FW / 2), (FL / 2, FW / 2), (-FL / 2, FW / 2)]
TRK = [np.array(p, float) for p in PLAN['track']]


def track_dist(q):
    best = (1e9, None)
    for a, b in zip(TRK, TRK[1:]):
        ab = b - a; t = np.clip(np.dot(q - a, ab) / np.dot(ab, ab), 0, 1)
        d = float(np.linalg.norm(a + t * ab - q))
        if d < best[0]: best = (d, a + t * ab)
    return best


def yard(a, b):
    ca, sa = math.cos(SYAW), math.sin(SYAW)
    return np.array([SC[0] + a * ca - b * sa, SC[1] + a * sa + b * ca])


# the entrance: the point of the fence closest to the track ((side, meters along it))
cand = []
for k, ((a0, b0), (a1, b1)) in enumerate(zip(corners_, corners_[1:] + corners_[:1])):
    L = math.hypot(a1 - a0, b1 - b0)
    for t in np.arange(4.0, L - 4.0, 0.5):
        cand.append((track_dist(yard(a0 + (a1 - a0) * t / L, b0 + (b1 - b0) * t / L))[0], k, t))
_, gk, gt = min(cand)
gate = (gk, gt)
GATE_W = 6.0
FENCE_H, RAIL_H = 1.5, 0.6
for k, ((a0, b0), (a1, b1)) in enumerate(zip(corners_, corners_[1:] + corners_[:1])):
    L = math.hypot(a1 - a0, b1 - b0)
    spans = [(0.0, L)]
    if k == gate[0]: spans = [(0.0, gate[1] - GATE_W / 2), (gate[1] + GATE_W / 2, L)]
    for t0_, t1_ in spans:
        for t0 in np.arange(t0_, t1_ - 0.01, 2.0):
            t1 = min(t1_, t0 + 2.0)
            pa = (a0 + (a1 - a0) * t0 / L, b0 + (b1 - b0) * t0 / L); pb = (a0 + (a1 - a0) * t1 / L, b0 + (b1 - b0) * t1 / L)
            qa, qb = yard(*pa), yard(*pb)
            y0 = Y_LAND - 0.3 + min(h(*qa), h(*qb))
            c = G(*((qa + qb) / 2), y0)
            rot = math.atan2(-(qb - qa)[1], (qb - qa)[0])
            box('sem_wall', c, t1 - t0 + 0.02, 0.3, FENCE_H + 0.3, rot, tile=2.0)
            top = y0 + FENCE_H + 0.3
            A_, B_ = G(*qa, top), G(*qb, top)
            bar('rail', A_ + UP * RAIL_H, B_ + UP * RAIL_H, 0.025)
            for q in np.linspace(0, 1, 8)[:-1]: bar('rail', A_ + (B_ - A_) * q, A_ + (B_ - A_) * q + UP * RAIL_H, 0.015)
    if k == gate[0]:
        ux = np.array([a1 - a0, b1 - b0]) / L
        # its gate, closed: a steel frame and bars across the opening
        ga = yard(*(np.array([a0, b0]) + ux * (gate[1] - GATE_W / 2 + 0.3)))
        gb = yard(*(np.array([a0, b0]) + ux * (gate[1] + GATE_W / 2 - 0.3)))
        gy = Y_LAND - 0.3 + h(*((ga + gb) / 2))
        GA, GB = G(*ga, gy), G(*gb, gy)
        for hb in (0.4, 1.0, 1.9): bar('sem_dark', GA + UP * hb, GB + UP * hb, 0.04)
        for q in np.linspace(0, 1, 34): bar('sem_dark', GA + (GB - GA) * q + UP * 0.35, GA + (GB - GA) * q + UP * 2.1, 0.018)
        for side in (-1, 1):                                                   # the entrance's posts
            pp = yard(*(np.array([a0, b0]) + ux * (gate[1] + side * GATE_W / 2)))
            box('sem_wall', G(*pp, Y_LAND - 0.3 + h(*pp)), 0.6, 0.6, FENCE_H + RAIL_H + 0.6, rot)
        # the way in from the track, and lawn either side of it, outside and in
        gc = yard(*(np.array([a0, b0]) + ux * gate[1]))
        d_, foot = track_dist(gc)
        out_ = gc - SC; out_ /= np.linalg.norm(out_)
        wdir = foot - gc if d_ > 0.5 else out_
        wl = max(2.0, float(np.linalg.norm(wdir)) + 1.0); wdir = wdir / max(1e-6, float(np.linalg.norm(wdir)))
        side_v = np.array([-wdir[1], wdir[0]])
        way = [gc + side_v * GATE_W / 2 - wdir * 4, gc + side_v * GATE_W / 2 + wdir * wl, gc - side_v * GATE_W / 2 + wdir * wl, gc - side_v * GATE_W / 2 - wdir * 4]
        for sd in (-1, 1):
            for along, depth in ((-2.0, -1.0),):                       # (inside only: outside is the track)
                c_ = gc + side_v * sd * (GATE_W / 2 + 2.2) + wdir * along
                lw = [c_ + wdir * (abs(along) * 0.5 + 1.5) + side_v * 1.6, c_ + wdir * (abs(along) * 0.5 + 1.5) - side_v * 1.6,
                      c_ - wdir * 1.5 - side_v * 1.6, c_ - wdir * 1.5 + side_v * 1.6]
                face('lawn', [G(*q_, Y_TRACK + 0.04) for q_ in lw], tile=4.0, want=UP)
grass = load(os.path.abspath('assets/textures/road/grass.jpg'))
MATS['lawn'] = mat('hp_lawn', (1, 1, 1), 0.95, tex=grass)

# --- The street workout ground ---------------------------------------------------------------------
WK = PLAN['workout']
P_ = np.array(WK); c0 = P_.mean(0)
ev, evec = np.linalg.eigh(np.cov((P_ - c0).T))
ax_ = evec[:, 1]; ay_ = np.array([-ax_[1], ax_[0]])
# its rubber floor under the machines only (22 m x 14 m), sand round it
flat('rubber', [list(c0 + ax_ * u + ay_ * v) for u, v in ((-11, -7), (11, -7), (11, 7), (-11, 7))], Y_PAD, 2.0)


def WP(u, v, y=Y_PAD):
    p = c0 + ax_ * u + ay_ * v
    return G(p[0], p[1], y + h(*p))


rot_w = math.atan2(-ax_[1], ax_[0])
POST = 0.08
def post(u, v, hb): bar('frame', WP(u, v), WP(u, v, Y_PAD + hb), POST, 10)
# pull-up bars: three heights
for k, hb in enumerate((2.0, 2.3, 2.6)):
    u0 = -9 + k * 1.6
    post(u0, -1.0, hb); post(u0, 1.0, hb)
    bar('steel', WP(u0, -1.0, Y_PAD + hb - 0.05), WP(u0, 1.0, Y_PAD + hb - 0.05), 0.02)
# parallel bars
for v in (-0.3, 0.3):
    for u in (-3.5, -1.0): post(u, v + 5.0, 1.2)
    bar('steel', WP(-3.6, v + 5.0, Y_PAD + 1.2), WP(-0.9, v + 5.0, Y_PAD + 1.2), 0.025)
# monkey bars: two side rails at 2.2 m, rungs every 0.4 m
for v in (-0.45, 0.45):
    for u in (1.0, 5.0): post(u, v - 4.5, 2.2)
    bar('steel', WP(1.0, v - 4.5, Y_PAD + 2.2), WP(5.0, v - 4.5, Y_PAD + 2.2), 0.03)
for u in np.arange(1.2, 5.0, 0.4):
    bar('steel', WP(u, -4.95, Y_PAD + 2.2), WP(u, -4.05, Y_PAD + 2.2), 0.018)
# wall bars (Swedish ladder)
for v in (-0.5, 0.5): post(7.5, v + 3.5, 2.6)
for hb in np.arange(0.3, 2.6, 0.3):
    bar('steel', WP(7.5, 3.0, Y_PAD + hb), WP(7.5, 4.0, Y_PAD + hb), 0.02)
# sit-up benches: inclined boards on legs
for k in range(2):
    u0, v0 = 2.0 + k * 2.2, 4.5
    a_, b_ = WP(u0, v0, Y_PAD + 0.25), WP(u0 + 1.6, v0, Y_PAD + 0.7)
    c_ = (a_ + b_) / 2
    box('bench', c_ - UP * 0.04, 1.7, 0.4, 0.06, rot_w, tile=1.0)
    for uu, hh in ((u0 + 0.1, 0.25), (u0 + 1.5, 0.68)): post(uu, v0, hh)
# low push-up bars
for k in range(3):
    u0 = 9.0; v0 = -3.0 + k * 1.2
    post(u0, v0 - 0.3, 0.35); post(u0, v0 + 0.3, 0.35)
    bar('steel', WP(u0, v0 - 0.3, Y_PAD + 0.35), WP(u0, v0 + 0.3, Y_PAD + 0.35), 0.02)

# --- Export -------------------------------------------------------------------------------------------
for key in ('sand', 'earth', 'track', 'step', 'pad_light', 'rubber', 'lawn'):
    drape(key)
drape('edge', below=-1.0)
MATS['step'] = mat('hp_step', (0.42, 0.39, 0.34), 0.95, tex=concrete)
MATS['edge'] = rock_mat                                                   # (the land's edge on the sea: rock)
for key, bm in meshes.items():
    me = bpy.data.meshes.new('hp_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('hp_' + key, me))
for k, (q, s_, yaw, y) in enumerate(rocks):
    o = bpy.data.objects.new(f'hp_rock_{k}', rock_me); coll.objects.link(o)
    o.location = G(q[0], q[1], y); o.rotation_euler = (0, 0, yaw); o.scale = (s_, s_, s_ * RNG.uniform(0.8, 1.2))
for k, mw in enumerate(face_rocks):
    o = bpy.data.objects.new(f'hp_rockface_{k}', rock_me); coll.objects.link(o)
    o.matrix_world = mw
for o in coll.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='AUTO')
base = os.path.splitext(out)[0]
json.dump({'_doc': 'tools/build_hank_point.py: the El Hank point (its land over the map: the map\'s buildings and trees there gone)',
           'replace': [LAND], 'noTrees': True}, open(base + '.json', 'w'), indent=1)
json.dump(props, open(base + '.props.json', 'w'))
print('written', out, sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH' and not o.name.startswith('hp_rock')), 'faces,',
      len(rocks), 'rocks,', len(face_rocks), 'on the cliff, of', len(rock_me.polygons), 'faces, lighthouse', round(LIGHT_H), 'm on', round(LY, 1), 'm')
