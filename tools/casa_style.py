"""Facade look of the buildings of boulevard Zerktouni (as on the video of
the boulevard), shared by tools/build_casa_buildings.py and
tools/build_zone_buildings.py: sizes of bays and floors, and a texture atlas
per style (4 x 5 tiles: windows, shop fronts, plain wall, roof, trims,
metal, an advertisement, glass curtain wall, dark, arched and large
windows, red pilasters, balcony railings) drawn in code, with the dust of
the city's facades (stains, grey streaks under the sills, dirty frames, as on
the generated models of downtown buildings).
make_atlas needs Blender (bpy); the rest is plain Python.
"""
import os, tempfile
import numpy as np

tmp = tempfile.mkdtemp()
rng = np.random.default_rng(11)

BAY = 3.2        # m, width of a window bay
FLOOR = 3.0      # m, floor height
GROUND = 4.2     # m, ground floor (shops)
TILE = 256       # px per atlas tile (4 x ROWS tiles)
ROWS = 5
dust_rng = np.random.default_rng(23)   # the dust's own draws (the rest stays as it was)


# --- Texture atlas --------------------------------------------------------------------------
def blur(a, r):
    for axis in (0, 1):
        a = sum(np.roll(a, d, axis) for d in range(-r, r + 1)) / (2 * r + 1)
    return a


def plaster(color, size=TILE, grain=0.05):
    n = blur(rng.random((size, size)), 1) * 0.5 + blur(rng.random((size, size)), 8) * 0.5
    t = np.clip(np.array(color)[None, None, :] * (1 - grain + 2 * grain * n[..., None]), 0, 1)
    return stains(t)


def stains(t):
    """Dust: the plaster a little greyer and warmer (the large stains are
    drawn by the game across the walls, src/surfaceFx.js: no tile seams)."""
    return t * np.array([0.97, 0.955, 0.93])[None, None, :]


def streaks(t, x0, x1, y_from, y_to, strength=0.3):
    """Grey rain streaks running down from a sill (tile pixels, y down):
    soft, of uneven widths and lengths, fading downward."""
    h = int(y_to) - int(y_from)
    if h <= 2: return
    xs = np.arange(t.shape[1])
    shade = np.zeros((h, t.shape[1]))
    for _ in range(int(dust_rng.integers(3, 7))):
        x = dust_rng.uniform(x0, x1)
        w = dust_rng.uniform(4, 16)
        length = dust_rng.uniform(0.5, 1.0) * h
        a = dust_rng.uniform(0.4, 1.0) * strength
        prof = np.exp(-((xs - x) / w) ** 2)
        ys = np.arange(h)
        fall = np.clip(1 - ys / length, 0, 1) ** 1.3
        shade = np.maximum(shade, a * fall[:, None] * prof[None, :])
    t[int(y_from):int(y_from) + h] *= 1 - shade[..., None] * np.array([1.0, 1.02, 1.08])[None, None, :]


def rect(img, x0, y0, x1, y1, color):
    """Rectangle in tile pixels (y from the top)."""
    img[int(y0):int(y1), int(x0):int(x1)] = color


def window_tile(wall, frame, glass, shutter, kind):
    """One bay of one floor: a window with its frame, glass (sky reflection
    toward the top), and a shutter or curtain half way down."""
    t = plaster(wall)
    S = TILE
    x0, x1 = S * 0.22, S * 0.78
    y0, y1 = S * 0.18, S * 0.78
    rect(t, x0 - 6, y0 - 6, x1 + 6, y1 + 8, frame)
    g = np.array(glass)
    for y in range(int(y0), int(y1)):
        k = (y - y0) / (y1 - y0)
        t[y, int(x0):int(x1)] = g * (1.25 - 0.5 * k)
    rect(t, (x0 + x1) / 2 - 2, y0, (x0 + x1) / 2 + 2, y1, frame)       # mullion
    if kind == 1:   # roller shutter half down
        h = y0 + (y1 - y0) * rng.uniform(0.25, 0.7)
        rect(t, x0, y0, x1, h, shutter)
        for y in range(int(y0), int(h), 6): rect(t, x0, y, x1, y + 1, np.array(shutter) * 0.85)
    elif kind == 2: # curtains
        rect(t, x0, y0, x0 + (x1 - x0) * 0.3, y1, (0.85, 0.82, 0.74))
        rect(t, x1 - (x1 - x0) * 0.25, y0, x1, y1, (0.85, 0.82, 0.74))
    elif kind == 3: # shutters open on the sides
        rect(t, x0 - 26, y0, x0 - 6, y1, shutter)
        rect(t, x1 + 6, y0, x1 + 26, y1, shutter)
    rect(t, x0 - 10, y1 + 6, x1 + 10, y1 + 14, np.array(wall) * 0.86)    # sill
    dusty(t, x0, x1, y0, y1)
    return t


def dusty(t, x0, x1, y0, y1):
    """Dust of a window: streaks under its sill (down to the floor below:
    the tile's top carries those of the window above), dirty frame corners."""
    S = TILE
    streaks(t, x0 - 6, x1 + 6, y1 + 14, S)
    streaks(t, x0 - 6, x1 + 6, 0, y0 - 8, 0.14)
    for (cx, cy) in ((x0, y1), (x1, y1)):
        yy, xx = np.mgrid[0:S, 0:S]
        d = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * 14.0 ** 2))
        t *= 1 - 0.08 * d[..., None]


def arch_window_tile(wall, frame, glass):
    """Window with a round arched top (top floors of the Art Deco buildings)."""
    t = plaster(wall)
    S = TILE
    x0, x1, y0, y1 = S * 0.24, S * 0.76, S * 0.12, S * 0.80
    r = (x1 - x0) / 2
    cx, cy = (x0 + x1) / 2, y0 + r
    yy, xx = np.mgrid[0:S, 0:S].astype(float)
    inside = lambda m: (xx >= x0 - m) & (xx <= x1 + m) & (yy <= y1 + m) & ((yy >= cy) | ((xx - cx) ** 2 + (yy - cy) ** 2 <= (r + m) ** 2))
    t[inside(7)] = frame
    g = np.array(glass)
    k = np.clip((yy - y0) / (y1 - y0), 0, 1)[..., None]
    t[inside(0)] = (g[None, None, :] * (1.25 - 0.5 * k))[inside(0)]
    rect(t, cx - 2, y0, cx + 2, y1, frame)
    rect(t, x0, cy - 2, x1, cy + 2, frame)
    rect(t, x0 - 10, y1 + 6, x1 + 10, y1 + 14, np.array(wall) * 0.86)
    dusty(t, x0, x1, y0, y1)
    return t


def big_window_tile(wall, frame, glass):
    """Large window in a grid of panes (1970s fronts)."""
    t = plaster(wall)
    S = TILE
    x0, x1, y0, y1 = S * 0.08, S * 0.92, S * 0.12, S * 0.84
    rect(t, x0 - 5, y0 - 5, x1 + 5, y1 + 5, frame)
    g = np.array(glass)
    for y in range(int(y0), int(y1)):
        t[y, int(x0):int(x1)] = g * (1.25 - 0.5 * (y - y0) / (y1 - y0))
    for x in np.linspace(x0, x1, 4)[1:-1]: rect(t, x - 3, y0, x + 3, y1, frame)
    rect(t, x0, y0 + (y1 - y0) * 0.3 - 3, x1, y0 + (y1 - y0) * 0.3 + 3, frame)
    dusty(t, x0, x1, y0, y1)
    return t


def railing_tile():
    """Balcony railing: dark metal bars against the shade of the balcony."""
    t = plaster((0.20, 0.20, 0.21), grain=0.08)
    rect(t, 0, 0, TILE, 14, (0.30, 0.30, 0.31))
    rect(t, 0, TILE - 10, TILE, TILE, (0.30, 0.30, 0.31))
    for x in range(8, TILE, 22): rect(t, x, 14, x + 6, TILE - 10, (0.34, 0.34, 0.35))
    return t


SIGNS = [(0.75, 0.10, 0.12), (0.10, 0.35, 0.65), (0.95, 0.75, 0.10), (0.10, 0.55, 0.30), (0.20, 0.20, 0.22), (0.90, 0.45, 0.10)]


def shop_tile(wall, k):
    """Ground floor bay: shop window, door, sign band."""
    t = plaster(np.array(wall) * 0.92)
    S = TILE
    sign = SIGNS[k % len(SIGNS)]
    rect(t, 0, S * 0.08, S, S * 0.26, sign)
    for x in range(12, S - 12, 26):   # letters-like marks on the sign
        if rng.random() < 0.75: rect(t, x, S * 0.13, x + 14, S * 0.21, (0.97, 0.96, 0.92))
    gx0, gx1, gy0, gy1 = S * 0.06, S * 0.94, S * 0.32, S * 0.97
    for y in range(int(gy0), int(gy1)):
        k2 = (y - gy0) / (gy1 - gy0)
        t[y, int(gx0):int(gx1)] = np.array((0.16, 0.20, 0.24)) * (1.4 - 0.6 * k2)
    rect(t, gx0, gy0, gx1, gy0 + 5, (0.25, 0.25, 0.26))
    rect(t, S * 0.6, gy0, S * 0.62, gy1, (0.25, 0.25, 0.26))
    # goods / lit interior
    for i in range(6):
        x = rng.uniform(gx0 + 10, gx1 - 40)
        rect(t, x, S * 0.7, x + rng.uniform(15, 35), S * 0.92, np.array(SIGNS[rng.integers(6)]) * 0.6 + 0.25)
    return t


def curtain_tile():
    """Glass office: blue-green panes, white spandrel band at the floor."""
    t = np.zeros((TILE, TILE, 3))
    for y in range(TILE):
        t[y, :] = np.array((0.20, 0.38, 0.42)) * (1.35 - 0.6 * y / TILE)
    rect(t, 0, TILE * 0.80, TILE, TILE, (0.90, 0.91, 0.90))
    for x in (0, TILE // 2):
        rect(t, x, 0, x + 6, TILE, (0.85, 0.87, 0.88))
    return t


def billboard(w, h):
    """Generic advertisement: color gradient, a big round shape, headline bars."""
    t = np.zeros((h, w, 3))
    c0, c1 = np.array(SIGNS[rng.integers(6)]), np.array((0.97, 0.95, 0.90))
    for y in range(h): t[y, :] = c0 * (1 - y / h) + c1 * 0.3 * (y / h)
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy, r = w * 0.68, h * 0.55, h * 0.3
    t[(xx - cx) ** 2 + (yy - cy) ** 2 < r * r] = (0.98, 0.85, 0.20)
    rect(t, w * 0.06, h * 0.15, w * 0.5, h * 0.27, (0.98, 0.98, 0.96))
    rect(t, w * 0.06, h * 0.33, w * 0.42, h * 0.40, (0.98, 0.98, 0.96))
    rect(t, w * 0.06, h * 0.75, w * 0.3, h * 0.88, (0.98, 0.98, 0.96))
    rect(t, 0, 0, w, 6, (0.2, 0.2, 0.2)); rect(t, 0, h - 6, w, h, (0.2, 0.2, 0.2))
    rect(t, 0, 0, 6, h, (0.2, 0.2, 0.2)); rect(t, w - 6, 0, w, h, (0.2, 0.2, 0.2))
    return t


def make_atlas(name, wall, frame, glass, shutter):
    import bpy
    A = np.zeros((ROWS * TILE, 4 * TILE, 3))
    put = lambda r, c, img: A.__setitem__((slice(r * TILE, r * TILE + img.shape[0]), slice(c * TILE, c * TILE + img.shape[1])), img)
    for c in range(4): put(0, c, window_tile(wall, frame, glass, shutter, c))
    for c in range(4): put(1, c, shop_tile(wall, int(rng.integers(100))))
    put(2, 0, plaster(wall))                                   # plain wall
    put(2, 1, plaster((0.55, 0.53, 0.50), grain=0.12))         # roof
    put(2, 2, plaster(np.minimum(np.array(wall) * 1.04, 1)))   # balconies, trims
    put(2, 3, plaster((0.62, 0.64, 0.66), grain=0.03))         # metal
    put(3, 0, billboard(2 * TILE, TILE))                       # ad (2 tiles)
    put(3, 2, curtain_tile())
    put(3, 3, plaster((0.18, 0.18, 0.19), grain=0.1))          # dark (AC grille, recess)
    put(4, 0, arch_window_tile(wall, frame, glass))
    put(4, 1, big_window_tile(wall, frame, glass))
    put(4, 2, plaster((0.62, 0.27, 0.21), grain=0.06))         # red pilasters
    put(4, 3, railing_tile())
    # streaks down the plain wall and the trims too
    for c in (0, 2):
        streaks(A[2 * TILE:3 * TILE, c * TILE:(c + 1) * TILE], 0, TILE, 0, TILE, 0.07)
    img = bpy.data.images.new(name, 4 * TILE, ROWS * TILE)
    rgba = np.concatenate([np.clip(A, 0, 1), np.ones((ROWS * TILE, 4 * TILE, 1))], 2)[::-1]   # Blender rows go up
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    path = os.path.join(tmp, name + '.jpg')
    img.filepath_raw = path; img.file_format = 'JPEG'; img.save()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    tex = m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path)
    m.node_tree.links.new(tex.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.8
    return m


def tile_uv(r, c, w=1, h=1):
    e = 2 / (4 * TILE)
    u0, u1 = c / 4 + e, (c + w) / 4 - e
    v1, v0 = 1 - r / ROWS - e, 1 - (r + h) / ROWS + e
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


WIN = [(0, c) for c in range(4)]
SHOP = [(1, c) for c in range(4)]
WALL, ROOF, TRIM, METAL, CURTAIN, DARK = (2, 0), (2, 1), (2, 2), (2, 3), (3, 2), (3, 3)
ARCH, BIG, RED, RAIL = (4, 0), (4, 1), (4, 2), (4, 3)


