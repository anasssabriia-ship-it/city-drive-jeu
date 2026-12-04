"""Blender --background --python tools/prepare_landmark_lod.py -- source.glb target.glb ratio.
Keep the source coordinate system, materials and UVs. Never overwrite source.
"""
import bpy
import sys
from pathlib import Path

source, target, ratio = sys.argv[sys.argv.index('--') + 1:]
source, target = Path(source).resolve(), Path(target).resolve()
ratio = float(ratio)
if source == target or target.exists() or not 0 < ratio < 1:
    raise ValueError('Use a new destination and a ratio between 0 and 1')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
before = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
for obj in meshes:
    bpy.context.view_layer.objects.active = obj
    modifier = obj.modifiers.new('Distance LOD', 'DECIMATE')
    modifier.ratio = ratio
    modifier.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=modifier.name)
after = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
target.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(target), export_format='GLB', export_image_format='AUTO', export_animations=False)
print(f'LOD_TRIANGLES before={before} after={after} ratio={after / before:.4f}', flush=True)
