"""Rend un GLB EuroLUX avec des caméras fixes (identiques Avant/Après).
blender -b -t 4 --python render.py -- <model.glb> <prefixe_sortie> [ref|tq ...]
'ref' : caméra posée à l'œil pour approcher l'angle de reference.png (avant + côté droit)."""
import sys
import bpy
from mathutils import Vector
args = sys.argv[sys.argv.index('--')+1:]
glb, prefix = args[0], args[1]; views = args[2:] or ['ref']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.samples = int(__import__("os").environ.get("SAMPLES", 32)); s.cycles.use_denoising = True
s.render.threads_mode = 'FIXED'; s.render.threads = 4
s.view_settings.view_transform = 'Standard'
s.world = bpy.data.worlds.new('Fond clair'); s.world.use_nodes = True
nt = s.world.node_tree; bg = nt.nodes['Background']
bg.inputs['Color'].default_value = (.85, .9, 1, 1); bg.inputs['Strength'].default_value = .8
wb = nt.nodes.new('ShaderNodeBackground'); wb.inputs['Color'].default_value = (1, 1, 1, 1)
lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); nt.links.new(bg.outputs[0], mix.inputs[1])
nt.links.new(wb.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], nt.nodes['World Output'].inputs['Surface'])
# Invisible ground (camera rays) so the fins' undersides are not lit from below, as on a street.
bpy.ops.mesh.primitive_plane_add(size=400, location=(12, 9, -.17)); gp = bpy.context.object
gm = bpy.data.materials.new('Sol'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.35, .34, .32, 1)
gp.data.materials.append(gm); gp.visible_camera = False
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 3.2; sun.data.angle = .08
sun.rotation_euler = Vector((.35, .75, -.75)).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.camera_add(); cam = bpy.context.object; s.camera = cam
CAMS = {'ref': ((29.5, -14.5, 1.7), (12, 7.5, 8.8), 18, (1500, 1120)),
        'c2': ((27, -17, 1.7), (11, 7, 8.6), 18, (1500, 1120)),
        'tq': ((-22, -30, 24), (12, 9, 7), 30, (1400, 1000)),
        'near': ((32, -8, 2.0), (22, 4, 4), 22, (1300, 900))}
for v in views:
    loc, tgt, lens, res = CAMS[v]
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = f'{prefix}_{v}.png'
    bpy.ops.render.render(write_still=True)
print('RENDERED', views)
