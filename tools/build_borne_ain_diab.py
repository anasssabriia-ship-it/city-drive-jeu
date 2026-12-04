"""The bollard of the Ain Diab corniche (the user's picture, 2026-10-24):
the « simple_bollard » of « PSX style bollards » (valse kamerplant,
Sketchfab) made 1.5 times thicker (as stocky as in the picture) and
repainted from it, from the top: a light grey cap, a thin white line, a
grey ring, two blue reflective bands with a grey gap, the grey post. The
bands are cut into the mesh (bisect), one plain material each. Run in
Blender:

    blender -b --python tools/build_borne_ain_diab.py -- <psx_style_bollards.glb> <out.glb>
"""
import sys
import bpy
import bmesh
from mathutils import Vector

src, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
keep = next(o for o in bpy.context.scene.objects if o.type == 'MESH' and o.parent and o.parent.name == 'simple_bollard')
# Its geometry in world space, standing on the origin
mesh = keep.data.copy()
mesh.transform(keep.matrix_world)
pts = [v.co for v in mesh.vertices]
cx = sum(p.x for p in pts) / len(pts)
cy = sum(p.y for p in pts) / len(pts)
z0 = min(p.z for p in pts)
mesh.transform(__import__('mathutils').Matrix.Translation((-cx, -cy, -z0)))
mesh.transform(__import__('mathutils').Matrix.Diagonal((1.5, 1.5, 1.0, 1.0)))
top = max(v.co.z for v in mesh.vertices)
for o in list(bpy.context.scene.objects):
    bpy.data.objects.remove(o, do_unlink=True)

# Bands, from the top (m down from it) and their colors (sRGB, from the picture)
BANDS = [
    (0.00, 0.06, 'cap', '#c9ccd2', 0.5),
    (0.06, 0.08, 'line', '#eef0f4', 0.6),
    (0.08, 0.14, 'ring', '#5c5955', 0.7),
    (0.14, 0.26, 'blue', '#1452a0', 0.35),
    (0.26, 0.33, 'gap', '#5c5955', 0.7),
    (0.33, 0.42, 'blue', '#1452a0', 0.35),
    (0.42, 9.00, 'post', '#625f5e', 0.75),
]


def linear(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


mats = {}
for _, _, name, color, rough in BANDS:
    if name in mats:
        continue
    m = bpy.data.materials.new('ain_diab_' + name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = linear(color)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = 0.0
    mats[name] = m

bm = bmesh.new()
bm.from_mesh(mesh)
for a, _, _, _, _ in BANDS[1:]:
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, top - a), plane_no=(0, 0, 1))
obj_mesh = bpy.data.meshes.new('borne_ain_diab')
bm.to_mesh(obj_mesh)
bm.free()
obj = bpy.data.objects.new('borne_ain_diab', obj_mesh)
bpy.context.scene.collection.objects.link(obj)
order = list(mats)
for m in mats.values():
    obj.data.materials.append(m)
for f in obj.data.polygons:
    d = top - f.center.z
    name = next(n for a, b, n, _, _ in BANDS if a <= d < b)
    f.material_index = order.index(name)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_materials='EXPORT')
print('BORNE written', out, 'height', round(top, 2))
