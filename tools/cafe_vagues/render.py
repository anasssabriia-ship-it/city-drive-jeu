"""Rendus de contrôle (Eevee) du café Les Vagues et de Tío Paco, en coordonnées du monde (Blender x, -z, y).
    blender -b --python tools/cafe_vagues/render.py   -> comparaisons/cafe_vagues_20261109/rendu_*.png"""
import bpy, math, json
from pathlib import Path
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[2]; A = ROOT / 'assets/cafe_vagues'; OUT = ROOT / 'comparaisons/cafe_vagues_20261109'
PL = json.loads((Path(__file__).parent / 'plan.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in ('cafe.glb', 'tio_paco.glb', 'mur_vegetal.glb', 'mur_blanc.glb'): bpy.ops.import_scene.gltf(filepath=str(A / f))
s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.view_settings.view_transform = 'AgX'
s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True; bg = s.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (.78, .84, .93, 1); bg.inputs[1].default_value = .8
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.collection.objects.link(sun); sun.data.energy = 4.5; sun.data.angle = .02
sun.rotation_euler = (math.radians(45), 0, math.radians(-120))
bpy.ops.mesh.primitive_plane_add(size=900, location=(-4120, -1340, -.02)); m = bpy.data.materials.new('sol'); m.diffuse_color = (.55, .55, .55, 1); bpy.context.object.data.materials.append(m)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam
B = lambda x, z, y: Vector((x, -z, y))
C = PL['cafe']['C']; F = PL['cafe']['F']; N = PL['cafe']['N']
cm = lambda u, v, h: B(C[0] + F[0] * u + N[0] * v, C[1] + F[1] * u + N[1] * v, h)
T = PL['tio']; P2 = T[1]
for name, eye, tgt, lens in (('rendu_cafe', cm(2, -14, 3.0), cm(11, 5, 2.4), 28),
                             ('rendu_cafe_coin', cm(26, -8, 4.0), cm(14, 6, 2.0), 28),
                             ('rendu_tio', B(-4160, 1335, 4.0), B(-4160, 1365, 3.0), 30),
                             ('rendu_tio_entree', B(-4146, 1345, 2.5), B(-4152, 1360, 3.0), 30),
                             ('rendu_aerien', B(-4060, 1300, 70), B(-4135, 1350, 0), 30),
                             ('rendu_tio_coin', B(-4116, 1346, 2.2), B(-4138, 1361, 3.2), 26)):
    cam.location = eye; cam.rotation_euler = (tgt - eye).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    s.render.resolution_x, s.render.resolution_y = 1500, 860; s.render.filepath = str(OUT / (name + '.png')); bpy.ops.render.render(write_still=True)
