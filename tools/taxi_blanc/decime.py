"""Le grand taxi blanc (Dacia Lodgy à damiers turquoise), étape 1 (2026-11-09) : le modèle IA de l'utilisateur
(assets/taxi_blanc/source/lodgy_ia.glb, 2 M de triangles, une seule texture) soudé, allégé à ~45 000 triangles et mis
à l'échelle réelle (4,50 m), avant vers -y (Blender). Sortie : assets/taxi_blanc/source/lodgy_decime.glb
    blender -b --python tools/taxi_blanc/decime.py"""
import bpy, bmesh
from pathlib import Path
from mathutils import Matrix
ROOT = Path(__file__).resolve().parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets/taxi_blanc/source/lodgy_ia.glb'))
o = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
ys = [v.co.y for v in o.data.vertices]; K = 4.50 / (max(ys) - min(ys))
o.data.transform(Matrix.Scale(K, 4))
bm = bmesh.new(); bm.from_mesh(o.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
bm.to_mesh(o.data); bm.free()
n0 = len(o.data.polygons)
bpy.context.view_layer.objects.active = o; o.select_set(True)
d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = 45000 / n0; d.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier='dec')
print('faces', n0, '->', len(o.data.polygons), 'échelle', round(K, 4))
bpy.ops.export_scene.gltf(filepath=str(ROOT / 'assets/taxi_blanc/source/lodgy_decime.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG')
