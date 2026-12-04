"""Rendus de contrôle de l'Hôtel Nassa V3 (bâtiment + jardin.glb), Eevee, soleil : perspective comme la planche (« hero »),
façade, gros plan de la façade, vue aérienne.
    blender -b --python tools/hotel_nassa/render_v3.py"""
import bpy, math
from pathlib import Path
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / 'assets/custom_buildings/hotel_nassa_v3'
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in ('hotel_nassa_v3_3d_v2.glb', 'jardin.glb'): bpy.ops.import_scene.gltf(filepath=str(OUT / f))
s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.view_settings.view_transform = 'AgX'
s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True; bg = s.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (.78, .84, .93, 1); bg.inputs[1].default_value = .8
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.collection.objects.link(sun); sun.data.energy = 4.5; sun.data.angle = .02
sun.rotation_euler = (math.radians(48), 0, math.radians(-35))
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -.02)); m = bpy.data.materials.new('sol'); m.diffuse_color = (.6, .6, .6, 1); bpy.context.object.data.materials.append(m)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam
for name, eye, tgt, lens, res in (('v3_hero', (-38, -42, 4.0), (6, 6, 7.5), 30, (1800, 1000)),
                                  ('v3_facade', (7.5, -70, 8), (7.5, 4, 8), 55, (1800, 900)),
                                  ('v3_facade_zoom', (12, -16, 9), (12, 4, 9.5), 35, (1400, 1000)),
                                  ('v3_aerien', (-45, -55, 45), (2, 6, 4), 32, (1800, 1100))):
    cam.location = eye; cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    s.render.resolution_x, s.render.resolution_y = res; s.render.filepath = str(OUT / (name + '.png')); bpy.ops.render.render(write_still=True)
cam.location = (2, -16.5, 1.7); cam.rotation_euler = (Vector((6, -7.8, 1.3)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 35
s.render.resolution_x, s.render.resolution_y = 1600, 800; s.render.filepath = str(OUT / 'v3_portails.png'); bpy.ops.render.render(write_still=True)
