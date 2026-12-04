# Gros plans en perspective de la terrasse (Blender, Eevee + soleil) : comprendre les objets fondus.
import bpy, os, sys, math
from mathutils import Vector
S = 33.687; Z0 = -0.3144
argv = sys.argv[sys.argv.index('--')+1:]
src = argv[0]; out = argv[1]; vues = argv[2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x = 1600; sc.render.resolution_y = 1000
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.65, 0.75, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3; sun.rotation_euler = (math.radians(40), 0, math.radians(20))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24; cam.data.clip_start = 0.001; cam.data.clip_end = 10
def P(x, y, z): return Vector((x/S, y/S, Z0 + z/S))
for i, v in enumerate(vues):
    ex, ey, ez, tx, ty, tz = map(float, v.split(','))
    cam.location = P(ex, ey, ez)
    d = P(tx, ty, tz) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, 'gros_plan_%02d.png' % i); bpy.ops.render.render(write_still=True)
