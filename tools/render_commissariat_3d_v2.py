"""Import the exported GLB and inspect it from several viewpoints."""
from pathlib import Path
import json
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/image_models_20261025/commissariat_3d_v2'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(OUT / 'commissariat_3d_v2.glb'))
imported = [o for o in bpy.context.scene.objects if o.type == 'MESH']
wall = next(o for o in imported if o.name == 'Murs')
bvh = BVHTree.FromPolygons([wall.matrix_world @ v.co for v in wall.data.vertices],
                          [list(p.vertices) for p in wall.data.polygons])
def hit(a, b, length):
    return bvh.ray_cast(Vector(a), Vector(b), length)[0] is not None
checks = {
    'front_window_passes_through_wall': not hit((11, -1, 2), (0, 1, 0), 1.5),
    'side_window_passes_through_wall': not hit((13, 2, 2), (-1, 0, 0), 1.5),
    'door_opening_passes_through_wall': not hit((6.6, -.5, 1.5), (0, 1, 0), 1),
    'porch_is_recessed': not hit((1.3, -.5, 2), (0, 1, 0), 1.5),
    'solid_wall_beside_door': hit((8.5, -.5, 2), (0, 1, 0), 1),
    'four_cameras_exported': len([o for o in imported if o.name.startswith('Camera_')]) == 4,
    'no_full_facade_images': not any('front.jpg' in im.name or 'side.jpg' in im.name for im in bpy.data.images),
}
(OUT / 'geometry_checks.json').write_text(json.dumps(checks, indent=2) + '\n')
if not all(checks.values()):
    raise RuntimeError(checks)
print('GLB GEOMETRY CHECKS:', checks)

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.image_settings.file_format = 'PNG'
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = .3
scene.world = bpy.data.worlds.new('Studio')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.82, .84, .88, 1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .5
ground = bpy.data.materials.new('Sol de presentation uniquement')
ground.diffuse_color = (.72, .72, .70, 1)
ground.use_nodes = True
ground.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.72, .72, .70, 1)
ground.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
bpy.ops.mesh.primitive_plane_add(size=200, location=(6, 3, -.145))
bpy.context.object.name = 'Studio non exporte'
bpy.context.object.data.materials.append(ground)
for location, power, size in [((-5, -10, 18), 2200, 8), ((18, -6, 12), 1200, 10)]:
    bpy.ops.object.light_add(type='AREA', location=location)
    light = bpy.context.object
    light.data.energy = power
    light.data.shape = 'DISK'
    light.data.size = size
    light.rotation_euler = (Vector((6, 3, 3)) - light.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.light_add(type='SUN', location=(-4, -8, 16))
sun = bpy.context.object
sun.data.energy = 1.5
sun.data.angle = .10
sun.rotation_euler = (Vector((6, 3, 0)) - sun.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.camera_add()
cam = bpy.context.object
cam.data.type = 'ORTHO'
scene.camera = cam
clay = bpy.data.materials.new('Controle geometrie sans textures')
clay.use_nodes = True
clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.46, .46, .43, 1)
clay.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8
views = {
    'facade': ((24, -32, 10.5), (6, 3, 3.95), 21.8, (1800, 1100), False),
    'hauteur': ((25, -22, 23), (6, 3.2, 3.4), 22.0, (1500, 1100), False),
    'arriere': ((-18, 24, 15), (6, 4, 3.4), 22.0, (1500, 1100), False),
    'details': ((18, -12, 7), (9.1, .30, 2.4), 8.0, (1500, 1100), False),
    'geometrie': ((24, -32, 12), (6, 3, 3.95), 21.8, (1500, 1000), True),
}
requested = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(views)
for name in requested:
    loc, target, width, resolution, use_clay = views[name]
    cam.location = loc
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = width
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.view_layers[0].material_override = clay if use_clay else None
    scene.render.filepath = str(OUT / (name + '.png'))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', name, flush=True)
