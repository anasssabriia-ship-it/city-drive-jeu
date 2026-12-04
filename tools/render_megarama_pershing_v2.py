"""Render imported Megarama and Pershing GLBs as clean V2 inspection views.

No reference-photo compositing: every building view is rendered from the GLB.
Usage: blender -b --python tools/render_megarama_pershing_v2.py
"""
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/image_models_20261026/megarama_pershing_v2'
MODELS = {
    'megarama': OUT / 'megarama_3d_v2.glb',
    'pershing_geometric': OUT / 'pershing_geometric_source.glb',
    'pershing_projection': OUT / 'pershing_projection_source.glb',
}


def render_model(key, path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not objects:
        raise RuntimeError(f'{path}: no mesh objects')
    # Ground/forecourt surfaces can cover tens of metres and distort the camera fit.
    # Keep them in the exported model, but exclude them from the render and framing.
    for o in objects:
        if o.name.lower().endswith('paving'):
            o.hide_render = True
    framing_objects = [o for o in objects if not o.name.lower().endswith('paving')]
    corners = [o.matrix_world @ Vector(c) for o in framing_objects for c in o.bound_box]
    lo = Vector([min(p[i] for p in corners) for i in range(3)])
    hi = Vector([max(p[i] for p in corners) for i in range(3)])
    center = (lo + hi) * .5
    extent = hi - lo
    scale = max(extent)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1300, 950
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.exposure = 0
    scene.world = bpy.data.worlds.new('V2 soft white studio')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (1, 1, 1, 1)
    bg.inputs['Strength'].default_value = 1.0
    bpy.ops.object.light_add(type='AREA', location=center + Vector((-1.2, -1.5, 1.8))*scale)
    keylight = bpy.context.object
    keylight.data.energy = scale*scale*3
    keylight.data.shape = 'DISK'; keylight.data.size = scale*1.25
    keylight.rotation_euler = (center-keylight.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.light_add(type='AREA', location=center + Vector((1.4, .7, 1.0))*scale)
    fill = bpy.context.object
    fill.data.energy = scale*scale*1.5
    fill.data.shape = 'DISK'; fill.data.size = scale*1.5
    fill.rotation_euler = (center-fill.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    scene.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.lens = 50
    views = [
        ('front', Vector((0,-1,.18))),
        ('three_quarter', Vector((1,-1,.22))),
        ('side', Vector((1,0,.18))),
        ('rear', Vector((0,1,.18))),
        ('aerial', Vector((1,-1,1.25))),
    ]
    if key == 'megarama':
        views.insert(0, ('front_reference', Vector((0,-1,-.10))))
    folder = OUT / key
    folder.mkdir(parents=True, exist_ok=True)
    for name, direction in views:
        target = center.copy()
        if name != 'aerial': target.z = lo.z + extent.z*.43
        if key == 'megarama' and name == 'front_reference':
            # Match the source photo's estimated camera and framing, without blending it.
            cam.data.type = 'PERSP'
            cam.data.lens = 22.2
            cam.location = (0.0, -44.0, 1.6)
            cam.rotation_euler = Vector((0, 1, .225)).to_track_quat('-Z','Y').to_euler()
            scene.render.resolution_x, scene.render.resolution_y = 1376, 768
            for o in objects:
                if o.name.lower().endswith('paving'):
                    o.hide_render = False
        else:
            cam.data.type = 'ORTHO'
            cam.location = target + direction.normalized() * scale * 2.6
            cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
            # Orthographic framing from the projected actual GLB bounds.
            rot = cam.rotation_euler.to_matrix().transposed()
            projected = [rot @ (p-target) for p in corners]
            w = max(p.x for p in projected)-min(p.x for p in projected)
            h = max(p.y for p in projected)-min(p.y for p in projected)
            cam.data.ortho_scale = max(w, h*(1300/950))*1.13
            scene.render.resolution_x, scene.render.resolution_y = 1300, 950
        cam.data.clip_end = scale*12 + 100
        scene.render.filepath = str(folder / f'{name}.png')
        bpy.ops.render.render(write_still=True)
        print('RENDERED', key, name, flush=True)
        if key == 'megarama' and name == 'front_reference':
            for o in objects:
                if o.name.lower().endswith('paving'):
                    o.hide_render = True


OUT.mkdir(parents=True, exist_ok=True)
for key, path in MODELS.items():
    if not path.exists():
        print('SKIP missing', path, flush=True)
        continue
    render_model(key, path)
