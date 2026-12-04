"""Megarama cut along the user's red line (2026-11-03, screenshot 2026-11-02_23-51): the west part
(the Opera side, where the parking goes) removed, the roundabout side kept, the cut closed by a white
wall as high as the building there.

    blender -b --python tools/corniche_elargie/cut_megarama.py -- <in.glb> <out.glb>

The line is in game coordinates (x, z); the model's placement comes from assets/godot/edits.json
(node 'megarama'): it is turned into the model's own glTF space (Blender: x, -z, y).
"""
import bpy, bmesh, sys, json, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
A, B = (-3299.0, 927.0), (-3266.0, 872.5)     # game x, z (from tools/corniche_elargie/user_lines.json, red on the roof)
KEEP = (-3220.0, 930.0)                        # a point of the kept side (toward the roundabout)


def find(x, name):
    if isinstance(x, dict):
        if x.get('name') == name and 'matrix' in x: return x
        for v in x.values():
            r = find(v, name)
            if r: return r
    elif isinstance(x, list):
        for v in x:
            r = find(v, name)
            if r: return r


node = find(json.load(open('assets/godot/edits.json')), 'megarama')
m = node['matrix']                              # column-major 4x4 (three.js), glTF axes
M = Matrix([[m[0], m[4], m[8], m[12]], [m[1], m[5], m[9], m[13]], [m[2], m[6], m[10], m[14]], [0, 0, 0, 1]])
Minv = M.inverted()
to_local = lambda x, z: Minv @ Vector((x, 0, z))           # glTF model space
to_bl = lambda v: Vector((v.x, -v.z, v.y))                  # glTF -> Blender

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
a, b, k = to_bl(to_local(*A)), to_bl(to_local(*B)), to_bl(to_local(*KEEP))
d = (b - a); d.z = 0; d.normalize()
n = Vector((-d.y, d.x, 0))
if (k - a).dot(n) < 0: n = -n                               # normal toward the kept side

top, wall_mat, removed = 0.0, None, 0
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH': continue
    mw = o.matrix_world; inv = mw.inverted()
    co = inv @ a; no = (inv.to_3x3().transposed() @ n).normalized()
    bm = bmesh.new(); bm.from_mesh(o.data)
    before = len(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True)
    removed += before - len(bm.faces)
    for v in bm.verts:
        w = mw @ v.co
        if abs((w - a).dot(n)) < 0.05: top = max(top, w.z)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    if not wall_mat and o.data.materials:
        for mat in o.data.materials:
            if mat and 'white' in mat.name.lower(): wall_mat = mat
print('faces removed', removed, 'height at the cut', round(top, 2))

# the new wall along the cut, inside the building's outline at that line
lo, hi = 1e9, -1e9
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        if abs((w - a).dot(n)) < 0.05:
            t = (w - a).dot(d); lo = min(lo, t); hi = max(hi, t)
p0, p1 = a + d * lo, a + d * hi
th = 0.3
verts = [p0 + n * 0.02, p1 + n * 0.02, p1 + n * (0.02 + th), p0 + n * (0.02 + th)]
verts = [Vector((v.x, v.y, 0)) for v in verts] + [Vector((v.x, v.y, top)) for v in verts]
faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
me = bpy.data.meshes.new('facade_coupe'); me.from_pydata(verts, [], faces); me.update()
ob = bpy.data.objects.new('facade_coupe', me); bpy.context.scene.collection.objects.link(ob)
if not wall_mat:
    wall_mat = bpy.data.materials.new('facade_coupe_blanc'); wall_mat.use_nodes = True
    wall_mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.86, 0.86, 0.84, 1)
me.materials.append(wall_mat)
# box UVs (metres / 4) so a textured white keeps its scale
uv = me.uv_layers.new()
for poly in me.polygons:
    nz = poly.normal
    for li in poly.loop_indices:
        v = me.vertices[me.loops[li].vertex_index].co
        u = (v - p0).dot(d) if abs(nz.z) < 0.5 else v.x
        uv.data[li].uv = (u / 4, (v.z if abs(nz.z) < 0.5 else v.y) / 4)
print('wall', round((p1 - p0).length, 1), 'm x', round(top, 1), 'm, material', wall_mat.name)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_yup=True, export_image_format='AUTO')
