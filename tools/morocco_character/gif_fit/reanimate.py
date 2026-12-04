"""Recalcule les clips du GIF (gif_animation.py) sur un GLB existant du personnage et réexporte (itérations rapides,
2026-11-07) : blender -b --python tools/morocco_character/gif_fit/reanimate.py -- <in.glb> <out.glb>"""
import bpy, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import importlib, gif_animation; importlib.reload(gif_animation)
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
rig = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
for act in list(bpy.data.actions): bpy.data.actions.remove(act)
if rig.animation_data:
    for t in list(rig.animation_data.nla_tracks): rig.animation_data.nla_tracks.remove(t)
for p in rig.pose.bones: p.rotation_mode = 'QUATERNION'
names = gif_animation.animate_from_gif(rig)
sc = bpy.context.scene; sc.render.fps = 50; sc.frame_set(1)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_animations=True, export_animation_mode='NLA_TRACKS',
                          export_force_sampling=True, export_frame_range=False, export_anim_slide_to_zero=True,
                          export_skins=True, export_image_format='AUTO')
print('REANIM', names)
