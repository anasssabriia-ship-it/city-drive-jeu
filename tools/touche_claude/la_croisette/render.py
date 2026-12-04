"""Rend un GLB La Croisette avec des caméras fixes (identiques Avant/Après).
blender -b -t 4 --python render.py -- <model.glb> <prefixe_sortie> [ref|tq|face ...]"""
import sys, os
import bpy
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:]
glb, prefix = args[0], args[1]; views = args[2:] or ['ref']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.samples = int(os.environ.get('SAMPLES', 32)); s.cycles.use_denoising = True
s.render.threads_mode = 'FIXED'; s.render.threads = 4
s.view_settings.view_transform = 'Standard'
s.world = bpy.data.worlds.new('Fond clair'); s.world.use_nodes = True
nt = s.world.node_tree; bg = nt.nodes['Background']
bg.inputs['Color'].default_value = (.85, .9, 1, 1); bg.inputs['Strength'].default_value = .8
wb = nt.nodes.new('ShaderNodeBackground'); wb.inputs['Color'].default_value = (1, 1, 1, 1)
lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); nt.links.new(bg.outputs[0], mix.inputs[1])
nt.links.new(wb.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], nt.nodes['World Output'].inputs['Surface'])
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 3.4; sun.data.angle = .08
sun.rotation_euler = Vector((-.45, .8, -.85)).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.camera_add(); cam = bpy.context.object; s.camera = cam
# Glb : +Y haut (Blender : Z haut) ; façade avant vers -Y Blender, x = longueur.
CAMS = {'ref': ((35, -22, 7.0), (12.0, 6, 3.4), 40, (1500, 1050)),
        'tq': ((-14, -22, 24), (11, 7, 3), 38, (1400, 1050)),
        'face': ((11.5, -40, 4.2), (11.5, 6, 4.2), 35, (1600, 900))}
for v in views:
    loc, tgt, lens, res = CAMS[v]
    cam.location = loc; cam.data.lens = lens; cam.data.clip_end = 500
    cam.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = f'{prefix}_{v}.png'
    bpy.ops.render.render(write_still=True)
print('RENDERED', views)
