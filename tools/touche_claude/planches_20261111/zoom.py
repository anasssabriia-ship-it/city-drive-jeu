import bpy, sys, math
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUT
a = sys.argv[sys.argv.index('--') + 1:]; key = a[0]; tx, ty, tz, dist, az, el = map(float, a[1:7]); name = a[7] if len(a) > 7 else 'zoom'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(OUT / key / (key + '_claude.glb')))
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1000, 700; sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.85, .9, 1, 1); sc.world = w
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 3.2; s.rotation_euler = (math.radians(50), 0, math.radians(-35))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 40
t = Vector((tx, ty, tz)); A, E = math.radians(az), math.radians(el)
# glTF import: Blender coordinates are the build coordinates (Z up, front -Y)
cam.location = t + Vector((math.sin(A) * math.cos(E), -math.cos(A) * math.cos(E), math.sin(E))) * dist
cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = str(OUT / key / f'{name}.png'); bpy.ops.render.render(write_still=True)
