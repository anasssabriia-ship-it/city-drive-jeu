"""Builds the Collège Ibno Hazm (El Hank, rue de Granville, south of the Anfa
football ground) for the game, after the user's picture
(tools/reality/sources/ibno_hazm/ibno_hazm.png) and map
(ibno_hazm_map.png), the way the Collège Idrissi was built
(tools/build_college_idrissi.py): little of the school is seen from the
street, so it is the Idrissi model with a white wall, old and weathered
(grime at its foot, damp streaks, patched spots), and the picture's gate:
a white portal with the school's board (its name in Arabic and French,
tools/ibno_hazm_signs.py), a light green sheet-metal door with dark wavy
lines, black grille panels at its sides, a second board on the wall and the
blue-rimmed painted panel (a girl) cut out of the picture; behind the wall,
three-floor white blocks with rows of barred windows on the map's
footprints, big leafy trees over the wall.

Writes <out>.glb (meters, origin on the ground at the block's south-west
corner, game (ORIGIN_X, ORIGIN_Z); Blender x = game x, y = -game z),
<out>.props.json (its trees) and <out>.json (replace / cut / closedRoads).

    blender -b --python tools/build_ibno_hazm.py -- assets/ibno_hazm.glb
    blender -b --python tools/build_ibno_hazm.py -- assets/observatoire.glb     (the Observatoire)
"""
import sys, os, json
import bpy, bmesh
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]
SRC = os.path.abspath('tools/reality/sources/ibno_hazm')

# The block inside its sidewalks (city tiles, tile_-2_0): south-west and
# north-west on rue de Granville, north-east and south-east
BLOCK = [(-1788.0, -110.0), (-1784.9, -165.0), (-1678.0, -165.0), (-1678.0, -110.0)]
ORIGIN_X, ORIGIN_Z = BLOCK[0]
WALL_H, WALL_T, INSET = 3.0, 0.3, 0.35
FLOOR, FLOORS = 3.3, 3
# The school's blocks on the map's footprints (game x0, x1, z0, z1)
BLOCKS = [(-1782.4, -1770.0, -149.3, -119.5), (-1736.0, -1722.9, -148.6, -117.5), (-1704.2, -1691.9, -148.5, -118.2)]
GATE_AT = 60.0           # m from the north-east corner along the north wall (toward the ocean): the gate's left end (seen from the street)

# The Observatoire régional next to it (its walled grounds between the
# school and the corniche, the same model): out = .../observatoire.glb
OBSERVATOIRE = 'observatoire' in os.path.basename(out)
GATE_SIDE = 'north'
BOARD, BOARD2, MURAL, DOOR_COLOR, FLOORS_HERE = 'board_gate.jpg', 'board_side.jpg', True, (0.55, 0.70, 0.30), FLOORS
if OBSERVATOIRE:
    BLOCK = [(-1784.7, -169.0), (-1782.3, -212.0), (-1728.0, -212.0), (-1728.0, -169.0)]
    ORIGIN_X, ORIGIN_Z = BLOCK[0]
    BLOCKS = [(-1774.0, -1744.0, -206.0, -186.0), (-1740.0, -1733.0, -206.0, -176.0), (-1772.0, -1752.0, -181.0, -175.0)]
    GATE_SIDE, GATE_AT = 'west', 18.0
    BOARD, BOARD2, MURAL, DOOR_COLOR, FLOORS_HERE = 'board_observatoire.jpg', None, False, (0.20, 0.24, 0.30), 2
FLOORS = FLOORS_HERE
TOP = FLOOR * FLOORS
PARAPET = TOP + 0.6

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(37)


def noise(n, cells, m=None):
    m = m or n
    g = RNG.random((cells, cells))
    def axis(k):
        x = np.arange(k) * cells / k
        i = x.astype(int); f = x - i
        return i, (i + 1) % cells, f * f * (3 - 2 * f)
    iy, jy, fy = axis(n); ix, jx, fx = axis(m)
    a = g[iy][:, ix] * (1 - fx)[None, :] + g[iy][:, jx] * fx[None, :]
    b = g[jy][:, ix] * (1 - fx)[None, :] + g[jy][:, jx] * fx[None, :]
    return a * (1 - fy)[:, None] + b * fy[:, None]


def grain(n, m=None):
    m = m or n
    return 0.5 * noise(n, 8, m) + 0.3 * noise(n, 32, m) + 0.2 * RNG.random((n, m))


def image(name, rgb, alpha=None):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    if alpha is not None: px[:, :, 3] = alpha
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def load(path):
    """An image file as (h, w, 3), row 0 at the bottom."""
    im = bpy.data.images.load(path)
    w, h = im.size
    return np.array(im.pixels[:], np.float32).reshape(h, w, im.channels)[:, :, :3].copy()


WHITE = np.array([0.93, 0.92, 0.89])
BLUE = np.array([0.10, 0.36, 0.67])
WALL_L = 4.0                                  # m of wall per texture width


def old_white_tex(w=640, h=480):
    """The wall, WALL_L x WALL_H m: old white paint, grime rising from the
    sidewalk, damp streaks from the coping, patched (whiter) and flaked
    (greyer) spots, a few cracks."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]     # yy 0 = foot
    rgb = WHITE * (0.95 + 0.07 * grain(h, w))[..., None]
    grime = np.clip(0.3 - yy, 0, 1) / 0.3 * (0.4 + 0.6 * noise(h, 7, w))
    rgb = rgb * (1 - 0.42 * grime)[..., None] + grime[..., None] * 0.12 * np.array([0.5, 0.45, 0.35])
    streak = noise(1, 9, w)[0] ** 3
    run = np.clip((yy - 0.35) / 0.65, 0, 1) ** 2
    rgb *= (1 - 0.35 * streak[None, :] * run * (0.6 + 0.4 * noise(h, 30, w)))[..., None] * np.array([1.0, 0.99, 0.96])
    patch = noise(h, 5, w) > 0.78
    rgb[patch] = rgb[patch] * 0.6 + WHITE * 1.03 * 0.4
    flake = (noise(h, 24, w) > 0.86) & (yy < 0.7)
    rgb[flake] *= 0.8
    crack = (np.abs(noise(h, 14, w) - 0.5) < 0.006) & (noise(h, 3, w) > 0.6)
    rgb[crack] *= 0.7
    k = w // 8; t = np.linspace(0, 1, k)[None, :, None]                 # seamless along the wall
    rgb[:, -k:] = rgb[:, -k:] * (1 - t) + rgb[:, :k] * t
    return rgb


def facade_tex(w=300, h=330):
    """A bay of the blocks, 3.0 m x one floor: old white render, a barred
    window on a sill, grime washed down under it."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    X, Y = xx * 3.0, yy * 3.3
    rgb = WHITE * (0.94 + 0.08 * grain(h, w))[..., None]
    win = (X > 0.5) & (X < 2.5) & (Y > 1.0) & (Y < 2.4)
    glass = np.array([0.15, 0.18, 0.22]) * (0.8 + 0.5 * (Y - 1.0))[..., None]
    rgb = np.where(win[..., None], glass, rgb)
    bars = win & (((X * 100) % 14 < 2.5) | ((Y * 100) % 40 < 2.5))
    rgb[bars] = (0.80, 0.80, 0.78)
    sill = (X > 0.4) & (X < 2.6) & (Y > 0.92) & (Y < 1.0)
    rgb[sill] = (0.78, 0.77, 0.74)
    under = (X > 0.5) & (X < 2.5) & (Y > 0.4) & (Y < 0.92)
    rgb[under] *= (0.90 + 0.06 * noise(h, 20, w)[under])[..., None]
    return rgb


def door_tex(w=260, h=400):
    """The gate's door: light green sheet metal, darker wavy lines down it."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array(DOOR_COLOR) * (0.93 + 0.08 * grain(h, w))[..., None]
    for k in range(6):
        xc = (k + 0.5) / 6 + 0.03 * np.sin(yy * 14 + k)
        rgb[np.abs(xx - xc) < 0.012] *= 0.55
    rgb[np.abs(xx - 0.5) < 0.006] *= 0.6
    rgb *= (1 - 0.25 * np.clip(0.15 - yy, 0, 1) / 0.15)[..., None]
    return rgb


def grille_tex(w=64, h=256):
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.zeros((h, w, 3)) + 0.05
    rgb[(xx * 8) % 1 < 0.2] = 0.14
    return rgb


def render_tex(color, n=256, stains=0.08):
    g = grain(n)
    v = 1.0 + 0.05 * (g - 0.5) - stains * np.clip(noise(n, 12) - 0.6, 0, 1) * 2
    return np.stack([v * color[0], v * color[1], v * color[2]], -1)


def pavers_tex(n=512, size=4.0):
    yy, xx = np.mgrid[0:n, 0:n] / n * size
    joint = ((xx % 0.4) < 0.012) | ((yy % 0.4) < 0.012)
    base = np.array([0.72, 0.69, 0.65]) * (0.95 + 0.06 * grain(n))[..., None]
    base[joint] *= 0.78
    return base


def mat(name, color, rough, metal=0.0, tex=None, decal=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not decal
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = tex
        t.extension = 'EXTEND' if decal else 'REPEAT'
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


pic = load(os.path.join(SRC, 'ibno_hazm.png'))
PH = pic.shape[0]
mural = pic[PH - 318:PH - 273, 460:531]                 # the painted panel (a girl), the picture's pixels
grass_img = bpy.data.images.load(os.path.abspath('assets/textures/road/grass.jpg')); grass_img.pack()
TEX_SIZE = {'wall': (WALL_L, WALL_H), 'facade': (3.0, FLOOR), 'white': (4.0, 4.0), 'roof': (6.0, 6.0)}
MATS = {
    'wall': mat('hazm_wall', (1, 1, 1), 0.9, tex=image('hazm_wall', old_white_tex())),
    'facade': mat('hazm_facade', (1, 1, 1), 0.85, tex=image('hazm_facade', facade_tex())),
    'white': mat('hazm_white', (1, 1, 1), 0.85, tex=image('hazm_white', render_tex(WHITE))),
    'roof': mat('hazm_roof', (1, 1, 1), 0.95, tex=image('hazm_roof', render_tex((0.6, 0.59, 0.57), stains=0.12))),
    'metal': mat('hazm_metal', (0.5, 0.52, 0.55), 0.45, 0.6),
    'blue': mat('hazm_blue', tuple(BLUE), 0.6),
    'door': mat('hazm_door', (1, 1, 1), 0.5, 0.3, tex=image('hazm_door', door_tex()), decal=True),
    'grille': mat('hazm_grille', (1, 1, 1), 0.5, 0.4, tex=image('hazm_grille', grille_tex()), decal=True),
    'board': mat('hazm_board', (1, 1, 1), 0.6, tex=image('hazm_board', load(os.path.join(SRC, BOARD))), decal=True),
    'board2': mat('hazm_board2', (1, 1, 1), 0.6, tex=image('hazm_board2', load(os.path.join(SRC, BOARD2 or BOARD))), decal=True),
    'mural': mat('hazm_mural', (1, 1, 1), 0.7, tex=image('hazm_mural', mural), decal=True),
    'pavers': mat('hazm_pavers', (1, 1, 1), 0.9, tex=image('hazm_pavers', pavers_tex()), decal=True),
    'lawn': mat('hazm_lawn', (1, 1, 1), 0.95, tex=grass_img, decal=True),
}
meshes = {k: bmesh.new() for k in MATS}
UP = Vector((0, 0, 1))
ONE = ((0, 0), (1, 0), (1, 1), (0, 1))


def G(x, z, h=0.0):
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), h))


def box(key, o, a, b, c):
    bm = meshes[key]
    vs = [bm.verts.new(o + a * i + b * j + c * k) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


def gbox(key, x0, x1, z0, z1, h0, h1):
    box(key, G(x0, z1, h0), Vector((x1 - x0, 0, 0)), Vector((0, z1 - z0, 0)), UP * (h1 - h0))


def quad(key, pts, uv=None):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    if uv:
        lay = bm.loops.layers.uv.verify()
        for l, q in zip(f.loops, uv): l[lay].uv = q


def picture(key, p, right, w, h):
    quad(key, [p, p + right * w, p + right * w + UP * h, p + UP * h], ONE)


def offset_in(pts, d):
    c = np.mean(pts, axis=0)
    lines = []
    for i in range(len(pts)):
        a, b = np.array(pts[i]), np.array(pts[(i + 1) % len(pts)])
        t = (b - a) / np.linalg.norm(b - a)
        nrm = np.array([-t[1], t[0]])
        if np.dot(c - a, nrm) < 0: nrm = -nrm
        lines.append((a + nrm * d, t))
    res = []
    for i in range(len(pts)):
        (p, t), (q, s) = lines[i - 1], lines[i]
        k = np.linalg.solve(np.array([t, -s]).T, q - p)[0]
        res.append(tuple(p + t * k))
    return res


WALL = offset_in(BLOCK, INSET)
CENTER = np.mean(BLOCK, axis=0)


def wall(a, b):
    a, b = np.array(a), np.array(b)
    if np.linalg.norm(b - a) < 0.05: return
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([-t[1], t[0]])
    box('wall', G(*(a - n * WALL_T / 2)), G(*b) - G(*a), G(*(a + n * WALL_T)) - G(*a), UP * WALL_H)
    # coping
    box('white', G(*(a - n * (WALL_T / 2 + 0.05)), WALL_H), G(*b) - G(*a), G(*(a + n * (WALL_T + 0.1))) - G(*a), UP * 0.08)


# --- Walls, the gate on the north one, toward the ocean (seen from the
# corniche side, the viewer faces south: his left is the east end) -----------
# (wall edges: 0 west, 1 north, 2 east, 3 south; sw = the viewer's left end)
GATE_EDGE = {'west': (0, 1, 0), 'north': (1, 2, 1)}[GATE_SIDE]
for i in range(4):
    if i != GATE_EDGE[0]: wall(WALL[i], WALL[(i + 1) % 4])
sw, se = np.array(WALL[GATE_EDGE[1]]), np.array(WALL[GATE_EDGE[2]])
along = (se - sw) / np.linalg.norm(se - sw)           # the viewer's right
n_out = np.array([along[1], -along[0]])
if np.dot(n_out, CENTER - sw) > 0: n_out = -n_out
# seen from the street, left to right: portal pillar, door, grille, wall (board, mural)
PILLAR, DOOR, GRILLE = 0.6, 3.0, 0.9
g0 = sw + along * GATE_AT
g1 = g0 + along * (PILLAR + DOOR + GRILLE)
wall(sw, g0)
wall(g1, se)
R = G(*along) - G(0, 0)
N = G(*n_out) - G(0, 0)


def at(p, h=0.0, out_=0.0):
    q = p + n_out * out_
    return G(q[0], q[1], h)


# portal: a white pillar, a white lintel over the door with the board on it
box('white', at(g0, 0, -0.35), R * PILLAR, N * 0.7, UP * 3.4)
box('white', at(g0, 2.9, -0.35), R * (PILLAR + DOOR), N * 0.7, UP * 0.5)
d0 = g0 + along * PILLAR
picture('door', at(d0, 0, 0.02), R, DOOR, 2.9)
picture('door', at(d0 + along * DOOR, 0, -0.02), -R, DOOR, 2.9)
picture('grille', at(d0 + along * DOOR, 0, 0.02), R, GRILLE, 2.6)
box('metal', at(d0 + along * DOOR, 0, -0.05), R * GRILLE, N * 0.1, UP * 0.05)
gbox_h = 1.15
box('blue', at(g0 - along * 0.05, 3.4, -0.1), R * (PILLAR + DOOR + 0.1), N * 0.12, UP * (gbox_h + 0.1))
picture('board', at(g0, 3.45, 0.03), R, PILLAR + DOOR, gbox_h)
# the second board and the painted panel on the wall right of the gate
b0 = g1 + along * 0.2
if BOARD2:
    picture('board2', at(b0, 2.0, 0.17), R, 2.1, 1.0)
    box('metal', at(b0, 2.0, 0.15), R * 2.1, N * 0.02, UP * 1.0)
if MURAL:
    m0 = b0 + along * 2.5
    box('blue', at(m0 - along * 0.06, 1.9, 0.15), R * 4.12, N * 0.03, UP * 1.42)
    picture('mural', at(m0, 1.96, 0.19), R, 4.0, 1.3)

# --- The blocks ---------------------------------------------------------------------------
for x0, x1, z0, z1 in BLOCKS:
    gbox('facade', x0, x1, z0, z1, 0, TOP)
    gbox('roof', x0 + 0.3, x1 - 0.3, z0 + 0.3, z1 - 0.3, TOP, TOP + 0.02)
    for a0, a1, b0_, b1 in ((x0, x1, z0, z0 + 0.25), (x0, x1, z1 - 0.25, z1), (x0, x0 + 0.25, z0, z1), (x1 - 0.25, x1, z0, z1)):
        gbox('white', a0, a1, b0_, b1, TOP, PARAPET)
    gbox('white', x0 - 0.12, x1 + 0.12, z0 - 0.12, z1 + 0.12, -0.02, 0.5)
    for k in range(1, FLOORS):
        gbox('white', x0 - 0.1, x1 + 0.1, z0 - 0.1, z1 + 0.1, k * FLOOR - 0.12, k * FLOOR + 0.05)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    gbox('white', cx - 2.0, cx + 2.0, cz - 1.5, cz + 1.5, TOP, TOP + 2.6)
    gbox('metal', cx - 0.5, cx + 0.5, cz + 2.0, cz + 3.0, TOP, TOP + 1.2)

# --- Grounds --------------------------------------------------------------------------------
quad('pavers', [G(x, z, 0.02) for x, z in BLOCK])
STRIP, FOOT = offset_in(WALL, 3.5), offset_in(WALL, 0.2)
for i in range(4):
    j = (i + 1) % 4
    quad('lawn', [G(*FOOT[i], 0.05), G(*FOOT[j], 0.05), G(*STRIP[j], 0.05), G(*STRIP[i], 0.05)])

# --- Trees: big leafy ones over the wall, a few palms ---------------------------------------
PROPS = []
def put(kind, x, z):
    PROPS.append([kind, round(float(x), 2), 0.0, round(float(z), 2), 0.0])


for i, step, kinds in ((3, 4.5, ['ficus_villa_free', 'ficus_villa_free', 'ficus_villa_free', 'palm_la_free']), (0, 5.0, ['ficus_villa_free', 'ficus_villa_free', 'ficus_villa_small_free']),
                       (1, 9.0, ['ficus_villa_free']), (2, 9.0, ['ficus_villa_free', 'palm_la_free'])):
    a, b = np.array(WALL[i]), np.array(WALL[(i + 1) % 4])
    L = np.linalg.norm(b - a); t = (b - a) / L
    nrm = np.array([-t[1], t[0]])
    if np.dot(CENTER - a, nrm) < 0: nrm = -nrm
    for k, s in enumerate(np.arange(3.0, L - 3.0, step)):
        p = a + t * s + nrm * 2.0
        put(kinds[k % len(kinds)], *p)

# --- Export ------------------------------------------------------------------------------------
def planar_uvs(bm, su, sv):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if any(l[uv].uv.length_squared > 0 for l in f.loops): continue
        nn = f.normal
        if abs(nn.z) > 0.7:
            for l in f.loops: l[uv].uv = (l.vert.co.x / su, l.vert.co.y / sv)
        else:
            t = Vector((-nn.y, nn.x, 0)).normalized()
            for l in f.loops: l[uv].uv = (l.vert.co.dot(t) / su, l.vert.co.z / sv)


coll = bpy.context.scene.collection
FLAT = ('pavers', 'lawn')
DECALS = ('door', 'grille', 'board', 'board2', 'mural')
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('hazm_' + key)
    if key in FLAT:
        for f in bm.faces:
            f.normal_update()
            if f.normal.z < 0: f.normal_flip()
    elif key not in DECALS:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX_SIZE: planar_uvs(bm, *TEX_SIZE[key])
    bm.to_mesh(me); bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('hazm_' + key, me))
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')
base = os.path.splitext(out)[0]
json.dump(PROPS, open(base + '.props.json', 'w'))
zone = [[round(x, 2), round(z, 2)] for x, z in BLOCK]
json.dump({'_doc': 'tools/build_ibno_hazm.py: the Collège Ibno Hazm block', 'replace': [zone], 'cut': [zone], 'closedRoads': [zone]},
          open(base + '.json', 'w'), indent=1)
print('written', out, 'faces', sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH'), 'props', len(PROPS))
