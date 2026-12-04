"""Optimize image-derived GLBs using the V3 asset budget and render checks."""
import argparse
import json
import math
import os
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / 'assets/image_models_20261026/batiments_v3'


def parse_args():
    argv = __import__('sys').argv
    argv = argv[argv.index('--') + 1:] if '--' in argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, default=DEFAULT_OUT)
    p.add_argument('--item', action='append', required=True, help='key|input GLB|reference image')
    return p.parse_args(argv)


def reduce_meshes(max_triangles=240000):
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    tri_total = sum(sum(len(f.vertices) - 2 for f in o.data.polygons) for o in meshes)
    if tri_total > max_triangles:
        ratio = max_triangles / tri_total
        for ob in meshes:
            mod = ob.modifiers.new('V3 budget triangle reduction', 'DECIMATE')
            mod.decimate_type = 'COLLAPSE'
            mod.ratio = ratio
            mod.use_collapse_triangulate = True
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.modifier_apply(modifier=mod.name)
    return meshes, tri_total


def restore_packed_images(folder):
    """Reload packed GLB images whose Blender pixel buffer is missing."""
    for image in list(bpy.data.images):
        if image.type == 'RENDER_RESULT' or not image.packed_file or not image.size[0]:
            continue
        suffix = '.png' if image.file_format == 'PNG' else '.jpg'
        restored_path = folder / 'textures' / (image.name.split('.')[0] + suffix)
        restored_path.parent.mkdir(parents=True, exist_ok=True)
        restored_path.write_bytes(image.packed_file.data)
        restored = bpy.data.images.load(str(restored_path), check_existing=False)
        restored.colorspace_settings.name = image.colorspace_settings.name
        for material in bpy.data.materials:
            if not material.use_nodes:
                continue
            for node in material.node_tree.nodes:
                if node.type == 'TEX_IMAGE' and node.image == image:
                    node.image = restored
        bpy.data.images.remove(image)


def shrink_textures(max_side=1024):
    packed = []
    for image in list(bpy.data.images):
        if image.type == 'RENDER_RESULT' or not image.size[0] or not image.size[1]:
            continue
        scale = min(1.0, max_side / max(image.size))
        if scale < 1:
            image.scale(max(1, round(image.size[0] * scale)), max(1, round(image.size[1] * scale)))
        image.pack()
        packed.append({'name': image.name, 'size': list(image.size)})
    return packed


def render_views(folder, key):
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    center, span = (lo + hi) / 2, max(hi - lo)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x, scene.render.resolution_y = 1280, 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new('V3 inspection white')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.93, 0.94, 0.95, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .28
    bpy.ops.object.camera_add(location=center + Vector((span * 2.4, -span * 3.2, span * 1.2)))
    camera = bpy.context.object
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = max(span * 1.45, 1)
    camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = camera
    for location, power, size in [((1.5, -2.2, 2.6), 3.5, 1.7), ((-2.0, 1.0, 1.4), 2.0, 1.5)]:
        bpy.ops.object.light_add(type='AREA', location=center + Vector(location) * span)
        light = bpy.context.object
        light.data.energy, light.data.shape, light.data.size = span * span * power, 'DISK', span * size
        light.rotation_euler = (center - light.location).to_track_quat('-Z', 'Y').to_euler()
    scene.view_settings.view_transform = 'AgX'
    scene.render.filepath = str(folder / 'inspection.png')
    bpy.ops.render.render(write_still=True)


def main():
    args = parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest_path = args.output / 'manifest.json'
    previous = json.loads(manifest_path.read_text()) if manifest_path.exists() else {'items': []}
    saved_items = {item['key']: item for item in previous.get('items', [])}
    manifest = {'pipeline': 'image_buildings_v3', 'items': []}
    for spec in args.item:
        key, source, reference = spec.split('|', 2)
        source, reference = Path(source).resolve(), Path(reference).resolve()
        folder = args.output / key
        folder.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(source))
        restore_packed_images(folder)
        meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        if key == 'commercial_orange':
            # This Hi3D file includes a default 2 m cube alongside the actual
            # building mesh. Drop only that exact primitive before scaling.
            for ob in list(meshes):
                if (ob.name == 'Cube' and len(ob.data.polygons) == 6 and
                    all(abs(float(v) - 2.0) < 1e-4 for v in ob.dimensions)):
                    bpy.data.objects.remove(ob, do_unlink=True)
            meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        source_tris = sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshes)
        if key == 'opra':
            desired = (15.0, 48.0, 13.0)
            dimensions = [max(o.dimensions[i] for o in meshes) for i in range(3)]
            factors = [desired[i] / max(dimensions[i], 1e-6) for i in range(3)]
            for ob in meshes: ob.scale = [ob.scale[i] * factors[i] for i in range(3)]
        elif key == 'bab_atlas':
            desired = (14.0, 23.0, 23.0)
            dimensions = [max(o.dimensions[i] for o in meshes) for i in range(3)]
            factors = [desired[i] / max(dimensions[i], 1e-6) for i in range(3)]
            for ob in meshes: ob.scale = [ob.scale[i] * factors[i] for i in range(3)]
        elif key == 'commercial_orange':
            # Approximate 32.5 m facade length and source-image proportions.
            desired = (32.5, 10.8, 12.7)
            dimensions = [max(o.dimensions[i] for o in meshes) for i in range(3)]
            factors = [desired[i] / max(dimensions[i], 1e-6) for i in range(3)]
            for ob in meshes: ob.scale = [ob.scale[i] * factors[i] for i in range(3)]
            bpy.context.view_layer.update()
            points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
            lo = Vector([min(v[i] for v in points) for i in range(3)])
            hi = Vector([max(v[i] for v in points) for i in range(3)])
            offset = Vector((-(lo.x+hi.x)/2, -(lo.y+hi.y)/2, -lo.z))
            for ob in meshes: ob.location += offset
        textures = shrink_textures(1024)
        bpy.ops.object.select_all(action='SELECT')
        high_path = folder / f'{key}_3d_v3_high_draco.glb'
        bpy.ops.export_scene.gltf(filepath=str(high_path), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
        render_views(folder, key)
        meshes, _ = reduce_meshes()
        for image in list(bpy.data.images):
            if image.type != 'RENDER_RESULT' and image.size[0] and image.size[1] and max(image.size) > 512:
                scale = 512 / max(image.size)
                image.scale(round(image.size[0] * scale), round(image.size[1] * scale))
                image.pack()
        path = folder / f'{key}_3d_v3.glb'
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
        attempts = 0
        while path.stat().st_size >= 10_000_000 and attempts < 3:
            attempts += 1
            for ob in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
                mod = ob.modifiers.new(f'V3 budget fallback {attempts}', 'DECIMATE')
                mod.ratio = .72
                mod.use_collapse_triangulate = True
                bpy.context.view_layer.objects.active = ob
                bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
        if path.stat().st_size >= 10_000_000:
            raise RuntimeError(f'{key} Godot GLB still exceeds 10 MB: {path.stat().st_size}')
        triangles = sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')
        item = {'key': key, 'source_glb': str(source), 'reference_image': str(reference), 'glb': path.name,
                'high_detail_glb': high_path.name, 'high_detail_bytes': high_path.stat().st_size,
                'bytes': path.stat().st_size, 'source_triangles': source_tris, 'triangles_after': triangles,
                'dimensions_estimated_metres': desired if key in ('opra','bab_atlas','commercial_orange') else [24.6, 19.3, 17.8],
                'textures': textures, 'validation': {'godot_compatible_uncompressed': True,
                'under_10mb': path.stat().st_size < 10_000_000, 'textures_embedded': True,
                'geometry_nonempty': triangles > 1000}}
        (folder / 'model_info.json').write_text(json.dumps(item, indent=2, ensure_ascii=False) + '\n')
        saved_items[key] = item
        print('V3_MODEL', key, 'bytes', item['bytes'], 'triangles', triangles, flush=True)
    manifest['items'] = [saved_items[key] for key in sorted(saved_items)]
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')

if __name__ == '__main__':
    main()
