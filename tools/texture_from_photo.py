"""A shape generated from a picture (Hunyuan3D-2mini, ~/tools/Hunyuan3D-2/
gen_shape.py: geometry only) made a game prop: decimated to <faces>, UV
unwrapped, its picture projected on it from the front (the back gets the
front's colors, mirrored: a prop seen from all sides), baked to a
<px> texture, scaled to <height> m, its foot at 0, centered.

    blender -b --python tools/texture_from_photo.py -- <shape.glb> <cut.png> <out.glb> [faces 8000] [height 1.0] [px 1024]

<cut.png>: the picture with its background cut away (gen_shape.py writes
it next to the shape): its opaque part's box is fitted on the shape's
front view (glTF +z: Blender -y).
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
src, cut, out = args[:3]
FACES = int(args[3]) if len(args) > 3 else 8000
HEIGHT = float(args[4]) if len(args) > 4 else 1.0
PX = int(args[5]) if len(args) > 5 else 1024

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
parts = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in bpy.context.scene.objects: o.select_set(o in parts)
bpy.context.view_layer.objects.active = parts[0]
if len(parts) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
ob.data.transform(ob.matrix_world); ob.matrix_world.identity(); ob.parent = None
for o in [o for o in bpy.context.scene.objects if o != ob]: bpy.data.objects.remove(o)
me = ob.data

# weld, then decimate (collapse) to FACES
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.to_mesh(me); bm.free()
d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = min(1.0, FACES / max(1, len(me.polygons)))
bpy.ops.object.modifier_apply(modifier=d.name)

# size: HEIGHT tall, foot at 0, centered on x, y
co = np.array([v.co[:] for v in me.vertices])
mn, mx = co.min(0), co.max(0)
s = HEIGHT / (mx[2] - mn[2])
for v in me.vertices:
    v.co = Vector(((v.co.x - (mn[0] + mx[0]) / 2) * s, (v.co.y - (mn[1] + mx[1]) / 2) * s, (v.co.z - mn[2]) * s))
co = np.array([v.co[:] for v in me.vertices]); mn, mx = co.min(0), co.max(0)

# the picture's opaque box
img = bpy.data.images.load(os.path.abspath(cut)); img.pack()
w, h = img.size
px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)          # (row 0 at the bottom)
ys, xs = np.nonzero(px[..., 3] > 0.5)
bx0, bx1, by0, by1 = xs.min() / w, (xs.max() + 1) / w, ys.min() / h, (ys.max() + 1) / h

# UVs for the bake, and the projection (front view: x across, z up) as a second UV map
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003)
bpy.ops.object.mode_set(mode='OBJECT')
me.uv_layers[0].name = 'bake'
proj = me.uv_layers.new(name='proj')
for poly in me.polygons:
    for li in poly.loop_indices:
        v = me.vertices[me.loops[li].vertex_index].co
        u = bx0 + (v.x - mn[0]) / (mx[0] - mn[0]) * (bx1 - bx0)
        t = by0 + (v.z - mn[2]) / (mx[2] - mn[2]) * (by1 - by0)
        proj.data[li].uv = (u, t)

# bake: emission from the picture through the projection UVs, into the bake UVs
mat = bpy.data.materials.new('photo'); mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'proj'
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.extension = 'EXTEND'
em = nt.nodes.new('ShaderNodeEmission'); outn = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(uvn.outputs['UV'], tex.inputs['Vector']); nt.links.new(tex.outputs['Color'], em.inputs['Color'])
nt.links.new(em.outputs['Emission'], outn.inputs['Surface'])
target = bpy.data.images.new('prop_color', PX, PX)
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = target; nt.nodes.active = tn
me.materials.clear(); me.materials.append(mat)
me.uv_layers.active = me.uv_layers['bake']
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
sc.render.bake.margin = 8
bpy.ops.object.bake(type='EMIT')
target.pack()

# the game's material: the baked color, the projection map dropped
nt.nodes.clear()
uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'bake'
t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = target
bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = 0.8
outn = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(uvn.outputs['UV'], t2.inputs['Vector']); nt.links.new(t2.outputs['Color'], bs.inputs['Base Color'])
nt.links.new(bs.outputs['BSDF'], outn.inputs['Surface'])
me.uv_layers.remove(me.uv_layers['proj'])
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=False, export_image_format='JPEG', export_jpeg_quality=90)
print('PROP', out, len(me.polygons), 'faces,', round(mx[0] - mn[0], 2), 'x', round(mx[1] - mn[1], 2), 'x', round(HEIGHT, 2), 'm', os.path.getsize(out) // 1000, 'kB')
