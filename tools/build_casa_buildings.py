"""Generates apartment and office buildings in the style seen along boulevard
Zerktouni (video of the boulevard): white and cream blocks of 6 to 16 floors
with balconies, bay windows or loggias, shops on the ground floor, a glass
office building, an Art Deco corner building, and a beige block with a big
advertising panel on its side wall. Facades are drawn in code (windows,
shutters, curtains, shop fronts, signs, a generic ad).

Each model: one mesh, one material (texture atlas), base centered at the
origin, front facing glTF +z, real size in meters. Then
tools/prepare_buildings.py makes the levels of detail.

Usage: blender -b --python tools/build_casa_buildings.py -- <out_dir>
"""
import bpy, sys, os, math
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from casa_style import *   # BAY, FLOOR, GROUND, make_atlas, tile_uv, tiles, rng

out_dir = sys.argv[sys.argv.index('--') + 1]
os.makedirs(out_dir, exist_ok=True)


# --- Geometry -------------------------------------------------------------------------------
class Mesh:
    def __init__(self):
        self.v, self.f, self.uv = [], [], []

    def quad(self, p, tile, w=1, h=1):
        i = len(self.v)
        self.v += p
        self.f.append((i, i + 1, i + 2, i + 3))
        self.uv.append(tile_uv(*tile, w, h))

    def box(self, x0, y0, z0, x1, y1, z1, tile, top=None):
        """Axis box (Blender axes, z up)."""
        P = lambda x, y, z: (x, y, z)
        self.quad([P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], top or tile)
        self.quad([P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1)], tile)   # -y
        self.quad([P(x1, y1, z0), P(x0, y1, z0), P(x0, y1, z1), P(x1, y1, z1)], tile)   # +y
        self.quad([P(x0, y1, z0), P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1)], tile)   # -x
        self.quad([P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1)], tile)   # +x

    def facade(self, a, b, z0, floors, inset=0.0, shops=True, tiles=None, skip=None):
        """Grid of bays on the vertical wall from a to b (x, y), facing out to
        the right of a -> b, from height z0: ground floor shops, then floors."""
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm(b - a)
        n = max(1, round(L / BAY))
        d = (b - a) / L
        out = np.array([d[1], -d[0]]) * inset
        z = z0
        rows = ([('shop', GROUND)] if shops else []) + [('win', FLOOR)] * floors
        for kind, h in rows:
            for k in range(n):
                p0 = a + d * L * k / n + out
                p1 = a + d * L * (k + 1) / n + out
                if skip and skip(kind, k, n):
                    tile = WALL
                elif kind == 'shop':
                    tile = SHOP[rng.integers(4)]
                else:
                    tile = (tiles or WIN)[rng.integers(len(tiles or WIN))]
                self.quad([(p0[0], p0[1], z), (p1[0], p1[1], z), (p1[0], p1[1], z + h), (p0[0], p0[1], z + h)], tile)
            z += h
        return z


def finish(name, mesh, mat, size):
    me = bpy.data.meshes.new(name)
    me.from_pydata(mesh.v, [], mesh.f)
    me.materials.append(mat)
    layer = me.uv_layers.new()
    for f, uv in zip(me.polygons, mesh.uv):
        for li, (u, v) in zip(f.loop_indices, uv): layer.data[li].uv = (u, v)
    me.validate()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, name + '.glb'), export_format='GLB',
                              export_yup=True, use_selection=True, export_image_format='JPEG')
    bpy.data.objects.remove(o)
    print(f'{name}: {size[0]:.1f} x {size[1]:.1f} m, {size[2]:.1f} m high, {len(mesh.f)} faces')


def block(m, W, D, floors, shops=True, tiles=None, side_skip=None):
    """Main volume: front (-y) and back (+y), sides; returns the roof height."""
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    top = m.facade((x0, y0), (x1, y0), 0, floors, shops=shops, tiles=tiles)
    m.facade((x1, y1), (x0, y1), 0, floors, shops=False, tiles=tiles)
    m.facade((x0, y1), (x0, y0), 0, floors, shops=False, tiles=tiles, skip=side_skip)
    m.facade((x1, y0), (x1, y1), 0, floors, shops=False, tiles=tiles, skip=side_skip)
    m.quad([(x0, y0, top), (x1, y0, top), (x1, y1, top), (x0, y1, top)], ROOF)
    return top


def roof_stuff(m, W, D, top, n=3):
    """Parapet, stair house, water tanks and antennas."""
    t = 0.18
    for (a0, b0, a1, b1) in ((-W / 2, -D / 2, W / 2, -D / 2 + t), (-W / 2, D / 2 - t, W / 2, D / 2),
                             (-W / 2, -D / 2, -W / 2 + t, D / 2), (W / 2 - t, -D / 2, W / 2, D / 2)):
        m.box(a0, b0, top, a1, b1, top + 1.0, TRIM)
    sx = rng.uniform(-W / 4, W / 4)
    m.box(sx - 2, -1.5, top, sx + 2, 1.5, top + 2.6, WALL, ROOF)
    for _ in range(n):
        x, y = rng.uniform(-W / 2 + 2, W / 2 - 2), rng.uniform(-D / 2 + 2, D / 2 - 2)
        m.box(x - 0.6, y - 0.6, top, x + 0.6, y + 0.6, top + 1.4, METAL)
    x = rng.uniform(-W / 3, W / 3)
    m.box(x - 0.05, -0.05, top, x + 0.05, 0.05, top + 4.0, METAL)


def ac_units(m, W, D, floors, count):
    for _ in range(count):
        k = rng.integers(1, floors)
        x = rng.uniform(-W / 2 + 1, W / 2 - 1)
        z = GROUND + k * FLOOR - 0.9
        m.box(x - 0.45, -D / 2 - 0.4, z, x + 0.45, -D / 2, z + 0.6, DARK, TRIM)


# 1. White block with continuous balconies (solid white parapets)
def white_balconies():
    W, D, F = 22.4, 14.0, 9
    mat = make_atlas('casa_white_balconies', (0.93, 0.92, 0.89), (0.80, 0.80, 0.78), (0.30, 0.36, 0.42), (0.86, 0.84, 0.80))
    m = Mesh()
    top = block(m, W, D, F)
    for k in range(1, F + 1):
        z = GROUND + (k - 1) * FLOOR
        m.box(-W / 2 + 0.6, -D / 2 - 1.3, z - 0.05, W / 2 - 0.6, -D / 2, z + 0.15, TRIM)     # slab
        m.box(-W / 2 + 0.6, -D / 2 - 1.3, z + 0.15, W / 2 - 0.6, -D / 2 - 1.15, z + 1.05, TRIM)  # parapet
    roof_stuff(m, W, D, top)
    finish('casa_white_balconies', m, mat, (W, D, top))


# 2. Cream block with bay windows (oriels) on the front
def cream_bays():
    W, D, F = 25.6, 15.0, 10
    mat = make_atlas('casa_cream_bays', (0.90, 0.84, 0.71), (0.95, 0.93, 0.88), (0.28, 0.33, 0.38), (0.55, 0.42, 0.30))
    m = Mesh()
    top = block(m, W, D, F)
    for c in (-8.0, 0.0, 8.0):
        x0, x1 = c - BAY, c + BAY
        y0 = -D / 2 - 1.0
        z0 = GROUND
        m.facade((x0, y0), (x1, y0), z0, F, shops=False)
        m.facade((x0, -D / 2), (x0, y0), z0, F, shops=False)
        m.facade((x1, y0), (x1, -D / 2), z0, F, shops=False)
        m.quad([(x0, y0, top), (x1, y0, top), (x1, -D / 2, top), (x0, -D / 2, top)], ROOF)
        m.quad([(x0, -D / 2, z0), (x1, -D / 2, z0), (x1, y0, z0), (x0, y0, z0)], TRIM)
    roof_stuff(m, W, D, top)
    ac_units(m, W, D + 2, F, 6)
    finish('casa_cream_bays', m, mat, (W, D + 1.0, top))


# 3. Glass office building with white frame
def glass_office():
    W, D, F = 25.6, 18.0, 8
    mat = make_atlas('casa_glass_office', (0.94, 0.94, 0.93), (0.85, 0.86, 0.86), (0.22, 0.36, 0.40), (0.7, 0.7, 0.7))
    m = Mesh()
    top = block(m, W, D, F, tiles=[CURTAIN])
    for x in (-W / 2, W / 2):
        m.box(x - 0.5, -D / 2 - 0.6, 0, x + 0.5, D / 2 + 0.6, top + 1.2, TRIM)   # end walls
    m.box(-W / 2, -D / 2 - 0.6, top, W / 2, D / 2 + 0.6, top + 1.2, TRIM)        # cornice
    m.box(-W / 2 + 1, -D / 2 - 3.0, GROUND - 0.3, W / 2 - 1, -D / 2, GROUND, TRIM)  # canopy
    roof_stuff(m, W, D, top + 1.2, n=5)
    finish('casa_glass_office', m, mat, (W + 1, D + 1.2, top + 1.2))


# 4. Art Deco corner building: rounded corner, pale blue shutters, crown fins
def art_deco():
    W, D, F = 19.2, 14.0, 6
    mat = make_atlas('casa_art_deco', (0.95, 0.94, 0.91), (0.88, 0.88, 0.86), (0.30, 0.36, 0.42), (0.55, 0.70, 0.80))
    m = Mesh()
    R = 4.0
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    top = m.facade((x0, y0), (x1 - R, y0), 0, F, tiles=[WIN[1], WIN[3]])
    m.facade((x1, y0 + R), (x1, y1), 0, F, shops=True, tiles=[WIN[1], WIN[3]])
    m.facade((x1, y1), (x0, y1), 0, F, shops=False)
    m.facade((x0, y1), (x0, y0), 0, F, shops=False, skip=lambda k, i, n: True)
    # Rounded corner: 6 facets
    cx, cy = x1 - R, y0 + R
    for s in range(6):
        a0 = -math.pi / 2 + s * math.pi / 12
        a1 = a0 + math.pi / 12
        pa = (cx + R * math.cos(a0), cy + R * math.sin(a0))
        pb = (cx + R * math.cos(a1), cy + R * math.sin(a1))
        m.facade(pa, pb, 0, F, tiles=[WIN[0]])
    pts = [(x0, y0), (x1 - R, y0)] + [(cx + R * math.cos(-math.pi / 2 + s * math.pi / 12), cy + R * math.sin(-math.pi / 2 + s * math.pi / 12)) for s in range(1, 7)] + [(x1, y1), (x0, y1)]
    for i in range(1, len(pts) - 1):   # roof as a fan
        m.v += [(pts[0][0], pts[0][1], top), (pts[i][0], pts[i][1], top), (pts[i + 1][0], pts[i + 1][1], top), (pts[i + 1][0], pts[i + 1][1], top)]
        j = len(m.v) - 4
        m.f.append((j, j + 1, j + 2, j + 3)); m.uv.append(tile_uv(*ROOF))
    # horizontal grooves between floors and crown fins on the corner
    for k in range(1, F + 1):
        z = GROUND + k * FLOOR - 0.1
        m.box(x0, y0 - 0.12, z, x1 - R, y0, z + 0.2, TRIM)
    for s in range(5):
        a = -math.pi / 2 + (s + 0.5) * math.pi / 10
        px, py = cx + (R + 0.1) * math.cos(a), cy + (R + 0.1) * math.sin(a)
        m.box(px - 0.12, py - 0.12, top, px + 0.12, py + 0.12, top + 3.5, TRIM)
    roof_stuff(m, W, D, top, n=2)
    finish('casa_art_deco', m, mat, (W, D, top))


# 5. White tower with loggias
def white_tower():
    W, D, F = 19.2, 18.0, 16
    mat = make_atlas('casa_white_tower', (0.92, 0.92, 0.91), (0.78, 0.79, 0.80), (0.26, 0.32, 0.38), (0.80, 0.80, 0.78))
    m = Mesh()
    top = block(m, W, D, F)
    for k in range(1, F + 1):
        z = GROUND + (k - 1) * FLOOR
        for x in (-6.4, 3.2):
            m.box(x - 0.1, -D / 2 - 1.1, z - 0.05, x + 3.3, -D / 2, z + 0.12, TRIM)
            m.box(x - 0.1, -D / 2 - 1.1, z + 0.12, x + 3.3, -D / 2 - 1.0, z + 1.0, METAL)
    roof_stuff(m, W, D, top, n=4)
    ac_units(m, W, D, F, 10)
    finish('casa_white_tower', m, mat, (W, D + 1.1, top))


# 6. Beige block with an advertising panel on its blind side wall
def beige_billboard():
    W, D, F = 19.2, 14.0, 8
    mat = make_atlas('casa_beige_billboard', (0.87, 0.77, 0.66), (0.93, 0.91, 0.86), (0.28, 0.33, 0.38), (0.60, 0.48, 0.36))
    m = Mesh()
    top = block(m, W, D, F, side_skip=lambda k, i, n: True)
    # panel on the +x wall, high up
    x = W / 2 + 0.3
    z0, z1 = GROUND + 3 * FLOOR, GROUND + 3 * FLOOR + 6.5
    m.quad([(x, -D / 2 + 0.8, z0), (x, D / 2 - 0.8, z0), (x, D / 2 - 0.8, z1), (x, -D / 2 + 0.8, z1)], (3, 0), w=2)
    m.box(W / 2, -D / 2 + 0.6, z0 - 0.3, x + 0.1, D / 2 - 0.6, z0, METAL)
    for k in range(1, F + 1, 2):
        z = GROUND + (k - 1) * FLOOR
        m.box(-W / 2 + 2, -D / 2 - 1.0, z - 0.05, W / 2 - 2, -D / 2, z + 0.12, TRIM)
        m.box(-W / 2 + 2, -D / 2 - 1.0, z + 0.12, W / 2 - 2, -D / 2 - 0.9, z + 1.0, METAL)
    roof_stuff(m, W, D, top)
    ac_units(m, W, D, F, 5)
    finish('casa_beige_billboard', m, mat, (W + 0.3, D + 1.0, top))


bpy.ops.wm.read_factory_settings(use_empty=True)
for build in (white_balconies, cream_bays, glass_office, art_deco, white_tower, beige_billboard):
    build()
