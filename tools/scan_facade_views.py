"""Straight-on views of a scanned building's four sides, in its texture
colors (no lighting), to cut facade textures from (tools/build_facade_kit.py).

Usage: blender -b --python tools/scan_facade_views.py -- <model.glb> <out_dir> [px 4096]

Writes <out_dir>/<side>.png (side: front/back/left/right along the model's
axes) and views.json: for each view its size in model units (width, height)
and the pixels per unit.
"""
import bpy, sys, os, json
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[0], args[1]
px = int(args[2]) if len(args) > 2 else 4096
os.makedirs(out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
lo = Vector((1e9, 1e9, 1e9))
hi = Vector((-1e9, -1e9, -1e9))
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        lo = Vector(map(min, lo, w))
        hi = Vector(map(max, hi, w))
size = hi - lo
mid = (lo + hi) / 2

scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
shading = scene.display.shading
shading.light = 'FLAT'
shading.color_type = 'TEXTURE'
shading.show_backface_culling = True
scene.view_settings.view_transform = 'Standard'
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'

cam_data = bpy.data.cameras.new('cam')
cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('cam', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

# (direction the camera looks from, width axis)
SIDES = {
    'front': (Vector((0, -1, 0)), 0),
    'back': (Vector((0, 1, 0)), 0),
    'left': (Vector((-1, 0, 0)), 1),
    'right': (Vector((1, 0, 0)), 1),
}
views = {}
for name, (d, wa) in SIDES.items():
    w, h = size[wa], size.z
    span = max(w, h) * 1.02
    cam_data.ortho_scale = span
    cam_data.clip_start = 0.001
    cam_data.clip_end = size.length * 3
    cam.location = mid + d * size.length
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = px if w >= h else max(16, int(px * w / h))
    scene.render.resolution_y = px if h >= w else max(16, int(px * h / w))
    scene.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)
    views[name] = {'width': w, 'height': h, 'px_per_unit': px / span}
json.dump({'size': list(size), 'views': views}, open(os.path.join(out, 'views.json'), 'w'), indent=1)
print('VIEWS written', out, list(size))
