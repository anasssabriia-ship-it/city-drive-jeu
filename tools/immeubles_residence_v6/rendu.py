"""Rendus de contrôle : face et 3/4 (soleil rasant de côté pour lire le relief) -> comparaisons/immeubles_residence_20261124/<nom>_{face,34}.png
    blender -b --python tools/immeubles_residence_v6/rendu.py -- fichier.glb prefixe"""
import bpy, math, sys
from mathutils import Vector
src, pre = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
ms = [o for o in bpy.data.objects if o.type == 'MESH']; pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
lo = Vector([min(p[k] for p in pts) for k in range(3)]); hi = Vector([max(p[k] for p in pts) for k in range(3)]); c = (lo + hi) / 2
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 700, 900; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('c'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.85, 0.95, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sc.collection.objects.link(s); s.data.energy = 3.5
s.rotation_euler = (math.radians(55), 0, math.radians(-40))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
H = hi.z - lo.z
VUES = [('face', Vector((c.x, lo.y - H * 1.9, c.z)), 50), ('34', Vector((c.x - H * 1.2, lo.y - H * 1.4, c.z + H * 0.25)), 45)]
if len(sys.argv[sys.argv.index('--') + 1:]) > 2:                     # vues de détail : fenêtres/RDC rapprochés, toit en plongée
    VUES += [('proche', Vector((c.x - 3.5, lo.y - 5.5, lo.z + 3.5)), 30, Vector((c.x, lo.y, lo.z + 4.0))),
             ('toit', Vector((c.x - 6, lo.y - 7, hi.z + 7)), 35, Vector((c.x, (lo.y + hi.y) / 2, hi.z - 1)))]
for v in VUES:
    nom, p, f = v[:3]; c2 = v[3] if len(v) > 3 else c
    cam.location = p; cam.data.lens = f; cam.rotation_euler = (c2 - p).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = pre + '_%s.png' % nom; bpy.ops.render.render(write_still=True)
