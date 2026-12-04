"""Clips du personnage v3 (Idle, Walk, Run, Jump), posés à la main d'après le GIF de l'utilisateur
(« Footballeur marocain en mouvement.gif », 2026-11-07) : marche bras le long du corps, course coudes pliés à 90°
et buste penché, saut genoux remontés et bras écartés, puis réception jambes fléchies.
Mêmes noms et durées que la v1 de Codex (src/embeddedCharacter.js : Walk/Run calés sur la phase, Jump joué une
fois puis figé sur sa dernière image tant que le joueur est en l'air).
Angles en degrés (balancement, torsion, écart), axes du modèle (face vers -y) : balancement > 0 = membre vers
l'arrière / buste vers l'avant ; genou > 0 = plié ; avant-bras < 0 = coude plié vers l'avant ; écart > 0 = vers l'extérieur."""
import bpy, math
from mathutils import Quaternion, Vector, Euler

FPS = 30

def _local(pb, rot):
    """Rotation (degrés, axes du modèle) -> quaternion local de l'os (repère de repos de l'os)."""
    r = pb.bone.matrix_local.to_quaternion()
    side = -1 if pb.name.startswith('Right') else 1
    x, tw, sp = rot     # balancement (axe x), torsion (axe vertical z), écart (axe avant y ; > 0 = vers l'extérieur)
    q = Euler((math.radians(x), math.radians(-sp * side), math.radians(tw * side)), 'XYZ').to_quaternion()
    return r.inverted() @ q @ r

def _key(rig, t, pose, hips=(0, 0, 0)):
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = _local(pb, pose.get(pb.name, (0, 0, 0)))
        pb.keyframe_insert('rotation_quaternion', frame=t * FPS + 1)
    h = rig.pose.bones['Hips']
    h.location = h.bone.matrix_local.to_quaternion().inverted() @ Vector(hips)
    h.keyframe_insert('location', frame=t * FPS + 1)

def mirror(p):
    """Même pose côté opposé (demi-cycle suivant)."""
    out = {}
    for k, (x, y, z) in p.items():
        k2 = k.replace('Left', '#').replace('Right', 'Left').replace('#', 'Right')
        out[k2] = (x, -y if k2 == k else y, -z if k2 == k else z)
    return out

def stride(leg_f, knee_f, foot_f, leg_b, knee_b, foot_b, arm, elbow, lean=0, twist=0, abd=6):
    """Pose avec la jambe gauche en avant (f) et la droite en arrière (b) ; bras opposés."""
    return {
        'LeftUpLeg': (-leg_f, 0, 0), 'LeftLeg': (knee_f, 0, 0), 'LeftFoot': (foot_f, 0, 0),
        'RightUpLeg': (leg_b, 0, 0), 'RightLeg': (knee_b, 0, 0), 'RightFoot': (foot_b, 0, 0),
        'RightArm': (-arm, 0, abd), 'RightForeArm': (-elbow - arm * .3, 0, 0),
        'LeftArm': (arm * .8, 0, abd), 'LeftForeArm': (-elbow, 0, 0),
        'Spine': (lean * .5, twist, 0), 'Chest': (lean * .5, twist, 0), 'Neck': (-lean * .6, -twist, 0),
    }

def passing(knee_up, arm_elbow, lean=0, abd=6, push=0):
    """Pose de passage : jambe gauche portée sous le corps (genou plié), droite en appui."""
    return {
        'LeftUpLeg': (-knee_up * .5, 0, 0), 'LeftLeg': (knee_up, 0, 0), 'LeftFoot': (-knee_up * .2, 0, 0),
        'RightUpLeg': (push, 0, 0), 'RightLeg': (4, 0, 0), 'RightFoot': (-2, 0, 0),
        'RightArm': (0, 0, abd), 'RightForeArm': (-arm_elbow, 0, 0),
        'LeftArm': (0, 0, abd), 'LeftForeArm': (-arm_elbow, 0, 0),
        'Spine': (lean * .5, 0, 0), 'Chest': (lean * .5, 0, 0), 'Neck': (-lean * .6, 0, 0),
    }

def cycle(rig, dur, contact, pas, bob):
    """Cycle de 4 poses : contact gauche, passage, contact droit (miroir), passage miroir."""
    keys = [(0, contact, 0), (.25, pas, bob), (.5, mirror(contact), 0), (.75, mirror(pas), bob), (1, contact, 0)]
    for f, p, b in keys: _key(rig, f * dur, p, (0, 0, b))

def build(rig):
    rig.animation_data_create()
    made = []
    def clip(name, fn):
        act = bpy.data.actions.new(name); rig.animation_data.action = act
        fn()
        for fc in getattr(act, 'fcurves', []) or []:
            for k in fc.keyframe_points: k.interpolation = 'BEZIER'
        tr = rig.animation_data.nla_tracks.new(); tr.name = name
        st = tr.strips.new(name, 1, act); st.name = name
        tr.mute = True
        made.append(act)
    rest_arms = {'LeftArm': (0, 0, 2), 'RightArm': (0, 0, 2), 'LeftForeArm': (-8, 0, 0), 'RightForeArm': (-8, 0, 0)}

    def idle():
        a = dict(rest_arms); b = dict(rest_arms)
        b.update({'Chest': (-1.5, 0, 0), 'Neck': (1, 0, 0), 'LeftArm': (0, 0, 3), 'RightArm': (0, 0, 3)})
        a.update({'Chest': (0.5, 0, 0)})
        for t, p, h in ((0, a, 0), (1.0, b, .004), (2.0333, a, 0)): _key(rig, t, p, (0, 0, h))

    def walk():   # GIF images 1 à 5 : pas souple, bras presque tendus qui balancent
        cycle(rig, 1.0333,
              stride(24, 4, -10, 14, 22, 12, arm=18, elbow=14, lean=2, twist=4),
              passing(36, 16, lean=3, push=6), .022)

    def run():    # GIF images 6 à 8 : coudes à 90°, buste en avant, genou arrière très plié
        cycle(rig, .7,
              stride(42, 22, -6, 24, 70, 25, arm=42, elbow=88, lean=10, twist=7, abd=10),
              passing(95, 92, lean=12, abd=10, push=14), .05)

    def jump():   # GIF images 9 à 12 : impulsion, genoux remontés bras écartés, réception jambes fléchies
        up = {'LeftUpLeg': (-12, 0, 2), 'RightUpLeg': (-12, 0, -2), 'LeftLeg': (10, 0, 0), 'RightLeg': (10, 0, 0),
              'LeftFoot': (25, 0, 0), 'RightFoot': (25, 0, 0), 'LeftArm': (-25, 0, 25), 'RightArm': (-25, 0, 25),
              'LeftForeArm': (-35, 0, 0), 'RightForeArm': (-35, 0, 0), 'Spine': (2, 0, 0)}
        tuck = {'LeftUpLeg': (-70, 0, 8), 'RightUpLeg': (-70, 0, 8), 'LeftLeg': (85, 0, 0), 'RightLeg': (85, 0, 0),
                'LeftFoot': (15, 0, 0), 'RightFoot': (15, 0, 0), 'LeftArm': (-10, 0, 55), 'RightArm': (-10, 0, 55),
                'LeftForeArm': (-50, 0, 0), 'RightForeArm': (-50, 0, 0), 'Spine': (8, 0, 0), 'Chest': (4, 0, 0),
                'Neck': (-8, 0, 0)}
        land = {'LeftUpLeg': (-35, 0, 6), 'RightUpLeg': (-35, 0, 6), 'LeftLeg': (40, 0, 0), 'RightLeg': (40, 0, 0),
                'LeftFoot': (-5, 0, 0), 'RightFoot': (-5, 0, 0), 'LeftArm': (-20, 0, 35), 'RightArm': (-20, 0, 35),
                'LeftForeArm': (-30, 0, 0), 'RightForeArm': (-30, 0, 0), 'Spine': (6, 0, 0), 'Neck': (-5, 0, 0)}
        for t, p, h in ((0, up, 0), (.25, tuck, .12), (.6667, land, .05)): _key(rig, t, p, (0, 0, h))

    clip('Idle', idle); clip('Walk', walk); clip('Run', run); clip('Jump', jump)
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    return made

def pose_at(rig, name, t):
    """Pose d'un clip au temps t (rendus de contrôle)."""
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
    rig.animation_data.action = bpy.data.actions[name]
    bpy.context.scene.frame_set(int(round(t * FPS)) + 1)
