"""Rendus avant/après avec la même caméra (Cycles faible échantillonnage).
blender -b -t 4 --python render.py -- <glb> <prefix> [vues...]
Vues : ref (aérienne avant-droite, comme la vue B de la référence), bas (vue avant basse, comme la vue A).
"""
import bpy, sys, math
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
glb, prefix, views = args[0], args[1], (args[2:] or ['ref'])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.samples = 28; s.cycles.use_denoising = True
s.cycles.device = 'CPU'; s.render.threads_mode = 'FIXED'; s.render.threads = 4
s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True
bg = s.world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.78, .84, .92, 1); bg.inputs['Strength'].default_value = .9
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object; sun.data.energy = 4.2; sun.data.angle = .05
sun.rotation_euler = Vector((-.55, .35, -1)).to_track_quat('-Z', 'Y').to_euler()
# sol clair
bpy.ops.mesh.primitive_plane_add(size=2000, location=(75, 90, -.72))
g = bpy.data.materials.new('sol'); g.use_nodes = True
g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.62, .62, .6, 1)
bpy.context.object.data.materials.append(g)
bpy.ops.object.camera_add(); cam = bpy.context.object; s.camera = cam; cam.data.clip_end = 3000
CAMS = dict(ref=((215, -170, 175), (68, 70, 6), 36),
            bas=((95, -175, 30), (62, 40, 16), 30),
            tour=((22, -75, 62), (-7, -25, 50), 45),
            tambour=((75, -55, 52), (50, 10, 28), 35))
s.render.resolution_x, s.render.resolution_y = 1400, 900
for v in views:
    loc, tgt, lens = CAMS[v]
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    s.render.filepath = f'{prefix}_{v}.png'; bpy.ops.render.render(write_still=True)
