"""Builds the corner building at boulevard de la Corniche / rue 19, west of
the Zerktouni crossing (the area marked on the city map, tools/reality/
sources/marina_corner_map.png), after a picture of it seen from the crossing
(tools/reality/sources/marina_corner.jpeg; seen from the east, so the
corniche is on the right and rue 19 on the left):

- on the point (the map's cut corner facing the crossing): a stack of deep
  white balconies with glass railings in front of grey walls, a blue steel
  strip on its left rising to a blue steel frame with louvres on the roof;
  on its right the corner glazed in blue, white fins across it at every
  floor, turning onto the corniche;
- on the corniche: a blue-grey rendered wall with small windows and fins
  along its parapet, then a white block;
- on rue 19, from the point: a tall white pier, grey cladding framing a
  bordeaux panel with a column of windows (glazed bands above and below),
  a recessed bordeaux bay with small balconies and glazed boxes, a blue
  curtain-wall bay, a dark grey pier, then the white block with bordeaux
  bands, its top floor set back behind terraces;
- shops on the ground floor, a planted bed with palms at the point, a small
  billboard on rue 19 and a big one on the corniche, both blank.

It stands on the city map's footprints (tile_-1_-1), whose buildings it
replaces. What the streets do not see is kept simple.

Writes:
  <out>.glb         the model (meters, origin on the ground at game
                    (ORIGIN_X, ORIGIN_Z): the landmark anchor in src/main.js;
                    Blender x = game x, Blender y = -game z)
  <out>.json        the city buildings it replaces ("replace")
  <out>.props.json  its palms (extraProps)

    blender -b --python tools/build_marina_corner.py -- assets/marina_corner.glb
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]

# Footprints on the city map, game (x, z)
P_N, P_S = (-649.2, 69.3), (-647.9, 78.7)          # the point's ends (north on the corniche, south on rue 19)
BLOCK_A = [P_N, (-696.3, 73.9), (-697.4, 91.7), (-692.4, 91.3), (-682.0, 101.4), P_S]
BLOCK_B = [(-692.7, 92.0), (-708.8, 93.6), (-708.5, 108.4), (-716.5, 108.5), (-714.9, 121.9), (-706.8, 121.7), (-682.6, 101.8)]
ORIGIN_X, ORIGIN_Z = P_N

GROUND = 4.5                      # shops
FLOOR = 3.1
FLOORS = 7
TOP = GROUND + FLOORS * FLOOR     # 26.2

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(23)


# --- Textures ----------------------------------------------------------------------
def noise(n, m, cells):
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
    return 0.5 * noise(n, m, 8) + 0.3 * noise(n, m, 32) + 0.2 * RNG.random((n, m))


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


def render_tex(color, n=512, streaks=0.05, blotch=0.04):
    """Render, a little weathered: faint grey streaks running down, blotches."""
    g = grain(n)
    lanes = noise(1, n, 24)[0][None, :] * np.ones((n, 1))
    run = np.clip(lanes - 0.62, 0, 1) * 3 * (0.4 + 0.6 * noise(n, n, 3))
    v = 1.0 + 0.04 * (g - 0.5) - streaks * run - blotch * np.clip(noise(n, n, 10) - 0.55, 0, 1) * 2
    return np.stack([v * color[0], v * color[1], v * color[2]], -1)


def cladding_tex(color, n=512, size=(4.0, 4.0), panel=(1.33, 1.03)):
    """Panel cladding (the grey and the bordeaux of the picture): slabs with
    thin dark joints, each a slightly different shade."""
    yy, xx = np.mgrid[0:n, 0:n] / n
    X, Y = xx * size[0], yy * size[1]
    i, j = (X // panel[0]).astype(int), (Y // panel[1]).astype(int)
    shade = 0.95 + 0.07 * RNG.random((i.max() + 2, j.max() + 2))[i, j]
    rgb = np.array(color) * (shade * (0.97 + 0.05 * grain(n)))[..., None]
    joint = ((X % panel[0]) < 0.015) | ((Y % panel[1]) < 0.015)
    rgb[joint] *= 0.7
    return rgb


def window_tex(w=128, h=160, panes=2):
    """Window: dark blue glass with the sky's light at the top, a white
    aluminium frame, mullions."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array([0.16, 0.24, 0.34]) * (0.75 + 0.5 * yy[..., None]) + 0.03 * RNG.random((h, w, 1))
    rgb += 0.10 * (np.sin(xx * 6 + yy * 5) > 0.7)[..., None]
    frame = (xx < 0.05) | (xx > 0.95) | (yy < 0.05) | (yy > 0.95)
    for k in range(1, panes):
        frame |= np.abs(xx - k / panes) < 0.02
    rgb[frame] = (0.90, 0.90, 0.89)
    return rgb


def curtain_tex(w=512, h=512, cols=4, rows=4, color=(0.22, 0.36, 0.52)):
    """Curtain wall, one tile = 4 panes x 4 panes: blue reflective glass, dark
    mullions, the sky's reflection brighter at the top."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array(color) * (0.65 + 0.55 * yy[..., None]) + 0.04 * RNG.random((h, w, 1))
    rgb += 0.09 * (np.sin(xx * 4 + yy * 7) > 0.6)[..., None]
    cell = (np.floor(xx * cols) + np.floor(yy * rows)) % 3 == 0
    rgb[cell] *= 0.9
    mull = ((xx * cols) % 1 < 0.03) | ((yy * rows) % 1 < 0.03)
    rgb[mull] = (0.24, 0.29, 0.35)
    return rgb


def shop_tex(w=256, h=192):
    """Shop front, 4 m x 3 m: dark glass with a faint inside, a thin frame."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array([0.10, 0.12, 0.14]) * (0.8 + 0.5 * yy[..., None]) + 0.05 * noise(h, w, 6)[..., None]
    rgb += 0.08 * (np.sin(xx * 5 + yy * 3) > 0.75)[..., None]
    frame = (xx < 0.02) | (xx > 0.98) | (yy < 0.03) | (yy > 0.97) | (np.abs(xx - 0.5) < 0.008)
    rgb[frame] = (0.30, 0.31, 0.32)
    return rgb


def billboard_tex(w=256, h=128):
    """Blank billboard, as on the picture: off-white, a light grey shade at
    the top under the lamps."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    v = 0.93 - 0.06 * np.clip(yy - 0.75, 0, 1) * 4 + 0.015 * grain(h, w)
    return np.stack([v, v, v * 0.99], -1)


def flag_tex(w=480, h=320):
    """The flag of Morocco (3:2): red, a green interlaced pentagram outline in
    the middle (its points on a circle of 1/3 of the height)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rgb = np.zeros((h, w, 3)) + np.array([0.76, 0.12, 0.17])
    cx, cy, r = w / 2, h / 2, h / 3
    pts = [(cx + r * math.sin(2 * math.pi * k / 5), cy + r * math.cos(2 * math.pi * k / 5)) for k in range(5)]   # row 0 at the bottom: tip up
    star = np.zeros((h, w), bool)
    for k in range(5):
        (ax, ay), (bx, by) = pts[k], pts[(k + 2) % 5]
        ex, ey = bx - ax, by - ay
        t = np.clip(((xx - ax) * ex + (yy - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        star |= np.hypot(xx - ax - ex * t, yy - ay - ey * t) < h * 0.022
    rgb[star] = (0.0, 0.38, 0.20)
    return rgb


def mat(name, color, rough, metal=0.0, tex=None, decal=False, alpha=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not (decal or alpha is not None)
    nodes = m.node_tree.nodes
    b = nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if alpha is not None:
        b.inputs['Alpha'].default_value = alpha               # exported as alphaMode BLEND
        m.surface_render_method = 'BLENDED'
    if tex is not None:
        t = nodes.new('ShaderNodeTexImage')
        t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


WHITE = (0.93, 0.93, 0.92)
GREY = (0.70, 0.70, 0.70)          # cladding, from the picture
BORDEAUX = (0.43, 0.15, 0.20)
BLUE_STEEL = (0.13, 0.20, 0.40)
BLUE_GREY = (0.50, 0.58, 0.68)     # the corniche wall of the corner
TEX_SIZE = {'white': (6.0, 6.0), 'grey': (4.0, 4.0), 'bordeaux': (4.0, 4.0), 'bluegrey': (5.0, 5.0),
            'roof': (6.0, 6.0), 'slab': (4.0, 4.0), 'curtain': (6.0, 6.2), 'bay': (4.0, 6.2), 'planter': (3.0, 3.0)}
MATS = {
    'white': mat('mc_white', (1, 1, 1), 0.85, tex=image('mc_white', render_tex(WHITE))),
    'slab': mat('mc_slab', (1, 1, 1), 0.8, tex=image('mc_slab', render_tex((0.90, 0.90, 0.89), 256, streaks=0.03))),
    'grey': mat('mc_grey', (1, 1, 1), 0.7, tex=image('mc_grey', cladding_tex(GREY))),
    'bordeaux': mat('mc_bordeaux', (1, 1, 1), 0.6, tex=image('mc_bordeaux', cladding_tex(BORDEAUX, 256))),
    'bluegrey': mat('mc_bluegrey', (1, 1, 1), 0.7, tex=image('mc_bluegrey', render_tex(BLUE_GREY, 256, streaks=0.04))),
    'dark': mat('mc_dark', (0.30, 0.31, 0.33), 0.7),
    'steel': mat('mc_steel', BLUE_STEEL, 0.55, 0.15),
    'window': mat('mc_window', (1, 1, 1), 0.2, 0.3, tex=image('mc_window', window_tex()), decal=True),
    'door': mat('mc_door', (1, 1, 1), 0.2, 0.3, tex=image('mc_door', window_tex(192, 160, 3)), decal=True),
    'curtain': mat('mc_curtain', (1, 1, 1), 0.06, 0.6, tex=image('mc_curtain', curtain_tex())),
    'bay': mat('mc_bay', (1, 1, 1), 0.06, 0.6, tex=image('mc_bay', curtain_tex(256, 512, 3, 4, (0.26, 0.38, 0.52)))),
    'shop': mat('mc_shop', (1, 1, 1), 0.15, 0.4, tex=image('mc_shop', shop_tex()), decal=True),
    'railing': mat('mc_railing', (0.45, 0.58, 0.66), 0.05, 0.2, alpha=0.38),
    'roof': mat('mc_roof', (1, 1, 1), 0.95, tex=image('mc_roof', render_tex((0.62, 0.61, 0.59), 256))),
    'board': mat('mc_board', (1, 1, 1), 0.6, tex=image('mc_board', billboard_tex()), decal=True),
    'flag': mat('mc_flag', (1, 1, 1), 0.6, tex=image('mc_flag', flag_tex()), decal=True),
    'metal': mat('mc_metal', (0.55, 0.56, 0.57), 0.4, 0.7),
    'planter': mat('mc_planter', (1, 1, 1), 0.85, tex=image('mc_planter', render_tex((0.80, 0.79, 0.76), 256))),
    'soil': mat('mc_soil', (0.24, 0.19, 0.14), 0.95),
    'shrub': mat('mc_shrub', (0.17, 0.30, 0.12), 0.9),
}
meshes = {k: bmesh.new() for k in MATS}
UP = Vector((0, 0, 1))
ONE = ((0, 0), (1, 0), (1, 1), (0, 1))


def G(x, z, h=0.0):
    return Vector((x - ORIGIN_X, -(z - ORIGIN_Z), h))


def game(v):
    """Game (x, z) of a model point."""
    return (v.x + ORIGIN_X, -v.y + ORIGIN_Z)


def box(key, origin, a, b, c):
    bm = meshes[key]
    pts = [origin + a * i + b * j + c * k for k in (0, 1) for j in (0, 1) for i in (0, 1)]
    vs = [bm.verts.new(p) for p in pts]
    for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        bm.faces.new([vs[i] for i in f])


def quad(key, a, b, c, d, uv=ONE):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])
    lay = bm.loops.layers.uv.verify()
    for l, q in zip(f.loops, uv): l[lay].uv = q
    return f


def cylinder(key, base, r, h, n=16):
    bm = meshes[key]
    lo = [bm.verts.new(base + Vector((math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0)) * r) for i in range(n)]
    hi = [bm.verts.new(v.co + UP * h) for v in lo]
    bm.faces.new(hi)
    bm.faces.new(lo[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


class Face:
    """A wall seen from outside: s from the viewer's left to right (0..W), h up,
    d out of the wall."""
    def __init__(self, left, right):
        self.a = G(*left)
        self.t = G(*right) - G(*left)
        self.W = self.t.length
        self.t.normalize()
        self.n = Vector((self.t.y, -self.t.x, 0))        # the viewer's left on the left: outward

    def p(self, s, h, d=0.0):
        return self.a + self.t * s + UP * h + self.n * d

    def box(self, key, s0, s1, h0, h1, d0, d1):
        box(key, self.p(s0, h0, d0), self.t * (s1 - s0), self.n * (d1 - d0), UP * (h1 - h0))

    def pic(self, key, s0, s1, h0, h1, d=0.012, uv=ONE):
        quad(key, self.p(s0, h0, d), self.p(s1, h0, d), self.p(s1, h1, d), self.p(s0, h1, d), uv)

    def window(self, s, h, w=1.3, ht=1.5, key='window', d=0.0):
        """Window centred on s, sill at h, a white sill under it."""
        self.box('slab', s - w / 2 - 0.08, s + w / 2 + 0.08, h - 0.10, h, d - 0.02, d + 0.08)
        self.pic(key, s - w / 2, s + w / 2, h, h + ht, d=d + 0.015)


def floor_h(k):
    """Floor level of floor k (1..FLOORS)."""
    return GROUND + (k - 1) * FLOOR


def wall(face, key, s0, s1, h0=0.0, h1=TOP):
    face.box(key, s0, s1, h0, h1, -0.3, 0.0)


def shops(face, s0, s1, d=0.0):
    """Ground floor: shop fronts between grey piers, a grey fascia over them."""
    n = max(1, round((s1 - s0) / 4.2))
    step = (s1 - s0) / n
    face.box('grey', s0, s1, GROUND - 0.9, GROUND, d - 0.3, d + 0.12)                  # fascia
    for i in range(n + 1):
        s = s0 + i * step
        face.box('grey', max(s0, s - 0.3), min(s1, s + 0.3), 0, GROUND - 0.9, d - 0.3, d + 0.05)
    for i in range(n):
        face.pic('shop', s0 + i * step + 0.3, s0 + (i + 1) * step - 0.3, 0.05, GROUND - 0.9, d=d - 0.25)
    face.box('dark', s0, s1, 0, GROUND - 0.9, d - 0.6, d - 0.3)                         # behind the glass


def white_block(face, s0, s1, bands=True, setback=True):
    """The white block: pairs of windows on every floor, bordeaux bands
    between the pairs (as on the picture's left), shops below, its top floor
    set back behind a terrace with planters."""
    wall(face, 'white', s0, s1, GROUND, TOP - (FLOOR if setback else 0))
    shops(face, s0, s1)
    n = max(1, int((s1 - s0) // 3.4))
    step = (s1 - s0) / n
    top_floor = FLOORS - 1 if setback else FLOORS
    for i in range(n):
        c = s0 + (i + 0.5) * step
        for k in range(1, top_floor + 1):
            face.window(c, floor_h(k) + 0.9, w=1.4, ht=1.5)
        if bands and i % 2 == 1:
            face.box('bordeaux', c - step / 2 + 0.25, c - step / 2 + 0.75, GROUND + 0.3, TOP - FLOOR - 0.3, 0, 0.08)
    for k in range(1, top_floor + 1):                                                  # floor lines
        face.box('slab', s0, s1, floor_h(k) - 0.08, floor_h(k), 0, 0.04)
    if setback:
        h = TOP - FLOOR
        face.box('slab', s0, s1, h - 0.25, h, -0.3, 0.25)                               # terrace edge
        face.box('railing', s0, s1, h, h + 1.05, 0.18, 0.2)
        face.box('white', s0, s1, h, TOP, -2.6, -2.3)                                   # set-back floor
        for i in range(n):
            face.window(s0 + (i + 0.5) * step, h + 0.9, w=1.6, ht=1.6, d=-2.3)
        for s in np.linspace(s0 + 2.0, s1 - 2.0, max(2, n // 2)):
            face.box('planter', s - 0.6, s + 0.6, h, h + 0.6, -1.2, -0.2)
            face.box('shrub', s - 0.5, s + 0.5, h + 0.6, h + 1.3, -1.1, -0.3)


# --- The point: balconies, the blue strip, the glazed corner ----------------------------
tip = Face(P_S, P_N)
TW = tip.W                                    # 9.5
BAL0, BAL1, GLASS0 = 0.55, 6.9, 6.9           # balcony stack, then the glazed corner
wall(tip, 'grey', BAL0, BAL1, GROUND, TOP)
shops(tip, 0, GLASS0)
tip.box('steel', 0.0, 0.55, 0, TOP + 3.6, -0.3, 0.25)                                   # the blue strip
for k in range(1, FLOORS + 1):
    h = floor_h(k)
    tip.box('slab', BAL0, BAL1 + 0.2, h - 0.35, h, 0, 1.7)                              # balcony slab
    tip.pic('door', BAL0 + 1.0, BAL0 + 3.6, h + 0.05, h + 2.4, d=0.015)                 # French windows
    tip.pic('window', BAL0 + 4.0, BAL1 - 0.4, h + 0.9, h + 2.4, d=0.015)
    tip.box('railing', BAL0, BAL1 + 0.2, h, h + 1.05, 1.62, 1.66)                       # glass railing
    tip.box('railing', BAL0, BAL0 + 0.04, h, h + 1.05, 0, 1.66)
tip.box('slab', BAL0, BAL1 + 0.2, TOP - 0.35, TOP, 0, 1.7)                              # the roof's overhang

# glazed corner: from the point's end round onto the corniche, in three facets
cor = Face(P_N, (-696.3, 73.9))               # the corniche front (left = the point)
corner_pts = [tip.p(GLASS0, 0), tip.p(TW, 0, -0.6), cor.p(1.6, 0, -0.6), cor.p(4.2, 0)]
for a, b in zip(corner_pts, corner_pts[1:]):
    t = (b - a)
    W = t.length
    n = Vector((t.y, -t.x, 0)).normalized()
    quad('curtain', a + UP * GROUND, b + UP * GROUND, b + UP * TOP, a + UP * TOP,
         ((0, GROUND / 6.2), (W / 6.0, GROUND / 6.2), (W / 6.0, TOP / 6.2), (0, TOP / 6.2)))
    for k in range(1, FLOORS + 1):                                                    # white fins, two a floor
        for h in (floor_h(k) + 0.1, floor_h(k) + 1.15):
            box('slab', a + UP * h - t * 0.02, t * 1.04, n * 0.45, UP * 0.07)
    box('slab', a + UP * (TOP - 0.3), t, n * 0.5, UP * 0.3)                           # cornice
    shops(Face(game(a), game(b)), 0, W)                                                # shop fronts below


# --- The corniche front --------------------------------------------------------------------
CW = cor.W
shops(cor, 4.2, CW)
wall(cor, 'bluegrey', 4.2, 20.0, GROUND, TOP)
for s in (7.0, 11.5, 16.0):                                                           # small windows, three columns
    for k in range(1, FLOORS + 1):
        cor.window(s, floor_h(k) + 1.0, w=1.0, ht=1.4)
    cor.box('dark', s + 1.9, s + 1.95, GROUND + 0.4, TOP - 0.3, 0, 0.02)             # thin recessed lines
for i, s in enumerate(np.linspace(6.0, 19.0, 6)):                                     # fins along the parapet, stepped
    cor.box('steel', s - 0.15, s + 0.15, TOP - 1.4 - 0.25 * (i % 2), TOP + 1.2, 0, 0.9)
cor.box('bluegrey', 4.2, 20.0, TOP, TOP + 1.0, -0.3, 0.0)
white_block(cor, 20.0, CW, bands=False)


# --- Rue 19 -------------------------------------------------------------------------------
r19 = Face((-682.0, 101.4), P_S)
RW = r19.W                                    # 41
E = RW                                        # the point's end
shops(r19, 0, E)
# tall white pier at the point
r19.box('white', E - 1.3, E, GROUND, TOP + 1.0, -0.3, 0.35)
# grey cladding framing the bordeaux panel and its column of windows
G0, G1 = E - 8.3, E - 1.3
wall(r19, 'grey', G0, G1, GROUND, TOP + 0.6)
r19.box('grey', G0 - 0.2, G1, TOP + 0.6, TOP + 0.9, -0.3, 0.3)                       # cornice
for k in (FLOORS - 1, FLOORS):                                                       # glazed bands at the top
    r19.pic('bay', G0 + 1.4, G1 - 1.0, floor_h(k) + 0.6, floor_h(k) + 2.6, d=0.015,
            uv=((0, 0), (1.15, 0), (1.15, 0.33), (0, 0.33)))
r19.box('bordeaux', G0 + 0.9, G1 - 0.5, floor_h(2) - 0.2, floor_h(FLOORS - 1), 0, 0.1)
r19.box('grey', G0 + 1.9, G1 - 1.5, floor_h(2) + 0.3, floor_h(FLOORS - 1) - 0.5, 0.1, 0.32)   # the frame
r19.box('white', G0 + 2.4, G1 - 2.0, floor_h(2) + 0.6, floor_h(FLOORS - 1) - 0.8, 0.32, 0.34)
for k in range(2, FLOORS - 1):
    r19.window((G0 + G1) / 2 + 0.2, floor_h(k) + 0.8, w=1.5, ht=1.6, d=0.34)
r19.box('bordeaux', G0 + 0.9, G1 - 0.5, floor_h(1) + 0.2, floor_h(1) + 0.6, 0, 0.1)
r19.pic('bay', G0 + 1.4, G1 - 1.0, floor_h(1) + 0.7, floor_h(1) + 2.6, d=0.015,
        uv=((0, 0), (1.15, 0), (1.15, 0.31), (0, 0.31)))
# recessed bordeaux bay with small balconies and glazed boxes
R0, R1 = E - 13.6, G0
wall(r19, 'bordeaux', R0, R1, GROUND, TOP - 0.8)
for k in range(1, FLOORS + 1):
    h = floor_h(k)
    for s, boxed in ((R0 + 1.4, k in (3, 4)), (R1 - 1.5, k in (2, 3, 4))):
        if boxed:
            r19.box('bay', s - 0.9, s + 0.9, h + 0.2, h + 2.9, 0, 0.9)               # glazed box
        else:
            r19.pic('door', s - 0.8, s + 0.8, h + 0.1, h + 2.3, d=0.015)
            r19.box('slab', s - 1.0, s + 1.0, h - 0.2, h, 0, 1.0)                     # small balcony
            r19.box('railing', s - 1.0, s + 1.0, h, h + 1.0, 0.96, 1.0)
# blue curtain-wall bay, standing out, a floor higher at the top
B0, B1 = E - 17.4, R0
r19.box('dark', B0, B1, GROUND, TOP + 0.5, -0.3, 0.0)
quad('bay', r19.p(B0, GROUND, 0.45), r19.p(B1, GROUND, 0.45), r19.p(B1, TOP + 0.5, 0.45), r19.p(B0, TOP + 0.5, 0.45),
     ((0, GROUND / 6.2), ((B1 - B0) / 4.0, GROUND / 6.2), ((B1 - B0) / 4.0, (TOP + 0.5) / 6.2), (0, (TOP + 0.5) / 6.2)))
r19.box('dark', B0 - 0.1, B0, GROUND, TOP + 0.5, 0, 0.45)
r19.box('dark', B1, B1 + 0.1, GROUND, TOP + 0.5, 0, 0.45)
r19.box('grey', B0 - 0.3, B1 + 0.3, TOP + 0.5, TOP + 0.8, -0.3, 0.6)
# dark grey pier
r19.box('dark', E - 19.4, B0, GROUND, TOP + 0.2, -0.3, 0.3)
# the white block
white_block(r19, 0, E - 19.4)

rb = Face((-706.8, 121.7), (-682.6, 101.8))     # block B on rue 19
white_block(rb, 0, rb.W)


# --- The roof of the corner: terrace, blue steel frame with louvres --------------------
h = TOP
c0, c1 = tip.p(0.2, h, -0.3), tip.p(TW - 0.4, h, -0.3)
back0, back1 = c0 - tip.n * 7.0, c1 - tip.n * 7.0
for p in (c0, c1, back0, back1):                                                       # posts
    box('steel', p - Vector((0.2, 0.2, 0)), Vector((0.4, 0, 0)), Vector((0, 0.4, 0)), UP * 3.6)
for a, b in ((c0, c1), (back0, back1), (c0, back0), (c1, back1)):                     # beams
    t = b - a
    nrm = Vector((t.y, -t.x, 0)).normalized()
    box('steel', a + UP * 3.2 - nrm * 0.2, t, nrm * 0.4, UP * 0.45)
for i in range(1, 8):                                                                 # louvres, out over the point
    a = c0 + (back0 - c0) * (i / 8) + tip.n * 2.0
    box('steel', a + UP * 3.65, (c1 - c0), tip.n * -0.25, UP * 0.06)
box('steel', c0 + UP * 3.2 + tip.n * 0.2, c1 - c0, tip.n * 1.8, UP * 0.45)           # front beam, out over the edge
tip.box('railing', BAL0, TW, h, h + 1.1, 1.6, 1.65)                                    # terrace railing
cylinder('white', (back0 + back1) / 2 - tip.n * 2.5, 2.2, 2.8, 20)                     # stair head
# roofs
for poly in (BLOCK_A, BLOCK_B):
    bm = meshes['roof']
    f = bm.faces.new([bm.verts.new(G(x, z, TOP - 0.02)) for x, z in poly])
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()


# --- Plain sides (against the neighbours or seen from afar) ---------------------------------
def plain(left, right, h1=TOP):
    f = Face(left, right)
    wall(f, 'white', 0, f.W, 0, h1)


plain((-696.3, 73.9), (-697.4, 91.7))
plain((-697.4, 91.7), (-692.4, 91.3))
plain((-716.5, 108.5), (-714.9, 121.9))
plain((-714.9, 121.9), (-706.8, 121.7))
plain((-708.5, 108.4), (-716.5, 108.5))
plain((-708.8, 93.6), (-708.5, 108.4))
plain((-692.7, 92.0), (-708.8, 93.6))


# --- Planted bed at the point, billboards ------------------------------------------------
bed = [tip.p(-0.2, 0, 0.3), tip.p(TW + 0.2, 0, 0.3), tip.p(TW + 0.2, 0, 3.0), tip.p(-0.2, 0, 3.0)]
for a, b in zip(bed, bed[1:] + bed[:1]):
    t = b - a
    n = Vector((-t.y, t.x, 0)).normalized()
    box('planter', a, t, n * 0.15, UP * 0.45)
quad('soil', *(p + UP * 0.4 for p in bed))
for s, d, r in ((1.0, 1.4, 0.7), (2.6, 2.2, 0.55), (4.4, 1.2, 0.8), (6.3, 2.3, 0.6), (8.4, 1.5, 0.75)):
    p = tip.p(s, 0.4, d)
    box('shrub', p - Vector((r, r, 0)), Vector((2 * r, 0, 0)), Vector((0, 2 * r, 0)), UP * r * 1.1)
# small billboard on rue 19, near the point: one grey post, the panel on it
s = E - 10.5
r19.box('grey', s - 0.4, s + 0.4, 0, 2.2, 2.6, 3.1)
r19.box('metal', s - 2.0, s + 2.0, 2.2, 5.0, 2.62, 3.08)
r19.pic('board', s - 1.9, s + 1.9, 2.3, 4.9, d=3.1)
# big billboard on the corniche: a pole, a panel across the sidewalk (seen
# along the street, overhanging the road a little), the flag of Morocco on
# both sides, its lamp rail on top
s, d = 9.0, 3.0
cylinder('grey', cor.p(s, 0, d), 0.45, 6.0, 16)
east = Face(game(cor.p(s, 0, d - 2.5)), game(cor.p(s, 0, d + 2.5)))      # facing the point
west = Face(game(cor.p(s, 0, d + 2.5)), game(cor.p(s, 0, d - 2.5)))
east.box('metal', -0.15, 5.15, 6.0, 9.65, -0.25, 0.25)
for face in (east, west):
    face.pic('flag', 0, 5.0, 6.16, 9.49, d=0.26)
    face.box('metal', -0.15, 5.15, 9.65, 9.75, 0.2, 1.2)
    for q in np.linspace(0.6, 4.4, 3):
        face.box('metal', q - 0.12, q + 0.12, 9.45, 9.65, 0.25, 1.2)


# --- Mesh objects and export -------------------------------------------------------------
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
DECALS = ('window', 'door', 'shop', 'board', 'curtain', 'bay')
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('mc_' + key)
    if key not in DECALS:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX_SIZE: planar_uvs(bm, *TEX_SIZE[key])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('mc_' + key, me))
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')

base = os.path.splitext(out)[0]


def grown(corners, d):
    c = np.mean(corners, axis=0)
    return [[round(float(v), 2) for v in np.array(p) + (np.array(p) - c) / np.linalg.norm(np.array(p) - c) * d] for p in corners]


json.dump({'_doc': 'tools/build_marina_corner.py: the city buildings it replaces',
           'replace': [grown(BLOCK_A, 0.8), grown(BLOCK_B, 0.8)]}, open(base + '.json', 'w'), indent=1)
# palms in the bed and on the corniche, as on the picture (game x, y, z, yaw)
palms = [('palm_free', tip.p(1.8, 0, 1.8)), ('palm_free', tip.p(5.2, 0, 2.0)), ('palm_small_free', tip.p(7.8, 0, 1.6)),
         ('palm_free', r19.p(E - 15.5, 0, 2.0)), ('palm_small_free', r19.p(E - 21.0, 0, 2.0)), ('palm_free', cor.p(14.0, 0, 2.2))]
json.dump([[k, round(p.x + ORIGIN_X, 2), 0.0, round(-p.y + ORIGIN_Z, 2), 0.0] for k, p in palms], open(base + '.props.json', 'w'))
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces, 'origin', ORIGIN_X, ORIGIN_Z)
