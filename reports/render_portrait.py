import bpy
import os
from mathutils import Vector
from pathlib import Path

model_path = os.environ.get("CHARACTER_GLB", r"C:\dev\game\assets\characters\morocco\morocco.glb")
out_dir = Path(os.environ.get("CHARACTER_AUDIT_DIR", r"C:\dev\game\resultats_codex\etude_texture_personnage_20261203"))
out_dir.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=model_path)
scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == "MESH"]
corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
low = Vector(tuple(min(p[i] for p in corners) for i in range(3)))
high = Vector(tuple(max(p[i] for p in corners) for i in range(3)))
center = (low + high) / 2
size = high - low
print("BLENDER_BOUNDS", list(low), list(high), list(size), flush=True)

world = bpy.data.worlds.new("audit world")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (.31, .33, .35, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = .42

def area(name, position, power, dimension, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = dimension
    data.color = color
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (center - obj.location).to_track_quat("-Z", "Y").to_euler()

extent = max(size)
area("key", center + Vector((-1.4, -2.4, 1.8)) * extent, 800, extent * 1.3, (1.0, .88, .75))
area("fill", center + Vector((1.7, -1.2, .7)) * extent, 420, extent * 1.1, (.72, .82, 1.0))
area("rim", center + Vector((.1, 1.7, 1.4)) * extent, 620, extent * 1.2, (1.0, .96, .88))

camera_data = bpy.data.cameras.new("audit camera")
camera_data.type = "ORTHO"
camera_data.ortho_scale = .38
camera = bpy.data.objects.new("audit camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
scene.render.resolution_x = 550
scene.render.resolution_y = 600
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = False
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.render.image_settings.color_depth = "8"
target = Vector((0, 0, 1.68))
for name, location in (
    ("personnage_final_face.png", Vector((0, -5, 1.68))),
    ("personnage_final_3quarts.png", Vector((3, -5, 1.68))),
    ("personnage_final_dos.png", Vector((0, 5, 1.68))),
    ("personnage_final_profil.png", Vector((5, 0, 1.68))),
):
    camera.location = location
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(out_dir / name)
    bpy.ops.render.render(write_still=True)

