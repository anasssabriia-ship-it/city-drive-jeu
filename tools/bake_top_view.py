"""A model's top view baked to an image (its colors, flat-lit, straight down):
ground scans made into ground textures.

    blender -b --python tools/bake_top_view.py -- <model.glb> <out.png> [pixels]
"""
import bpy, sys
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[:2]
px = int(args[2]) if len(args) > 2 else 2048
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
c = (mn + mx) / 2
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.scene.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(mx.x - mn.x, mx.y - mn.y)
cam.location = (c.x, c.y, mx.z + 10); cam.rotation_euler = (0, 0, 0)
s = bpy.context.scene; s.camera = cam
s.render.engine = 'BLENDER_WORKBENCH'; s.display.shading.light = 'FLAT'; s.display.shading.color_type = 'TEXTURE'
s.view_settings.view_transform = 'Standard'
w, h = mx.x - mn.x, mx.y - mn.y
s.render.resolution_x = px if w >= h else int(px * w / h); s.render.resolution_y = px if h >= w else int(px * h / w)
s.render.filepath = out
bpy.ops.render.render(write_still=True)
print('TOP', out, round(w, 3), 'x', round(h, 3), 'model units')
