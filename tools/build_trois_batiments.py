"""Builds three buildings on boulevard Sidi Mohamed Ben Abdellah between
boulevard Zerktouni and rue 9 (the area marked on the city map), after a
picture of them seen from the boulevard (tools/reality/sources/
trois_batiments.jpeg; seen from the north, so east is on the left):

- two white office towers (ground floor on pilotis + 9 floors): on the
  boulevard, two tall glazed bays one over the other in thick red frames
  standing out, a red attic with small windows and notches under the
  cornice, columns of windows on both sides (some in red surrounds, arched
  ones at the top), striped stone pillars over a paved forecourt; on the
  middle one's east side a big beige trapezoid panel with bands and a red
  disc; the other one's east side blank;
- (the small old house beside them, against rue 9, is a Hi3D scan placed
  in Godot; its plot is still replaced below).

They stand on the city map's footprints (tile_-1_-1), whose buildings they
replace. What the boulevard does not see is kept simple.

Writes:
  <out>.glb    the model (meters, origin on the ground at game (ORIGIN_X,
               ORIGIN_Z): the landmark anchor in src/main.js; Blender x =
               game x, Blender y = -game z)
  <out>.json   the city buildings it replaces ("replace")

    blender -b --python tools/build_trois_batiments.py -- assets/trois_batiments.glb
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector

out = sys.argv[sys.argv.index('--') + 1]
PICTURE = os.path.abspath('tools/reality/sources/trois_batiments.jpeg')

# Footprints on the city map, game (x, z): north-west, north-east (the
# boulevard between them), south-east, south-west
TOWER_MID = [(-518.7, 55.6), (-503.3, 50.9), (-500.0, 63.0), (-515.7, 66.4)]
TOWER_WEST = [(-546.1, 64.4), (-529.8, 57.5), (-527.0, 72.4), (-545.0, 74.6)]
HOUSE_PLOT = [(-497.9, 57.0), (-491.3, 53.7), (-488.8, 64.2), (-494.3, 65.9)]
ORIGIN_X, ORIGIN_Z = TOWER_MID[0]

GROUND = 4.5                      # the towers' pilotis
FLOOR = 3.0
FLOORS = 9
TOP = GROUND + FLOORS * FLOOR     # 31.5

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(17)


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


_pic = bpy.data.images.load(PICTURE)
PIC_W, PIC_H = _pic.size
PIC = np.array(_pic.pixels[:], np.float32).reshape(PIC_H, PIC_W, 4)[:, :, :3]   # row 0 at the bottom


def crop(box):
    """Part of the picture, its pixels (left, top, right, bottom from the top-left)."""
    x0, y0, x1, y1 = box
    return PIC[PIC_H - y1:PIC_H - y0, x0:x1].copy()


def render_tex(color, n=512, streaks=0.10, blotch=0.06):
    """Render with grey rain streaks running down and blotches, as on the picture."""
    g = grain(n)
    yy, xx = np.mgrid[0:n, 0:n] / n
    lanes = noise(1, n, 24)[0][None, :] * np.ones((n, 1))
    run = np.clip(lanes - 0.62, 0, 1) * 3 * (0.4 + 0.6 * noise(n, n, 3))
    v = 1.0 + 0.04 * (g - 0.5) - streaks * run - blotch * np.clip(noise(n, n, 10) - 0.55, 0, 1) * 2
    return np.stack([v * color[0], v * color[1], v * color[2]], -1)


def window_tex(shutter=0.0, w=128, h=160):
    """Window 1.2 m x 1.5 m: dark blue glass, a white aluminium frame, a
    middle mullion; shutter: the part covered by a beige roller shutter."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array([0.16, 0.22, 0.32]) * (0.75 + 0.5 * yy[..., None]) + 0.03 * RNG.random((h, w, 1))
    rgb += 0.10 * (np.sin(xx * 6 + yy * 5) > 0.7)[..., None]
    if shutter:
        sh = yy > 1 - shutter
        rgb[sh] = np.array([0.82, 0.80, 0.75]) * (0.9 + 0.1 * ((yy[sh] * 60) % 1 < 0.5))[..., None]
    frame = (xx < 0.06) | (xx > 0.94) | (yy < 0.05) | (yy > 0.95) | (np.abs(xx - 0.5) < 0.025)
    rgb[frame] = (0.90, 0.90, 0.89)
    return rgb


def arched_tex(w=96, h=160):
    """Small arched window, 0.8 m x 1.4 m (alpha: the arch)."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array([0.16, 0.22, 0.32]) * (0.75 + 0.5 * yy[..., None])
    r = 0.5
    cy = 1 - r * w / h
    arch = (yy > cy) & ((xx - 0.5) ** 2 + ((yy - cy) * h / w) ** 2 > r * r)
    frame = (xx < 0.08) | (xx > 0.92) | (yy < 0.05) | (np.abs(xx - 0.5) < 0.03)
    rgb[frame] = (0.9, 0.9, 0.89)
    alpha = (~arch).astype(np.float32)
    return rgb, alpha


def curtain_tex(w=512, h=512):
    """Glazed bay, 6 m x 9 m: blue reflective panes 1 m x 1.5 m, dark mullions,
    the sky's reflection brighter at the top."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array([0.20, 0.36, 0.55]) * (0.65 + 0.55 * yy[..., None]) + 0.05 * RNG.random((h, w, 1))
    rgb += 0.10 * (np.sin(xx * 4 + yy * 7) > 0.6)[..., None]
    cell = (np.floor(xx * 6) + np.floor(yy * 6)) % 3 == 0
    rgb[cell] *= 0.88
    mull = ((xx * 6) % 1 < 0.035) | ((yy * 6) % 1 < 0.03)
    rgb[mull] = (0.25, 0.30, 0.36)
    return rgb


def stone_tex(w=128, h=512):
    """Pillar cladding, 0.8 m x 4.5 m: light beige stone slabs, groups of three
    dark grey bands at a third and two thirds of the height."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    Y = yy * 4.5
    rgb = np.array([0.80, 0.76, 0.69]) * (0.92 + 0.12 * grain(h, w))[..., None]
    for base in (1.6, 3.2):
        for k in range(3):
            band = np.abs(Y - (base + k * 0.16)) < 0.045
            rgb[band] = (0.22, 0.21, 0.21)
    rgb[(Y % 0.6) < 0.008] *= 0.8
    return rgb


def pavers_tex(n=512, size=4.0):
    yy, xx = np.mgrid[0:n, 0:n] / n * size
    joint = ((xx % 1.0) < 0.012) | ((yy % 0.5) < 0.012)
    tone = 0.92 + 0.08 * RNG.random((int(size / 0.5) + 1, int(size) + 1))[(yy // 0.5).astype(int), (xx // 1.0).astype(int)]
    base = np.array([0.74, 0.71, 0.66]) * (tone * (0.95 + 0.06 * grain(n)))[..., None]
    base[joint] *= 0.75
    return base


def house_tex(n=512):
    """The house's render, 6 m x 6 m: cream, heavy stains, peeled patches."""
    rgb = render_tex((0.90, 0.85, 0.75), n, streaks=0.16, blotch=0.12)
    peel = noise(n, n, 18) > 0.78
    rgb[peel] = rgb[peel] * 0.93 + np.array([0.03, 0.03, 0.03])
    return rgb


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
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            cut = nodes.new('ShaderNodeMath')
            cut.operation = 'ROUND'                       # exported as a cut-out (alphaMode MASK)
            m.node_tree.links.new(t.outputs['Alpha'], cut.inputs[0])
            m.node_tree.links.new(cut.outputs[0], b.inputs['Alpha'])
    return m


WHITE = (0.93, 0.93, 0.92)
RED = (0.58, 0.12, 0.15)          # from the picture
TEX_SIZE = {'white': (6.0, 6.0), 'red': (4.0, 4.0), 'beige': (4.0, 4.0), 'house': (6.0, 6.0), 'wall': (5.0, 5.0),
            'pavers': (4.0, 4.0), 'roof': (6.0, 6.0), 'house_foot': (6.0, 6.0)}
MATS = {
    'white': mat('tb_white', (1, 1, 1), 0.85, tex=image('tb_white', render_tex(WHITE))),
    'red': mat('tb_red', (1, 1, 1), 0.7, tex=image('tb_red', render_tex(RED, 256, streaks=0.05, blotch=0.04))),
    'beige': mat('tb_beige', (1, 1, 1), 0.8, tex=image('tb_beige', render_tex((0.86, 0.84, 0.79), 256, streaks=0.05))),
    'window': mat('tb_window', (1, 1, 1), 0.2, 0.3, tex=image('tb_window', window_tex()), decal=True),
    'window_shut': mat('tb_window_shut', (1, 1, 1), 0.3, 0.2, tex=image('tb_window_shut', window_tex(0.55)), decal=True),
    'arched': mat('tb_arched', (1, 1, 1), 0.2, 0.3, tex=image('tb_arched', *arched_tex()), alpha=True),
    'curtain': mat('tb_curtain', (1, 1, 1), 0.06, 0.6, tex=image('tb_curtain', curtain_tex()), decal=True),
    'stone': mat('tb_stone', (1, 1, 1), 0.6, tex=image('tb_stone', stone_tex())),
    'dark': mat('tb_dark', (0.06, 0.06, 0.07), 0.6, decal=True),
    'glass_door': mat('tb_glass_door', (0.10, 0.12, 0.14), 0.15, 0.4, decal=True),
    'pavers': mat('tb_pavers', (1, 1, 1), 0.9, tex=image('tb_pavers', pavers_tex()), decal=True),
    'roof': mat('tb_roof', (1, 1, 1), 0.95, tex=image('tb_roof', render_tex((0.62, 0.61, 0.59), 256))),
    'house': mat('tb_house', (1, 1, 1), 0.9, tex=image('tb_house', house_tex())),
    'house_foot': mat('tb_house_foot', (1, 1, 1), 0.9, tex=image('tb_house_foot', render_tex((0.86, 0.86, 0.85), 256, streaks=0.2, blotch=0.1))),
    'wall': mat('tb_wall', (1, 1, 1), 0.9, tex=image('tb_wall', render_tex((0.88, 0.88, 0.86), 256, streaks=0.18, blotch=0.12))),
    'house_window': mat('tb_house_window', (1, 1, 1), 0.5, tex=image('tb_house_window', crop((640, 1095, 760, 1215))), decal=True),
    'barred': mat('tb_barred', (1, 1, 1), 0.5, tex=image('tb_barred', crop((400, 1365, 505, 1415))), decal=True),
    'house_door': mat('tb_house_door', (1, 1, 1), 0.6, tex=image('tb_house_door', crop((640, 1360, 715, 1425))), decal=True),
    'gate': mat('tb_gate', (1, 1, 1), 0.6, 0.4, tex=image('tb_gate', crop((805, 1450, 990, 1660))), decal=True),
    'metal': mat('tb_metal', (0.62, 0.63, 0.64), 0.4, 0.7),
    'dish': mat('tb_dish', (0.78, 0.78, 0.77), 0.4, 0.5),
    'ac': mat('tb_ac', (0.85, 0.85, 0.84), 0.5, 0.2),
}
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


def quad(key, a, b, c, d, uv=ONE):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])
    lay = bm.loops.layers.uv.verify()
    for l, q in zip(f.loops, uv): l[lay].uv = q
    return f


def cylinder(key, base, r, h, n=20, axis=None):
    bm = meshes[key]
    axis = axis or UP
    t = axis.orthogonal().normalized()
    s = axis.cross(t).normalized()
    lo = [bm.verts.new(base + (t * math.cos(2 * math.pi * i / n) + s * math.sin(2 * math.pi * i / n)) * r) for i in range(n)]
    hi = [bm.verts.new(v.co + axis * h) for v in lo]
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

    def window(self, s, h, w=1.2, ht=1.5, key='window', surround=None):
        """Window centred on s, sill at h; white sill, a red surround on request."""
        self.box('white', s - w / 2 - 0.08, s + w / 2 + 0.08, h - 0.12, h, -0.02, 0.10)   # sill
        self.box('white', s - w / 2 - 0.05, s + w / 2 + 0.05, h + ht, h + ht + 0.08, -0.02, 0.05)   # lintel
        self.pic(key, s - w / 2, s + w / 2, h, h + ht, d=0.015)
        if surround:
            k = surround
            self.box('red', s - w / 2 - k, s - w / 2, h - k, h + ht + k, 0, 0.16)
            self.box('red', s + w / 2, s + w / 2 + k, h - k, h + ht + k, 0, 0.16)
            self.box('red', s - w / 2, s + w / 2, h + ht, h + ht + k, 0, 0.16)
            self.box('red', s - w / 2, s + w / 2, h - k, h - 0.12, 0, 0.16)

    def arched(self, s, h, w=0.8, ht=1.4):
        self.pic('arched', s - w / 2, s + w / 2, h, h + ht, d=0.012)


def walls(key, corners, h0, h1):
    """The four walls of a block (north-west, north-east, south-east, south-west)."""
    nw, ne, se, sw = corners
    for a, b in ((ne, nw), (se, ne), (sw, se), (nw, sw)):
        Face(a, b).box(key, 0, Face(a, b).W, h0, h1, -0.3, 0.0)


def roof(key, corners, h):
    bm = meshes[key]
    f = bm.faces.new([bm.verts.new(G(x, z, h)) for x, z in corners])
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()


def floor_h(k):
    """Sill height of floor k (1..FLOORS)."""
    return GROUND + (k - 1) * FLOOR + 0.9


# --- The towers -------------------------------------------------------------------------
def red_frame(face, s0, s1, h0, h1, k=0.65, depth=0.45):
    """Thick red frame standing out around a glazed bay, the ears of its
    lintel and sill sticking out at the sides, as on the picture."""
    face.box('red', s0 - k, s0, h0 - k, h1 + k, 0, depth)
    face.box('red', s1, s1 + k, h0 - k, h1 + k, 0, depth)
    face.box('red', s0 - k - 0.35, s1 + k + 0.35, h1, h1 + k, 0, depth)       # lintel, its ears
    face.box('red', s0 - k - 0.35, s1 + k + 0.35, h0 - k, h0, 0, depth)       # sill, its ears
    for s in (s0 - k - 0.35, s1 + k):
        face.box('red', s, s + 0.35, h1 - 0.5, h1, 0, depth)                   # ears hang down a little
    face.pic('curtain', s0, s1, h0, h1, d=0.02)
    for k in range(1, 3):                                                    # floor slabs across the glazing
        h = h0 + (h1 - h0) * k / 3
        face.box('white', s0, s1, h - 0.06, h + 0.06, 0.0, 0.12)


def boulevard_face(face):
    """The towers' front on the boulevard (from the picture, left to right):
    a column of windows, the red-framed glazed bays with the red attic over
    them, a narrow column of windows."""
    W = face.W
    face.box('white', 0, W, GROUND, TOP, -0.3, 0.0)
    L0, L1 = 0.05 * W, 0.26 * W            # left column
    C0, C1 = 0.34 * W, 0.80 * W            # the bays (inside the frames)
    R0, R1 = 0.87 * W, 0.97 * W            # right column
    # left column: a window on each floor, red surrounds on the 2nd and 5th
    lc = (L0 + L1) / 2
    for k in range(1, FLOORS):
        face.window(lc, floor_h(k), key='window_shut' if k in (2, 5) else 'window', surround=0.3 if k in (2, 5) else None)
    for ds in (-0.55, 0.55):
        face.arched(lc + ds, floor_h(FLOORS) - 0.1)
    # right column: narrow windows, red surrounds on the 3rd and 6th
    rc = (R0 + R1) / 2
    for k in range(1, FLOORS):
        face.window(rc, floor_h(k), w=0.9, key='window', surround=0.25 if k in (3, 6) else None)
    for ds in (-0.45, 0.45):
        face.arched(rc + ds, floor_h(FLOORS) - 0.1, w=0.6)
    # the two glazed bays, three floors each
    red_frame(face, C0, C1, GROUND + 0.4, GROUND + 3 * FLOOR - 0.2)
    red_frame(face, C0, C1, GROUND + 3 * FLOOR + 0.9, GROUND + 6 * FLOOR + 0.4)
    # small windows between the bays and the columns (floor 4, the gap)
    for s in (C0 + 1.2, (C0 + C1) / 2, C1 - 1.2):
        face.window(s, GROUND + 3 * FLOOR + 0.05, w=0.9, ht=0.6)
    # red attic over the bays: floors 7-9, a slightly curved top, notches
    A0, A1 = C0 - 1.3, C1 + 1.3
    a_h0 = GROUND + 6 * FLOOR + 1.3
    n = 10
    for i in range(n):
        sa, sb = A0 + (A1 - A0) * i / n, A0 + (A1 - A0) * (i + 1) / n
        mid = (sa + sb) / 2
        top = TOP + 0.6 + 0.6 * (1 - ((mid - (A0 + A1) / 2) / ((A1 - A0) / 2)) ** 2)
        face.box('red', sa, sb, a_h0, top, 0, 0.5)
    for i in range(10):
        s = A0 + 0.6 + i * (A1 - A0 - 1.2) / 9
        face.box('dark', s - 0.08, s + 0.08, TOP + 0.2, TOP + 0.75, 0.5, 0.52)   # notches
    for k in (FLOORS - 1, FLOORS):
        for s in np.linspace(A0 + 1.0, A1 - 1.0, 6):
            face.pic('window', s - 0.35, s + 0.35, floor_h(k), floor_h(k) + 1.3, d=0.52)
            face.box('white', s - 0.45, s + 0.45, floor_h(k) - 0.1, floor_h(k), 0.5, 0.6)
    # pilotis: stone-clad pillars along the front, the ground floor 2.5 m back
    face.box('white', 0, W, GROUND - 0.6, GROUND, -2.6, 0.0)                  # slab edge
    quad('white', face.p(0, GROUND - 0.6, -2.6), face.p(0, GROUND - 0.6, 0), face.p(W, GROUND - 0.6, 0), face.p(W, GROUND - 0.6, -2.6))
    face.pic('glass_door', 0.3, W - 0.3, 0.15, GROUND - 0.6, d=-2.6)
    for s in np.linspace(0.45, W - 0.45, 6):
        face.box('stone', s - 0.4, s + 0.4, 0, GROUND - 0.6, -0.8, 0.0)
    for s in (W * 0.5 - 1.0, W * 0.5 + 1.0):
        face.box('dark', s - 0.6, s + 0.6, 0.15, 2.4, -2.62, -2.6)            # doors
    face.box('ac', W * 0.62, W * 0.62 + 0.8, 1.5, 2.1, -2.6, -2.25)           # AC units
    face.box('ac', W * 0.62, W * 0.62 + 0.8, 2.2, 2.8, -2.6, -2.25)
    # forecourt and its step
    face.box('pavers', -0.5, W + 0.5, 0, 0.15, 0, 3.5)
    face.box('pavers', -0.5, W + 0.5, 0, 0.08, 3.5, 4.2)


def side_face(face, panel=False):
    """East side of the middle tower: the big beige trapezoid panel with
    bands and the red disc on its near half; no windows (the small house is
    built against it)."""
    W = face.W
    face.box('white', 0, W, 0, TOP, -0.3, 0.0)
    # the panel: narrow at the top (floor 9) toward the corner, wide at floor 2
    b0, b1, t0, t1 = 0.40 * W, 0.95 * W, 0.66 * W, 0.92 * W
    hb, ht = floor_h(2) - 0.5, TOP - 0.6
    bands = 8
    for i in range(bands):
        h0 = hb + (ht - hb) * i / bands
        h1 = hb + (ht - hb) * (i + 1) / bands - 0.06
        f0 = (h0 - hb) / (ht - hb)
        f1 = (h1 - hb) / (ht - hb)
        bm = meshes['beige']
        pts = [face.p(b0 + (t0 - b0) * f0, h0, 0.18), face.p(b1 + (t1 - b1) * f0, h0, 0.18),
               face.p(b1 + (t1 - b1) * f1, h1, 0.18), face.p(b0 + (t0 - b0) * f1, h1, 0.18)]
        top = [bm.verts.new(p) for p in pts]
        bot = [bm.verts.new(p - face.n * 0.18) for p in pts]
        bm.faces.new(top)
        for j in range(4):
            k = (j + 1) % 4
            bm.faces.new((bot[j], bot[k], top[k], top[j]))
    # the red disc on its left edge
    hd = hb + (ht - hb) * 0.55
    sd = b0 + (t0 - b0) * 0.55
    cylinder('red', face.p(sd, hd, 0.0), 1.7, 0.35, 32, axis=face.n)


def plain_face(face, windows=True):
    W = face.W
    face.box('white', 0, W, 0, TOP, -0.3, 0.0)
    if not windows: return
    n = max(1, int(W // 3.2))
    for k in range(1, FLOORS + 1):
        for i in range(n):
            face.window((i + 0.5) * W / n, floor_h(k), w=1.1, ht=1.3, key='window_shut' if (i + k) % 3 == 0 else 'window')


def tower(corners, east_panel):
    nw, ne, se, sw = corners
    boulevard_face(Face(ne, nw))
    if east_panel: side_face(Face(se, ne))
    else: plain_face(Face(se, ne), windows=False)            # blank, as on the picture
    plain_face(Face(sw, se))
    plain_face(Face(nw, sw))
    # cornice: a white band, a red stripe on it, all round
    c = np.mean(corners, axis=0)
    grow = lambda p, d: tuple(np.array(p) + (np.array(p) - c) / np.linalg.norm(np.array(p) - c) * d)
    out1 = [grow(p, 0.45) for p in corners]
    for i in range(4):
        a, b = out1[i], out1[(i + 1) % 4]
        f = Face(b, a)
        f.box('white', 0, f.W, TOP, TOP + 0.45, -0.45, 0.0)
        f.box('red', 0, f.W, TOP + 0.45, TOP + 0.6, -0.45, 0.02)
        f.box('white', 0, f.W, TOP + 0.6, TOP + 0.75, -0.45, 0.0)
    roof('roof', corners, TOP + 0.7)


tower(TOWER_MID, east_panel=True)
tower(TOWER_WEST, east_panel=False)


# --- The house and its yard ------------------------------------------------------------
# Not built here any more: the small house beside the towers is the Hi3D scan
# added in Godot (its house only, cut out of the scan), which the user
# preferred; its plot stays in "replace" so the map's building there goes.


# --- Mesh objects and export ---------------------------------------------------------------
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


def stone_uvs(bm):
    """Pillars: the texture once over each pillar's height (0.8 m wide)."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        t = Vector((-n.y, n.x, 0)).normalized() if abs(n.z) < 0.7 else Vector((1, 0, 0))
        for l in f.loops: l[uv].uv = (l.vert.co.dot(t) / 0.8, l.vert.co.z / (GROUND - 0.6))


coll = bpy.context.scene.collection
DECALS = ('window', 'window_shut', 'arched', 'curtain', 'dark', 'glass_door', 'house_window', 'barred', 'house_door', 'gate', 'pavers')
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('tb_' + key)
    if key not in DECALS:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX_SIZE: planar_uvs(bm, *TEX_SIZE[key])
    if key == 'stone': stone_uvs(bm)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('tb_' + key, me))
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')

base = os.path.splitext(out)[0]
def grown(corners, d):
    c = np.mean(corners, axis=0)
    return [[round(float(v), 2) for v in np.array(p) + (np.array(p) - c) / np.linalg.norm(np.array(p) - c) * d] for p in corners]
json.dump({'_doc': 'tools/build_trois_batiments.py: the city buildings it replaces',
           'replace': [grown(TOWER_MID, 1.0), grown(TOWER_WEST, 1.0), grown(HOUSE_PLOT, 1.0)]}, open(base + '.json', 'w'), indent=1)
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces, 'origin', ORIGIN_X, ORIGIN_Z)
