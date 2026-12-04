import bpy
import json
import math
import os
from mathutils import Vector
from pathlib import Path

ROOT = Path(os.environ.get("MODEL_OUTPUT_DIR", r"C:\dev\game\resultats_codex\palmier_hi3d_leger"))
MODEL = Path(os.environ.get("MODEL_INPUT", os.environ.get("PALMIER_MODEL", str(ROOT / "Hi3D_Modèle de Palmier 3D Réaliste_allparts_20261201_103006_leger.glb"))))
PREFIX = os.environ.get("PREVIEW_PREFIX", os.environ.get("PALMIER_PREFIX", ""))
SOURCE_SIZE_BYTES = int(os.environ.get("MODEL_SOURCE_SIZE_BYTES", "58173712"))
SOURCE_TRIANGLES = int(os.environ.get("MODEL_SOURCE_TRIANGLES", "1720552"))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
scene = bpy.context.scene
meshes = [obj for obj in scene.objects if obj.type == "MESH"]
coords = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
minimum = Vector((min(p.x for p in coords), min(p.y for p in coords), min(p.z for p in coords)))
maximum = Vector((max(p.x for p in coords), max(p.y for p in coords), max(p.z for p in coords)))
center = (minimum + maximum) / 2
size = maximum - minimum
largest = max(size.x, size.y, size.z)

floor_mat = bpy.data.materials.new("fond ivoire mat")
floor_mat.diffuse_color = (0.82, 0.81, 0.77, 1)
floor_mat.use_nodes = True
floor_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.82, 0.81, 0.77, 1)
floor_mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = 0.92
bpy.ops.mesh.primitive_plane_add(size=largest * 8, location=(center.x, center.y, minimum.z - largest * 0.012))
floor = bpy.context.object
floor.name = "sol de présentation"
floor.data.materials.append(floor_mat)

world = bpy.data.worlds.new("studio clair")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.78, 0.80, 0.83, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55

def area_light(name, location, energy, size_value, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size_value
    data.color = color
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(center) - obj.location).to_track_quat("-Z", "Y").to_euler()

area_light("key doux", center + Vector((-1.7, -2.0, 2.8)) * largest, 900, largest * 1.8, (1.0, 0.89, 0.73))
area_light("remplissage", center + Vector((2.2, -0.5, 1.2)) * largest, 520, largest * 1.7, (0.74, 0.84, 1.0))
area_light("contre-jour", center + Vector((0.4, 2.0, 2.1)) * largest, 850, largest * 1.4, (1.0, 0.95, 0.84))

camera_data = bpy.data.cameras.new("camera studio")
camera = bpy.data.objects.new("camera studio", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
camera_data.ortho_scale = largest * 2.05
scene.render.resolution_x = 1200
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = False
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.image_settings.color_depth = "8"
scene.view_settings.view_transform = "AgX"
scene.render.resolution_percentage = 100

views = [
    (PREFIX + "apercu_3_quarts.png", Vector((2.7, -4.0, 2.3))),
    (PREFIX + "apercu_face.png", Vector((0.0, -5.0, 0.18))),
    (PREFIX + "apercu_haut.png", Vector((0.0, -0.15, 5.0))),
]
for filename, direction in views:
    camera.location = center + direction.normalized() * largest * 3.2
    camera.rotation_euler = (Vector(center) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(ROOT / filename)
    bpy.ops.render.render(write_still=True)

info = {
    "model": MODEL.name,
    "size_bytes": MODEL.stat().st_size,
    "triangles": sum(len(obj.data.polygons) for obj in meshes),
    "source_size_bytes": SOURCE_SIZE_BYTES,
    "source_triangles": SOURCE_TRIANGLES,
    "dimensions": [round(x, 4) for x in size],
    "mesh_compression": "KHR_draco_mesh_compression",
    "previews": [filename for filename, _ in views],
}
(ROOT / (PREFIX + "infos.json")).write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(info, ensure_ascii=False))
