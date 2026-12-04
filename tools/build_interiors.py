"""The rooms seen through the windows of the models placed by hand (interior
mapping, src/surfaceFx.js interiorGlass): an atlas of 4 x 2 rooms, each a
one-point perspective picture of a room (its back wall at half the picture's
size: BACK = 0.5), 512 px:
  row 0 (ground floors, shops): the grocery, the dark bar and the brick bar
        wall of « Building + Interior Effect » by Daniele Cocchi (CC BY 4.0,
        Sketchfab; its pictures are stored upside down), then a café rendered here;
  row 1 (upper floors): three flats rendered here, and the closed blinds of
        blinds generated here (shown flat, without depth).
The rendered rooms: a box 3.5 x 3 x 4 m seen from its open front, the camera
4 m before it (back wall at half size), walls, floor, ceiling light, a few
pieces of furniture, curtains.

    blender -b --python tools/build_interiors.py -- <interior_effect.glb> <out_atlas.jpg>
"""
import sys, os, io, json, struct, math, random
import bpy
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[0], args[1]
T = 512
tmp = os.path.join(os.path.dirname(os.path.abspath(out)), '_rooms')
os.makedirs(tmp, exist_ok=True)

# --- the model's pictures --------------------------------------------------------------------
b = open(src, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); blob = b[20 + n + 8:]


def model_image(i):
    bv = j['bufferViews'][j['images'][i]['bufferView']]
    p = os.path.join(tmp, f'model_{i}.jpg')
    open(p, 'wb').write(blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])
    im = bpy.data.images.load(p)
    w, h = im.size
    px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)       # (Blender: rows bottom up)
    # (stored upside down: Blender's bottom-up rows are then the right way up)
    return px[::-1]


# --- rendered rooms ---------------------------------------------------------------------------
W, H, D = 3.5, 3.0, 4.0


def render_room(seed, kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    rnd = random.Random(seed)

    def mat(name, col, rough=0.8, emit=0.0):
        m = bpy.data.materials.new(name); m.use_nodes = True
        bs = m.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = rough
        if emit:
            bs.inputs['Emission Color'].default_value = (*col, 1); bs.inputs['Emission Strength'].default_value = emit
        return m

    def box(name, c, s, m):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c)
        o = bpy.context.object; o.scale = s; o.name = name; o.data.materials.append(m)
        return o

    walls = {'flat': [(0.86, 0.80, 0.70), (0.80, 0.84, 0.86), (0.90, 0.86, 0.78), (0.78, 0.72, 0.62)],
             'cafe': [(0.62, 0.42, 0.28)]}[kind]
    wall = mat('wall', rnd.choice(walls))
    floor = mat('floor', (0.42, 0.28, 0.17) if rnd.random() < 0.6 else (0.75, 0.73, 0.70), 0.4)
    ceil = mat('ceil', (0.92, 0.91, 0.88))
    # (x across, y depth into the room, z up; the front opening at y = 0)
    box('floor', (0, D / 2, -0.05), (W, D, 0.1), floor)
    box('ceil', (0, D / 2, H + 0.05), (W, D, 0.1), ceil)
    box('back', (0, D + 0.05, H / 2), (W, 0.1, H), wall)
    box('left', (-W / 2 - 0.05, D / 2, H / 2), (0.1, D, H), wall)
    box('right', (W / 2 + 0.05, D / 2, H / 2), (0.1, D, H), wall)
    # light: a ceiling lamp, warm
    box('lamp', (0, D * 0.55, H - 0.04), (0.5, 0.5, 0.05), mat('lampm', (1.0, 0.85, 0.65), 0.5, 6.0))
    bpy.ops.object.light_add(type='AREA', location=(0, D * 0.5, H - 0.1))
    L = bpy.context.object.data; L.energy = 70; L.size = 1.2; L.color = (1.0, 0.86, 0.7)
    if kind == 'flat':
        sofa = mat('sofa', rnd.choice([(0.25, 0.30, 0.42), (0.45, 0.20, 0.18), (0.55, 0.50, 0.42), (0.20, 0.32, 0.25)]))
        x = rnd.choice([-0.6, 0.0, 0.6])
        box('sofa', (x, D - 0.5, 0.25), (2.0, 0.8, 0.5), sofa)
        box('sofaback', (x, D - 0.15, 0.6), (2.0, 0.2, 0.7), sofa)
        box('table', (x, D - 1.6, 0.22), (1.0, 0.6, 0.06), mat('tab', (0.30, 0.20, 0.12), 0.4))
        # a picture on the back wall, a shelf on a side
        box('pic', (x + rnd.uniform(-0.3, 0.3), D - 0.01, 1.7), (0.9, 0.02, 0.6), mat('pic', (rnd.random(), rnd.random() * 0.6, rnd.random() * 0.5)))
        side = rnd.choice([-1, 1])
        box('shelf', (side * (W / 2 - 0.2), D * 0.45, 0.9), (0.35, 1.2, 1.8), mat('sh', (0.35, 0.24, 0.15), 0.5))
        for k in range(8):
            box(f'bk{k}', (side * (W / 2 - 0.4), D * 0.45 - 0.5 + k * 0.14, 1.2 + (k % 3) * 0.4), (0.05, 0.1, 0.25),
                mat(f'b{k}', (rnd.random(), rnd.random(), rnd.random())))
        # curtains at the window's sides
        cur = mat('cur', rnd.choice([(0.85, 0.80, 0.70), (0.70, 0.60, 0.50), (0.80, 0.82, 0.85)]), 0.9)
        for s in (-1, 1):
            box(f'cur{s}', (s * (W / 2 - 0.15), 0.6, H / 2), (0.3, 0.1, H), cur)
    else:
        # the café: counter at the back, chairs and round tables, warm light
        box('counter', (0, D - 0.6, 0.55), (2.8, 0.6, 1.1), mat('ctr', (0.18, 0.12, 0.08), 0.5))
        box('top', (0, D - 0.6, 1.12), (2.9, 0.7, 0.05), mat('ctt', (0.85, 0.85, 0.82), 0.2))
        box('shelves', (0, D - 0.06, 1.9), (2.6, 0.1, 0.9), mat('shv', (0.30, 0.20, 0.12)))
        for k in range(10):
            box(f'bt{k}', (-1.1 + k * 0.24, D - 0.15, 1.75 + (k % 2) * 0.35), (0.08, 0.08, 0.25),
                mat(f'bt{k}', (rnd.random() * 0.5 + 0.3, rnd.random() * 0.4, rnd.random() * 0.3)))
        for x, y in ((-1.0, 1.2), (1.0, 1.4), (0.0, 2.2)):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=0.04, location=(x, y, 0.75))
            bpy.context.object.data.materials.append(mat('tt', (0.85, 0.84, 0.80), 0.3))
            bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=0.75, location=(x, y, 0.37))
            bpy.context.object.data.materials.append(mat('tl', (0.1, 0.1, 0.1), 0.4))
    # the camera: before the opening, its frame exactly the opening (back wall at half size)
    bpy.ops.object.camera_add(location=(0, -D, H / 2))
    cam = bpy.context.object; sc.camera = cam
    cam.rotation_euler = (math.pi / 2, 0, 0)
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.angle = 2 * math.atan((H / 2) / D)
    sc.render.resolution_x, sc.render.resolution_y = T, T
    sc.render.pixel_aspect_x = H / W                     # (the opening's shape squeezed into a square)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.4
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'CUDA'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        pass
    sc.view_settings.view_transform = 'Standard'
    p = os.path.join(tmp, f'room_{kind}_{seed}.png')
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p)
    return np.array(im.pixels[:], np.float32).reshape(T, T, 4)[::-1]


def fit(px):
    """A picture resized to T x T (rows top down)."""
    im = bpy.data.images.new('fit', px.shape[1], px.shape[0])
    im.pixels.foreach_set(px[::-1].ravel())
    im.scale(T, T)
    return np.array(im.pixels[:], np.float32).reshape(T, T, 4)[::-1]


def blinds():
    """Closed venetian blinds (shown flat): light slats, the warm room glimpsed between them."""
    y = np.arange(T)[:, None] / T
    slat = (np.mod(y * 22, 1.0) < 0.82).astype(np.float32)
    shade = 0.78 + 0.12 * np.mod(y * 22, 1.0)
    px = np.zeros((T, T, 4), np.float32); px[..., 3] = 1
    x = np.arange(T)[None, :] / T
    room = np.stack([0.30 + 0.1 * x, 0.22 + 0.05 * x, 0.15 + 0.0 * x], -1) * np.ones((T, 1, 1))
    lam = (shade * np.ones((1, T)))[..., None] * np.array([0.92, 0.90, 0.85])
    px[..., :3] = lam * slat[..., None] + room * (1 - slat[..., None])
    return px


# (pictures 1 and 2 the other way up again)
up = lambda px: px[::-1]
tiles = [fit(model_image(3)), fit(up(model_image(2))), fit(up(model_image(1))), render_room(7, 'cafe'),
         render_room(11, 'flat'), render_room(24, 'flat'), render_room(35, 'flat'), blinds()]
atlas = np.zeros((2 * T, 4 * T, 4), np.float32)
for k, t in enumerate(tiles):
    r, c = divmod(k, 4)
    atlas[r * T:(r + 1) * T, c * T:(c + 1) * T] = t
atlas[..., 3] = 1
img = bpy.data.images.new('atlas', 4 * T, 2 * T)
img.pixels.foreach_set(atlas[::-1].ravel())
img.filepath_raw = os.path.abspath(out); img.file_format = 'JPEG'
bpy.context.scene.render.image_settings.quality = 90
img.save()
print('written', out)
