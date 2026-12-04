"""Rendu de contrôle du mur végétalisé, côté rue, à l'abscisse s : blender -b --python vue.py -- s distance sortie.png"""
import bpy, json, sys, math
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; s, d, out = float(a[0]), float(a[1]), a[2]
R = 'C:/dev/game/'; PL = json.load(open(R + 'tools/mur_vegetalise/plan.json'))
lg = np.array(PL['ligne']); cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(lg, axis=0).T))])
i = min(max(int(np.searchsorted(cum, s)) - 1, 0), len(lg) - 2); t = (lg[i + 1] - lg[i]) / np.linalg.norm(lg[i + 1] - lg[i])
p = lg[i] + t * (s - cum[i]); n = np.array([-t[1], t[0]]); zc = np.array(PL['zone']).mean(0)
if (p + n - zc) @ n < (p - zc) @ n: n = -n
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=R + 'assets/mur_vegetalise/mur.glb')
import os
if os.path.exists(R + 'assets/mur_vegetalise/haies.glb'): bpy.ops.import_scene.gltf(filepath=R + 'assets/mur_vegetalise/haies.glb')
G = lambda x, z, h: Vector((float(x), -float(z), float(h)))
bpy.ops.mesh.primitive_plane_add(size=400, location=G(p[0], p[1], -.02))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam)
c = p + n * d - t * d * .35; cam.location = G(c[0], c[1], 1.7)
dirv = G(p[0], p[1], 1.5) - cam.location; cam.rotation_euler = dirv.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 28
bpy.context.scene.camera = cam
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); bpy.context.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), 0, math.radians(30)); sun.data.energy = 4
w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1400, 700
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
