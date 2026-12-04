"""Replaces the far levels of detail (lod2, lod3) of a model prepared by
tools/prepare_buildings.py with an impostor: a box whose four sides and roof
are pictures of the close-up model (orthographic renders in Blender). For
models whose decimation stalls (many small separate parts).

Usage: blender -b --python tools/impostor_lods.py -- <model.glb>
(rewrites the file)
"""
import bpy, bmesh, sys, os, tempfile
import numpy as np
from mathutils import Vector

path = sys.argv[sys.argv.index('--') + 1]
tmp = tempfile.mkdtemp()
ATLAS = 2048

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
objs = {o.name.split('.')[0]: o for o in bpy.context.scene.objects if o.type == 'MESH'}
lod0 = next(o for n, o in objs.items() if n.startswith('lod0'))
mn = Vector((1e9,) * 3)
mx = Vector((-1e9,) * 3)
for c in lod0.bound_box:
    w = lod0.matrix_world @ Vector(c)
    mn = Vector(map(min, mn, w))
    mx = Vector(map(max, mx, w))
size = mx - mn
ctr = (mn + mx) / 2
print('bounds', tuple(mn), tuple(mx))

# Render setup: only lod0 visible, soft daylight, transparent background
for o in bpy.context.scene.objects:
    o.hide_render = o is not lod0
scene = bpy.context.scene
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engines else 'BLENDER_EEVEE'
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new('w')
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.78, 0.82, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 1.4
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.type = 'ORTHO'
scene.collection.objects.link(cam)
scene.camera = cam


def render(name, eye_dir, w, h, slot_w, slot_h):
    """Orthographic picture of the side facing eye_dir (w x h meters), as
    large as fits in a slot_w x slot_h pixel slot, at the side's exact
    proportions (so the whole picture is the whole side)."""
    k = min(slot_w / w, slot_h / h)
    px_w, px_h = max(1, round(w * k)), max(1, round(h * k))
    scene.render.resolution_x, scene.render.resolution_y = px_w, px_h
    cam.data.sensor_fit = 'AUTO'
    cam.data.ortho_scale = max(w, h)  # spans the longer image side
    dist = size.length * 2
    cam.location = ctr + eye_dir * dist
    cam.data.clip_end = dist * 3
    if eye_dir.z > 0.5:
        cam.rotation_euler = (0, 0, 0)  # looking down, image up = +y
    else:
        cam.rotation_euler = (-eye_dir).to_track_quat('-Z', 'Y').to_euler()
    f = os.path.join(tmp, name + '.png')
    scene.render.filepath = f
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(f)
    return np.array(img.pixels[:]).reshape(px_h, px_w, 4)


# Sides (Blender axes: x across, y depth (front is -y), z up) and their
# slots in the atlas: (x, y, width, height) in pixels, rows from the bottom
half = ATLAS // 2
SLOTS = {'front': (0, 0, half, half), 'back': (half, 0, half, half),
         'left': (0, half, half // 2, half), 'right': (half // 2, half, half // 2, half),
         'top': (half, half, half, half // 2)}
VIEWS = {'front': (Vector((0, -1, 0)), size.x, size.z), 'back': (Vector((0, 1, 0)), size.x, size.z),
         'left': (Vector((-1, 0, 0)), size.y, size.z), 'right': (Vector((1, 0, 0)), size.y, size.z),
         'top': (Vector((0, 0, 1)), size.x, size.y)}
atlas = np.zeros((ATLAS, ATLAS, 4))
uvs = {}
for key, (eye, w, h) in VIEWS.items():
    x, y, sw, sh = SLOTS[key]
    t = render(key, eye, w, h, sw, sh)
    th, tw = t.shape[:2]
    atlas[y:y + th, x:x + tw] = t
    # Half-pixel inset against bleeding
    uvs[key] = ((x + 0.5) / ATLAS, (y + 0.5) / ATLAS, (x + tw - 0.5) / ATLAS, (y + th - 0.5) / ATLAS)
# Background holes (transparent pixels) filled with the concrete grey
alpha = atlas[..., 3:4]
atlas[..., :3] = atlas[..., :3] * alpha + np.array([0.5, 0.5, 0.5]) * (1 - alpha)
atlas[..., 3] = 1
img = bpy.data.images.new('impostor', ATLAS, ATLAS)
img.pixels.foreach_set(atlas.astype(np.float32).ravel())
img.filepath_raw = os.path.join(tmp, 'impostor.png')
img.file_format = 'PNG'
img.save()
img = bpy.data.images.load(img.filepath_raw)

mat = bpy.data.materials.new('impostor')
mat.use_nodes = True
b = mat.node_tree.nodes['Principled BSDF']
b.inputs['Roughness'].default_value = 0.85
t = mat.node_tree.nodes.new('ShaderNodeTexImage')
t.image = img
mat.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])


def box_lod(name):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    sides = [
        # key, corners (bottom-left, bottom-right, top-right, top-left seen from outside), size
        ('front', [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
        ('back', [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)]),
        ('left', [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)]),
        ('right', [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]),
        ('top', [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
    ]
    for key, corners in sides:
        u0, v0, u1, v1 = uvs[key]
        f = bm.faces.new([bm.verts.new(c) for c in corners])
        for l, (u, v) in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
            l[uv].uv = (u, v)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return o


for n, o in list(objs.items()):
    if n.startswith('lod2') or n.startswith('lod3'):
        bpy.data.objects.remove(o, do_unlink=True)
box_lod('lod2')
box_lod('lod3')
for o in scene.objects:
    o.select_set(o.type == 'MESH')
    o.hide_render = False
bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                          export_image_format='JPEG', export_yup=True)
print('impostor written', path, os.path.getsize(path) // 1048576, 'MB')
