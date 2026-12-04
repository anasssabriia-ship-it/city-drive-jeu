"""Rendus avant/après avec la même caméra (Cycles faible échantillonnage, fond clair).
blender -b -t 4 --python render.py -- <glb> <prefix> [vues...]   vues : ref (comme le panneau haut-gauche de la référence), trois, cote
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
s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True
bg = s.world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.85, .88, .93, 1); bg.inputs['Strength'].default_value = 1.0
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object; sun.data.energy = 3.5; sun.data.angle = .06
sun.rotation_euler = Vector((.35, .75, -1)).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=600, location=(12, 7, -.21))
g = bpy.data.materials.new('sol'); g.use_nodes = True
g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.78, .78, .76, 1)
bpy.context.object.data.materials.append(g)
bpy.ops.object.camera_add(); cam = bpy.context.object; s.camera = cam; cam.data.clip_end = 2000
CAMS = dict(ref=((34, -26.5, 8.5), (12.6, 5, 6.2), 30, (1300, 760)),
            trois=((-22, -34, 26), (13, 6, 4), 30, (1300, 860)),
            cote=((52, -14, 7), (18, 4, 5.5), 35, (1300, 760)))
for v in views:
    loc, tgt, lens, res = CAMS[v]
    s.render.resolution_x, s.render.resolution_y = res
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    s.render.filepath = f'{prefix}_{v}.png'; bpy.ops.render.render(write_still=True)
