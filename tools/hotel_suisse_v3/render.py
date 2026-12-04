"""Re-import V3 GLBs, check wall apertures and render five inspection views."""
from pathlib import Path
import os
import sys
import json
import struct
import hashlib
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
BASE = Path(os.environ.get('BUILDING_V2_OUTPUT_ROOT', ROOT / 'assets/image_models_20261026/hotel_suisse_v3'))
REDIRECTED_OUTPUT = bool(os.environ.get('BUILDING_V2_OUTPUT_ROOT'))
KEYS = ['complexe_calypso', 'immeuble_eurolux', 'hotel_suisse']
requested = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else KEYS


def render_model(key):
    folder = BASE / key
    info = json.loads((folder / 'model_info.json').read_text())
    calibrated = json.loads((folder / info['reference_camera']).read_text()) if info.get('reference_camera') else None
    path = folder / info.get('glb_filename', key + '_3d_v3.glb')
    raw = path.read_bytes()
    length = struct.unpack_from('<I', raw, 12)[0]
    gltf = json.loads(raw[20:20+length])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    wall = next(o for o in meshes if o.name == 'Murs')
    bvh = BVHTree.FromPolygons([wall.matrix_world @ v.co for v in wall.data.vertices], [list(p.vertices) for p in wall.data.polygons])
    checks = {}
    for check in info['ray_checks']:
        pos = bvh.ray_cast(Vector(check['origin']), Vector(check['direction']), check['length'])[0]
        checks[check['name']] = (pos is not None) == check['hit']
    checks['textures_embarquees'] = all('bufferView' in image for image in gltf.get('images', []))
    if not REDIRECTED_OUTPUT:
        checks['copie_godot_identique'] = raw == (BASE / 'godot_test/models' / path.name).read_bytes()
    checks['geometrie_non_vide'] = len(meshes) >= 12 and info['triangles'] > 1000
    if calibrated:
        checks['moins_de_10_mo'] = len(raw) < 10_000_000
        checks['textures_presentes'] = len(gltf.get('images', [])) >= 4
        checks['volumes_architecturaux_presents'] = {'Murs','Cage_escalier','Entree','Terrasses','Garde_corps_balcons'}.issubset({o.name for o in meshes})
    report = dict(checks=checks, nodes=len(gltf['nodes']), embedded_images=len(gltf.get('images', [])),
                  bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    (folder / 'validation.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    if not all(checks.values()):
        raise RuntimeError((key, checks))
    print('VALIDATED', key, checks, flush=True)
    context_groups = {'Voirie', 'Palmiers', 'Panneau_rue', 'Mobilier_urbain'}
    fit_meshes = [o for o in meshes if o.name not in context_groups]
    points = [o.matrix_world @ Vector(v) for o in fit_meshes for v in o.bound_box]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center = (lo + hi) / 2
    span = max(hi - lo)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    if os.environ.get('BUILDING_V2_NO_STUDIO_GROUND'):
        scene.view_settings.view_transform = 'Standard'
    scene.view_settings.exposure = .25
    if calibrated:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.exposure = .65
        scene.cycles.samples = 48
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.use_nodes = True
    no_studio_ground = bool(os.environ.get('BUILDING_V2_NO_STUDIO_GROUND')) or bool(calibrated)
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1) if no_studio_ground else (.80, .83, .88, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0 if no_studio_ground else .50
    if calibrated:
        # Keep the camera background white while lighting the material with a
        # lower ambient intensity, preserving the reference's recessed shadows.
        nt=scene.world.node_tree
        ambient=nt.nodes['Background'];ambient.inputs['Strength'].default_value=.22
        background=nt.nodes.new('ShaderNodeBackground');background.inputs['Color'].default_value=(1,1,1,1);background.inputs['Strength'].default_value=32
        lightpath=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(lightpath.outputs['Is Camera Ray'],mix.inputs[0])
        nt.links.new(ambient.outputs[0],mix.inputs[1]);nt.links.new(background.outputs[0],mix.inputs[2])
        nt.links.new(mix.outputs[0],nt.nodes['World Output'].inputs['Surface'])
    if not no_studio_ground:
        ground = bpy.data.materials.new('Sol studio hors du GLB')
        ground.use_nodes = True
        p = ground.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (.70, .71, .70, 1)
        p.inputs['Roughness'].default_value = .9
        bpy.ops.mesh.primitive_plane_add(size=span*12, location=(center.x, center.y, lo.z-.01))
        bpy.context.object.data.materials.append(ground)
    for offset, power, size in [((-1, -1, 1.3), 3.5, .6), ((1, -.3, .7), 2.0, .7)]:
        bpy.ops.object.light_add(type='AREA', location=center + Vector(offset)*span)
        light = bpy.context.object
        light.data.energy = span*span*power
        if calibrated: light.data.energy *= .025
        light.data.shape = 'DISK'
        light.data.size = span*size
        light.rotation_euler = (center-light.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.light_add(type='SUN')
    sun = bpy.context.object
    sun.data.energy = 1.3
    sun.data.angle = .12
    sun.rotation_euler = Vector((.4,.6,-1)).to_track_quat('-Z','Y').to_euler()
    if calibrated:
        sun.data.energy=6.0
        sun.data.angle=.045
        sun.rotation_euler=Vector((-.7,.85,-1)).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    cam.data.type = 'ORTHO'
    scene.camera = cam
    clay = bpy.data.materials.new('Controle des volumes sans texture')
    clay.use_nodes = True
    clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.47,.47,.44,1)
    clay.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .82
    views = [
        ('facade', info['views']['direction'], None, (1600,1050), False),
        ('hauteur', (1,-1.3,1.2), None, (1250,950), False),
        ('arriere', (-1,1.3,.75), None, (1250,950), False),
        ('details', (1,-1.4,.55), info['views']['detail'], (1400,1000), False),
        ('geometrie', info['views']['direction'], None, (1250,900), True),
    ]
    if key == 'hotel_suisse':
        views.insert(0, ('photo_reference', None, None, (1800,1000), False))
        if calibrated:
            views.append(('photo_geometrie', None, None, (2048,1143), True))
    only_view = os.environ.get('BUILDING_V2_VIEW_FILTER')
    if only_view:
        views = [view for view in views if view[0] == only_view]
        if not views:
            raise ValueError(f'Unknown view filter: {only_view}')
    for name, direction, detail, resolution, override in views:
        if name in ('photo_reference', 'photo_geometrie'):
            # Three-quarter street view, closer to the supplied reference which
            # shows the left return, projecting lobby volume and the full street.
            target = Vector((21.0, 2.0, 13.0))
            cam.data.type = 'PERSP'
            cam.data.sensor_fit = 'HORIZONTAL'
            cam.data.sensor_width = 36
            cam.data.lens = 50
            cam.location = (-5.0, -75.0, 17.0)
            cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
            scene.render.resolution_x,scene.render.resolution_y = resolution
            if calibrated:
                cam.location=calibrated['loc']
                cam.rotation_euler=Matrix(calibrated['rot']).to_euler()
                cam.data.lens=36*calibrated['f']/calibrated['width']
                cam.data.shift_y=(calibrated.get('principal_y',calibrated['height']/2)-calibrated['height']/2)/calibrated['width']
                scene.render.resolution_x=calibrated['width'];scene.render.resolution_y=calibrated['height']
        else:
            cam.data.shift_y=0
            target = Vector(detail) if detail else center
            cam.data.type = 'ORTHO'
            cam.location = target + Vector(direction).normalized()*span*2.5
            cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
            scene.render.resolution_x,scene.render.resolution_y = resolution
            aspect = resolution[0]/resolution[1]
            if detail:
                cam.data.ortho_scale = info['views']['detail_width']
            else:
                rotation = cam.rotation_euler.to_matrix().transposed()
                projected = [rotation @ (p-target) for p in points]
                width = max(p.x for p in projected)-min(p.x for p in projected)
                height = max(p.y for p in projected)-min(p.y for p in projected)
                cam.data.ortho_scale = max(width,height*aspect)*1.12
        scene.view_layers[0].material_override = clay if override else None
        scene.render.filepath = str(folder / (name+'.png'))
        bpy.ops.render.render(write_still=True)
        print('RENDERED',key,name,flush=True)


for key in requested:
    render_model(key)
