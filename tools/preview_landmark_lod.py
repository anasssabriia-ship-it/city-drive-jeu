"""CPU Cycles comparison in source coordinates; no GPU/display required."""
import bpy, sys, math
from mathutils import Vector
from pathlib import Path
source, output = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(Path(source).resolve()))
points = [o.matrix_world @ Vector(c) for o in bpy.context.scene.objects if o.type == 'MESH' for c in o.bound_box]
lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
center = (lo + hi) * .5
size = max(hi - lo)
bpy.ops.object.camera_add(location=center + Vector((1.6, -2, 1.1)) * size)
camera = bpy.context.object
camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.type = 'ORTHO'; camera.data.ortho_scale = size * 1.65
scene = bpy.context.scene; scene.camera = camera
bpy.ops.object.light_add(type='SUN', location=center + Vector((1,-1,2))*size)
bpy.context.object.rotation_euler = (math.radians(25),math.radians(-30),math.radians(-25))
bpy.context.object.data.energy = 2
scene.world = bpy.data.worlds.new('Neutral environment'); scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.4,.45,.5,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value = .6
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 8
scene.render.resolution_x = 640; scene.render.resolution_y = 640; scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'; scene.render.filepath = str(Path(output).resolve())
bpy.ops.render.render(write_still=True)
