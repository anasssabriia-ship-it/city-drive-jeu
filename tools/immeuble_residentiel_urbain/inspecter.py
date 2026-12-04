"""Immeuble résidentiel urbain (Hi3D, 2026-12-03) : stats + rendus des 6 côtés pour repérer la façade.
    blender -b --python tools/immeuble_residentiel_urbain/inspecter.py -- source.glb dossier_sortie"""
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene
objs = [o for o in sc.objects if o.type == 'MESH']
tri = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
print('OBJETS', [(o.name, len(o.data.polygons), [m.name for m in o.data.materials]) for o in objs])
print('TRI', tri, 'MIN', tuple(mn), 'MAX', tuple(mx))
for im in bpy.data.images: print('IMG', im.name, tuple(im.size))
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 800
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.9, 0.9, 0.92, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.2
c = (mn + mx) / 2; R = (mx - mn).length
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = R * 0.9; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
for nom, d in (('px', (1, 0, 0)), ('nx', (-1, 0, 0)), ('py', (0, 1, 0)), ('ny', (0, -1, 0)), ('pz', (0, 0, 1)), ('iso', (-0.7, -1, 0.6))):
    d = Vector(d).normalized(); co.location = c + d * R * 2
    co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y' if abs(d.z) < 0.99 else 'X').to_euler()
    sc.render.filepath = os.path.join(OUT, 'vue_' + nom + '.png'); bpy.ops.render.render(write_still=True)
