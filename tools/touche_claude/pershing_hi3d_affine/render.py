"""Rendus avant/après, même caméra et éclairage (Cycles faible échantillonnage, fond clair).
blender -b -t 4 --python render.py -- <glb> <prefix> [vues...]   vues : ref (avant-gauche comme la référence), tq (trois-quarts avant-droit)
"""
import bpy, sys
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
glb, prefix, views = args[0], args[1], (args[2:] or ['ref'])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.samples = 32; s.cycles.use_denoising = True
s.cycles.device = 'CPU'; s.render.threads_mode = 'FIXED'; s.render.threads = 4
s.view_settings.view_transform = 'Standard'
s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True
bg = s.world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.85, .88, .93, 1); bg.inputs['Strength'].default_value = .75
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object; sun.data.energy = 2.6; sun.data.angle = .06
sun.rotation_euler = Vector((-.7, -.35, -.6)).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -.01))
g = bpy.data.materials.new('sol'); g.use_nodes = True
g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.8, .8, .78, 1)
bpy.context.object.data.materials.append(g)
bpy.ops.object.camera_add(); cam = bpy.context.object; s.camera = cam
CAMS = dict(ref=((75, -14, 11.0), (0, 0, 11.0), 46),
            tq=((48, 42, 22), (0, -1, 8), 38), det=((26, -14, 6), (6, -6, 7), 30))
s.render.resolution_x, s.render.resolution_y = 1500, 840
for v in views:
    loc, tgt, lens = CAMS[v]
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    s.render.filepath = f'{prefix}_{v}.png'; bpy.ops.render.render(write_still=True)
