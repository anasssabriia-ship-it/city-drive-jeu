"""Rendu de contrôle d'un escalier (avec la promenade et la dune) : blender -b --python vue.py -- k sortie.png [recul]"""
import bpy, json, sys, math
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; k, out = int(a[0]), a[1]; rec = float(a[2]) if len(a) > 2 else 14
R = 'C:/dev/game/'; st = json.load(open(R + 'tools/corniche_escaliers/sites.json'))['sites'][k]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=R + f'assets/corniche_escaliers/escalier_{k}.glb')
ch = int(st['u'] // 400)
for f in (f'assets/corniche_mall/chunk_{ch}.glb', f'assets/corniche_mall/dunes_{ch}.glb'):
    bpy.ops.import_scene.gltf(filepath=R + f)
E = np.array(st['emprise']); c = np.array(st['centre']); t = (E[1] - E[0]) / np.linalg.norm(E[1] - E[0]); n = (E[3] - E[0]) / np.linalg.norm(E[3] - E[0])
G = lambda p, h: Vector((float(p[0]), -float(p[1]), float(h)))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam)
pc = c - n * rec - t * rec * .45; cam.location = G(pc, 4.5)
cam.rotation_euler = (G(c, .8) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 26; bpy.context.scene.camera = cam
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); bpy.context.collection.objects.link(sun)
sun.rotation_euler = (math.radians(45), 0, math.radians(200)); sun.data.energy = 4
w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.2
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1400, 760
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
