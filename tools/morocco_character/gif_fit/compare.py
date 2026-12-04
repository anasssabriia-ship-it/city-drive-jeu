"""Compare la séquence GIFReference d'un GLB du personnage au GIF de l'utilisateur, image par image (2026-11-07) :
rendu de face (orthographique) de chaque image + positions 2D des articulations du modèle vs repères du GIF
(gif-motion.json), alignées sur le bassin et mises à l'échelle du tronc. Écrit <out>/cmp_XX.png et erreurs.json.
    blender -b --python tools/morocco_character/gif_fit/compare.py -- <glb> <out_dir> [clip]"""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
args = sys.argv[sys.argv.index('--') + 1:]
glb, out = args[0], Path(args[1]); clip = args[2] if len(args) > 2 else 'GIFReference'
out.mkdir(parents=True, exist_ok=True)
HERE = Path(__file__).resolve().parent
data = json.loads((HERE.parent / 'gif-motion.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
rig = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x, sc.render.resolution_y = 356, 350
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.2; cam.location = (0, -6, 0.95); cam.rotation_euler = (math.radians(90), 0, 0)
act = bpy.data.actions.get(clip)
rig.animation_data_create(); rig.animation_data.action = act
for t in rig.animation_data.nla_tracks: t.mute = True
fps = sc.render.fps / sc.render.fps_base
JOINTS = {'RightShoulder': ('RightArm', 'head'), 'LeftShoulder': ('LeftArm', 'head'), 'RightElbow': ('RightForeArm', 'head'),
          'LeftElbow': ('LeftForeArm', 'head'), 'RightWrist': ('RightHand', 'head'), 'LeftWrist': ('LeftHand', 'head'),
          'RightHip': ('RightUpLeg', 'head'), 'LeftHip': ('LeftUpLeg', 'head'), 'RightKnee': ('RightLeg', 'head'),
          'LeftKnee': ('LeftLeg', 'head'), 'RightAnkle': ('RightFoot', 'head'), 'LeftAnkle': ('LeftFoot', 'head'),
          'neck': ('Neck', 'head'), 'head': ('Head', 'tail')}
def proj(p):
    v = world_to_camera_view(sc, cam, p); return Vector((v.x * 356, (1 - v.y) * 350))
def norm(J, which):   # bassin -> origine ; échelle fixe par source : tronc de son image 0 = 100
    hip = (Vector(J['RightHip']) + Vector(J['LeftHip'])) / 2
    if which not in SCALE: SCALE[which] = 100 / ((Vector(J['neck']) - hip).length or 1)
    return {k: (Vector(v) - hip) * SCALE[which] for k, v in J.items()}
SCALE = {}
errs = []
# temps de chaque image du GIF dans le clip (start frame 1 = 0 s ; images toutes les 0,14 s)
f0 = act.frame_range[0]
for i, fr in enumerate(data['frames']):
    sc.frame_set(int(round(f0 + i * 0.14 * fps)))
    J = {}
    for k, (b, end) in JOINTS.items():
        pb = rig.pose.bones[b]; p = rig.matrix_world @ (pb.head if end == 'head' else pb.tail); J[k] = tuple(proj(p))
    G, M = norm({k: fr['joints'][k] for k in JOINTS}, 'g'), norm(J, 'm')
    if i == 0: G0, M0 = G, M          # (mouvement = déplacement depuis l'image 0 : les proportions ne comptent pas)
    e = {k: round(((G[k] - G0[k]) - (M[k] - M0[k])).length, 1) for k in JOINTS}
    errs.append({'frame': i, 'mean': round(sum(e.values()) / len(e), 1), 'joints': e})
    sc.render.filepath = str(out / f'model_{i:02d}.png'); bpy.ops.render.render(write_still=True)
    json.dump({'model': J}, open(out / f'model_{i:02d}.json', 'w'))
json.dump(errs, open(out / 'erreurs.json', 'w'), indent=1)
print('ERREUR moyenne par image', [e['mean'] for e in errs], 'globale', round(sum(e['mean'] for e in errs) / len(errs), 1))
