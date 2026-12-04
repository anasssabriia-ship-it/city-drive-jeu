"""Render a GLB (old Codex or new Claude) with fixed cameras/lights for comparison.
Usage: blender -b -t 4 --python render_claude.py -- <glb> <out_prefix> view[,view...]
Prints bounds and triangle count of the imported meshes.
"""
import sys
import bpy
from mathutils import Vector

glb, prefix, views = sys.argv[sys.argv.index('--') + 1:][:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3); tris = 0
for o in meshes:
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print('BOUNDS', tuple(round(c, 3) for c in lo), tuple(round(c, 3) for c in hi), 'TRIS', tris)

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.threads_mode = 'FIXED'
scene.render.threads = 4
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = .25
scene.world = bpy.data.worlds.new('Studio')
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (.85, .87, .9, 1)
bg.inputs['Strength'].default_value = .6
ground = bpy.data.materials.new('sol')
ground.use_nodes = True
ground.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.8, .8, .78, 1)
bpy.ops.mesh.primitive_plane_add(size=300, location=(6, 3, -.15))
bpy.context.object.data.materials.append(ground)
bpy.ops.object.light_add(type='SUN', location=(0, 0, 20))
sun = bpy.context.object
sun.data.energy = 3.2
sun.data.angle = .08
sun.rotation_euler = (Vector((0, 0, 0)) - Vector((-6, -10, 14))).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.camera_add()
cam = bpy.context.object
scene.camera = cam
VIEWS = {
    # close to the reference: nearly frontal, right side visible, eye slightly up
    'ref': ((20.0, -20.5, 6.0), (6.6, 3.4, 4.3), 42, (1200, 800)),
    'tq': ((-14.0, -17.0, 11.0), (6.0, 3.5, 3.2), 35, (1200, 800)),
    'top': ((24, -22, 20), (6, 3.5, 3.0), 35, (1200, 800)),
}
for name in views.split(','):
    loc, target, lens, res = VIEWS[name]
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = prefix + name + '.png'
    bpy.ops.render.render(write_still=True)
    print('RENDERED', scene.render.filepath, flush=True)
