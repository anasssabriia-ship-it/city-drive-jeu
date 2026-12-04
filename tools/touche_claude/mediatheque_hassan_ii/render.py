"""Rendus avant/après, même caméra et même éclairage (Cycles faible échantillonnage).
blender -b -t 4 --python render.py -- <glb> <prefixe> [ref|tq|tour ...]
ref : vue avant-gauche basse comme la 1re vue de la planche ; tq : trois-quarts aérien avant-droit."""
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
nt = s.world.node_tree; bg = nt.nodes['Background']
bg.inputs['Color'].default_value = (.80, .86, .95, 1); bg.inputs['Strength'].default_value = .8
wb = nt.nodes.new('ShaderNodeBackground'); wb.inputs['Color'].default_value = (1, 1, 1, 1); wb.inputs['Strength'].default_value = 1.0
lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); nt.links.new(bg.outputs[0], mix.inputs[1])
nt.links.new(wb.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], nt.nodes['World Output'].inputs['Surface'])
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object; sun.data.energy = 4.0; sun.data.angle = .05
sun.rotation_euler = Vector((.55, .75, -.75)).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=1500, location=(56, 50, -.32))
g = bpy.data.materials.new('sol'); g.use_nodes = True
g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.7, .7, .68, 1)
bpy.context.object.data.materials.append(g)
bpy.ops.object.camera_add(); cam = bpy.context.object; s.camera = cam; cam.data.clip_end = 3000
CAMS = dict(ref=((-36, -70, 10), (28, 14, 14.5), 26, (1500, 640)),
            tq=((150, -95, 85), (52, 45, 6), 38, (1400, 950)),
            tour=((-30, -38, 22), (10, 6, 20), 32, (1200, 900)))
for v in views:
    loc, tgt, lens, res = CAMS[v]
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = f'{prefix}_{v}.png'; bpy.ops.render.render(write_still=True)
print('RENDERED', views)
