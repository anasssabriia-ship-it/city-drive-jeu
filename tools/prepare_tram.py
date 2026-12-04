"""Turns the Paris tram (Alstom Citadis, Sketchfab "Tramway de Paris" by
miguterj2106, CC BY 4.0) into a Casablanca tram for the game: meters, the
Casablanca livery (red roof and upper band, black window band, charcoal
lower body, red skirt and front ends), lighter (bellows and bogies
decimated), cut at the bellows into its 7 articulated modules so it can
follow the curves (src/tram.js).

    blender -b --python tools/prepare_tram.py -- tramwayde_paris.glb assets/tram.glb

Output: one node per module, "module_0" (rear, -x) .. "module_6" (front), each with
its origin on the rail level in the middle of the module, +x forward. The
modules' centers and lengths are written to the node extras.
"""
import sys
import bpy, bmesh
from mathutils import Vector, Matrix

src, out = sys.argv[sys.argv.index('--') + 1:][:2]
INCH = 0.0254
# Bellows (model x, inches): module boundaries
CUTS = [311, 568, 756, 1008, 1191, 1448]
X0, X1 = 13, 1758

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)


def mat(name, color, rough, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    m.use_backface_culling = True  # the model has an inner shell behind the panels
    return m


# Linear colors (glTF): Casablanca tram red, black glass, charcoal paint
RED = mat('tram_red', (0.50, 0.012, 0.018), 0.3, 0.1)
BODY = mat('tram_body', (0.04, 0.042, 0.045), 0.35, 0.2)
GLASS = mat('tram_glass', (0.006, 0.008, 0.010), 0.06, 0.5)
DARK = mat('tram_dark', (0.012, 0.012, 0.013), 0.6)
GREY = mat('tram_grey', (0.12, 0.12, 0.12), 0.5, 0.6)
LIGHT = mat('tram_light', (0.9, 0.9, 0.85), 0.2)
NEW = [RED, BODY, GLASS, DARK, GREY, LIGHT]
PANEL = len(NEW)  # body panels, painted by position once cut at the livery's lines

# Old material -> new (None: by position, see below)
MAP = {
    'Color_004_1': None, 'Color_A02_2': None,          # body panels
    'Color_J17': RED, 'DarkRed': RED, 'Color_A01_2': RED,
    'Black_2': GLASS, 'Translucent_Glass_Gray_5': GLASS, 'Translucent_Glass_Gray_1': GLASS,
    '0136_Charcoal_1': DARK, '0136_Charcoal_2': DARK, 'Charcoal': DARK, 'Color_008': DARK,
    'Color_B24_1': DARK, 'Beige_2': DARK, 'Color_009_2': DARK, 'drqjwsjg': BODY, 'Brick_Tumbled': BODY,
    'Color_F01': GLASS, '0016_Tomato': RED,
    'Color_006_1': GREY, 'Color_007': GREY, 'Silver_1': GREY, 'LightGray': GREY, 'Color_003_1': GREY,
    'Color_000': LIGHT, 'Color_002_1': LIGHT, 'Green1': GREY, 'Color_C01': GREY,
}


def body_material(c):
    """Livery on the body panels, from the face center (inches)."""
    if c.x < X0 + 75 or c.x > X1 - 75: return RED      # cab ends
    if c.z < 22: return RED                             # skirt
    if c.z > 106: return RED                            # upper band and roof
    return BODY


# One mesh, in meters, materials remapped
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bm = bmesh.new()
for o in meshes:
    tmp = bmesh.new()
    tmp.from_mesh(o.data)
    tmp.transform(o.matrix_world)
    slots = [s.material.name if s.material else '' for s in o.material_slots]
    for f in tmp.faces:
        name = slots[f.material_index] if slots else ''
        new = MAP.get(name, GREY)
        f.material_index = PANEL if new is None else NEW.index(new)
    me = bpy.data.meshes.new('t')
    tmp.to_mesh(me)
    tmp.free()
    bm.from_mesh(me)
for o in meshes: bpy.data.objects.remove(o)
# Cut the faces at the livery's lines, then paint the body panels
for co, no in (((0, 0, 22), (0, 0, 1)), ((0, 0, 106), (0, 0, 1)), ((X0 + 75, 0, 0), (1, 0, 0)), ((X1 - 75, 0, 0), (1, 0, 0))):
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
for f in bm.faces:
    if f.material_index == PANEL: f.material_index = NEW.index(body_material(f.calc_center_median()))
    elif f.material_index in (NEW.index(DARK), NEW.index(BODY)):
        # the cab's nose, dark in Paris, red in Casablanca (the windscreen stays black)
        c = f.calc_center_median()
        if (c.x < X0 + 60 or c.x > X1 - 60) and 22 < c.z < 135 and f.normal.length > 0 and abs(f.normal.z) < 0.9:
            f.material_index = NEW.index(RED)

cy = 333.0  # model y of the axis
modules = []
edges = [X0] + CUTS + [X1]
for i in range(len(edges) - 1):
    lo, hi = edges[i], edges[i + 1]
    part = bm.copy()
    kill = [f for f in part.faces if not (lo <= f.calc_center_median().x < hi or (i == 0 and f.calc_center_median().x < lo) or (i == len(edges) - 2 and f.calc_center_median().x >= hi))]
    bmesh.ops.delete(part, geom=kill, context='FACES')
    xc = (lo + hi) / 2
    # meters, +x forward, origin in the middle of the module on the rails
    part.transform(Matrix.Scale(INCH, 4) @ Matrix.Translation(Vector((-xc, -cy, 0))))
    me = bpy.data.meshes.new(f'module_{i}')
    part.to_mesh(me)
    part.free()
    for m in NEW: me.materials.append(m)
    o = bpy.data.objects.new(f'module_{i}', me)
    bpy.context.scene.collection.objects.link(o)
    o['center'] = round((xc - (X0 + X1) / 2) * INCH, 3)
    o['length'] = round((hi - lo) * INCH, 3)
    modules.append(o)
bm.free()

# Lighter: the dark parts (bellows, bogies, inner shell) decimated, the
# painted panels and glass kept as they are
DECIMATE = {NEW.index(DARK): 0.08, NEW.index(GREY): 0.3}
for o in modules:
    n = len(o.data.polygons)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for idx, ratio in DECIMATE.items():
        part = bm.copy()
        bmesh.ops.delete(part, geom=[f for f in part.faces if f.material_index != idx], context='FACES')
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == idx], context='FACES')
        me = bpy.data.meshes.new('part')
        part.to_mesh(me)
        part.free()
        tmp = bpy.data.objects.new('part', me)
        bpy.context.scene.collection.objects.link(tmp)
        d = tmp.modifiers.new('dec', 'DECIMATE')
        d.ratio = ratio
        bpy.context.view_layer.objects.active = tmp
        bpy.ops.object.modifier_apply(modifier='dec')
        bm.from_mesh(tmp.data)
        bpy.data.objects.remove(tmp)
    bm.to_mesh(o.data)
    bm.free()
    print(o.name, 'faces', n, '->', len(o.data.polygons), 'center', o['center'], 'length', o['length'])

for o in bpy.context.scene.objects: o.select_set(o in modules)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_extras=True)
print('written', out)
