"""Décimation forcée (2026-12-03) pour les scans dont le feuillage cale la décimation normale (villa Art déco :
plantes en milliers de feuilles détachées) : soudure à distance donnée (en mètres, modèle déjà normalisé) puis collapse.
    blender -b --python tools/immeuble_residentiel_urbain/souder_decimer.py -- entree.glb sortie.glb distance_m triangles"""
import bpy, bmesh, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o = [x for x in bpy.context.scene.objects if x.type == 'MESH'][0]; me = o.data
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=float(a[2])); bm.to_mesh(me); bm.free()
n0 = sum(len(p.vertices) - 2 for p in me.polygons)
bpy.context.view_layer.objects.active = o; o.select_set(True)
d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1.0, int(a[3]) / n0); d.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier='d')
print('DECIME', n0, '->', sum(len(p.vertices) - 2 for p in me.polygons))
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_image_format='AUTO')
