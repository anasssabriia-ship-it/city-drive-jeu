"""Rendu de contrôle « depuis la chaussée » d'une jardinière (centrée à l'origine) : caméra à 1,7 m, à 5 m du terre-plein,
regard le long du terre-plein ; ciel Nishita, sol gris. blender -b --python vue_rue.py -- modele.glb sortie.png"""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
P = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
ax = 0 if hi.x - lo.x > hi.y - lo.y else 1
cam_p = Vector((0, 0, 1.7)); cam_p[ax] = lo[ax] + 6; cam_p[1 - ax] = (lo[1 - ax] + hi[1 - ax]) / 2 + 6
cib = Vector((0, 0, 0.8)); cib[ax] = lo[ax] + 40; cib[1 - ax] = (lo[1 - ax] + hi[1 - ax]) / 2
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.01))
g = bpy.data.materials.new('sol'); g.use_nodes = True; g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.08, 0.08, 0.085, 1)
bpy.context.object.data.materials.append(g)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.scene.collection.objects.link(cam); cam.location = cam_p
cam.rotation_euler = (cib - cam_p).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 28; bpy.context.scene.camera = cam
w = bpy.context.scene.world or bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
sky = w.node_tree.nodes.new('ShaderNodeTexSky'); w.node_tree.links.new(sky.outputs['Color'], w.node_tree.nodes['Background'].inputs['Color'])
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), 0, math.radians(35)); bpy.context.scene.collection.objects.link(sun)
r = bpy.context.scene.render; r.engine = 'CYCLES'; bpy.context.scene.cycles.samples = 48; r.resolution_x, r.resolution_y = 1400, 800
try: bpy.context.scene.view_settings.view_transform = 'AgX'
except Exception: pass
r.filepath = a[1]; bpy.ops.render.render(write_still=True); print('RENDU', a[1])
