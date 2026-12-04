"""The McDonald's terrace (the user's red area, capture 2026-10-23_00-50), as in
the user's picture tools/reality/sources/models7/bancs.jpeg: the part of the
McDo's block on the pole side of the building, its ground of grey and white
checkered tiles, and over it the shade structure of the picture:
  - posts: teak-clad timber columns (two halves, a slit between), their steel
    heads, a floodlight on each, facing in;
  - steel beams across each post line and along the two post rows;
  - the white membranes: one a bay, hanging between the beams (lowest in the
    bay's middle), its sides scalloped between the posts;
  - under it the picnic sets of tools/build_bancs.py in two columns either
    side of the middle aisle (each table across the strip), close rows;
  - the teak planters with their dark steel back panels and their shrubs,
    along the strip's outer side and at its ends.
An aisle is kept along the building, and round the sign pole.

The McDo (and its pole) are read from the game's assets/godot/edits.json (the
model the user placed in Godot): run ~/mygame/tools/sync.sh first.
The block: the cells of the street mask (assets/villas/anfa2/street_mask.npz)
free of roads and sidewalks round the pole; the terrace: those past the
building's pole-side wall, its outline their convex hull pulled in by EDGE m.

    blender -b --python tools/build_mcdo_terrace.py -- <out.glb> [--render shot.png]

The model's origin is printed (ORIGIN, world x, z; y = 0): place it there in
Godot, unrotated, at scale 1.

MCDO_SITE=<json> (2026-11-02, the second McDonald's, at Ain Diab's corner: tools/build_aindiab_mcdo.py):
its own McDo matrix ('matrix') and terrace outline ('terrace', convex: the user's red area) instead of the
Godot one and the street mask; ORIGIN written to the json ('origin').
"""
import sys, os, math, json, struct
import bpy, bmesh
import numpy as np
from collections import deque
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
RENDER = args[args.index('--render') + 1] if '--render' in args else None
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

EDGE = 0.4            # m kept from the sidewalks' curbs
FLOOR_Y = 0.04        # the tiles' top (the block's ground ~ -0.02)
TILE = 0.6            # a tile's side
WALK = 2.2            # the aisle along the building
POLE_CLEAR = 1.0
# the shade structure (measured on the picture: the posts ~4.4 m, a bay ~6 m)
SET_L, SET_D = 4.9, 2.0          # a picnic set's footprint (the table's length; benches to benches)
AISLE = 2.2                      # the strip's middle aisle
STRIP_W = 2 * SET_L + AISLE + 2 * 0.45     # post line to post line, across
BAY = 6.0
POST_H, POST_W = 4.4, 0.36
BEAM_Z = POST_H + 0.25
ROW = 2.55                       # the tables' rows, along the strip

# --- The McDo placed in Godot: its building's pole-side wall, its pole -------------------------
def glb_json(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n])


def node_mats(j):
    def local(nd):
        if 'matrix' in nd: return np.array(nd['matrix']).reshape(4, 4).T
        x, y, z, w = nd.get('rotation', [0, 0, 0, 1])
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        M = np.eye(4); M[:3, :3] = R * np.array(nd.get('scale', [1, 1, 1]))[None, :]; M[:3, 3] = nd.get('translation', [0, 0, 0])
        return M
    out = {}
    def walk(i, P):
        M = P @ local(j['nodes'][i]); out.setdefault(j['nodes'][i].get('name'), M)
        for c in j['nodes'][i].get('children', []): walk(c, M)
    for r in j['scenes'][0]['nodes']: walk(r, np.eye(4))
    return out


edits = json.load(open(os.path.join(ROOT, 'assets/godot/edits.json')))
mc = [a for a in edits['added'] if 'mcdonalds' in a['url']][0]
SITE_OVR = json.load(open(os.environ['MCDO_SITE'])) if os.environ.get('MCDO_SITE') else None
if SITE_OVR: mc = {'url': mc['url'], 'matrix': SITE_OVR['matrix']}
MW = np.array(mc['matrix']).reshape(4, 4).T
NM = node_mats(glb_json(os.path.join(ROOT, mc['url'])))
P = lambda node, p: (MW @ NM[node] @ np.array([*p, 1]))[[0, 2]]
corners = [P('building', (sx, -0.5, sz)) for sx, sz in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
CENTER = sum(corners) / 4
POLE = P('sign_pole', (0, -1, 0))
# the pole-side wall: the building's side nearest the pole
A, B = min(((corners[i], corners[(i + 1) % 4]) for i in range(4)), key=lambda e: np.linalg.norm((e[0] + e[1]) / 2 - POLE))
# (2026-11-09, prolongement de la terrasse d'Aïn Diab : 'mur_proche' = la façade la plus proche du contour donné)
if SITE_OVR and SITE_OVR.get('mur_proche'):
    _cc = np.array(SITE_OVR['terrace'], float).mean(0)
    A, B = min(((corners[i], corners[(i + 1) % 4]) for i in range(4)), key=lambda e: np.linalg.norm((e[0] + e[1]) / 2 - _cc))
SEED = tuple(POLE + (POLE - CENTER) / np.linalg.norm(POLE - CENTER) * 1.5)
print('McDo wall', A.round(2), B.round(2), 'pole', POLE.round(2))

# --- The block and the terrace's outline -----------------------------------------------------
if not SITE_OVR:
  m = np.load(os.path.join(ROOT, 'assets/villas/anfa2/street_mask.npz'))
  g, (ox, oz) = m['grid'], m['origin']
  r0, c0 = int(SEED[1] - oz), int(SEED[0] - ox)
  free = np.zeros_like(g, bool); free[r0, c0] = True; q = deque([(r0, c0)])
while not SITE_OVR and q:
    r, c = q.popleft()
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a, b = r + dr, c + dc
        if not free[a, b] and g[a, b] == 0 and abs(a - r0) < 120 and abs(b - c0) < 120:
            free[a, b] = True; q.append((a, b))
U = (B - A) / np.linalg.norm(B - A)                    # along the wall
M = (A + B) / 2
N = np.array([-U[1], U[0]]);  N = N if (M - CENTER) @ N > 0 else -N   # away from the building
if SITE_OVR:
    cells = np.array(SITE_OVR['terrace'], float)
else:
    rows, cols = np.nonzero(free)
    pts = np.c_[cols + ox + 0.5, rows + oz + 0.5]
    side = pts[(pts - M) @ N > 0.0]
    cells = (side[:, None, :] + np.array([[dx, dz] for dx in (-0.5, 0.5) for dz in (-0.5, 0.5)])[None]).reshape(-1, 2)


def hull(p):
    p = sorted(set(map(tuple, np.round(p, 3))))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for x in p:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], x) <= 0: lo.pop()
        lo.append(x)
    for x in reversed(p):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], x) <= 0: hi.pop()
        hi.append(x)
    return np.array(lo[:-1] + hi[:-1])


H = hull(cells)
c = H.mean(0); n = len(H); inner = []
for i in range(n):
    e0, e1 = H[i] - H[i - 1], H[(i + 1) % n] - H[i]
    n0 = np.array([e0[1], -e0[0]]) / np.linalg.norm(e0); n1 = np.array([e1[1], -e1[0]]) / np.linalg.norm(e1)
    if (H[i] - c) @ n0 < 0: n0, n1 = -n0, -n1
    mm = n0 + n1; mm /= np.linalg.norm(mm)
    inner.append(H[i] - mm * EDGE / max(0.4, mm @ n0))
H = np.array(inner)
ORIGIN = M.round(2)
if SITE_OVR: SITE_OVR['origin'] = [float(ORIGIN[0]), float(ORIGIN[1])]; json.dump(SITE_OVR, open(os.environ['MCDO_SITE'], 'w'), indent=1)
print('ORIGIN', list(ORIGIN), 'area', round(0.5 * abs(sum(H[i, 0] * H[i - 1, 1] - H[i - 1, 0] * H[i, 1] for i in range(len(H)))), 1), 'm2')


def inside(p):
    s = False
    for i in range(len(H)):
        (x1, z1), (x2, z2) = H[i], H[i - 1]
        if (z1 > p[1]) != (z2 > p[1]) and p[0] < (x2 - x1) * (p[1] - z1) / (z2 - z1) + x1: s = not s
    return s


W = lambda u, v: M + U * u + N * v            # terrace frame (u along the wall, v away) -> world x, z


def u_range(v0, v1, step=0.25):
    """The u span inside the terrace for the whole band v0..v1."""
    us = [u for u in np.arange(-60, 60, step) if all(inside(W(u, v)) for v in np.linspace(v0, v1, 6))]
    return (min(us), max(us)) if us else None


# --- The layout: strips of shade along the wall, past the aisle ------------------------------------
strips = []
v = WALK + 0.6
if SITE_OVR and SITE_OVR.get('mur_proche'): v = max(v, float(min((h - M) @ N for h in H)) + 1.4)   # (contour éloigné de la façade)
while True:
    v0, v1 = v, v + STRIP_W
    r = u_range(v0 - 1.2, v1 + 1.2)
    if r is None or r[1] - r[0] < 2 * BAY: break
    nb = int((r[1] - r[0] - 1.6) // BAY)
    um = (r[0] + r[1]) / 2
    strips.append((um - nb * BAY / 2, um + nb * BAY / 2, v0, v1))
    v = v1 + 2.6
print('strips', [(round(a, 1), round(b, 1), round(c_, 1), round(d, 1)) for a, b, c_, d in strips])

pole_uv = np.array([(POLE - M) @ U, (POLE - M) @ N])
near_pole = lambda u, v, r: math.hypot(u - pole_uv[0], v - pole_uv[1]) < r

# --- Blender ----------------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
coll = bpy.context.scene.collection
W2B = lambda p, y=0.0: Vector((p[0] - ORIGIN[0], -(p[1] - ORIGIN[1]), y))
B2 = lambda u, v, y=0.0: W2B(W(u, v), y)        # terrace frame -> Blender
UB, NB = Vector((U[0], -U[1], 0)), Vector((N[0], -N[1], 0))

bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'assets/models7/bancs_set.glb'))
src = list(bpy.context.selected_objects)
src_root = [o for o in src if o.parent is None][0]
WOOD = bpy.data.materials['bc_wood']


def mat(name, color, rough=0.6, metal=0.0, two=False):
    m_ = bpy.data.materials.new(name); m_.use_nodes = True
    b = m_.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    m_.use_backface_culling = not two
    return m_


img = bpy.data.images.new('mt_tiles', 256, 256)
rng = np.random.default_rng(3)
t = np.zeros((256, 256, 4), np.float32); t[..., 3] = 1
light, dark = np.array([0.80, 0.79, 0.76]), np.array([0.44, 0.43, 0.42])
for i in range(2):
    for j in range(2):
        col = light if (i + j) % 2 == 0 else dark
        blk = col[None, None, :] * (1 + 0.04 * rng.standard_normal((128, 128, 1)))
        blk[:2] *= 0.85; blk[:, :2] *= 0.85
        t[i * 128:(i + 1) * 128, j * 128:(j + 1) * 128, :3] = np.clip(blk, 0, 1)
img.pixels.foreach_set(t.ravel()); img.pack(); img.file_format = 'JPEG'
FLOOR = mat('mt_floor', (1, 1, 1), 0.85)
FLOOR.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.15   # (matt: no sky in it)
tx = FLOOR.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = img
FLOOR.node_tree.links.new(tx.outputs['Color'], FLOOR.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
MATS = {'floor': FLOOR, 'edge': mat('mt_edge', (0.55, 0.55, 0.53), 0.9), 'wood': WOOD,
        'steel': mat('mt_steel', (0.72, 0.73, 0.74), 0.35, 0.8), 'dark': mat('mt_dark', (0.05, 0.05, 0.055), 0.5, 0.4),
        'sail': mat('mt_sail', (0.93, 0.91, 0.86), 0.65, 0.0, two=True), 'lamp': mat('mt_lamp', (0.9, 0.9, 0.85), 0.3),
        'shrub': mat('mt_shrub', (0.13, 0.26, 0.08), 0.9), 'shrub2': mat('mt_shrub2', (0.20, 0.35, 0.10), 0.9),
        'slot': mat('mt_slot', (0.02, 0.02, 0.02), 0.9)}
meshes = {}


def bm_of(key):
    if key not in meshes: meshes[key] = bmesh.new()
    return meshes[key]


def face(key, pts, uvs=None, tile=1.0, want=None):
    bm = bm_of(key); vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs); f.normal_update()
    if want is not None and f.normal.dot(want) < 0: f.normal_flip(); f.normal_update()
    lay = bm.loops.layers.uv.verify()
    for k, l in enumerate(f.loops):
        if uvs is not None: l[lay].uv = uvs[vs.index(l.vert)]
        else:
            co, nn = l.vert.co, f.normal
            if abs(nn.z) > 0.7: uv = (co.x, co.y)
            elif abs(nn.x) > abs(nn.y): uv = (co.y, co.z)
            else: uv = (co.x, co.z)
            l[lay].uv = (uv[0] / tile, uv[1] / tile)
    return f


def obox(key, c, a, b, h0, h1, wa, wb, tile=1.0, uvw=None):
    """An oriented box: centre c (Blender xy), half sizes wa along a, wb along b, z h0..h1."""
    P_ = lambda sa, sb, z: Vector((c.x, c.y, z)) + a * sa * wa + b * sb * wb
    q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    lo = [P_(sa, sb, h0) for sa, sb in q]; hi = [P_(sa, sb, h1) for sa, sb in q]
    cen = Vector((c.x, c.y, (h0 + h1) / 2))
    for i in range(4):
        j = (i + 1) % 4
        quad = [lo[i], lo[j], hi[j], hi[i]]
        if uvw:          # (the wood's grain up the faces)
            L = (lo[j] - lo[i]).length
            face(key, quad, uvs=[(0, h0 / uvw), (L / 0.5, h0 / uvw), (L / 0.5, h1 / uvw), (0, h1 / uvw)], want=sum(quad, Vector()) / 4 - cen)
        else:
            face(key, quad, tile=tile, want=sum(quad, Vector()) / 4 - cen)
    face(key, hi, tile=tile, want=Vector((0, 0, 1))); face(key, lo, tile=tile, want=Vector((0, 0, -1)))


def beam(key, p0, p1, z, w, h):
    d = (p1 - p0); L = d.length; a = d.normalized(); b = Vector((-a.y, a.x, 0))
    obox(key, (p0 + p1) / 2, a, b, z - h, z, L / 2, w / 2)


# the floor
bm = bm_of('floor'); uv = bm.loops.layers.uv.verify()
top = [bm.verts.new(W2B(p, FLOOR_Y)) for p in H]
f = bm.faces.new(top); f.normal_update()
if f.normal.z < 0: f.normal_flip()
for l in f.loops:
    w2 = Vector((l.vert.co.x, l.vert.co.y))
    l[uv].uv = (w2.dot(UB.to_2d()) / (2 * TILE), w2.dot(NB.to_2d()) / (2 * TILE))
bot = [bm_of('edge').verts.new(W2B(p, -0.25)) for p in H]
for i in range(len(H)):
    j = (i + 1) % len(H)
    face('edge', [W2B(H[i], FLOOR_Y), W2B(H[i], -0.25), W2B(H[j], -0.25), W2B(H[j], FLOOR_Y)],
         want=W2B(H[i]) + W2B(H[j]) - 2 * W2B(c))
for v_ in bot: bm_of('edge').verts.remove(v_)

sets, planters = [], []
for (u0, u1, v0, v1) in strips:
    vm = (v0 + v1) / 2
    nb = int(round((u1 - u0) / BAY))
    # posts: both rows, at each bay line
    for k in range(nb + 1):
        u = u0 + k * BAY
        for v in (v0, v1):
            if near_pole(u, v, POLE_CLEAR + 0.4): continue
            cpt = B2(u, v)
            # (two timber halves, a slit between them; the steel head; the clamp)
            for s in (-1, 1):
                obox('wood', cpt + UB * s * POST_W * 0.26, UB, NB, FLOOR_Y, POST_H - 0.35, POST_W * 0.23, POST_W / 2, uvw=1.5)
            obox('dark', cpt, UB, NB, FLOOR_Y, POST_H - 0.40, 0.02, POST_W * 0.45)
            obox('steel', cpt, UB, NB, POST_H - 0.35, BEAM_Z - 0.15, 0.07, 0.07)
            obox('steel', cpt, UB, NB, BEAM_Z - 0.32, BEAM_Z + 0.06, 0.16, 0.13)
            # the floodlight, facing the strip's middle
            inward = NB * (1 if v == v0 else -1)
            obox('dark', cpt + inward * (POST_W / 2 + 0.12), UB, NB, POST_H - 0.95, POST_H - 0.68, 0.17, 0.10)
            face('lamp', [cpt + inward * (POST_W / 2 + 0.225) + UB * su * 0.14 + Vector((0, 0, z)) for su, z in
                          ((-1, POST_H - 0.92), (1, POST_H - 0.92), (1, POST_H - 0.71), (-1, POST_H - 0.71))], want=inward)
        # the steel beam across, at the post line
        beam('steel', B2(u, v0 - 0.6), B2(u, v1 + 0.6), BEAM_Z, 0.16, 0.24)
    # the beams along the two rows (a timber beam under the steel one, as in the picture)
    for v in (v0, v1):
        beam('steel', B2(u0 - 0.3, v), B2(u1 + 0.3, v), BEAM_Z, 0.14, 0.18)
        beam('wood', B2(u0 - 0.3, v), B2(u1 + 0.3, v), BEAM_Z - 0.18, 0.12, 0.14)
    # the membranes: a bay each, hanging between the beams across, scalloped along its sides
    NU, NV = 12, 18
    over = 0.7                           # (past the post rows, the sails' wings)
    for k in range(nb):
        ua = u0 + k * BAY
        grid = []
        for i in range(NU + 1):
            s_u = math.sin(math.pi * i / NU)
            row_ = []
            for jv in range(NV + 1):
                t_ = jv / NV
                v = v0 - over + t_ * (STRIP_W + 2 * over)
                cv = math.cos(math.pi * (t_ - 0.5)) ** 2        # 1 in the middle, 0 at the wings
                z = BEAM_Z - 0.26 - s_u * (0.75 * cv + 0.55 * (1 - cv)) + 0.45 * (1 - cv) * (1 - s_u)
                row_.append(B2(ua + BAY * i / NU, v, z))
            grid.append(row_)
        for i in range(NU):
            for jv in range(NV):
                q_ = [grid[i][jv], grid[i + 1][jv], grid[i + 1][jv + 1], grid[i][jv + 1]]
                face('sail', q_, uvs=[(i / NU, jv / NV), ((i + 1) / NU, jv / NV), ((i + 1) / NU, (jv + 1) / NV), (i / NU, (jv + 1) / NV)],
                     want=Vector((0, 0, 1)))
    # the tables: two columns either side of the middle aisle, each table across the strip
    for vc in (vm - AISLE / 2 - SET_L / 2, vm + AISLE / 2 + SET_L / 2):
        nrow = int((u1 - u0 - 1.2) // ROW)
        for k in range(nrow):
            u = u0 + (u1 - u0 - (nrow - 1) * ROW) / 2 + k * ROW
            d = np.array([u, vc]) - pole_uv
            du, dv = abs(d[0]) - SET_D / 2, abs(d[1]) - SET_L / 2
            if math.hypot(max(du, 0), max(dv, 0)) < POLE_CLEAR: continue
            sets.append((u, vc))
    # the planters: outside the far post row, a bay's middle each, and at the strip's two ends
    for k in range(nb):
        planters.append((u0 + (k + 0.5) * BAY, v1 + 1.0, NB))
    for u, sgn in ((u0 - 1.2, 1), (u1 + 1.2, -1)):
        for v in (vm - AISLE / 2 - 1.2, vm + AISLE / 2 + 1.2):
            planters.append((u, v, UB * sgn))

planters = [p for p in planters if inside(W(p[0], p[1])) and not near_pole(p[0], p[1], POLE_CLEAR + 0.8)]


def planter(cu, cv, back):
    """The teak box (0.9 m), its handle slot, the dark steel panels behind and on one side, its shrub."""
    cpt = B2(cu, cv); a = Vector((-back.y, back.x, 0)); b = -back
    S, Hh = 0.45, 0.92
    obox('wood', cpt, a, b, FLOOR_Y, FLOOR_Y + Hh, S, S, uvw=1.0)
    face('slot', [cpt + b * (S + 0.003) + a * sa * 0.13 + Vector((0, 0, FLOOR_Y + z)) for sa, z in ((-1, Hh - 0.20), (1, Hh - 0.20), (1, Hh - 0.13), (-1, Hh - 0.13))], want=b)
    obox('dark', cpt - b * (S + 0.02), a, b, FLOOR_Y, FLOOR_Y + Hh + 0.32, S + 0.02, 0.02)
    obox('dark', cpt + a * (S + 0.02), a, b, FLOOR_Y, FLOOR_Y + Hh + 0.32, 0.02, S + 0.02)
    # the shrub: lumpy balls over the box
    r_ = np.random.default_rng(int(abs(cu * 7 + cv * 13)))
    for k in range(16):
        off = Vector((r_.uniform(-0.32, 0.32), r_.uniform(-0.32, 0.32), 0))
        bm = bm_of('shrub' if k % 3 else 'shrub2')
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r_.uniform(0.15, 0.24))
        for vv in res['verts']:
            vv.co *= 1 + 0.10 * r_.standard_normal()
            vv.co.z *= 0.8
            vv.co += cpt + off + Vector((0, 0, FLOOR_Y + Hh + 0.12 + r_.uniform(0, 0.12)))


for p in planters: planter(*p)

root = bpy.data.objects.new('mcdo_terrace', None); coll.objects.link(root)
for key, bm in meshes.items():
    bmesh.ops.recalc_face_normals(bm, faces=[f_ for f_ in bm.faces]) if key in ('shrub', 'shrub2') else None
    me = bpy.data.meshes.new('mt_' + key); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    o = bpy.data.objects.new('mt_' + key, me); coll.objects.link(o); o.parent = root
yaw = math.atan2(NB.y, NB.x)                     # (the set's x across the strip)
for k, (u, v) in enumerate(sets):
    e = bpy.data.objects.new(f'set_{k}', None); coll.objects.link(e); e.parent = root
    e.location = B2(u, v, FLOOR_Y); e.rotation_euler = (0, 0, yaw)
    for o in src_root.children:
        d = o.copy(); coll.objects.link(d); d.parent = e; d.matrix_parent_inverse = Matrix.Identity(4)
        d.location = (0, 0, 0); d.rotation_euler = (0, 0, 0); d.scale = (1, 1, 1)
for o in src: bpy.data.objects.remove(o)
print(len(sets), 'sets,', len(planters), 'planters')

bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_image_format='JPEG')
print('written', out, os.path.getsize(out) // 1000, 'kB')

if RENDER:
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); coll.objects.link(cam)
    (u0, u1, v0, v1) = strips[0]
    cam.data.lens = 22
    cam.location = B2(u0 - 7.0, (v0 + v1) / 2 + 1.0, 1.7)
    cam.rotation_euler = (B2(u1, (v0 + v1) / 2, 1.2) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); coll.objects.link(sun)
    sun.data.energy = 4; sun.rotation_euler = (0.6, 0.3, 0.8)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.8
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        pass
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.render.filepath = os.path.abspath(RENDER)
    bpy.ops.render.render(write_still=True)
