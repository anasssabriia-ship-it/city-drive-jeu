"""Rendus avant/après avec la même caméra (Cycles faible échantillonnage).
blender -b -t 4 --python render.py -- <glb> <prefix> [vues...]
Vues : entree (porche est + lettres, comme le panneau 2 de la référence), pano (façade sud longue),
trois (aérienne trois-quarts).
"""
import bpy, sys
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
glb, prefix, views = args[0], args[1], (args[2:] or ['entree'])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.samples = 24; s.cycles.use_denoising = True
s.cycles.device = 'CPU'; s.render.threads_mode = 'FIXED'; s.render.threads = 4
s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True
bg = s.world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.80, .85, .92, 1); bg.inputs['Strength'].default_value = .9
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object; sun.data.energy = 4.0; sun.data.angle = .05
sun.rotation_euler = Vector((-.45, .55, -1)).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=2000, location=(72, 41, -.52))
g = bpy.data.materials.new('sol'); g.use_nodes = True
g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.66, .66, .64, 1)
bpy.context.object.data.materials.append(g)
bpy.ops.object.camera_add(); cam = bpy.context.object; s.camera = cam; cam.data.clip_end = 3000
CAMS = dict(entree=((196, 78, 7), (141, 30, 10), 21),
            pano=((72, -128, 9), (72, 0, 8), 30),
            trois=((205, -80, 62), (88, 36, 6), 30))
s.render.resolution_x, s.render.resolution_y = 1400, 760
for v in views:
    loc, tgt, lens = CAMS[v]
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    s.render.filepath = f'{prefix}_{v}.png'; bpy.ops.render.render(write_still=True)
