"""Rendus de contrôle du quartier rose sous les angles de la planche -> comparaisons/quartier_rose_20261124/rendu_*.png
    blender -b --python tools/quartier_rose/rendu.py"""
import bpy, math
from mathutils import Vector
R = 'C:/dev/game/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=R + 'assets/quartier_rose/quartier_rose.glb')
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1280, 720
w = bpy.data.worlds.new('ciel'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.75, 0.85, 1.0, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
s = bpy.data.objects.new('soleil', bpy.data.lights.new('soleil', 'SUN')); sc.collection.objects.link(s)
s.data.energy = 4.0; s.rotation_euler = (math.radians(50), 0, math.radians(-35))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
VUES = {'iso': ((-25, -60, 45), (50, 2, 4), 35), 'face': ((64, -80, 7), (64, 0, 7), 30), 'bloc': ((100, -14, 3), (118, 0, 6), 30),
        'rue': ((110, -9, 2.0), (40, -2, 5), 28), 'balcon': ((-6, -14, 11), (45, -4, 3), 30), 'proche': ((8, -9, 1.7), (30, 0, 6), 30)}
for nom, (p, c, f) in VUES.items():
    cam.location = p; cam.data.lens = f; cam.data.clip_end = 1000
    cam.rotation_euler = (Vector(c) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = R + 'comparaisons/quartier_rose_20261124/rendu2_%s.png' % nom; bpy.ops.render.render(write_still=True)
