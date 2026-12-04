"""Readies a downloaded plant for the Godot map and the game: its pivot put
on the ground under its middle, and its leaves' alpha made a cut-out (glTF
MASK, through a Math ROUND node on the texture's alpha) instead of a blend,
which three.js and Godot draw out of order. Run in Blender:

    blender -b --python tools/fix_plant_glb.py -- <in.glb> <out.glb> [darken]

darken (e.g. 0.7): the textures' colors times it, a little less saturated
(leaves too light a green for the city's palms and ficus).
"""
import sys
import bpy
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[:2]
darken = float(args[2]) if len(args) > 2 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']

# Bake every transform into the meshes, then move them so the pivot is on
# the ground under the middle
for o in meshes:
    o.data.transform(o.matrix_world)
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH':
        bpy.data.objects.remove(o, do_unlink=True)
pts = [v.co for o in meshes for v in o.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
shift = Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
for o in meshes:
    o.data.transform(shift)

# Cut-out leaves
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsdf or not bsdf.inputs['Alpha'].links:
        continue
    src_socket = bsdf.inputs['Alpha'].links[0].from_socket
    rnd = nodes.new('ShaderNodeMath')
    rnd.operation = 'ROUND'
    links.new(src_socket, rnd.inputs[0])
    links.new(rnd.outputs[0], bsdf.inputs['Alpha'])
    print('MASK', m.name)
if darken:
    import numpy as np
    for im in bpy.data.images:
        if im.size[0] == 0:
            continue
        px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
        grey = px[:, :3].mean(1, keepdims=True)
        px[:, :3] = (grey + (px[:, :3] - grey) * 0.85) * darken
        im.pixels.foreach_set(px.ravel())
        im.pack()
        print('DARKENED', im.name)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB')
print('PLANT written', out, 'size', [round(hi[i] - lo[i], 2) for i in range(3)])
