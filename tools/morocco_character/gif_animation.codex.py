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
    def orient(name,direction):
        p=rig.pose.bones[name];rest=p.bone
        q=(rest.tail_local-rest.head_local).rotation_difference(direction.normalized()) @ rest.matrix_local.to_quaternion()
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
            bpy.context.view_layer.update()
            hip=(marker('RightHip')+marker('LeftHip'))*.5
            neck=marker('neck')
            up=Vector(((neck.x-hip.x)*px,0,(hip.y-neck.y)*px)).normalized()
            orient('Spine',up);orient('Chest',up)
            head=marker('head');headup=Vector(((head.x-neck.x)*px,0,(neck.y-head.y)*px))
            orient('Neck',headup);orient('Head',headup)
            for side in ('Right','Left'):
                src_side=('Left' if side=='Right' else 'Right') if mirror else side
                for bone,a,b,sign in [
                  ('UpLeg','Hip','Knee',thigh_sign[src_side][frame]),
                  ('Leg','Knee','Ankle',-1),
                  ('Arm','Shoulder','Elbow',arm_sign[src_side][frame]),
                  ('ForeArm','Elbow','Wrist',1)]:
                    d=marker(side+b)-marker(side+a)
                    reference=(Vector(base[src_side+b])-Vector(base[src_side+a])).length
                    x=d.x/reference;z=-d.y/reference
                    depth=math.sqrt(max(0,1-x*x-z*z))
                    # Suppress tiny noisy depth in the neutral reference pose.
                    if frame==0:depth=0
                    orient(side+bone,Vector((x,-sign*depth,z)))
                # Feet remain horizontal while planted; lifted heels roll
                # modestly upward rather than copying an invisible ankle angle.
                orient(side+'Foot',Vector((0,-1,-.25)))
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
