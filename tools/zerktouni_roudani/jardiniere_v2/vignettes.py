"""Vignettes côte à côte de modèles GLB (pour choisir la végétation de la jardinière v2).
    blender -b --python vignettes.py -- <sortie.png> <a.glb> <b.glb> ..."""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; fichiers = a[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
x = 0.0; hmax = 1.0
for f in fichiers:
    avant = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); objs = [o for o in bpy.data.objects if o not in avant]
    bpy.context.view_layer.update()
    ms = [o for o in objs if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    for r in [o for o in objs if o.parent is None]:
        r.location.x += x - mn.x; r.location.y -= (mn.y + mx.y) / 2; r.location.z -= mn.z
    print('TAILLE', f.split('/')[-1], [round(v, 2) for v in (mx - mn)], 'meshes', len(ms))
    x += (mx.x - mn.x) + 1.0; hmax = max(hmax, mx.z - mn.z)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 2000, 800
w = bpy.data.worlds.new('w'); w.color = (0.75, 0.8, 0.85); sc.world = w
s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.data.energy = 4; s.rotation_euler = (math.radians(50), 0, math.radians(30)); sc.collection.objects.link(s)
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c
c.data.type = 'ORTHO'; c.data.ortho_scale = max(x, hmax * 2.5) + 0.5; c.location = (x / 2, -60, hmax * 0.5); c.rotation_euler = (math.radians(88), 0, 0)
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
