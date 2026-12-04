"""Vue de contrôle cadrée comme une planche (2026-11-11) : trois quarts avant gauche, légèrement en hauteur.
    blender -b --python vue.py -- <clé> [azimut° élévation° distance×]   -> assets/models_touche_claude/<clé>/vue_planche.png"""
import bpy, sys, math
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUT
a = sys.argv[sys.argv.index('--') + 1:]; key = a[0]; az = float(a[1]) if len(a) > 1 else -32; el = float(a[2]) if len(a) > 2 else 16; k = float(a[3]) if len(a) > 3 else 1.0
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(OUT / key / (key + '_claude.glb')))
sc = bpy.context.scene; obs = [o for o in sc.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); c = (lo + hi) / 2; size = hi - lo
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.render.resolution_x, sc.render.resolution_y = 1600, 700; sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.85, .9, 1, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .8; sc.world = w
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 3.2; s.data.angle = math.radians(10); s.rotation_euler = (math.radians(50), 0, math.radians(-35))
bpy.ops.mesh.primitive_plane_add(size=max(size) * 6, location=(c.x, c.y, lo.z - .01)); g = bpy.context.object; mt = bpy.data.materials.new('sol'); mt.diffuse_color = (.93, .93, .92, 1); g.data.materials.append(mt)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 40; cam.data.clip_end = 3000
r = max(size.x, size.y) * 1.05 * k; A = math.radians(az); E = math.radians(el)
cam.location = c + Vector((math.sin(A) * math.cos(E), -math.cos(A) * math.cos(E), math.sin(E))) * r
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = str(OUT / key / 'vue_planche.png'); bpy.ops.render.render(write_still=True)
