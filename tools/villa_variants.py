"""Villa variants from one light villa model (the user's Hi3D scan
~/Téléchargements/villa_base.glb rebuilt by ~/mygame/tools/rebuild_from_scan.py),
one per villa of the user's pictures (tools/reality/sources/villas/villas_sheet.jpeg,
the villas of tools/build_villas.py): the same plot repainted and a little
reshaped after each picture:
  - the two houses' walls, the garden wall, the hedge's flowers (red, pink,
    white, none), the doors and car gates (grey, black, brown wood), a
    weathered look; texture pixels picked by their place (house, garden wall)
    and their color (painted walls, greens, flowers, wood);
  - each house a little taller or lower (its part above the garden wall), the
    whole a little wider.
Each villa may be mirrored where it is placed (a negative scale: no file).
The scan's front sidewalk is cut off (the game has its own).

    blender -b --python tools/villa_variants.py -- <villa_light.glb> <out dir>

Writes <out dir>/villa_<n>.glb (n = 1..7, the pictures), model units as the
scan (1 = the plot's width, about 22 m), front (street side) toward -y in
Blender (+z in glTF / the game), and <out dir>/variants.json (each one's
trees, after its picture, in model units).
"""
import bpy, bmesh, sys, os, json
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[:2]
os.makedirs(out, exist_ok=True)

GROUND = -0.2267          # the scan's ground (model units)
WALL_TOP = GROUND + 0.11  # above the garden wall and hedge: the houses
FRONT = -0.215            # the garden wall's front (under the hedge): the sidewalk lies beyond, its top at -0.214
WHITE_X = (-0.40, 0.10)   # the white house (left), the beige one (right)
BEIGE_X = (0.14, 0.52)
WHITE = (0.93, 0.93, 0.92)
CUT = 0.12                # the paved court between the houses: the plot cut in two there (parts L and R)

# After the pictures (villas_sheet.jpeg): house 1 (left, modern) and house 2
# (right) colors, garden wall color (None: as scanned), flowers (rgb, share of
# the hedge in flower; None: the scan's), doors and gates, weathering, heights,
# width; trees in front (kind, x, y model units: x across, y from the front)
THEMES = {
    1: dict(h1=WHITE, h2=WHITE, wall=None, flowers=((0.92, 0.55, 0.70), 0.28), doors=(0.42, 0.43, 0.44), stains=0,
            f1=1.0, f2=1.0, wide=1.0, trees=[('palm_free', 0.05, -0.18), ('ficus_free', 0.42, -0.10), ('palm_small_free', -0.30, -0.12)]),
    2: dict(h1=WHITE, h2=(0.45, 0.46, 0.47), wall=None, flowers=None, doors=(0.42, 0.43, 0.44), stains=0,
            f1=0.88, f2=0.9, wide=1.04, trees=[('palm_free', -0.20, -0.16), ('palm_tall_free', 0.40, 0.25)]),
    3: dict(h1=WHITE, h2=WHITE, wall=(0.78, 0.74, 0.66), flowers=((0.75, 0.06, 0.12), 0.16), doors=None, stains=0,
            f1=1.0, f2=1.04, wide=1.06, trees=[('palm_tall_free', 0.45, -0.12), ('palm_small_free', 0.15, -0.10)]),
    4: dict(h1=WHITE, h2=WHITE, wall=None, flowers=((0.80, 0.07, 0.20), 0.45), doors=(0.06, 0.06, 0.07), stains=0,
            f1=1.0, f2=1.0, wide=1.08, trees=[('palm_free', 0.47, -0.16), ('palm_small_free', -0.10, -0.08)]),
    5: dict(h1=(0.87, 0.86, 0.81), h2=(0.86, 0.84, 0.78), wall=(0.84, 0.83, 0.78), flowers=((0.3, 0.45, 0.2), 1.0), doors=(0.42, 0.43, 0.44), stains=0.6,
            f1=0.95, f2=0.95, wide=1.0, trees=[('palm_free', -0.42, -0.17), ('palm_free', 0.46, -0.17), ('ficus_free', 0.20, -0.06), ('ficus_free', -0.15, -0.05)]),
    6: dict(h1=(0.30, 0.31, 0.32), h2=(0.30, 0.31, 0.32), wall=(0.62, 0.62, 0.61), flowers=((0.3, 0.45, 0.2), 1.0), doors=(0.06, 0.06, 0.07), stains=0,
            f1=1.0, f2=0.95, wide=1.02, trees=[('palm_free', 0.10, -0.12), ('palm_free', 0.32, -0.08), ('palm_small_free', 0.45, -0.05)]),
    7: dict(h1=WHITE, h2=WHITE, wall=WHITE, flowers=((0.88, 0.32, 0.58), 0.32), doors=(0.32, 0.17, 0.10), stains=0,
            f1=1.08, f2=1.06, wide=1.05, trees=[('palm_small_free', 0.10, -0.08), ('palm_small_free', 0.25, -0.10), ('palm_small_free', 0.38, -0.08), ('palm_free', 0.49, -0.12)]),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
base = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
mat = base.data.materials[0]
bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
color_img = bsdf.inputs['Base Color'].links[0].from_node.image
W, H = color_img.size
px = np.array(color_img.pixels[:], dtype=np.float32).reshape(H, W, 4)

# --- Where each texel is: 1 white house, 2 beige house, 3 garden (wall, hedge, gates) -------------------
bm = bmesh.new(); bm.from_mesh(base.data)
uv = bm.loops.layers.uv.active
place = np.zeros((H, W), np.int8)
for f in sorted(bm.faces, key=lambda f: -f.calc_center_median().z):     # the low faces last: they win
    c = f.calc_center_median()
    if c.z < WALL_TOP: k = 3
    elif WHITE_X[0] < c.x < WHITE_X[1]: k = 1
    elif BEIGE_X[0] < c.x < BEIGE_X[1]: k = 2
    else: continue
    us = [l[uv].uv for l in f.loops]
    x0, x1 = int(min(u.x for u in us) * W), int(max(u.x for u in us) * W) + 1
    y0, y1 = int(min(u.y for u in us) * H), int(max(u.y for u in us) * H) + 1
    place[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] = k

# --- The texture's unused texels (between the UV islands) filled with their
# neighbours' colors: the levels of detail (tools/build_villa_models.py) slide
# a few triangles over the islands' edges, which showed the bare atlas there
# (white slivers in the hedges) ---------------------------------------------------------------------------
used_t = np.zeros((H, W), bool)
for f in bm.faces:
    us = [l[uv].uv for l in f.loops]
    for k in range(1, len(us) - 1):
        a_, b_, c_ = us[0], us[k], us[k + 1]
        x0, x1 = int(min(a_.x, b_.x, c_.x) * W), int(max(a_.x, b_.x, c_.x) * W) + 1
        y0, y1 = int(min(a_.y, b_.y, c_.y) * H), int(max(a_.y, b_.y, c_.y) * H) + 1
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x0 >= x1 or y0 >= y1: continue
        gx, gy = np.meshgrid((np.arange(x0, x1) + 0.5) / W, (np.arange(y0, y1) + 0.5) / H)
        d = (b_.y - c_.y) * (a_.x - c_.x) + (c_.x - b_.x) * (a_.y - c_.y)
        if abs(d) < 1e-12: continue
        l1 = ((b_.y - c_.y) * (gx - c_.x) + (c_.x - b_.x) * (gy - c_.y)) / d
        l2 = ((c_.y - a_.y) * (gx - c_.x) + (a_.x - c_.x) * (gy - c_.y)) / d
        used_t[y0:y1, x0:x1] |= (l1 > -0.05) & (l2 > -0.05) & (l1 + l2 < 1.05)


def pushpull(col, m):
    """col (H, W, 3) where m, the rest filled from coarser averages (push-pull)."""
    if min(m.shape) <= 1 or m.all(): return col
    h, w = (m.shape[0] + 1) // 2 * 2, (m.shape[1] + 1) // 2 * 2
    c2 = np.zeros((h, w, 3), np.float32); m2 = np.zeros((h, w), np.float32)
    c2[:m.shape[0], :m.shape[1]] = col * m[..., None]; m2[:m.shape[0], :m.shape[1]] = m
    cs = c2.reshape(h // 2, 2, w // 2, 2, 3).sum((1, 3)); ms = m2.reshape(h // 2, 2, w // 2, 2).sum((1, 3))
    coarse = pushpull(cs / np.maximum(ms, 1e-6)[..., None], ms > 0)
    up = np.repeat(np.repeat(coarse, 2, 0), 2, 1)[:m.shape[0], :m.shape[1]]
    return np.where(m[..., None], col, up)


px[..., :3] = pushpull(px[..., :3], used_t)
print('VARIANTS atlas texels unused, filled', int((~used_t).sum()), flush=True)

rgb = px[..., :3]
mx, mn = rgb.max(-1), rgb.min(-1)
sat = (mx - mn) / np.maximum(mx, 1e-4)
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
d = np.maximum(mx - mn, 1e-4)
hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
# painted walls: light, grey-white or beige; greens: the hedges; flowers: pinks and reds;
# wood: the doors and gates' browns (darker, saturated)
painted = (mx > 0.55) & ((sat < 0.12) | ((sat < 0.42) & (hue > 0.06) & (hue < 0.16)))
green = (sat > 0.18) & (hue > 0.16) & (hue < 0.48)
flower = (sat > 0.2) & ((hue > 0.78) | (hue < 0.035)) & (mx > 0.25)
wood = (sat > 0.35) & (hue > 0.02) & (hue < 0.11) & (mx > 0.15) & (mx < 0.6)
M = {'h1': (place == 1) & painted, 'h2': (place == 2) & painted, 'wall': (place == 3) & painted,
     'green': green & (place != 0), 'flower': flower & (place != 0), 'wood': (place == 3) & wood}
print('VARIANTS texels', {k: int(v.sum()) for k, v in M.items()}, flush=True)


def blur(m, n=2):
    m = m.astype(np.float32)
    for _ in range(n):
        m = (m + np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 5
    return m


soft = {k: blur(v)[..., None] for k, v in M.items()}


def noise(scale, seed):
    """Smooth noise over the texture (0..1)."""
    rs = np.random.RandomState(seed)
    small = rs.rand(H // scale + 2, W // scale + 2).astype(np.float32)
    big = np.kron(small, np.ones((scale, scale), np.float32))[:H, :W]
    for _ in range(3): big = (big + np.roll(big, scale // 2, 0) + np.roll(big, scale // 2, 1)) / 3
    return (big - big.min()) / max(1e-4, big.max() - big.min())


def paint(img, key, col, ref=None):
    """The texels of M[key] in col, the scan's shading (luminance against its median) kept."""
    m = soft[key]
    ref = ref or (np.median(lum[M[key]]) if M[key].any() else 0.8)
    shade = (lum / max(ref, 1e-3))[..., None]
    img[..., :3] = img[..., :3] * (1 - m) + np.clip(np.array(col, np.float32) * shade, 0, 1) * m


def box(m, r):
    """Mean of m over a (2r+1)² box (a separable running sum)."""
    c = np.cumsum(np.pad(m, ((r + 1, r), (0, 0)), mode='edge'), 0); m = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
    c = np.cumsum(np.pad(m, ((0, 0), (r + 1, r)), mode='edge'), 1); return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)


# the hedges' white holes (the rebuild's bake found no scan there: light grey
# specks in the foliage): painted the foliage's green around them
_g = green.astype(np.float32)
_frac = box(_g, 5)
_holes = (mx > 0.5) & (sat < 0.22) & (_frac > 0.3) & ~M['h1'] & ~M['h2']
_gcol = np.stack([box(rgb[..., c] * _g, 7) for c in range(3)], -1) / np.maximum(box(_g, 7), 1e-3)[..., None]
# the garden wall's texels among the hedge's (the wall runs through it: they
# flicker through the leaves in the game): the foliage's green too
_behind = (place == 3) & painted & (box(_g, 6) > 0.32)
_holes |= _behind
print('VARIANTS hedge holes', int(_holes.sum()), 'wall behind the hedge', int(_behind.sum()), flush=True)


def theme_texture(t, seed):
    img = px.copy()
    img[..., :3] = np.where(_holes[..., None], _gcol * 0.85, img[..., :3])
    paint(img, 'h1', t['h1']); paint(img, 'h2', t['h2'])
    if t['wall']: paint(img, 'wall', t['wall'])
    if t['doors']: paint(img, 'wood', t['doors'], ref=0.35)
    if t['flowers']:
        col, share = t['flowers']
        # the scan's flowers in the new color, and more (or fewer) of the hedge in flower
        paint(img, 'flower', col, ref=0.5)
        if share < 1.0:
            spots = blur(noise(6, seed) > 1.0 - share, 1)[..., None] * soft['green']
            target = np.clip(np.array(col, np.float32) * (lum / 0.35)[..., None], 0, 1)
            img[..., :3] = img[..., :3] * (1 - spots) + target * spots
    if t['stains']:
        # weathered: grey-brown streaks and patches on the walls
        st = np.clip((noise(24, seed + 1) * 0.6 + noise(6, seed + 2) * 0.4 - 0.38) * 3.0, 0, 1) * t['stains']
        wall = np.maximum(np.maximum(soft['h1'], soft['h2']), soft['wall'])
        img[..., :3] *= 1 - 0.6 * (st[..., None] * wall) * np.array([1.0, 1.04, 1.15], np.float32)
    return img


# the sidewalk: low faces in front of the garden wall
bm.faces.ensure_lookup_table()
side = [f for f in bm.faces if f.calc_center_median().y < FRONT and all(v.co.z < GROUND + 0.027 for v in f.verts)]
bmesh.ops.delete(bm, geom=side, context='FACES')
bm.to_mesh(base.data); bm.free()
print('VARIANTS sidewalk faces cut', len(side), flush=True)

coll = bpy.context.scene.collection
info = {}
for n, t in THEMES.items():
    me = base.data.copy()
    bm = bmesh.new(); bm.from_mesh(me)
    for vert in bm.verts:
        co = vert.co
        f = t['f1'] if WHITE_X[0] < co.x < WHITE_X[1] else t['f2'] if BEIGE_X[0] < co.x < BEIGE_X[1] else 1.0
        if co.z > WALL_TOP: co.z = WALL_TOP + (co.z - WALL_TOP) * f
        co.x *= t['wide']
    bm.to_mesh(me); bm.free()
    img = bpy.data.images.new(f'villa_{n}_color', W, H, alpha=False)
    img.pixels = theme_texture(t, 100 + n).ravel()
    m2 = mat.copy(); m2.name = f'villa_{n}'
    b2 = next(x for x in m2.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    b2.inputs['Base Color'].links[0].from_node.image = img
    me.materials.clear(); me.materials.append(m2)
    ob = bpy.data.objects.new(f'villa_{n}', me); coll.objects.link(ob)
    for o in coll.objects: o.select_set(o is ob)
    path = os.path.join(out, f'villa_{n}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
    # the two halves alone (a villa with one house; or two halves of two villas side by side)
    parts = {}
    for side in ('L', 'R'):
        me2 = me.copy()
        bm = bmesh.new(); bm.from_mesh(me2)
        cut = CUT * t['wide']
        gone = [f for f in bm.faces if (f.calc_center_median().x > cut) == (side == 'L')]
        bmesh.ops.delete(bm, geom=gone, context='FACES')
        xs = [v.co.x for v in bm.verts]
        bm.to_mesh(me2); bm.free()
        ob2 = bpy.data.objects.new(f'villa_{n}_{side}', me2); coll.objects.link(ob2)
        for o in coll.objects: o.select_set(o is ob2)
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, f'villa_{n}_{side}.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
        parts[side] = {'file': f'villa_{n}_{side}.glb', 'x': [round(min(xs), 4), round(max(xs), 4)]}
        bpy.data.objects.remove(ob2)
    info[n] = {'file': f'villa_{n}.glb', 'wide': t['wide'], 'parts': parts, 'trees': [[k, x * t['wide'], y] for k, x, y in t['trees']]}
    print('VARIANT', n, os.path.getsize(path) // 1000, 'kB', flush=True)
    bpy.data.objects.remove(ob)
json.dump({'_doc': 'tools/villa_variants.py: the villa variants (model units: x across the front, y from the front toward the back, front y = %g)' % FRONT,
           'front': FRONT, 'ground': GROUND, 'variants': info}, open(os.path.join(out, 'variants.json'), 'w'), indent=1)
