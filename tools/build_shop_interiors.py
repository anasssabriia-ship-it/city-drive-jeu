"""Shop interiors for the windows' room effect (src/surfaceFx.js interiorGlass), from the user's pick
(2026-11-02): « [FREE] Simple Storefront Interior Pack » by 99.Miles (Sketchfab, CC BY 4.0, credited in
index.html), kept in assets/interiors/storefront_pack.glb for later use too. The pack is a row of open-fronted
boxes (shops, a café, a bar, offices...: each box its walls, floor, ceiling and back wall with the shop's
picture baked in, emissive). Each box rendered head on from its open front, one-point perspective, the camera
as far in front as the box is deep (its back wall at half size, as interiorGlass wants), squeezed to a cell;
written:
  - assets/interiors/shops/<k>.jpg (every box, 512 x 440, for later: SHOPS below lists them);
  - assets/interiors/shops_atlas.jpg: 4 x 2 cells (the boxes ATLAS picks), the layout of
    assets/textures/interiors/rooms.jpg (row 0 = ground floor).

    blender -b --python tools/build_shop_interiors.py
"""
import bpy, os, math, json
import numpy as np
from mathutils import Vector

OUT = 'assets/interiors'
os.makedirs(f'{OUT}/shops', exist_ok=True)
# the boxes (Blender coordinates after import: x along the row, y from the open front (y0) to the back wall
# (y1), z up), read off the pack's loose faces
SHOPS = {
    'a': (-23.76, -16.96, 2.33, 22.39, 25.49), 'b': (-23.76, -17.16, 1.56, 17.02, 20.51), 'c': (23.43, 28.08, 1.56, 10.15, 13.64),
    'd': (-4.21, 0.45, 1.56, 10.15, 13.64), 'e': (-11.32, -4.93, 1.56, 10.15, 13.64), 'f': (-15.97, -11.97, 1.31, 10.15, 13.15),
    'g': (-21.15, -17.16, 1.31, 10.15, 13.15), 'h': (6.62, 13.39, 1.43, 22.39, 25.63), 'i': (15.55, 22.33, 1.43, 22.39, 25.63),
    'j': (-25.81, -21.81, 1.31, 10.15, 13.15), 'k': (14.75, 24.07, 1.56, 17.02, 20.52), 'l': (6.47, 13.13, 2.32, 17.02, 22.02),
    'm': (-3.61, 5.70, 1.56, 17.02, 20.52), 'n': (-15.13, -5.82, 1.56, 17.02, 20.52), 'o': (6.05, 22.33, 3.27, 27.65, 30.65),
    'p': (10.19, 20.89, 3.86, 10.15, 14.65), 'q': (-12.6, 1.31, 1.56, 22.39, 25.88), 'r': (-5.73, 1.31, 1.37, 27.65, 31.15),
    's': (1.87, 9.01, 2.92, 10.15, 13.64)}
Y0 = -0.21
# (the clean ones, checked on a contact sheet 2026-11-02: c d f g j l whole, a and e cropped to their band;
# a: a shop counter and shelves, e: a counter, l: a reception desk — the McDonald's: l e a c, d f g j)
ATLAS = os.environ.get('ATLAS', 'l,e,a,c,d,f,g,j').split(',')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(f'{OUT}/storefront_pack.glb'))
for o in list(bpy.context.scene.objects):
    if o.type == 'MESH' and 'HUMAN' in o.name: bpy.data.objects.remove(o)
for m in bpy.data.materials:                          # (the pictures as they are: emission only)
    if not m.node_tree: continue
    nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b: b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = 0.0
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.0
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
CW, CH = 512, 440
sc.render.resolution_x, sc.render.resolution_y = CW, CH
sc.render.image_settings.file_format = 'JPEG'
for k, (x0, x1, y1, z0, z1) in SHOPS.items():
    W_, H_, D = x1 - x0, z1 - z0, y1 - Y0
    cam.location = Vector(((x0 + x1) / 2, Y0 - D, (z0 + z1) / 2))
    cam.rotation_euler = (math.radians(90), 0, 0)
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.lens = 36 * D / W_                       # (the opening's width fills the frame at D)
    sc.render.pixel_aspect_x = 1.0
    sc.render.pixel_aspect_y = (W_ / H_) / (CW / CH)  # (its height fills it too: squeezed)
    sc.render.filepath = os.path.abspath(f'{OUT}/shops/{k}.jpg')
    bpy.ops.render.render(write_still=True)
    print('SHOP', k, '%.1f x %.1f x %.1f m' % (W_, H_, D))
# the atlas
cells = []
for k in ATLAS:
    im = bpy.data.images.load(os.path.abspath(f'{OUT}/shops/{k}.jpg'))
    c = np.array(im.pixels[:], np.float32).reshape(CH, CW, 4); bpy.data.images.remove(im)
    # (cropped to the box's own picture: the biggest band of rows, then of columns, mostly not black; stretched back)
    lit = c[..., :3].max(2) > 0.03

    def band(v):
        best, cur, s0 = (0, len(v)), None, 0
        runs = []
        for i, x in enumerate(list(v) + [False]):
            if x and cur is None: cur = i
            if not x and cur is not None: runs.append((cur, i)); cur = None
        return max(runs, key=lambda r: r[1] - r[0]) if runs else (0, len(v))
    r0, r1 = band(lit.mean(1) > 0.6)
    c0, c1 = band(lit[r0:r1].mean(0) > 0.6)
    sub = c[r0:r1, c0:c1]
    yi = np.linspace(0, sub.shape[0] - 1, CH).astype(int); xi = np.linspace(0, sub.shape[1] - 1, CW).astype(int)
    cells.append(sub[yi][:, xi])
A = np.zeros((2 * CH, 4 * CW, 4), np.float32)
for i, c in enumerate(cells):
    r, col = i // 4, i % 4
    A[(1 - r) * CH:(2 - r) * CH, col * CW:(col + 1) * CW] = c          # (Blender rows go up: row 0 at the top)
img = bpy.data.images.new('atlas', 4 * CW, 2 * CH); img.pixels[:] = A.ravel()
img.filepath_raw = os.path.abspath(f'{OUT}/shops_atlas.jpg'); img.file_format = 'JPEG'; img.save()
json.dump({'_doc': 'tools/build_shop_interiors.py', 'cell': [CW, CH], 'atlas': ATLAS, 'shops': SHOPS}, open(f'{OUT}/shops.json', 'w'), indent=1)
print('ATLAS', ATLAS)
