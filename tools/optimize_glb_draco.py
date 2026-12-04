import bpy
import json
import math
import os
from mathutils import Vector

SOURCE = os.environ["GLB_SOURCE"]
OUTPUT = os.environ["GLB_OUTPUT"]
TEXTURE_DIR = os.environ["GLB_TEXTURE_DIR"]
RATIO = float(os.environ.get("GLB_DECIMATE_RATIO", "0.08"))
POS_BITS = int(os.environ.get("GLB_POS_BITS", "12"))
NORMAL_BITS = int(os.environ.get("GLB_NORMAL_BITS", "10"))
UV_BITS = int(os.environ.get("GLB_UV_BITS", "12"))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SOURCE)
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
triangles_before = sum(len(obj.data.polygons) for obj in meshes)
original_images = [img for img in bpy.data.images if img.source == "FILE"]
roof_texture_path = os.path.join(TEXTURE_DIR, "roof_texture.jpg")
roof_image = (bpy.data.images.load(roof_texture_path, check_existing=False)
              if os.path.isfile(roof_texture_path) else None)

for obj in meshes:
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    decimate = obj.modifiers.new("Réduction géométrie", "DECIMATE")
    decimate.decimate_type = "COLLAPSE"
    decimate.ratio = RATIO
    decimate.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=decimate.name)

    # Find upper-envelope faces so roof decks can be recolored without changing
    # balconies or the facades beneath them.
    mesh = obj.data
    mesh.update()
    coords = [v.co for v in mesh.vertices]
    lo = Vector((min(v.x for v in coords), min(v.y for v in coords), min(v.z for v in coords)))
    hi = Vector((max(v.x for v in coords), max(v.y for v in coords), max(v.z for v in coords)))
    cell = max(hi.x - lo.x, hi.y - lo.y) / 64.0
    cell = max(cell, 0.015)
    upper = {}
    for vertex in mesh.vertices:
        key = (int((vertex.co.x - lo.x) / cell), int((vertex.co.y - lo.y) / cell))
        upper[key] = max(upper.get(key, -1.0e9), vertex.co.z)
    roof_faces = []
    height = hi.z - lo.z
    for poly in mesh.polygons:
        if poly.normal.z < 0.72 or poly.center.z < lo.z + height * 0.24:
            continue
        key = (int((poly.center.x - lo.x) / cell), int((poly.center.y - lo.y) / cell))
        local_top = max(upper.get((key[0] + dx, key[1] + dy), -1.0e9)
                        for dx in (-1, 0, 1) for dy in (-1, 0, 1))
        if poly.center.z >= local_top - 0.25:
            roof_faces.append(poly)
    roof = bpy.data.materials.new("Toit gris doux")
    roof.diffuse_color = (0.20, 0.20, 0.20, 1.0)
    roof.use_nodes = True
    roof.node_tree.nodes.clear()
    output_node = roof.node_tree.nodes.new("ShaderNodeOutputMaterial")
    shader = roof.node_tree.nodes.get("Principled BSDF")
    if shader is None:
        shader = roof.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    roof.node_tree.links.new(shader.outputs["BSDF"], output_node.inputs["Surface"])
    shader.inputs["Base Color"].default_value = (0.055, 0.055, 0.055, 1.0)
    shader.inputs["Roughness"].default_value = 0.92
    if roof_image is not None:
        texture_node = roof.node_tree.nodes.new("ShaderNodeTexImage")
        texture_node.image = roof_image
        roof.node_tree.links.new(texture_node.outputs["Color"], shader.inputs["Base Color"])
        shader.inputs["Base Color"].default_value = (0.72, 0.72, 0.72, 1.0)
    obj.data.materials.append(roof)
    roof_index = len(obj.data.materials) - 1
    for poly in roof_faces:
        poly.material_index = roof_index
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50), keep_sharp_edges=True)
    print("faces toit gris:", len(roof_faces), "/", len(mesh.polygons))
    obj.select_set(False)

replacement_images = [
    bpy.data.images.load(os.path.join(TEXTURE_DIR, "texture_%d.jpg" % index), check_existing=False)
    for index in range(len(original_images))
]
replacement_for = dict(zip(original_images, replacement_images))
for material in bpy.data.materials:
    if not material.use_nodes:
        continue
    for node in material.node_tree.nodes:
        if node.type == "TEX_IMAGE" and node.image in replacement_for:
            node.image = replacement_for[node.image]

triangles_after = sum(len(obj.data.polygons) for obj in meshes)
bpy.ops.export_scene.gltf(
    filepath=OUTPUT,
    export_format="GLB",
    export_image_format="AUTO",
    export_apply=False,
    export_yup=True,
    export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=10,
    export_draco_position_quantization=POS_BITS,
    export_draco_normal_quantization=NORMAL_BITS,
    export_draco_texcoord_quantization=UV_BITS,
    export_draco_color_quantization=8,
    export_draco_generic_quantization=12,
)

print(json.dumps({
    "source": SOURCE,
    "output": OUTPUT,
    "source_bytes": os.path.getsize(SOURCE),
    "output_bytes": os.path.getsize(OUTPUT),
    "triangles_before": triangles_before,
    "triangles_after": triangles_after,
    "mesh_count": len(meshes),
    "image_sizes": [list(image.size) for image in replacement_images],
}, ensure_ascii=False))
