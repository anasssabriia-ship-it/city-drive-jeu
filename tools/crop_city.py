"""Crops a square district out of a large city model and exports it as GLB.

Usage (Blender 3.x or newer, headless):
  blender -b --python tools/crop_city.py -- <source.fbx> <out.glb> <center_x> <center_y> <half_size>

Coordinates are in the source's meters (Blender Z-up). Examples:
  blender -b --python tools/crop_city.py -- 2025-M-049.fbx assets/casablanca.glb -1200 2800 800
  blender -b --python tools/crop_city.py -- 2025-M-049.fbx assets/casablanca_mosque.glb -900 3950 700

Faces outside the square are deleted and the district is moved to the origin
with the lowest terrain point at 0; then city_processing.process() cleans it
(smoothed roads, sidewalks, grounded buildings...).
"""
import bpy, bmesh, sys, math, mathutils
from mathutils import Vector
from mathutils.bvhtree import BVHTree

src, out, cx, cy, half = sys.argv[-5], sys.argv[-4], float(sys.argv[-3]), float(sys.argv[-2]), float(sys.argv[-1])

# --- Import and crop -------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH':
        bpy.data.objects.remove(o, do_unlink=True)
zmin = 1e9
for o in list(bpy.context.scene.objects):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    out_faces = [f for f in bm.faces if abs(f.calc_center_median().x - cx) > half or abs(f.calc_center_median().y - cy) > half]
    bmesh.ops.delete(bm, geom=out_faces, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if not bm.faces:
        bm.free(); bpy.data.objects.remove(o, do_unlink=True); continue
    if o.name == 'Terrain':
        zmin = min(v.co.z for v in bm.verts)
    bm.to_mesh(o.data); bm.free()
    o.matrix_world = mathutils.Matrix.Identity(4)
shift = mathutils.Matrix.Translation((-cx, -cy, -zmin))
for o in bpy.context.scene.objects:
    o.data.transform(shift)

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from city_processing import process
props = process(offset=(cx, cy))
import json
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
json.dump(props, open(out.rsplit('.', 1)[0] + '.props.json', 'w'))

bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True,
                          export_cameras=False, export_lights=False, export_materials='EXPORT')
