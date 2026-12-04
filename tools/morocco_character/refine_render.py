"""Neutral studio checks of the exported character, not screenshots of Electron."""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'tools/morocco_character/refinement'
args = sys.argv[sys.argv.index('--') + 1:]
file = ROOT / args[0]
label = args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(file))
scene = bpy.context.scene
rig = next(o for o in scene.objects if o.type == 'ARMATURE')
print('RIG', [(b.name, tuple(round(v, 3) for v in b.head_local)) for b in rig.data.bones])
if rig.animation_data:
    rig.animation_data.action = None
    for track in rig.animation_data.nla_tracks: track.mute = True
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.world = bpy.data.worlds.new('Studio')
scene.world.color = (.55, .55, .55)
scene.view_settings.view_transform = 'AgX'
for location, energy, size in [((2, -3, 4), 300, 4), ((-2, 1, 3), 180, 3)]:
    bpy.ops.object.light_add(type='AREA', location=location)
    light = bpy.context.object
    light.data.energy, light.data.size = energy, size
    light.rotation_euler = (Vector((0, 0, .9)) - light.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.008))
floor = bpy.context.object
mat = bpy.data.materials.new('Studio grey')
mat.diffuse_color = (.22, .22, .22, 1)
floor.data.materials.append(mat)
bpy.ops.object.camera_add()
cam = bpy.context.object
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 2.10
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y = 480, 640
scene.render.resolution_percentage = 100
clips = [('Rest', 0)] if len(args) < 3 else [(a, float(t)) for a,t in (s.split(':') for s in args[2].split(','))]
for clip, time in clips:
    if clip != 'Rest':
        action = next(a for a in bpy.data.actions if a.name == clip)
        rig.animation_data_create()
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
    scene.frame_set(int(time * 30), subframe=(time * 30) % 1)
    for view, location in [('front', (0,-5,.95)), ('back', (0,5,.95)), ('side', (5,0,.95))]:
        cam.location = location
        cam.rotation_euler = (Vector((0,0,.9))-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath = str(OUT / f'{label}_{clip}_{view}.png')
        bpy.ops.render.render(write_still=True)
