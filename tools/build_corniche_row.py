"""Builds the row of buildings on the south side of boulevard de la Corniche,
from the corner building at rue 19 (tools/build_marina_corner.py) west,
the map's Marina Center replaced, on both sides of rue du Cimetière (the areas
marked on the city map, tools/reality/sources/corniche_row_map.png), after
a picture of the row seen from the boulevard (tools/reality/sources/
corniche_row.jpeg; seen from the north, so east is on the left). Its five
buildings, east to west:

- a blue glass office tower: curtain wall, light grey slab edges on its
  east part, grey pilasters standing above the roof, a band of dark
  louvres up its middle framed by grey boxes, a louvred screen on the roof,
  a blue canopy; on the ground floor hoardings printed with leaves and a
  glazed entrance;
- a white streamline building rounding the corner of rue du Cimetière:
  ribbon windows between string courses, its top floor set back under a
  curved canopy; a dark café front with its terrace on the ground floor;
- a beige building with loggias and white balustrades, its ground floor a
  bright yellow concrete frame, empty (building works);
- a weathered cream building: stained render, windows with roller shutters
  and grilles, two big white-framed glazed bays, red-framed empty openings
  and a granite entrance below;
- a cream building with the HESTIA SMART DESIGNS shop: dark glass between
  marble piers.

A corrugated metal hoarding stands on the sidewalk in front of the works,
with a parking sign. The picture's five buildings are about 80 m long and
the marked areas about 380 m: the rest of the row is variants of them
(colors, floors, shops); the picture's five come first, in its order, from
the corner building. The map's two streets crossing the areas toward
the south stay open (the traffic uses them).

The ground floor textures come from the picture (leaf hoardings, granite,
marble); the letters are drawn with PIL first:

    python3 tools/build_corniche_row.py --prep assets/corniche_row_parts
    blender -b --python tools/build_corniche_row.py -- assets/corniche_row.glb assets/corniche_row_parts

Writes <out>.glb (meters, origin on the ground at game (ORIGIN_X, ORIGIN_Z),
Blender x = game x, Blender y = -game z), <out>.json (the city buildings it
replaces) and <out>.props.json (its palms).
"""
import sys, os, math, json
import numpy as np

PICTURE = os.path.abspath('tools/reality/sources/corniche_row.jpeg')
# Crops of the picture (left, top, right, bottom, full size 2752 x 1536)
CROPS = {
    'leaves': (262, 1252, 340, 1345),      # printed hoarding, clear of the cars, palms, lamp post and people in front
    'granite': (2015, 1222, 2270, 1290),   # the entrance's granite cladding
    'marble': (2434, 1095, 2486, 1380),    # HESTIA's marble pier
}

if sys.argv[1:2] == ['--prep']:
    from PIL import Image, ImageDraw, ImageFont
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    pic = Image.open(PICTURE).convert('RGB')
    for name, box in CROPS.items():
        pic.crop(box).save(f'{out}/{name}.png')
    bold = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    # HESTIA / SMART DESIGNS: white letters on transparent, 4 x 1.2 m
    img = Image.new('RGBA', (1024, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    big, small = ImageFont.truetype(bold, 150), ImageFont.truetype(bold, 52)
    for text, font, y, spacing in (('HESTIA', big, 20, 34), ('SMART DESIGNS', small, 212, 10)):
        w = sum(d.textlength(c, font=font) for c in text) + spacing * (len(text) - 1)
        x = (1024 - w) / 2
        for c in text:
            d.text((x, y), c, font=font, fill=(245, 245, 245, 255))
            x += d.textlength(c, font=font) + spacing
    img.save(f'{out}/hestia.png')
    # Parking sign: white P on blue
    img = Image.new('RGB', (128, 128), (20, 70, 170))
    d = ImageDraw.Draw(img)
    d.rectangle((4, 4, 123, 123), outline=(240, 240, 240), width=5)
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 96)
    d.text((64, 66), 'P', font=f, fill=(245, 245, 245), anchor='mm')
    img.save(f'{out}/parking.png')
    # Signs of the corner block (corniche_very.jpeg): white letters on dark or
    # colored boards, drawn (palms stand in front of them on the picture)
    def board(name, size, bg, text, fg, font_px, bold_font=True, extra=None):
        img = Image.new('RGB', size, bg)
        d = ImageDraw.Draw(img)
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold_font else bold, font_px)
        d.text((size[0] / 2, size[1] / 2), text, font=f, fill=fg, anchor='mm')
        if extra: extra(d)
        img.save(f'{out}/{name}.png')
    board('very', (256, 96), (24, 24, 26), 'Very', (245, 245, 245), 64)
    board('garmet', (512, 96), (14, 14, 16), 'GARMET', (236, 236, 236), 60)
    board('pharma', (512, 96), (18, 140, 70), 'PHARMACIE', (250, 250, 250), 56)
    board('tele', (512, 96), (22, 60, 150), 'TELIAUGI', (250, 250, 250), 56)
    def ggsur(d):
        d.rectangle((118, 22, 142, 74), fill=(232, 150, 40))
    board('ggsur', (256, 96), (246, 246, 246), 'GG  SUR', (30, 60, 150), 60, extra=ggsur)
    def bank(d):
        d.ellipse((232, 8, 280, 56), outline=(250, 250, 250), width=6)
        d.rectangle((40, 66, 472, 80), fill=(70, 120, 210))
    board('bank', (512, 96), (24, 80, 175), '', (250, 250, 250), 40, extra=bank)
    img = Image.new('RGB', (96, 96), (250, 250, 250))
    d = ImageDraw.Draw(img)
    d.rectangle((36, 8, 60, 88), fill=(30, 170, 70)); d.rectangle((8, 36, 88, 60), fill=(30, 170, 70))
    img.save(f'{out}/cross.png')
    # the bank's stone entrance panel with its diamond (cut from the picture)
    pic2 = Image.open(os.path.abspath('tools/reality/sources/corniche_very.jpeg')).convert('RGB')
    pic2.crop((1488, 1326, 1572, 1410)).save(f'{out}/diamond.png')
    print('prepared', out)
    sys.exit()

import bpy, bmesh
from mathutils import Vector

out, PARTS = sys.argv[sys.argv.index('--') + 1:][:2]

# The building line (the sidewalk's back edge on the corniche's south side),
# game (x, z), read off the city tiles every 5 m
LINE = [(-1160, 23.6), (-1155, 24.8), (-1145, 27.2), (-1135, 29.4), (-1125, 31.8), (-1115, 34.0), (-1105, 36.2),
        (-1090, 39.6), (-1070, 44.6), (-1060, 46.8), (-1055, 48.0), (-1030, 53.6), (-1020, 56.0), (-1010, 58.2),
        (-1005, 59.4), (-995, 63.8), (-985, 67.0), (-975, 69.4), (-965, 71.6), (-955, 72.4), (-945, 73.2),
        (-935, 75.4), (-925, 77.8), (-915, 79.6), (-905, 81.4), (-895, 82.0), (-880, 82.0), (-860, 81.6),
        (-845, 82.4), (-835, 81.6), (-825, 80.8), (-815, 79.4), (-805, 77.8), (-795, 77.2), (-785, 76.6),
        (-775, 76.0), (-765, 75.4), (-755, 75.0), (-745, 75.4), (-735, 75.3), (-725, 74.9), (-715, 74.5),
        (-705, 74.0), (-697, 73.6)]
# The gap of rue du Cimetière (not a street on the map): a sliver of the map
# building behind stands in it, welded to it (its parapet showed in the air);
# every face in the gap goes
CIMETIERE_GAP = [(-967.0, 70.0), (-947.5, 72.5), (-947.5, 92.0), (-967.0, 92.0)]
# The map's Marina Center, replaced too (the row starts at the corner building)
MARINA_CENTER = [(-754.6, 77.0), (-754.5, 90.5), (-721.5, 88.8), (-721.2, 94.5), (-698.1, 91.8), (-697.0, 74.0)]
DEPTH = 15.0                                  # m, front to back
ORIGIN_X, ORIGIN_Z = -945.0, 73.2

bpy.ops.wm.read_factory_settings(use_empty=True)
RNG = np.random.default_rng(31)


def line_z(x):
    xs, zs = zip(*LINE)
    return float(np.interp(x, xs, zs))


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


def load(name):
    img = bpy.data.images.load(os.path.abspath(f'{PARTS}/{name}.png'))
    img.pack()
    return img


def render_tex(color, n=512, streaks=0.05, blotch=0.04, stain=None, stain_rgb=(0.55, 0.47, 0.32)):
    """Render: grey streaks running down, blotches; stain: the weathered
    cream's ochre runs and patches, as on the picture."""
    g = grain(n)
    lanes = noise(1, n, 24)[0][None, :] * np.ones((n, 1))
    run = np.clip(lanes - 0.62, 0, 1) * 3 * (0.4 + 0.6 * noise(n, n, 3))
    v = 1.0 + 0.04 * (g - 0.5) - streaks * run - blotch * np.clip(noise(n, n, 10) - 0.55, 0, 1) * 2
    rgb = np.stack([v * color[0], v * color[1], v * color[2]], -1)
    if stain:
        drip = np.clip(noise(1, n, 40)[0][None, :] * np.ones((n, 1)) - 0.55, 0, 1) * 2.2 * (0.3 + 0.7 * noise(n, n, 5))
        patch = np.clip(noise(n, n, 7) - 0.6, 0, 1) * 2.5
        k = np.clip(stain * (drip + patch), 0, 0.8)[..., None]
        rgb = rgb * (1 - k) + np.array(stain_rgb) * k
    return rgb


def window_tex(shutter=0.0, grille=False, w=128, h=160, panes=2):
    """Window: dark glass, white aluminium frame, mullions; shutter: the part
    covered by a roller shutter (beige slats); grille: a white lattice."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array([0.14, 0.18, 0.24]) * (0.75 + 0.5 * yy[..., None]) + 0.03 * RNG.random((h, w, 1))
    rgb += 0.08 * (np.sin(xx * 6 + yy * 5) > 0.7)[..., None]
    if grille:
        lat = (np.abs(((xx * 8 + yy * 10) % 1) - 0.5) < 0.07) | (np.abs(((xx * 8 - yy * 10) % 1) - 0.5) < 0.07)
        rgb[lat] = (0.9, 0.9, 0.88)
    if shutter:
        sh = yy > 1 - shutter
        rgb[sh] = np.array([0.80, 0.77, 0.70]) * (0.9 + 0.1 * ((yy[sh] * 70) % 1 < 0.5))[..., None]
    frame = (xx < 0.05) | (xx > 0.95) | (yy < 0.05) | (yy > 0.95)
    for k in range(1, panes):
        frame |= np.abs(xx - k / panes) < 0.02
    rgb[frame] = (0.92, 0.92, 0.91)
    return rgb


def ribbon_tex(w=512, h=128, panes=6):
    """Ribbon window of the streamline building, ~6 m x 1.5 m: white frames,
    dark panes, some with light curtains."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array([0.16, 0.19, 0.23]) * (0.8 + 0.4 * yy[..., None]) + 0.03 * RNG.random((h, w, 1))
    cell = np.floor(xx * panes).astype(int)
    curtain = RNG.random(panes + 1) < 0.35
    rgb[curtain[cell]] = rgb[curtain[cell]] * 0.3 + np.array([0.75, 0.74, 0.70]) * 0.7
    frame = ((xx * panes) % 1 < 0.06) | ((xx * panes) % 1 > 0.94) | (yy < 0.07) | (yy > 0.93)
    rgb[frame] = (0.95, 0.95, 0.94)
    return rgb


def curtain_tex(w=512, h=512, cols=4, rows=4, color=(0.20, 0.34, 0.52)):
    """Curtain wall, one tile 6 m x 6.6 m: blue reflective glass, thin dark
    mullions, the sky's reflection brighter at the top, a few open vents."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array(color) * (0.6 + 0.6 * yy[..., None]) + 0.04 * RNG.random((h, w, 1))
    rgb += 0.10 * (np.sin(xx * 3.5 + yy * 6.5) > 0.55)[..., None]
    cell = (np.floor(xx * cols) + np.floor(yy * rows)) % 3 == 0
    rgb[cell] *= 0.88
    mull = ((xx * cols) % 1 < 0.025) | ((yy * rows) % 1 < 0.025)
    rgb[mull] = (0.22, 0.27, 0.33)
    return rgb


def louver_tex(w=256, h=256):
    """Dark grey horizontal louvres over glass, 3 m x 3 m."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    slat = ((yy * 20) % 1) < 0.55
    rgb = np.where(slat[..., None], np.array([0.17, 0.18, 0.19]) * (0.9 + 0.2 * ((yy * 20) % 1))[..., None],
                   np.array([0.10, 0.14, 0.19]))
    rgb[(xx * 2) % 1 < 0.02] = (0.3, 0.32, 0.34)
    return rgb


def corrugated_tex(w=256, h=128):
    """Corrugated metal hoarding, 4 m x 2.6 m: grey vertical ribs."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rib = 0.5 + 0.5 * np.sin(xx * 2 * math.pi * 26)
    v = 0.62 + 0.12 * rib + 0.04 * (grain(h, w) - 0.5)
    rgb = np.stack([v * 0.98, v, v * 1.02], -1)
    rgb[(xx * 4) % 1 < 0.008] *= 0.7              # panel joints
    return rgb


def shop_tex(w=256, h=192, tint=(0.08, 0.10, 0.12)):
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array(tint) * (0.8 + 0.5 * yy[..., None]) + 0.05 * noise(h, w, 6)[..., None]
    rgb += 0.07 * (np.sin(xx * 5 + yy * 3) > 0.75)[..., None]
    frame = (xx < 0.015) | (xx > 0.985) | (yy < 0.02) | (yy > 0.98)
    rgb[frame] = (0.22, 0.23, 0.24)
    return rgb


def bays_tex(w=256, h=384):
    """Big glazed bay of the weathered building: white frames in a grid
    (4 columns, 6 rows), pale reflecting panes, some milky."""
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    cx, cy = np.floor(xx * 4).astype(int), np.floor(yy * 6).astype(int)
    milky = RNG.random((7, 5)) < 0.3
    rgb = np.array([0.55, 0.62, 0.70]) * (0.75 + 0.4 * yy[..., None]) + 0.04 * RNG.random((h, w, 1))
    rgb[milky[cy, cx]] = rgb[milky[cy, cx]] * 0.4 + 0.55
    frame = ((xx * 4) % 1 < 0.05) | ((xx * 4) % 1 > 0.95) | ((yy * 6) % 1 < 0.05) | ((yy * 6) % 1 > 0.95)
    rgb[frame] = (0.95, 0.95, 0.95)
    return rgb


def mat(name, color, rough, metal=0.0, tex=None, decal=False, alpha=None, cutout=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not (decal or alpha is not None or cutout)
    nodes = m.node_tree.nodes
    b = nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if alpha is not None:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    if tex is not None:
        t = nodes.new('ShaderNodeTexImage')
        t.image = tex
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if cutout:                                       # letters: alpha 0 / 1, exported as MASK
            r = nodes.new('ShaderNodeMath')
            r.operation = 'ROUND'
            m.node_tree.links.new(t.outputs['Alpha'], r.inputs[0])
            m.node_tree.links.new(r.outputs[0], b.inputs['Alpha'])
    return m


TEX_SIZE = {}                 # key -> (u, v) meters of its texture
MATS = {}
meshes = {}


def add_mat(key, size, *a, **k):
    MATS[key] = mat('cr_' + key, *a, **k)
    meshes[key] = bmesh.new()
    if size: TEX_SIZE[key] = size


WHITE = (0.94, 0.94, 0.93)
add_mat('white', (6, 6), (1, 1, 1), 0.85, tex=image('cr_white', render_tex(WHITE, streaks=0.03)))
add_mat('slab', (4, 4), (1, 1, 1), 0.8, tex=image('cr_slab', render_tex((0.90, 0.90, 0.89), 256, streaks=0.02)))
add_mat('grey', (4, 4), (1, 1, 1), 0.7, tex=image('cr_grey', render_tex((0.74, 0.74, 0.73), 256, streaks=0.02)))
add_mat('dark', None, (0.10, 0.11, 0.12), 0.6)
add_mat('black', None, (0.04, 0.04, 0.045), 0.5)
add_mat('steel', None, (0.16, 0.26, 0.55), 0.5, 0.2)
add_mat('curtain', (6, 6.6), (1, 1, 1), 0.06, 0.6, tex=image('cr_curtain', curtain_tex()))
add_mat('curtain2', (6, 6.6), (1, 1, 1), 0.06, 0.6, tex=image('cr_curtain2', curtain_tex(color=(0.24, 0.30, 0.36))))
add_mat('louver', (3, 3), (1, 1, 1), 0.5, 0.3, tex=image('cr_louver', louver_tex()))
add_mat('ribbon', None, (1, 1, 1), 0.2, 0.3, tex=image('cr_ribbon', ribbon_tex()), decal=True)
add_mat('window', None, (1, 1, 1), 0.2, 0.3, tex=image('cr_window', window_tex()), decal=True)
add_mat('shutter', None, (1, 1, 1), 0.4, 0.1, tex=image('cr_shutter', window_tex(0.55)), decal=True)
add_mat('shut_full', None, (1, 1, 1), 0.5, 0.1, tex=image('cr_shut_full', window_tex(0.92)), decal=True)
add_mat('grille', None, (1, 1, 1), 0.4, 0.2, tex=image('cr_grille', window_tex(0.0, True)), decal=True)
add_mat('bays', None, (1, 1, 1), 0.1, 0.3, tex=image('cr_bays', bays_tex()), decal=True)
add_mat('shop', None, (1, 1, 1), 0.15, 0.4, tex=image('cr_shop', shop_tex()), decal=True)
add_mat('cafe', None, (1, 1, 1), 0.2, 0.3, tex=image('cr_cafe', shop_tex(tint=(0.13, 0.12, 0.11))), decal=True)
add_mat('leaves', (1.6, 1.9), (1, 1, 1), 0.8, tex=load('leaves'), decal=True)
add_mat('granite', (2.5, 0.65), (1, 1, 1), 0.5, tex=load('granite'))
add_mat('marble', (0.6, 3.3), (1, 1, 1), 0.4, tex=load('marble'))
add_mat('hestia', None, (1, 1, 1), 0.4, tex=load('hestia'), cutout=True)
add_mat('parking', None, (1, 1, 1), 0.5, tex=load('parking'), decal=True)
add_mat('corrugated', (4, 2.6), (1, 1, 1), 0.45, 0.6, tex=image('cr_corrugated', corrugated_tex()))
add_mat('yellow', (4, 4), (1, 1, 1), 0.7, tex=image('cr_yellow', render_tex((0.93, 0.78, 0.08), 256, streaks=0.02)))
add_mat('redframe', (4, 4), (1, 1, 1), 0.7, tex=image('cr_redframe', render_tex((0.66, 0.28, 0.22), 256, streaks=0.02)))
add_mat('roof', (6, 6), (1, 1, 1), 0.95, tex=image('cr_roof', render_tex((0.60, 0.59, 0.57), 256)))
add_mat('railing', None, (0.95, 0.95, 0.94), 0.5)
add_mat('wood', None, (0.55, 0.38, 0.22), 0.7)
add_mat('metal', None, (0.55, 0.56, 0.57), 0.4, 0.7)
add_mat('plant', None, (0.16, 0.30, 0.12), 0.9)
add_mat('stucco', (3, 3), (1, 1, 1), 0.9, tex=image('cr_stucco', render_tex((0.66, 0.58, 0.47), 256, streaks=0.08, blotch=0.1)))
add_mat('soil', None, (0.25, 0.20, 0.15), 0.95)
add_mat('stone', (3, 3), (1, 1, 1), 0.7, tex=image('cr_stone', render_tex((0.80, 0.72, 0.62), 256, streaks=0.04, blotch=0.12, stain=0.35)))
add_mat('woodcarve', None, (1, 1, 1), 0.6, tex=image('cr_woodcarve', window_tex(0.0, True, panes=1) * np.array([0.45, 0.32, 0.22]) / 0.9), decal=True)
for name in ('very', 'garmet', 'pharma', 'tele', 'ggsur', 'bank', 'cross', 'diamond'):
    add_mat(name, None, (1, 1, 1), 0.5, tex=load(name), decal=True)
# renders of the variants, made once per color
RENDERS = {}


def render_key(color, stain=None, grey=False):
    key = 'r_%02x%02x%02x%s%s' % (tuple(int(c * 255) for c in color) + ('s' if stain else '', 'g' if grey else ''))
    if key not in MATS:
        add_mat(key, (6, 6), (1, 1, 1), 0.85, tex=image('cr_' + key, render_tex(
            color, streaks=0.06 if stain else 0.04, stain=stain, stain_rgb=(0.48, 0.48, 0.46) if grey else (0.55, 0.47, 0.32))))
    return key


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


def cylinder(key, base, r, h, n=12):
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
    d out of the wall. Built from two points of the model's frame."""
    def __init__(self, a, b):
        self.a = a.copy()
        self.t = b - a
        self.t.z = 0
        self.W = self.t.length
        self.t.normalize()
        self.n = Vector((self.t.y, -self.t.x, 0))        # outward with the viewer's left on the left

    def p(self, s, h, d=0.0):
        return self.a + self.t * s + UP * h + self.n * d

    def box(self, key, s0, s1, h0, h1, d0, d1):
        box(key, self.p(s0, h0, d0), self.t * (s1 - s0), self.n * (d1 - d0), UP * (h1 - h0))

    def pic(self, key, s0, s1, h0, h1, d=0.012, uv=ONE):
        quad(key, self.p(s0, h0, d), self.p(s1, h0, d), self.p(s1, h1, d), self.p(s0, h1, d), uv)

    def tiled(self, key, s0, s1, h0, h1, d=0.0, size=None):
        su, sv = size or TEX_SIZE[key]
        self.pic(key, s0, s1, h0, h1, d, uv=((s0 / su, h0 / sv), (s1 / su, h0 / sv), (s1 / su, h1 / sv), (s0 / su, h1 / sv)))

    def window(self, s, h, w=1.2, ht=1.4, key='window', d=0.0, sill='slab'):
        self.box(sill, s - w / 2 - 0.08, s + w / 2 + 0.08, h - 0.10, h, d - 0.02, d + 0.08)
        self.pic(key, s - w / 2, s + w / 2, h, h + ht, d=d + 0.015)


def wall(face, key, s0, s1, h0, h1):
    face.box(key, s0, s1, h0, h1, -0.3, 0.0)


# --- One building: its block and simple sides ---------------------------------------------
class Lot:
    """A building of the row: from game x0 (west) to x1 (east) on the
    building line, DEPTH deep; its front seen from the boulevard."""
    def __init__(self, x0, x1, top):
        self.east, self.west = G(x1, line_z(x1)), G(x0, line_z(x0))
        self.front = Face(self.east, self.west)             # viewer on the corniche: east on the left
        n = self.front.n
        if n.y < 0: raise ValueError('front faces away from the boulevard')
        self.top = top
        back = -n * DEPTH
        self.corners = [self.east, self.west, self.west + back, self.east + back]
        self.front_edges = 1                      # the first edges of corners are the front (built by the style)
        self.x0, self.x1 = x0, x1

    def shell(self, key, sides_key=None, side_windows=False):
        """Back and sides (plain), roof and its parapet."""
        edges = list(zip(self.corners, self.corners[1:] + self.corners[:1]))
        for a, b in edges[self.front_edges:]:
            f = Face(a, b)
            wall(f, sides_key or key, 0, f.W, 0, self.top)
            if side_windows:
                for k in range(1, int((self.top - 5) // 3.1)):
                    for s in np.arange(2.5, f.W - 2, 3.4):
                        f.window(s, 4.5 + (k - 1) * 3.1 + 0.9, w=1.0, ht=1.3, key='shutter' if (k + int(s)) % 3 == 0 else 'window')
        bm = meshes['roof']
        f = bm.faces.new([bm.verts.new(p + UP * (self.top - 0.02)) for p in self.corners])
        f.normal_update()
        if f.normal.z < 0: f.normal_flip()
        for a, b in zip(self.corners, self.corners[1:] + self.corners[:1]):
            fa = Face(a, b)
            fa.box(key, 0, fa.W, self.top, self.top + 0.9, -0.25, 0.0)

    def footprint(self):
        return [[round(p.x + ORIGIN_X, 2), round(-p.y + ORIGIN_Z, 2)] for p in self.corners]


LOTS = []
PALMS = []


def shops(face, s0, s1, key='shop', fascia='grey', h=4.5, pier='grey'):
    n = max(1, round((s1 - s0) / 4.5))
    step = (s1 - s0) / n
    face.box(fascia, s0, s1, h - 0.9, h, -0.3, 0.12)
    for i in range(n + 1):
        s = s0 + i * step
        face.box(pier, max(s0, s - 0.3), min(s1, s + 0.3), 0, h - 0.9, -0.3, 0.05)
    for i in range(n):
        face.pic(key, s0 + i * step + 0.3, s0 + (i + 1) * step - 0.3, 0.05, h - 0.9, d=-0.25)
    face.box('dark', s0, s1, 0, h - 0.9, -0.6, -0.3)


# --- 1. Blue glass office tower ---------------------------------------------------------------
def glass_tower(x0, x1, floors=8, glass='curtain', hoarding=True):
    G0, FL = 5.0, 3.3
    top = G0 + floors * FL
    lot = Lot(x0, x1, top)
    f = lot.front
    W = f.W
    # curtain wall over the whole front, the ground floor under it
    f.box('dark', 0, W, G0, top, -0.3, -0.05)
    f.tiled(glass, 0, W, G0, top, d=0.0)
    # east part: light grey slab edges every floor, and its corner pier
    E1 = 0.3 * W
    for k in range(floors + 1):
        h = G0 + k * FL
        f.box('grey', 0, E1, h - 0.35, h, 0, 0.45)
    f.box('grey', E1 - 0.5, E1, G0, top - FL, 0, 0.5)
    # pilasters standing above the roof with their caps
    for s in (0.36 * W, 0.93 * W):
        f.box('grey', s - 0.3, s + 0.3, G0 + FL, top + 1.2, 0, 0.35)
        f.box('grey', s - 0.8, s + 0.8, top + 1.2, top + 3.4, -0.2, 0.5)
    # middle: a band of dark louvres, framed by grey boxes on floors 3 to 6
    M0, M1 = 0.46 * W, 0.62 * W
    f.tiled('louver', M0, M1, G0 + FL, top - 0.5, d=0.18)
    for s0, s1 in ((0.39 * W, M0), (M1, 0.70 * W)):
        h0, h1 = G0 + 2 * FL, G0 + 6 * FL
        f.box('grey', s0 - 0.35, s0, h0, h1, 0, 0.45)
        f.box('grey', s1, s1 + 0.35, h0, h1, 0, 0.45)
        f.box('grey', s0 - 0.35, s1 + 0.35, h1, h1 + 0.35, 0, 0.45)
        f.box('grey', s0 - 0.35, s1 + 0.35, h0 - 0.35, h0, 0, 0.45)
        for k in range(3, 6):
            f.box('white', s0, s1, G0 + k * FL - 0.5, G0 + k * FL + 0.4, 0.05, 0.3)   # white spandrels
    f.box('grey', 0.75 * W, 0.98 * W, G0 + 6 * FL, G0 + 6 * FL + 0.35, 0, 0.45)
    f.box('grey', 0.75 * W, 0.75 * W + 0.35, G0 + 2 * FL, G0 + 6 * FL, 0, 0.45)
    # roof: louvred screen over the middle, blue canopy at the east corner
    f.box('black', 0.40 * W, 0.62 * W, top, top + 2.6, -3.0, -0.2)
    f.tiled('louver', 0.40 * W, 0.62 * W, top + 0.1, top + 2.5, d=-0.18)
    f.box('steel', -0.5, 0.12 * W, top + 1.3, top + 1.5, -3.0, 1.2)
    # ground floor: grey corner pier, leaf hoardings, a glazed entrance
    f.box('grey', 0, 0.06 * W, 0, G0, -0.3, 0.3)
    f.box('slab', 0, W, G0 - 0.6, G0, -0.3, 0.25)
    shopping = (0.06 * W, 0.62 * W) if hoarding else (0.06 * W, 0.98 * W)
    if hoarding:
        f.box('white', 0.06 * W, 0.62 * W, 0, G0 - 0.6, -0.3, 0.0)
        f.tiled('leaves', 0.08 * W, 0.60 * W, 0.4, G0 - 1.0, d=0.03)
        f.box('dark', 0.62 * W, 0.66 * W, 0, G0 - 0.6, -0.3, 0.1)
        f.box('black', 0.66 * W, 0.80 * W, 0, G0 - 0.6, -0.6, -0.4)
        f.pic('shop', 0.67 * W, 0.79 * W, 0.05, G0 - 0.7, d=-0.35)
        for s in np.linspace(0.67 * W, 0.79 * W, 5):
            f.box('slab', s - 0.04, s + 0.04, 0, G0 - 0.6, -0.36, -0.3)                 # glazing bars
        f.box('white', 0.80 * W, 0.98 * W, 0, G0 - 0.6, -0.3, 0.0)
        f.tiled('leaves', 0.81 * W, 0.97 * W, 0.4, G0 - 1.0, d=0.03)
    else:
        shops(f, *shopping)
    lot.shell('grey', sides_key='white')
    LOTS.append(lot)
    for s in (0.2 * W, 0.55 * W):
        PALMS.append(('palm_free', f.p(s, 0, 2.0)))
    return lot


# --- 2. White streamline corner building ---------------------------------------------------
def streamline(x0, x1, floors=6, color=WHITE, corner_west=True, cafe=True):
    G0, FL = 4.5, 3.2
    top = G0 + floors * FL + 3.0                 # and its set-back top floor
    lot = Lot(x0, x1, top - 3.0)
    f = lot.front
    W = f.W
    key = render_key(color)
    R = 5.0 if corner_west else 0.0
    straight = W - R
    wall(f, key, 0, straight, G0, top - 3.0)
    # the rounded corner: a quarter round to the west side, in segments
    arcs = []
    if R:
        c = f.p(straight, 0, -R)                 # the arc's centre, R behind the front
        side = -f.n                              # along the west side, toward the back
        n = 6
        for i in range(n):
            a0, a1 = math.pi / 2 * i / n, math.pi / 2 * (i + 1) / n
            pa = c + (f.n * math.cos(a0) + f.t * math.sin(a0)) * R
            pb = c + (f.n * math.cos(a1) + f.t * math.sin(a1)) * R
            arcs.append(Face(pa, pb))
    faces = [(f, 0, straight)] + [(a, 0, a.W) for a in arcs]
    for face, s0, s1 in faces:
        if face is not f: wall(face, key, s0, s1, G0, top - 3.0)
        for k in range(floors + 1):
            h = G0 + k * FL
            face.box('slab', s0 - 0.02, s1 + 0.02, h - 0.12, h + 0.12, 0, 0.32)          # string courses
        for k in range(floors):
            h = G0 + k * FL + 1.0
            n_ = max(1, round((s1 - s0) / 6.0))
            for j in range(n_):
                a, b = s0 + (s1 - s0) * j / n_ + 0.25, s0 + (s1 - s0) * (j + 1) / n_ - 0.25
                face.pic('ribbon', a, b, h, h + 1.5, d=0.015, uv=((0, 0), ((b - a) / 6, 0), ((b - a) / 6, 1), (0, 1)))
                face.box('slab', a, b, h - 0.08, h, 0, 0.12)
    # set-back top floor and its curved canopy
    hb = G0 + floors * FL
    f.box(key, 0.04 * W, straight - 0.5, hb, top, -2.5, -2.2)
    for s in np.arange(0.1 * W, straight - 1.5, 3.0):
        f.window(s + 0.8, hb + 0.9, w=1.4, ht=1.4, d=-2.2)
    f.box('slab', 0.02 * W, straight + 0.3, top, top + 0.3, -3.0, 0.35)
    f.box('railing', 0, straight, hb, hb + 1.0, 0.25, 0.32)
    for a in arcs:
        a.box('slab', 0, a.W, top, top + 0.3, -0.2, 0.35)
        a.box('railing', 0, a.W, hb, hb + 1.0, 0.25, 0.32)
    # ground floor: dark café front, its awning line, the terrace
    if cafe:
        f.box('black', 0, straight, G0 - 1.2, G0, -0.3, 0.2)
        f.box('slab', 0, straight, G0 - 1.25, G0 - 1.15, 0.2, 1.4)                  # thin awning
        f.box('black', 0, straight, 0, G0 - 1.2, -0.6, -0.3)
        f.pic('cafe', 0.2, straight - 0.2, 0.05, G0 - 1.3, d=-0.25)
        for s in np.arange(1.5, straight - 1, 2.4):                                   # terrace tables, chairs
            p = f.p(s, 0, 1.6)
            cylinder('metal', p, 0.04, 0.72, 6)
            cylinder('black', p + UP * 0.72, 0.35, 0.03, 12)
            for ds in (-0.55, 0.55):
                q = f.p(s + ds, 0, 1.6)
                box('wood', q - Vector((0.2, 0.2, 0)), Vector((0.4, 0, 0)), Vector((0, 0.4, 0)), UP * 0.45)
                box('wood', q - Vector((0.2, 0.2, -0.45)) + f.n * 0.0, Vector((0.4, 0, 0)), Vector((0, 0.06, 0)), UP * 0.45)
    else:
        shops(f, 0, straight, fascia='black')
    for a in arcs:
        a.box('black', 0, a.W, G0 - 1.2, G0, -0.3, 0.2)
        a.pic('cafe' if cafe else 'shop', 0, a.W, 0.05, G0 - 1.3, d=-0.25)
        a.box('black', 0, a.W, 0, G0 - 1.2, -0.6, -0.3)
    # the block behind the rounded corner
    e, w_, wb, eb = lot.corners
    if R:
        lot.corners = [e, f.p(straight, 0, 0)] + [a.p(a.W, 0, 0) for a in arcs] + [wb, eb]
        lot.front_edges = 1 + len(arcs)
    lot.shell(key)
    LOTS.append(lot)
    PALMS.append(('palm_free', f.p(-0.6, 0, 2.2)))
    return lot


# --- 3. Beige building with loggias, its ground floor under works ---------------------------
def loggias(x0, x1, floors=6, color=(0.92, 0.84, 0.62), works=True):
    G0, FL = 4.5, 3.1
    top = G0 + floors * FL + 1.0
    lot = Lot(x0, x1, top)
    f = lot.front
    W = f.W
    key = render_key(color, stain=0.25)
    cols = [(0.06 * W, 0.47 * W), (0.53 * W, 0.94 * W)] if W > 12 else [(0.1 * W, 0.9 * W)]
    # the front in pieces around the loggias: piers between the columns, the
    # attic, then per floor either a wall with windows or an open loggia
    edges = [0.0] + [v for c in cols for v in c] + [W]
    for a, b in zip(edges[0::2], edges[1::2]):
        wall(f, key, a, b, G0, top)
    wall(f, key, 0, W, G0 + floors * FL, top)
    for k in range(floors):
        h = G0 + k * FL
        for c, (s0, s1) in enumerate(cols):
            if (k + c) % 3 == 2:                                     # a plain row of windows
                wall(f, key, s0, s1, h, h + FL)
                f.window((s0 + s1) / 2 - 1.0, h + 0.9, key='shutter')
                f.window((s0 + s1) / 2 + 1.2, h + 0.9, w=0.8, key='grille')
                continue
            # loggia: recess 1.6 m deep, its back wall and window, its sides,
            # the lintel over it, white balustrade along its front
            f.box(key, s0, s1, h, h + FL, -1.9, -1.6)
            f.window((s0 + s1) / 2, h + 0.4, w=(s1 - s0) * 0.55, ht=2.0, key='grille' if k % 2 else 'window', d=-1.6)
            f.box(key, s0, s0 + 0.2, h, h + FL, -1.6, -0.3)
            f.box(key, s1 - 0.2, s1, h, h + FL, -1.6, -0.3)
            f.box(key, s0, s1, h + FL - 0.45, h + FL, -1.6, 0.0)
            f.box('slab', s0, s1, h - 0.1, h + 0.12, -1.6, 0.1)
            f.box('railing', s0, s1, h + 0.88, h + 1.0, -0.1, 0.06)
            f.box('railing', s0, s1, h + 0.1, h + 0.2, -0.1, 0.06)
            for s in np.arange(s0 + 0.12, s1, 0.24):
                f.box('railing', s - 0.04, s + 0.04, h + 0.2, h + 0.88, -0.07, 0.03)
    if works:
        # the ground floor: a bright yellow concrete frame, empty behind it
        f.box('dark', 0, W, 0, G0, -4.0, -3.7)
        f.box('yellow', 0, W, G0 - 1.1, G0, -0.3, 0.1)
        f.box('yellow', 0, W, 2.0, 2.4, -0.3, 0.1)
        for s in np.linspace(0, W, max(2, round(W / 5)) + 1):
            f.box('yellow', max(0, s - 0.35), min(W, s + 0.35), 0, G0, -0.3, 0.1)
        f.box('redframe', 0, W, 1.95, 2.0, -3.7, -0.3)
    else:
        shops(f, 0, W)
    lot.shell(key)
    LOTS.append(lot)
    return lot


# --- 4. Weathered cream building: shutters, big glazed bays, granite entrance --------------
def weathered(x0, x1, floors=7, color=(0.93, 0.89, 0.78), bays=True, works=False):
    G0, FL = 4.5, 3.1
    top = G0 + floors * FL
    lot = Lot(x0, x1, top)
    f = lot.front
    W = f.W
    key = render_key(color, stain=0.55)
    wall(f, key, 0, W, G0, top)
    B0, B1 = (0.55 * W, 0.92 * W) if bays else (W, W)
    kinds = ['shutter', 'window', 'shut_full', 'grille', 'shutter', 'window', 'shutter']
    for k in range(floors):
        h = G0 + k * FL + 0.9
        for i, s in enumerate(np.arange(1.8, B0 - 1.0, 3.2)):
            f.window(s, h, w=1.1, ht=1.4, key=kinds[(k * 3 + i) % len(kinds)])
            f.box(key, s - 0.68, s + 0.68, h + 1.4, h + 1.55, 0, 0.12)                  # lintel
    if bays:
        for h0, h1 in ((G0 + 0.5, G0 + 3 * FL + 0.4), (G0 + 3 * FL + 1.2, G0 + 6 * FL + 0.8)):
            f.box(key, B0 - 0.45, B1 + 0.45, h0 - 0.45, h1 + 0.45, 0, 0.35)          # the frame stands out
            f.box('dark', B0, B1, h0, h1, -0.2, 0.36)
            f.pic('bays', B0, B1, h0, h1, d=0.37)
        f.window((B0 + B1) / 2, top - 2.0, w=1.4, ht=1.2, key='shutter')
    # ground floor
    f.box(key, 0, W, G0 - 1.0, G0, -0.3, 0.1)
    if works:
        f.box('dark', 0, 0.55 * W, 0, G0 - 1.0, -3.5, -3.2)
        for s0, s1 in ((0.02 * W, 0.26 * W), (0.29 * W, 0.53 * W)):              # red-framed empty openings
            f.box('redframe', s0, s1, G0 - 1.25, G0 - 1.0, -0.3, 0.12)
            f.box('redframe', s0, s0 + 0.25, 0, G0 - 1.0, -0.3, 0.12)
            f.box('redframe', s1 - 0.25, s1, 0, G0 - 1.0, -0.3, 0.12)
        f.box(key, 0.55 * W, 0.62 * W, 0, G0 - 1.0, -0.3, 0.05)
        e0 = 0.62 * W
    else:
        shops(f, 0, 0.62 * W)
        e0 = 0.62 * W
    # the granite-clad entrance, a glass door in a dark frame, small posters
    f.box('granite', e0, W, 0, G0 - 1.0, -0.3, 0.08)
    f.box('black', e0 + 0.12 * W, W - 0.1 * W, 0, G0 - 1.6, -0.1, 0.1)
    f.pic('shop', e0 + 0.13 * W, W - 0.11 * W, 0.05, G0 - 1.7, d=0.105)
    f.pic('window', W - 0.08 * W, W - 0.03 * W, 1.2, 2.4, d=0.09)
    lot.shell(key)
    LOTS.append(lot)
    return lot


# --- 5. Cream building with the HESTIA SMART DESIGNS shop ------------------------------------
def hestia(x0, x1, floors=7, color=(0.94, 0.91, 0.82), sign=True):
    G0, FL = 5.0, 3.1
    top = G0 + floors * FL
    lot = Lot(x0, x1, top)
    f = lot.front
    W = f.W
    key = render_key(color, stain=0.3)
    wall(f, key, 0, W, G0, top)
    for k in range(floors):
        h = G0 + k * FL + 0.9
        for i, s in enumerate(np.arange(2.0, W - 1.0, 3.3)):
            f.window(s, h, w=1.2, ht=1.4, key='shutter' if (k + i) % 2 else 'shut_full')
    # ground floor: marble piers, dark glass shop, its letters, a second glass bay
    f.box(key, 0, W, G0 - 0.6, G0, -0.3, 0.1)
    for s in (0.0, 0.33 * W, W - 0.9):
        f.box('marble', s, s + 0.9, 0, G0 - 0.6, -0.3, 0.12)
    f.box('black', 0.9, 0.33 * W, 0, G0 - 0.6, -0.5, -0.3)
    f.pic('shop', 0.95, 0.33 * W - 0.05, 0.05, G0 - 0.65, d=-0.28)
    f.box('black', 0.33 * W + 0.9, W - 0.9, 0, G0 - 0.6, -0.5, -0.3)
    f.pic('shop', 0.33 * W + 0.95, W - 0.95, 0.05, G0 - 0.65, d=-0.28)
    if sign:
        c = (0.33 * W + 0.9 + W - 0.9) / 2
        f.pic('hestia', c - 2.2, c + 2.2, G0 - 2.4, G0 - 1.1, d=-0.26)
    lot.shell(key)
    LOTS.append(lot)
    return lot


# --- 6. White residential block (corniche_very.jpeg, left) ---------------------------------
def residential(x0, x1, floors=7, color=(0.95, 0.95, 0.94), seed=0):
    """Weathered white render with grey stains: windows with roller shutters,
    lattice (claustra) panels beside some, a column of deep loggias with AC
    units, three deep vertical fins up the middle, a stepped attic; shops and
    a stone-framed residence door below."""
    G0, FL = 4.2, 3.1
    top = G0 + floors * FL
    lot = Lot(x0, x1, top)
    f = lot.front
    W = f.W
    key = render_key(color, stain=0.4, grey=True)
    rng = np.random.default_rng(seed + 5)
    L0, L1 = 0.18 * W, 0.34 * W                     # the loggia column
    F0, F1 = 0.40 * W, 0.56 * W                     # the fins
    wall(f, key, 0, L0, G0, top)
    wall(f, key, L1, W, G0, top)
    for k in range(floors):
        h = G0 + k * FL
        # loggia: recess, its window, a balcony slab, an AC unit
        f.box(key, L0, L1, h, h + FL, -1.5, -1.2)
        f.window((L0 + L1) / 2, h + 0.5, w=(L1 - L0) * 0.6, ht=1.9, key='window' if k % 2 else 'shutter', d=-1.2)
        f.box(key, L0, L1, h + FL - 0.4, h + FL, -1.5, 0.0)
        f.box('slab', L0, L1, h - 0.1, h + 0.1, -1.5, 0.15)
        f.box('railing', L0, L1, h + 0.9, h + 1.0, 0.1, 0.15)
        if rng.random() < 0.6:
            f.box('slab', L1 - 1.3, L1 - 0.5, h + 1.6, h + 2.2, -1.2, -0.9)     # AC unit
        # windows elsewhere
        for i, sx in enumerate(list(np.arange(1.0, L0 - 0.6, 2.2)) + list(np.arange(F1 + 1.2, W - 0.8, 2.4))):
            kind = ['shutter', 'shut_full', 'window', 'shutter'][(i + k + seed) % 4]
            f.window(sx, h + 0.9, w=1.1, ht=1.4, key=kind)
            if (i + k) % 5 == 0:
                f.pic('grille', sx + 0.7, sx + 1.3, h + 0.6, h + 2.1, d=0.02)                 # claustra
        if k >= 1:
            f.window((F0 + F1) / 2, h + 0.9, w=0.7, ht=1.2, key='window')
    for s0 in np.linspace(F0, F1 - 0.5, 3):                                             # deep fins
        f.box(key, s0, s0 + 0.5, G0 + FL, top - 0.6, 0, 0.9)
    # stepped attic: blocks of different heights along the top
    for i, (a, b) in enumerate(zip(np.linspace(0, W, 7)[:-1], np.linspace(0, W, 7)[1:])):
        f.box(key, a, b, top, top + [0.6, 1.4, 0.9, 1.8, 1.1, 0.7][(i + seed) % 6], -0.6, 0.0)
    # ground floor: shops, the residence door in its stone frame
    D0, D1 = 0.30 * W, 0.40 * W
    shops(f, 0, D0, fascia='black')
    shops(f, D1, W, fascia='grey')
    f.pic('tele', D1 + 0.5, min(W - 0.5, D1 + 6.5), G0 - 0.85, G0 - 0.15, d=0.13)
    f.box('stone', D0, D1, 0, G0, -0.3, 0.15)
    f.box('dark', D0 + 0.5, D1 - 0.5, 0, 2.8, -0.2, 0.16)
    f.pic('woodcarve', D0 + 0.6, D1 - 0.6, 0.05, 2.7, d=0.17)
    lot.shell(key)
    LOTS.append(lot)
    return lot


# --- 7. Office building on the corner (corniche_very.jpeg, right) --------------------------
def office_corner(x0, x1, floors=7):
    """Its west corner on rue du Cimetière: a blue-grey curtain wall behind
    white stone volumes (a pier with a column of windows, the middle block
    with its grid of windows in a frame and three round columns before a
    tall glazed bay below, the GG SUR pier, the corner tower), a glass top
    floor set back; shops below (pharmacy, GARMET, the bank's stone
    entrance, the café Very) and a car park entrance at the corner."""
    G0, FL = 4.5, 3.3
    top = G0 + floors * FL
    lot = Lot(x0, x1, top + 3.3)
    f = lot.front
    W = f.W
    key = render_key((0.93, 0.93, 0.92), stain=0.3, grey=True)
    f.box('dark', 0, W, G0, top, -0.3, -0.05)
    f.tiled('curtain2', 0, W, G0, top, d=0.0)
    # glass top floor, set back
    f.box('dark', 0.02 * W, 0.92 * W, top, top + 3.3, -1.6, -1.35)
    f.tiled('curtain2', 0.02 * W, 0.92 * W, top, top + 3.3, d=-1.34)
    f.box('slab', 0, W, top - 0.2, top + 0.1, -1.6, 0.3)
    # east pier: white stone with a column of windows
    P0, P1 = 0.04 * W, 0.20 * W
    f.box(key, P0, P1, G0, top - 2 * FL, 0, 0.5)
    for k in range(floors - 2):
        f.window((P0 + P1) / 2, G0 + k * FL + 0.9, w=1.2, ht=1.3, key='window', d=0.5)
    # middle block: frame, a grid of windows, three columns below
    M0, M1 = 0.30 * W, 0.72 * W
    f.box(key, M0 - 1.2, M1 + 1.2, G0 + 3 * FL, top - 0.3, 0, 0.6)
    f.box('slab', M0 - 0.4, M1 + 0.4, G0 + 3 * FL - 0.2, G0 + 3 * FL + 0.2, 0.6, 0.85)
    f.box('slab', M0 - 0.4, M1 + 0.4, top - 1.4, top - 1.0, 0.6, 0.85)
    for s0 in (M0 - 0.4, M1):
        f.box('slab', s0, s0 + 0.4, G0 + 3 * FL, top - 1.0, 0.6, 0.85)
    for k in range(3, floors - 1):
        for i in range(4):
            sx = M0 + (M1 - M0) * (i + 0.5) / 4
            f.window(sx, G0 + k * FL + 0.8, w=1.3, ht=1.5, key='window', d=0.6)
    for k in range(3, floors):                                                # side windows of the block
        for sx in (M0 - 0.7, M1 + 0.7):
            f.window(sx, G0 + k * FL + 0.8, w=0.8, ht=1.3, key='window', d=0.6)
    for i in range(3):
        c = f.p(M0 + (M1 - M0) * (i + 1) / 4, G0, 0.5)
        cylinder('slab', c, 0.35, 3 * FL, 16)
    # GG SUR pier and the corner tower
    R0, R1 = 0.78 * W, 0.90 * W
    f.box(key, R0, R1, G0, top - FL, 0, 0.5)
    for k in range(floors - 1):
        if k != 3: f.window((R0 + R1) / 2, G0 + k * FL + 0.9, w=1.1, ht=1.3, key='window', d=0.5)
    f.pic('ggsur', R0 + 0.2, R1 - 0.2, G0 + 3 * FL + 0.6, G0 + 3 * FL + 1.9, d=0.52)
    f.box(key, 0.93 * W, W, G0, top + 1.5, -0.3, 0.2)
    for k in range(floors):
        f.window(0.965 * W, G0 + k * FL + 0.9, w=0.9, ht=1.3, key='shutter' if k % 2 else 'window', d=0.2)
    # ground floor: pharmacy, GARMET, the bank's entrance, café Very, car park
    B = [0.0, 0.17 * W, 0.34 * W, 0.62 * W, 0.80 * W, W]
    shops(f, B[0], B[1], fascia='black')
    f.pic('pharma', B[0] + 0.3, B[1] - 0.3, G0 - 0.85, G0 - 0.15, d=0.13)
    shops(f, B[1], B[2], fascia='black')
    f.pic('garmet', B[1] + 0.3, B[2] - 0.3, G0 - 0.85, G0 - 0.15, d=0.13)
    f.box('stone', B[2], B[3], 0, G0, -0.3, 0.2)
    f.box('black', B[2] + 1.0, B[3] - 1.0, 0, G0 - 1.2, -0.1, 0.21)
    f.pic('shop', B[2] + 1.1, B[3] - 1.1, 0.05, G0 - 1.3, d=0.215)
    f.pic('diamond', (B[2] + B[3]) / 2 - 0.8, (B[2] + B[3]) / 2 + 0.8, G0 - 1.15, G0 - 0.05, d=0.21)
    f.box('steel', B[2] - 0.2, B[3] + 0.2, G0 - 0.1, G0 + 0.9, 0, 0.45)
    f.pic('bank', B[2], B[3], G0, G0 + 0.85, d=0.455)
    shops(f, B[3], B[4], fascia='grey')
    f.pic('very', B[4] - 3.2, B[4] - 0.4, G0 + 0.2, G0 + 1.2, d=0.52)
    f.box('black', B[4], W, 0, 3.2, -4.0, -3.7)                                  # car park, open
    f.box(key, B[4], W, 3.2, G0, -0.3, 0.2)
    lot.shell(key)
    # the side on rue du Cimetière: windows up the corner tower, a cross sign
    e, w_, wb, eb = lot.corners
    side = Face(w_, wb)
    for k in range(floors):
        for sx in np.arange(1.5, side.W - 1.0, 2.8):
            side.window(sx, G0 + k * FL + 0.9, w=1.0, ht=1.3, key='shutter' if (k + int(sx)) % 3 else 'window')
    side.box('black', 0, side.W * 0.6, 0, 3.2, -0.6, -0.3)
    side.pic('cross', 0.6, 1.5, 3.3, 4.2, d=0.4)
    side.box('metal', 0.5, 0.6, 3.3, 4.2, 0, 0.4)
    LOTS.append(lot)
    return lot


def planter(x0, x1, d0=1.3, width=1.4, h=0.75):
    """The raised planter along the sidewalk before the corner block: beige
    stucco walls, soil, shrubs, palms in it (as on the picture)."""
    a, b = G(x1, line_z(x1)), G(x0, line_z(x0))
    f = Face(a, b)
    f.box('stucco', 0, f.W, 0, h, d0, d0 + 0.25)
    f.box('stucco', 0, f.W, 0, h, d0 + width - 0.25, d0 + width)
    f.box('stucco', 0, 0.25, 0, h, d0, d0 + width)
    f.box('stucco', f.W - 0.25, f.W, 0, h, d0, d0 + width)
    f.box('soil', 0.25, f.W - 0.25, 0, h - 0.1, d0 + 0.25, d0 + width - 0.25)
    for sx in np.arange(1.0, f.W - 0.8, 2.3):
        r = 0.35 + 0.15 * ((sx * 7) % 1)
        p = f.p(sx, h - 0.1, d0 + width / 2)
        box('plant', p - Vector((r, r, 0)), Vector((2 * r, 0, 0)), Vector((0, 2 * r, 0)), UP * r * 1.4)
    for sx in np.arange(3.0, f.W - 1.0, 6.5):
        PALMS.append(('palm_free', f.p(sx, 0, d0 + width / 2)))


# --- The row, east to west ---------------------------------------------------------------------
# zone 2: the picture's five buildings in its order from the corner building
# (tools/build_marina_corner.py) westward, then variants to rue du Cimetière
# (a map street at -871 stays open)
glass_tower(-727, -697.5, floors=8)                     # the picture's glass tower
streamline(-749, -727, floors=6)                        # the picture's white streamline building
loggias(-769, -749, floors=6)                           # the picture's loggias, under works
weathered(-794, -769, floors=7, works=True)             # the picture's weathered building
hestia(-812, -794, floors=7)                            # the picture's HESTIA building
# from HESTIA to rue du Cimetière: the white residential blocks and the
# office building on the corner (corniche_very.jpeg), a planter before them
residential(-838, -812, floors=7, seed=0)
residential(-864, -838, floors=7, seed=1)
residential(-900, -878, floors=7, seed=2)
residential(-921, -900, floors=7, seed=3)
office_corner(-947, -921)                               # café Very on the corner of rue du Cimetière
planter(-864, -812)
planter(-947, -878)
# zone 1: from rue du Cimetière west (a map street at -1083 stays open)
hestia(-985, -968, floors=6, color=(0.92, 0.88, 0.80), sign=False)   # clear of the wing of the map building behind
weathered(-1010, -985, floors=7, color=(0.94, 0.90, 0.80), bays=True)
loggias(-1030, -1010, floors=6, color=(0.94, 0.88, 0.70), works=False)
glass_tower(-1052, -1030, floors=6, glass='curtain2', hoarding=False)
weathered(-1074, -1052, floors=6, color=(0.90, 0.88, 0.82), bays=False)
# (west of the map street at -1083: the apartment buildings added in Godot)

# the corrugated hoarding in front of the works (the loggias and the weathered
# building's east part), its posts, the parking sign
fx0, fx1 = -782, -749
a, b = G(fx1, line_z(fx1)), G(fx0, line_z(fx0))
fence = Face(a, b)
n = fence.n
fa = Face(a + n * 1.0, b + n * 1.0)
fa.box('corrugated', 0, fa.W, 0, 2.6, -0.04, 0.0)
fa.tiled('corrugated', 0, fa.W, 0, 2.6, d=0.001)
for s in np.arange(0, fa.W + 0.1, 4.0):
    fa.box('metal', s - 0.05, s + 0.05, 0, 2.7, -0.12, -0.04)
p = fa.p(0.62 * fa.W, 0, 0.6)
cylinder('metal', p, 0.04, 2.6, 6)
fa.pic('parking', 0.62 * fa.W - 0.3, 0.62 * fa.W + 0.3, 2.0, 2.6, d=0.62)
fa.pic('parking', 0.62 * fa.W + 0.3, 0.62 * fa.W - 0.3, 2.0, 2.6, d=0.58)


# --- Mesh objects and export -------------------------------------------------------------------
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
DECALS = ('ribbon', 'window', 'shutter', 'shut_full', 'grille', 'bays', 'shop', 'cafe', 'leaves', 'hestia', 'parking', 'curtain', 'curtain2', 'louver')
for key, bm in meshes.items():
    if not bm.faces: continue
    me = bpy.data.meshes.new('cr_' + key)
    if key not in DECALS:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if key in TEX_SIZE: planar_uvs(bm, *TEX_SIZE[key])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[key])
    coll.objects.link(bpy.data.objects.new('cr_' + key, me))
for o in coll.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_image_format='AUTO')

base = os.path.splitext(out)[0]


def grown(corners, d):
    c = np.mean(corners, axis=0)
    return [[round(float(v), 2) for v in np.array(p) + (np.array(p) - c) / np.linalg.norm(np.array(p) - c) * d] for p in corners]


json.dump({'_doc': 'tools/build_corniche_row.py: the city buildings it replaces',
           'replace': [grown(l.footprint(), 0.8) for l in LOTS] + [grown(MARINA_CENTER, 0.8), {'zone': [list(p) for p in CIMETIERE_GAP], 'except': [], 'faces': True}]}, open(base + '.json', 'w'), indent=1)
# tall palms along the sidewalk across the boulevard, on the promenade's
# side (the middle of that sidewalk, read off the tiles), every 10 m
NORTH = [(-1160, 0.6), (-1140, 5.0), (-1120, 9.6), (-1080, 19.0), (-1060, 23.7), (-1040, 28.2), (-1020, 32.6),
         (-980, 41.7), (-960, 46.2), (-920, 55.2), (-880, 58.5), (-860, 57.5), (-840, 56.5), (-820, 55.3),
         (-780, 52.9), (-760, 51.7), (-740, 51.0), (-720, 50.3)]
nx, nz = zip(*NORTH)
props = [[k, round(p.x + ORIGIN_X, 2), 0.0, round(-p.y + ORIGIN_Z, 2), 0.0] for k, p in PALMS]
props += [['palm_tall_free', float(x), 0.0, round(float(np.interp(x, nx, nz)), 2), 0.0] for x in np.arange(-1155, -704, 10.0)]
json.dump(props, open(base + '.props.json', 'w'))
faces = sum(len(o.data.polygons) for o in coll.objects if o.type == 'MESH')
print('written', out, 'faces', faces, 'buildings', len(LOTS), 'origin', ORIGIN_X, ORIGIN_Z)
