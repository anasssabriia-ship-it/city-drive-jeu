"""Met un scan Hi3D aux conventions du kit (2026-12-03) : mètres (hauteur donnée), façade avant (côté -y de Blender)
en y = 0, soit glTF z = 0 vers +z, base au sol, centré en x. Rien d'autre ne change.
    blender -b --python tools/immeuble_residentiel_urbain/normaliser.py -- entree.glb sortie.glb hauteur_m"""
import bpy, sys
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
for o in [x for x in bpy.context.scene.objects if x.type == 'MESH']:
    bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
objs = [x for x in bpy.context.scene.objects if x.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
s = float(a[2]) / (mx.z - mn.z)
for o in objs:
    o.data.transform(Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -mn.y, -mn.z)))); o.data.transform(Matrix.Scale(s, 4))
print('DIMS', round((mx.x - mn.x) * s, 2), round((mx.y - mn.y) * s, 2), a[2])
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_image_format='AUTO')
