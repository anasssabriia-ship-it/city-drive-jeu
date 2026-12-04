"""Réimporte un GLB et le rend avec des caméras fixes (identiques Avant/Après).
usage : blender -b -t 4 --python render_compare.py -- in.glb out_prefix [views]"""
import sys, json, math
import bpy
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
glb, prefix = a[0], a[1]
want = a[2].split(',') if len(a) > 2 else ['ref', 'tq']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb); bpy.context.view_layer.update()
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box]
lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
tris = 0
for o in meshes:
    o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
json.dump(dict(bounds_min=lo, bounds_max=hi, triangles=tris, objects=len(meshes)), open(prefix + '_stats.json', 'w'), indent=1)
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.samples = 32; s.cycles.use_denoising = True; s.cycles.device = 'CPU'
s.render.threads_mode = 'FIXED'; s.render.threads = 4
s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True
bg = s.world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.85, .88, .93, 1); bg.inputs['Strength'].default_value = .8
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 4.0; sun.data.angle = .05; sun.rotation_euler = (math.radians(48), 0, math.radians(-40))
C = Vector((17, 7, 3.6))
views = {'ref': ((-0.22, -1.0, 0.10), 46, 32, (1600, 900)),
         'tq': ((1.0, -1.1, 0.75), 40, 32, (1400, 1000))}
bpy.ops.object.camera_add(); cam = bpy.context.object; s.camera = cam
for name in want:
    d, dist, lens, res = views[name]
    cam.location = C + Vector(d).normalized() * dist
    cam.rotation_euler = (C - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = prefix + '_' + name + '.png'; bpy.ops.render.render(write_still=True)
