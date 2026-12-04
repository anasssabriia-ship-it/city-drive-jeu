import bpy
import json
import os

SOURCE = r"C:\Users\anass\Pictures\Hi3D_Modèle de Palmier 3D Réaliste_allparts_20261201_103006.glb"
OUTPUT = r"C:\dev\game\resultats_codex\palmier_hi3d_leger\Hi3D_Modèle de Palmier 3D Réaliste_allparts_20261201_103006_leger.glb"
TEXTURE_DIR = r"C:\dev\game\reports\palmier_textures"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SOURCE)

meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
triangles_before = sum(len(obj.data.polygons) for obj in meshes)
for obj in meshes:
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    decimate = obj.modifiers.new("Réduction géométrie", "DECIMATE")
    decimate.decimate_type = "COLLAPSE"
    decimate.ratio = 0.035
    decimate.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=decimate.name)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.00001)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)

# Keep the color map detailed enough for the leaves and use a smaller map for
# the metallic/roughness channel. JPEG cuts the two 4096px PNGs dramatically.
original_images = [img for img in bpy.data.images if img.source == "FILE"]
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
    export_draco_position_quantization=10,
    export_draco_normal_quantization=8,
    export_draco_texcoord_quantization=9,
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
    "images": [{"name": image.name, "size": list(image.size), "format": image.file_format}
               for image in replacement_images],
}, ensure_ascii=False))
