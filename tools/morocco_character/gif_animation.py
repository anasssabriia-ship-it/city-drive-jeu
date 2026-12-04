"""Lift the observed frontal markers to the character's fixed bone lengths.

Depth signs are anatomical estimates: the GIF is not 3D motion capture.
Walk/run are short half-cycles, mirrored to make repeatable locomotion.
GIFReference preserves the complete observed sequence and its frame timing.
"""
import bpy
import json
import math
from pathlib import Path
from mathutils import Vector

def animate_from_gif(rig):
    data=json.loads((Path(__file__).parent/'gif-motion.json').read_text())
    frames=data['frames'];base=frames[0]['joints'];px=1.8/333
    # (2026-11-07, Claude) longueurs de référence du tronc et de la tête, image 0 (debout, face caméra) : leur
    # raccourcissement dans une image = le buste penché vers la caméra (course ~30°, saut ~40°) ; sol = chevilles image 0
    _bh=(Vector(base['RightHip'])+Vector(base['LeftHip']))*.5
    T0=(Vector(base['neck'])-_bh).length; HD0=(Vector(base['head'])-Vector(base['neck'])).length
    GROUND=max(base['RightAnkle'][1],base['LeftAnkle'][1])
    # longueur vraie d'un segment = sa plus grande longueur apparente sur les 12 images (jamais plus long que vrai),
    # moyenne des deux côtés ; l'image 0 seule sous-estimait les avant-bras (poignets faux en course et au saut)
    def _seg(a,b):
        return max(max((Vector(f['joints'][s_+b])-Vector(f['joints'][s_+a])).length for f in frames) for s_ in ('Right','Left'))
    TRUE={('UpLeg'):_seg('Hip','Knee'),('Leg'):_seg('Knee','Ankle'),('Arm'):_seg('Shoulder','Elbow'),('ForeArm'):_seg('Elbow','Wrist')}

    names=('Idle','Walk','Run','Jump','GIFReference')
    rig.animation_data_clear()
    for name in names:
        action=bpy.data.actions.get(name)
        if action:bpy.data.actions.remove(action)
    rig.animation_data_create()
    specs={'Idle':[(0,False),(0,False)],
           'Walk':[(i,False) for i in range(5)]+[(i,True) for i in range(1,5)]+[(0,False)],
           'Run':[(i,False) for i in (5,6,7)]+[(i,True) for i in (5,6,7)]+[(5,False)],
           'Jump':[(i,False) for i in (8,9,10,11,0)],
           'GIFReference':[(i,False) for i in range(12)]+[(0,False)]}
    # Positive sign means toward the viewer (Blender -Y).
    thigh_sign={'Right':[-1,-1,-1,-1,1,-1,1,1,1,1,1,1],
                'Left':[1,1,1,-1,-1,1,-1,-1,1,1,1,1]}
    arm_sign={'Right':[1,1,1,1,1,-1,-1,-1,-1,1,1,1],
              'Left':[-1,-1,-1,-1,-1,1,1,1,1,1,1,1]}
    # (2026-11-07, Claude) le maillage fourni est vrillé (bas du corps -9,5°, tête -21° : regard vers sa droite) ;
    # correction de lacet par os (autour de la verticale) pour qu'il soit de face comme dans le GIF
    from mathutils import Quaternion
    YAW={'Hips':9.5,'Spine':5,'Chest':-3,'Neck':10,'Head':21}
    for s_ in ('Left','Right'):
        for b_ in ('UpLeg','Leg','Foot','ToeBase'):YAW[s_+b_]=9.5
    def orient(name,direction):
        p=rig.pose.bones[name];rest=p.bone
        q=(rest.tail_local-rest.head_local).rotation_difference(direction.normalized()) @ rest.matrix_local.to_quaternion()
        q=Quaternion((0,0,1),math.radians(YAW.get(name,0))) @ q
        m=q.to_matrix().to_4x4();m.translation=p.head
        p.matrix=m
        bpy.context.view_layer.update()

    for name,samples in specs.items():
        action=bpy.data.actions.new(name);rig.animation_data.action=action
        for index,(frame,mirror) in enumerate(samples):
            source=frames[frame]['joints']
            cx=(source['RightHip'][0]+source['LeftHip'][0])/2
            def marker(key):
                if mirror:
                    key=key.replace('Right','@').replace('Left','Right').replace('@','Left')
                v=Vector(source[key])
                if mirror:v.x=2*cx-v.x
                return v
            for p in rig.pose.bones:
                p.rotation_mode='QUATERNION';p.rotation_quaternion=(1,0,0,0);p.location=(0,0,0)
            _hb=rig.pose.bones['Hips'].bone.matrix_local.to_quaternion()
            rig.pose.bones['Hips'].rotation_quaternion=_hb.inverted() @ Quaternion((0,0,1),math.radians(YAW['Hips'])) @ _hb
            bpy.context.view_layer.update()
            hip=(marker('RightHip')+marker('LeftHip'))*.5
            neck=marker('neck')
            def lifted(a,b,L):
                # direction 3D d'un segment vu de face : sa longueur apparente / sa longueur vraie donne la profondeur,
                # vers la caméra (-y) : buste et tête penchés en avant
                x=(b.x-a.x)/L;z=(a.y-b.y)/L
                r=math.hypot(x,z)
                if r>1:x,z=x/r,z/r
                return Vector((x,-math.sqrt(max(0,1-x*x-z*z)),z))
            up=lifted(hip,neck,T0)
            # (penché réparti : bassin+lombaires un peu moins que le haut du dos)
            orient('Spine',(up*.85+Vector((0,0,.15))).normalized());orient('Chest',up)
            head=marker('head');headup=lifted(neck,head,HD0)
            # (la tête se redresse : regard vers l'avant)
            headup=Vector((headup.x,headup.y*.15+.05,headup.z)).normalized()   # (regard droit devant malgré le buste penché, comme le GIF)
            orient('Neck',headup);orient('Head',headup)
            for side in ('Right','Left'):
                src_side=('Left' if side=='Right' else 'Right') if mirror else side
                for bone,a,b,sign in [
                  ('UpLeg','Hip','Knee',thigh_sign[src_side][frame]),
                  ('Leg','Knee','Ankle',-1),
                  ('Arm','Shoulder','Elbow',arm_sign[src_side][frame]),
                  ('ForeArm','Elbow','Wrist',1)]:
                    d=marker(side+b)-marker(side+a)
                    reference=TRUE[bone] if bone=='ForeArm' else (Vector(base[src_side+b])-Vector(base[src_side+a])).length
                    x=d.x/reference;z=-d.y/reference
                    depth=math.sqrt(max(0,1-x*x-z*z))
                    # Suppress tiny noisy depth in the neutral reference pose.
                    if frame==0:depth=0
                    orient(side+bone,Vector((x,-sign*depth,z)))
                # Feet remain horizontal while planted; lifted heels roll
                # modestly upward rather than copying an invisible ankle angle.
                # (Claude) pied posé : à plat ; pied levé (saut, jambe arrière en course) : pointe vers le bas
                hgt=(GROUND-marker(side+'Ankle').y)*px
                k=max(0.0,min(1.0,(hgt-.06)/.18))
                orient(side+'Foot',Vector((0,-1,-.12-.95*k)).normalized())
            dz=0
            if name=='GIFReference':
                dz=(175.5-hip.y)*px
            elif name=='Jump':
                dz={8:-.08,9:0,10:0,11:-.15,0:0}[frame]
            elif name in ('Walk','Run'):
                dz=max(-.045,min(.06,(175.5-hip.y)*px))
            dx=(hip.x-179)*px if name=='GIFReference' else 0
            rig.pose.bones['Hips'].location=rig.data.bones['Hips'].matrix_local.to_quaternion().inverted() @ Vector((dx,0,dz))
            time=index*.14 if name!='Idle' else index*1.68
            for p in rig.pose.bones:
                p.keyframe_insert('rotation_quaternion',frame=1+time*50,group=p.name)
                if p.name=='Hips':p.keyframe_insert('location',frame=1+time*50,group=p.name)
        # Explicit linear interpolation retains the observed poses without
        # Bezier overshoot between the few reference samples.
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:key.interpolation='LINEAR'
        track=rig.animation_data.nla_tracks.new();track.name=name
        track.strips.new(name,1,action);track.mute=True
    rig.animation_data.action=None
    for p in rig.pose.bones:p.rotation_quaternion=(1,0,0,0);p.location=(0,0,0)
    bpy.context.view_layer.update()
    return list(names)
