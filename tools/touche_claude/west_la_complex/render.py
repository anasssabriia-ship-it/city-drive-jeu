"""Rend un GLB West L.A avec des caméras fixes (identiques Avant/Après).
blender -b -t 4 --python render.py -- <model.glb> <prefixe_sortie> [ref|tq ...]"""
import sys, bpy
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:]
glb, prefix = args[0], args[1]; views = args[2:] or ['ref']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.samples = 32; s.cycles.use_denoising = True
s.render.threads_mode = 'FIXED'; s.render.threads = 4
s.view_settings.view_transform = 'Standard'
s.world = bpy.data.worlds.new('Fond clair'); s.world.use_nodes = True
nt = s.world.node_tree; bg = nt.nodes['Background']
bg.inputs['Color'].default_value = (.85, .9, 1, 1); bg.inputs['Strength'].default_value = .7
wb = nt.nodes.new('ShaderNodeBackground'); wb.inputs['Color'].default_value = (1, 1, 1, 1)
lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); nt.links.new(bg.outputs[0], mix.inputs[1])
nt.links.new(wb.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], nt.nodes['World Output'].inputs['Surface'])
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 3.0; sun.data.angle = .1
sun.rotation_euler = Vector((-.45, .8, -.9)).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.camera_add(); cam = bpy.context.object; s.camera = cam
VIEWS = {'ref': ((24, -70, 14), (29, 14, 7), 40, (1600, 900)),
         'tq': ((82, -42, 42), (29, 15, 5), 38, (1400, 950)),
         'aerial': ((-30, -40, 60), (29, 15, 4), 36, (1400, 950))}
for v in views:
    loc, tgt, lens, res = VIEWS[v]
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = f'{prefix}_{v}.png'
    bpy.ops.render.render(write_still=True)
print('RENDERED', views)
