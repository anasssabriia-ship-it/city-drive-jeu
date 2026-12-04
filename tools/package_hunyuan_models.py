"""Package the selected Hunyuan image-to-3D results as game-ready GLBs.

The meshes in assets/old/essais_20261025/hunyuan_batiments are direct Hunyuan
outputs. This script preserves their embedded appearance, removes only the
lowest horizontal ground fragments, centers each mesh and scales it to an
approximate real-world height.

Run from the repository root:
  blender-5.0.0-linux-x64/blender -b --python tools/package_hunyuan_models.py
"""
import os
import bpy
import bmesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "assets", "old", "essais_20261025", "hunyuan_batiments")
OUT = os.path.join(ROOT, "assets", "image_models_20261025", "hunyuan")

# Target height includes attached rooftop antennas/palms where they define the
# silhouette in the reference. These are initial meter estimates, not surveyed
# dimensions of real buildings.
MODELS = {
    4: ("poste_police_hunyuan.glb", 14.0, 0.50),
    6: ("complexe_calypso_hunyuan.glb", 15.0, 0.50),
    7: ("immeuble_eurolex_hunyuan.glb", 20.0, 1.00),
    9: ("hotel_suisse_hunyuan.glb", 23.0, 1.70),
}


def package(number, filename, target_height, ground_cut):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source = os.path.join(SOURCE, f"b{number}.glb")
    bpy.ops.import_scene.gltf(filepath=source)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if len(meshes) != 1:
        raise RuntimeError(f"Expected one Hunyuan mesh in {source}, found {len(meshes)}")
    obj = meshes[0]
    mesh = obj.data

    # Remove small horizontal ground/sidewalk patches at the base. The cutoff
    # is model-specific because Hunyuan gives each result its own ground height.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    ground_faces = [f for f in bm.faces
                    if f.normal.z > 0.88 and max(v.co.z for v in f.verts) <= ground_cut]
    if ground_faces:
        bmesh.ops.delete(bm, geom=ground_faces, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.normal_update()

    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    if not zs:
        bm.free()
        raise RuntimeError(f"Ground trimming removed all geometry from b{number}")
    min_z, max_z = min(zs), max(zs)
    scale = target_height / (max_z - min_z)
    center_x, center_y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    for vert in bm.verts:
        vert.co.x = (vert.co.x - center_x) * scale
        vert.co.y = (vert.co.y - center_y) * scale
        vert.co.z = (vert.co.z - min_z) * scale
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    for image in bpy.data.images:
        if image.source == "FILE" and not image.packed_file:
            image.pack()

    os.makedirs(OUT, exist_ok=True)
    destination = os.path.join(OUT, filename)
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=destination, export_format="GLB",
                              export_apply=True, export_image_format="AUTO")
    print(f"HUNYUAN {destination}: {len(mesh.polygons)} faces, "
          f"{target_height:.1f} m high, removed {len(ground_faces)} low ground triangles")


def main():
    for number, (filename, height, cutoff) in MODELS.items():
        package(number, filename, height, cutoff)


if __name__ == "__main__":
    main()
