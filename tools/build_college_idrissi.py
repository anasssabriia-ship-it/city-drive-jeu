"""Builds the Collège Idrissi (boulevard Moulay Youssef / rue de Tiznit, north
of the Moulay Youssef hospital) for the game, after a picture of it seen from
the boulevard (tools/reality/sources/college_idrissi.jpeg): a tall wall
painted in wide blue and white stripes all around the block; at the corner on
rue de Tiznit the gate: blue double doors under a grille between dark blue
pillars, painted panels on both sides (a compass rose and a sunset on the
left, a palm by the sea on the right) and the white board with the school's
name above; a blank white board on a post on the sidewalk beside it; behind
the wall, white three-floor blocks with long rows of barred windows on blue
sills, three of their gables toward the boulevard painted (a woman in a blue
veil, a woman's face on pink, a lion and an eagle under a starry sky), a
canopy in the yard; palms and leafy trees.

The painted panels, doors, board and murals are cut out of the picture. What
the boulevard does not see is kept simple (same wall, same facades).

It fills the whole block between boulevard Moulay Youssef, rue de Tiznit,
rue du Zaïre and rue de Laaroussiyine (OpenStreetMap: "Collège Idrissi",
tools/osm/melliber.osm), measured on the city tiles inside their sidewalks;
the blocks stand on the city map's footprints.

Writes:
  <out>.glb          the model (meters, origin on the ground at the block's
                     south-west corner, game (ORIGIN_X, ORIGIN_Z): the
                     landmark anchor in src/main.js; Blender x = game x,
                     Blender y = -game z)
  <out>.props.json   its palms and trees, placed by the game (extraProps)
  <out>.json         the block: city buildings removed ("replace"), city
                     ground cut out ("cut", the model has its own),
                     the yard closed to the traffic ("closedRoads")

    blender -b --python tools/build_college_idrissi.py -- assets/college_idrissi.glb
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]
PICTURE = os.path.abspath('tools/reality/sources/college_idrissi.jpeg')

# The block, game (x, z), inside its sidewalks (city tiles): south-west,
# north-west (boulevard Moulay Youssef between them), north-east (rue de
# Tiznit), south-east (rue du Zaïre); rue de Laaroussiyine closes it
BLOCK = [(19.0, 117.8), (6.3, 50.8), (90.8, 5.8), (113.0, 72.6)]
ORIGIN_X, ORIGIN_Z = BLOCK[0]
CHAMFER = [5.0, 6.2, 4.5, 4.5]  # corners cut (m along each side), the gate on the north-west one
WALL_H = 3.2                    # tall: it hides the ground floor, as on the picture
WALL_T = 0.3
INSET = 0.35                    # wall's middle inside the block's edge
FLOOR = 3.3
FLOORS = 3
TOP = FLOOR * FLOORS            # 9.9
PARAPET = TOP + 0.6
# Blocks on the map's footprints, game (x0, x1, z0, z1)
BLOCKS = [(21.5, 38.0, 52.0, 61.0), (38.0, 54.0, 44.0, 52.0), (54.0, 77.0, 35.0, 44.0), (77.0, 89.0, 23.0, 47.0),
          (24.0, 31.5, 68.5, 85.0), (60.0, 77.0, 75.0, 84.0), (27.0, 44.0, 91.5, 100.0)]
CANOPY = (57.0, 65.0, 53.0, 70.0, 3.4)   # covered yard (x0, x1, z0, z1, height)

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(31)


# --- Textures ----------------------------------------------------------------------
def noise(n, cells, m=None):
    m = m or n
    g = RNG.random((cells, cells))
    def axis(k):
        x = np.arange(k) * cells / k
        i = x.astype(int)
        f = x - i
        return i, (i + 1) % cells, f * f * (3 - 2 * f)
    iy, jy, fy = axis(n)
    ix, jx, fx = axis(m)
    a = g[iy][:, ix] * (1 - fx)[None, :] + g[iy][:, jx] * fx[None, :]
    b = g[jy][:, ix] * (1 - fx)[None, :] + g[jy][:, jx] * fx[None, :]
    return a * (1 - fy)[:, None] + b * fy[:, None]


def grain(n, m=None):
    m = m or n
    return 0.5 * noise(n, 8, m) + 0.3 * noise(n, 32, m) + 0.2 * RNG.random((n, m))


def image(name, rgb, alpha=None):
    """numpy (h, w, 3) sRGB 0..1, row 0 at the bottom -> packed Blender image."""
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    if alpha is not None: px[:, :, 3] = alpha
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


_pic = bpy.data.images.load(PICTURE)
PIC_W, PIC_H = _pic.size
PIC = np.array(_pic.pixels[:], np.float32).reshape(PIC_H, PIC_W, 4)[:, :, :3]   # row 0 at the bottom


def crop(box):
    """Part of the picture, box in its pixels (left, top, right, bottom from
    the top-left corner), as an (h, w, 3) array, row 0 at the bottom."""
    x0, y0, x1, y1 = box
    return PIC[PIC_H - y1:PIC_H - y0, x0:x1].copy()


def render_tex(color, n=512, stains=0.05):
    g = grain(n)
    v = 1.0 + 0.05 * (g - 0.5) - stains * np.clip(noise(n, 12) - 0.6, 0, 1) * 2
    return np.stack([v * color[0], v * color[1], v * color[2]], -1)


BLUE = np.array([0.07, 0.54, 0.765])     # the wall's blue, from the picture
WHITE = np.array([0.935, 0.915, 0.89])
NAVY = (0.12, 0.16, 0.42)                # gate pillars
STRIPE_B, STRIPE_W = 2.6, 2.0            # m


def stripes_tex(w=920, h=320):
    """The wall, STRIPE_B + STRIPE_W m x WALL_H m: a blue and a white stripe,
    worn paint, grime rising from the sidewalk, a few drips."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    blue = xx * (STRIPE_B + STRIPE_W) < STRIPE_B
    rgb = np.where(blue[..., None], BLUE, WHITE)
    g = grain(h, w)
    rgb = rgb * (0.96 + 0.08 * g)[..., None]
    grime = np.clip(0.35 - yy, 0, 1) / 0.35 * (0.5 + 0.5 * noise(h, 6, w))
    rgb = rgb * (1 - 0.28 * grime)[..., None]
    chip = (noise(h, 40, w) > 0.82) & ~blue       # blue paint showing on the white edge, chipped spots
    rgb[chip] = rgb[chip] * 0.9
    drip = (RNG.random(w) < 0.02)[None, :] & (yy > 0.4) & (noise(h, 3, w) > 0.55)
    rgb[drip] *= 0.88
    return rgb


def facade_tex(w=300, h=330):
    """A bay of the blocks, 3.0 m x one floor (3.3 m): white render; a long
    window from 0.9 m to 2.3 m: dark glass behind white bars, its lower part
    blue panels, a blue sill; a white post between the bays."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    X, Y = xx * 3.0, yy * 3.3
    rgb = WHITE * (0.97 + 0.05 * grain(h, w))[..., None]
    win = (X > 0.18) & (X < 2.82) & (Y > 0.9) & (Y < 2.3)
    glass = np.array([0.16, 0.20, 0.25]) * (0.8 + 0.5 * (Y - 0.9))[..., None] + 0.05 * (np.sin(X * 3 + Y * 5) > 0.7)[..., None]
    rgb = np.where(win[..., None], glass, rgb)
    panel = win & (Y < 1.3)
    rgb[panel] = BLUE * 0.92
    bars = win & ~panel & ((X * 100) % 11 < 2.2)
    rgb[bars] = (0.86, 0.87, 0.88)
    frame = win & ((np.abs(X - 1.5) < 0.04) | (np.abs(Y - 1.3) < 0.03) | (Y > 2.25) | (X < 0.22) | (X > 2.78))
    rgb[frame] = (0.80, 0.82, 0.84)
    sill = (X > 0.1) & (X < 2.9) & (Y > 0.82) & (Y < 0.92)
    rgb[sill] = BLUE * 0.8
    under = (X > 0.18) & (X < 2.82) & (Y > 0.6) & (Y < 0.82)     # rust and dirt washed down under the sill
    rgb[under] *= (0.93 + 0.05 * noise(h, 20, w)[under])[..., None]
    return rgb


def pavers_tex(n=512, size=4.0):
    """Light concrete tiles, 40 cm, worn."""
    yy, xx = np.mgrid[0:n, 0:n] / n * size
    joint = ((xx % 0.4) < 0.012) | ((yy % 0.4) < 0.012)
    tone = 0.93 + 0.07 * RNG.random((int(size / 0.4) + 1, int(size / 0.4) + 1))[(yy // 0.4).astype(int), (xx // 0.4).astype(int)]
    base = np.array([0.74, 0.70, 0.66]) * (tone * (0.95 + 0.06 * grain(n)))[..., None]
    base[joint] *= 0.78
    return base


def mat(name, color, rough, metal=0.0, tex=None, alpha=False, decal=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not (decal or alpha)
    nodes = m.node_tree.nodes
    b = nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex is not None:
        t = nodes.new('ShaderNodeTexImage')
        t.image = tex
        t.extension = 'EXTEND' if decal else 'REPEAT'
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            m.blend_method = 'CLIP'
    return m


grass_img = bpy.data.images.load(os.path.abspath('assets/textures/road/grass.jpg'))
grass_img.pack()
# Cut out of the picture (its pixels, 2752 x 1536)
PIC_PARTS = {
    'board': (344, 794, 828, 980),        # the name board over the gate
    'panel_l': (127, 956, 429, 1365),     # compass rose, sunset
    'doors': (498, 982, 765, 1365),       # blue doors under their grille
    'panel_r': (790, 967, 916, 1380),     # palm by the sea
    'woman': (512, 560, 722, 780),        # gables
    'pink': (725, 555, 980, 647),
    'lion': (2237, 559, 2438, 770),
}
TEX_SIZE = {'wall': (STRIPE_B + STRIPE_W, WALL_H), 'facade': (3.0, FLOOR), 'white': (4.0, 4.0), 'roof': (6.0, 6.0),
            'pavers': (4.0, 4.0), 'lawn': (4.0, 4.0)}
MATS = {
    'wall': mat('idrissi_wall', (1, 1, 1), 0.85, tex=image('idrissi_wall', stripes_tex())),
    'facade': mat('idrissi_facade', (1, 1, 1), 0.8, tex=image('idrissi_facade', facade_tex())),
    'white': mat('idrissi_white', (1, 1, 1), 0.85, tex=image('idrissi_white', render_tex(WHITE, stains=0.08))),
    'roof': mat('idrissi_roof', (1, 1, 1), 0.95, tex=image('idrissi_roof', render_tex((0.60, 0.59, 0.57), stains=0.1))),
    'navy': mat('idrissi_navy', NAVY, 0.6),
    'blue': mat('idrissi_blue', tuple(BLUE), 0.6),
    'metal': mat('idrissi_metal', (0.55, 0.57, 0.62), 0.4, 0.7),
    'pavers': mat('idrissi_pavers', (1, 1, 1), 0.9, tex=image('idrissi_pavers', pavers_tex()), decal=True),
    'lawn': mat('idrissi_lawn', (1, 1, 1), 0.95, tex=grass_img, decal=True),
    'blank': mat('idrissi_blank', (0.90, 0.91, 0.92), 0.5, decal=True),
}
for k, box_px in PIC_PARTS.items():
    MATS[k] = mat('idrissi_' + k, (1, 1, 1), 0.8, tex=image('idrissi_' + k, crop(box_px)), decal=True)
meshes = {k: bmesh.new() for k in MATS}
UP = Vector((0, 0, 1))
ONE = ((0, 0), (1, 0), (1, 1), (0, 1))


def G(x, z, h=0.0):
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), h))


def box(key, origin, a, b, c):
    bm = meshes[key]
    pts = [origin + a * i + b * j + c * k for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    vs = [bm.verts.new(p) for p in pts]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


def gbox(key, x0, x1, z0, z1, h0, h1):
    """Box on game axes."""
    box(key, G(x0, z1, h0), Vector((x1 - x0, 0, 0)), Vector((0, z1 - z0, 0)), UP * (h1 - h0))


def quad(key, a, b, c, d, uv=None):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])
    if uv:
        lay = bm.loops.layers.uv.verify()
        for l, q in zip(f.loops, uv): l[lay].uv = q
    return f


def poly(key, pts):
    bm = meshes[key]
    return bm.faces.new([bm.verts.new(p) for p in pts])


def picture(key, p, right, w, h):
    """Picture on a wall facing the viewer: p bottom-left, right along the
    wall (as the viewer sees it), w x h m."""
    quad(key, p, p + right * w, p + right * w + UP * h, p + UP * h, ONE)


# --- The block's outline: chamfered corners, the wall's line ---------------------------
def chamfered(pts, cuts):
    out_pts = []
    n = len(pts)
    for i, p in enumerate(pts):
        p = np.array(p)
        a, b = np.array(pts[i - 1]), np.array(pts[(i + 1) % n])
        out_pts.append(tuple(p + (a - p) / np.linalg.norm(a - p) * cuts[i]))
        out_pts.append(tuple(p + (b - p) / np.linalg.norm(b - p) * cuts[i]))
    return out_pts


def offset_in(pts, d):
    """The polygon moved d m inward (each side parallel)."""
    c = np.mean(pts, axis=0)
    n = len(pts)
    lines = []
    for i in range(n):
        a, b = np.array(pts[i]), np.array(pts[(i + 1) % n])
        t = (b - a) / np.linalg.norm(b - a)
        nrm = np.array([-t[1], t[0]])
        if np.dot(c - a, nrm) < 0: nrm = -nrm
        lines.append((a + nrm * d, t))
    res = []
    for i in range(n):
        (p, t), (q, s) = lines[i - 1], lines[i]
        k = np.linalg.solve(np.array([t, -s]).T, q - p)[0]
        res.append(tuple(p + t * k))
    return res


OUTLINE = chamfered(BLOCK, CHAMFER)        # 8 points: SW (2), NW (2), NE (2), SE (2)
# its sides: 0 SW corner, 1 boulevard, 2 NW corner, 3 rue de Tiznit, 4 NE corner,
# 5 rue du Zaïre, 6 SE corner, 7 rue de Laaroussiyine
WALL = offset_in(OUTLINE, INSET)
CENTER = np.mean(BLOCK, axis=0)


def outward(a, b):
    """Unit normal of the wall a->b (game xz) toward the street."""
    t = (np.array(b) - np.array(a)) / np.linalg.norm(np.array(b) - np.array(a))
    n = np.array([-t[1], t[0]])
    if np.dot(CENTER - np.array(a), n) > 0: n = -n
    return n


def wall(a, b):
    """The striped wall from a to b (game xz), WALL_H tall, WALL_T thick."""
    a, b = np.array(a), np.array(b)
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([-t[1], t[0]])
    p = G(*(a - n * WALL_T / 2))
    box('wall', p, G(*b) - G(*a), G(*(a + n * WALL_T)) - G(*a), UP * WALL_H)


GATE_EDGE = 2   # the north-west corner, on rue de Tiznit and the boulevard
for i in range(len(WALL)):
    if i != GATE_EDGE:
        wall(WALL[i], WALL[(i + 1) % len(WALL)])

# --- Gate on the corner ---------------------------------------------------------------
# Seen from the street, left to right: painted panel, pillar, doors, pillar,
# painted panel; the board above; m along the corner from its left end
a, b = np.array(WALL[GATE_EDGE]), np.array(WALL[(GATE_EDGE + 1) % len(WALL)])
n = outward(a, b)
right_g = np.array([n[1], -n[0]])                 # the viewer faces -n: his right
left_end = a if np.dot(b - a, right_g) > 0 else b
span = np.linalg.norm(b - a)
PARTS = [('panel_l', 3.0, 3.7), ('navy', 0.5, 3.9), ('doors', 2.6, 3.5), ('navy', 0.35, 3.9), ('panel_r', 1.3, 3.7)]
total = sum(w for _, w, _ in PARTS)
edge = (span - total) / 2
Rb = G(*right_g) - G(0, 0)                         # Blender vectors
Nb = G(*n) - G(0, 0)
D = 0.5                                            # the gate's depth


def at(s, h=0.0, out=0.0):
    p = left_end + right_g * s + n * out
    return G(p[0], p[1], h)


wall(left_end, left_end + right_g * edge)          # bits of wall at both ends
wall(left_end + right_g * (edge + total), left_end + right_g * span)
s = edge
for key, w, h in PARTS:
    if key == 'navy':
        box('navy', at(s, 0, -D / 2), Rb * w, Nb * (D + 0.1), UP * h)
    elif key == 'doors':
        box('navy', at(s, h, -D / 2), Rb * w, Nb * D, UP * 0.4)                # lintel
        picture('doors', at(s, 0, 0.02), Rb, w, h)
        picture('doors', at(s + w, 0, -0.02), -Rb, w, h)                       # its back, from the yard
    else:
        box('white', at(s, 0, -D / 2), Rb * w, Nb * D, UP * h)
        picture(key, at(s, 0, D / 2 + 0.01), Rb, w, h)
    s += w
# The board on top: white, a blue rim, the name cut out of the picture
BW, BH, B0 = 5.8, 2.1, 3.75
bs = edge + 3.0 + 0.5 + 1.3 - BW / 2              # centered on the doors
box('blue', at(bs - 0.08, B0 - 0.08, -0.05), Rb * (BW + 0.16), Nb * 0.2, UP * (BH + 0.16))
picture('board', at(bs, B0, 0.16), Rb, BW, BH)
box('white', at(bs, B0, -0.15), Rb * BW, Nb * 0.1, UP * BH)                   # its back
for k in (0.6, BW - 0.6):
    box('metal', at(bs + k - 0.06, WALL_H, -0.12), Rb * 0.12, Nb * 0.12, UP * (B0 - WALL_H + 0.2))

# Blank board on a post on the boulevard's sidewalk beside the gate, facing
# the same way as the gate
along_blvd = (np.array(WALL[1]) - np.array(WALL[2])) / np.linalg.norm(np.array(WALL[1]) - np.array(WALL[2]))
post = np.array(WALL[2]) + along_blvd * 2.5 + outward(WALL[1], WALL[2]) * 1.6
P = G(*post)
box('metal', P + Vector((-0.06, -0.06, 0)), Vector((0.12, 0, 0)), Vector((0, 0.12, 0)), UP * 2.8)
box('metal', P - Rb * 1.08 - Nb * 0.1 + UP * 2.6, Rb * 2.16, Nb * 0.2, UP * 2.9)
picture('blank', P - Rb * 1.0 + Nb * 0.11 + UP * 2.68, Rb, 2.0, 2.74)
picture('blank', P + Rb * 1.0 - Nb * 0.11 + UP * 2.68, -Rb, 2.0, 2.74)

# --- The blocks -----------------------------------------------------------------------
for x0, x1, z0, z1 in BLOCKS:
    gbox('facade', x0, x1, z0, z1, 0, TOP)
    gbox('roof', x0 + 0.3, x1 - 0.3, z0 + 0.3, z1 - 0.3, TOP, TOP + 0.02)
    for a0, a1, b0, b1 in ((x0, x1, z0, z0 + 0.25), (x0, x1, z1 - 0.25, z1), (x0, x0 + 0.25, z0, z1), (x1 - 0.25, x1, z0, z1)):
        gbox('white', a0, a1, b0, b1, TOP, PARAPET)
    gbox('white', x0 - 0.12, x1 + 0.12, z0 - 0.12, z1 + 0.12, -0.02, 0.5)        # plinth
    for k in range(1, FLOORS):                                                     # floor slabs standing out
        gbox('white', x0 - 0.1, x1 + 0.1, z0 - 0.1, z1 + 0.1, k * FLOOR - 0.12, k * FLOOR + 0.05)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2                                          # stair house, water tank
    gbox('white', cx - 2.0, cx + 2.0, cz - 1.5, cz + 1.5, TOP, TOP + 2.6)
    gbox('metal', cx + 2.4, cx + 3.4, cz - 0.5, cz + 0.5, TOP, TOP + 1.2)


def gable_west(key, x0, z0, z1, w, h, top=TOP - 0.3):
    """Mural on the west gable (toward the boulevard) of a block, w x h m,
    centered, its top `top` m above the ground."""
    zc = (z0 + z1) / 2
    p = G(x0 - 0.02, zc - w / 2, top - h)
    picture(key, p, Vector((0, -1, 0)), w, h)    # facing -x: the viewer's right is game +z


gable_west('woman', 21.5, 52.0, 61.0, 8.4, 8.8)
gable_west('pink', 38.0, 44.0, 52.0, 7.6, 2.8)
gable_west('lion', 27.0, 91.5, 100.0, 8.0, 8.4)

# Canopy in the yard: a white slab on blue posts
x0, x1, z0, z1, ch = CANOPY
gbox('white', x0, x1, z0, z1, ch, ch + 0.35)
for xx in (x0 + 0.4, x1 - 0.6):
    for zz in np.arange(z0 + 0.4, z1, 4.0):
        gbox('blue', xx, xx + 0.2, zz, zz + 0.2, 0, ch)

# --- Grounds ---------------------------------------------------------------------------
poly('pavers', [G(x, z, 0.02) for x, z in OUTLINE])
# planted strips along the inside of the wall (the bushes over the wall on the picture)
STRIP, FOOT = offset_in(WALL, 3.5), offset_in(WALL, 0.2)
for i in range(len(WALL)):
    j = (i + 1) % len(WALL)
    a0, a1, b1, b0 = FOOT[i], FOOT[j], STRIP[j], STRIP[i]
    poly('lawn', [G(*a0, 0.05), G(*a1, 0.05), G(*b1, 0.05), G(*b0, 0.05)])


# --- Trees, written for the game -------------------------------------------------------
PROPS = []
def put(kind, x, z):
    PROPS.append([kind, round(float(x), 2), 0.0, round(float(z), 2), 0.0])


def along(i, step, inset, kinds, skip_ends=4.0):
    """Trees along the inside of wall i, every `step` m, `inset` m in."""
    a, b = np.array(WALL[i]), np.array(WALL[(i + 1) % len(WALL)])
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    nrm = -outward(a, b)
    for k, s in enumerate(np.arange(skip_ends, L - skip_ends + 0.1, step)):
        p = a + t * s + nrm * inset
        put(kinds[k % len(kinds)], *p)


along(1, 6.5, 1.8, ['ficus_free', 'palm_small_free', 'ficus_free', 'palm_free'])     # the boulevard
along(2, 3.0, 2.2, ['palm_free'], skip_ends=1.5)                                     # the two tall palms by the gate
along(3, 9.0, 2.0, ['ficus_free', 'palm_small_free'])                                # rue de Tiznit
along(5, 9.0, 2.0, ['ficus_free'])                                                   # rue du Zaïre
along(7, 9.0, 2.0, ['ficus_free', 'palm_small_free'])                                # rue de Laaroussiyine
for x, z in ((40, 70), (50, 88), (46, 62), (70, 60), (82, 60), (20, 104), (36, 104), (94, 52)):
    put('palm_free', x, z)                                                           # palms in the yard
for x, z in ((48, 78), (40, 84), (52, 96), (84, 70)):
    put('ficus_free', x, z)


# --- Mesh objects and export ------------------------------------------------------------
def planar_uvs(bm, su, sv):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if any(l[uv].uv.length_squared > 0 for l in f.loops): continue
        n = f.normal
        if abs(n.z) > 0.7:
            for l in f.loops: l[uv].uv = (l.vert.co.x / su, l.vert.co.y / sv)
        else:
            t = Vector((-n.y, n.x, 0)).normalized()
            for l in f.loops: l[uv].uv = (l.vert.co.dot(t) / su, l.vert.co.z / sv)


coll = bpy.context.scene.collection
FLAT = ('pavers', 'lawn')
DECALS = ('blank',) + tuple(PIC_PARTS)
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('idrissi_' + key)
    if key in FLAT:
        for f in bm.faces:
            f.normal_update()
            if f.normal.z < 0: f.normal_flip()
    elif key not in DECALS:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX_SIZE: planar_uvs(bm, *TEX_SIZE[key])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('idrissi_' + key, me))
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')

base = os.path.splitext(out)[0]
json.dump(PROPS, open(base + '.props.json', 'w'))
zone = [[round(x, 2), round(z, 2)] for x, z in OUTLINE]
json.dump({'_doc': 'tools/build_college_idrissi.py: the Collège Idrissi block',
           'replace': [zone], 'cut': [zone], 'closedRoads': [zone]}, open(base + '.json', 'w'), indent=1)
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces, 'props', len(PROPS), 'origin', ORIGIN_X, ORIGIN_Z)
