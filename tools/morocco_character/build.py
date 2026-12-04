"""Reconstruct a lightweight, skinned character from the supplied turnaround.

Run with Blender --background --python tools/morocco_character/build.py.
Geometry is authored here; the supplied reference is projected onto its UVs.
This is an approximation, not a recovered original 3D model.
"""
import bpy
import json
import math
import shutil
from collections import deque
import numpy as np
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/characters/morocco'
OUT.mkdir(parents=True, exist_ok=True)
WORK = ROOT / 'tools/morocco_character/output'
WORK.mkdir(parents=True, exist_ok=True)
REFERENCE = ROOT / 'tools/morocco_character/reference.png'
if not REFERENCE.exists():
    shutil.copyfile('/home/videtics/Téléchargements/ed21918e-c53c-40de-a88e-2bec14d1dd50.png', REFERENCE)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
SCALE = 1.80 / 590

# Coordinates in the front-view panel: image x/y and depth in pixels.
def xyz(x, y, depth=0):
    return Vector(((x-708)*SCALE, depth*SCALE, (605-y)*SCALE))

image = bpy.data.images.load(str(REFERENCE), check_existing=True)
image.pack()
# Background-connected pixels are excluded from projected UVs. This only
# adjusts mesh coordinates; the user's source image remains untouched.
pixels = np.array(image.pixels[:], dtype=np.float32).reshape(1024,1536,4)[::-1,:,:3]
background = np.zeros((1024,1536), dtype=bool)
for left,right in [(590,817),(1175,1380)]:
    colors=pixels[10:606,left:right]
    pale=(colors.min(axis=2)>.70)&((colors.max(axis=2)-colors.min(axis=2))<.12)
    seen=np.zeros(pale.shape,dtype=bool)
    q=deque([(y,x) for y in range(pale.shape[0]) for x in (0,pale.shape[1]-1)])
    q.extend((y,x) for y in (0,pale.shape[0]-1) for x in range(pale.shape[1]))
    while q:
        y,x=q.popleft()
        if y<0 or x<0 or y>=pale.shape[0] or x>=pale.shape[1] or seen[y,x] or not pale[y,x]: continue
        seen[y,x]=True
        q.extend(((y-1,x),(y+1,x),(y,x-1),(y,x+1)))
    background[10:606,left:right]=seen

def inset_uv(u,v):
    y=max(10,min(605,round(v)));x=round(u)
    if 17<y<553 and background[y,x]:
        for distance in range(1,45):
            choices=[xx for xx in (x-distance,x+distance)
                     if 590<xx<1380 and not background[y,xx]]
            if choices:
                xx=choices[0]
                u=xx+(2 if xx>x else -2)
                break
    return (u/1536,1-v/1024)
material = bpy.data.materials.new('Reference fabric and skin')
material.use_nodes = True
bsdf = material.node_tree.nodes.get('Principled BSDF')
tex = material.node_tree.nodes.new('ShaderNodeTexImage')
tex.image = image
material.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = .88
bsdf.inputs['Specular IOR Level'].default_value = .2

vertices, faces, uv_faces, weights, face_materials = [], [], [], [], []

def add_surface(rings, group, head=False, sides=32, cap=True, sole=False):
    """Elliptical cross-sections; separate front/back UVs at the side seam.

    ring = image center x, image y, half width, half depth, depth offset.
    group(y) gives normalized skinning weights.
    """
    start = len(vertices)
    for cx, cy, rx, ry, dy in rings:
        for j in range(sides):
            a = 2*math.pi*j/sides
            x, depth = cx + rx*math.sin(a), dy - ry*math.cos(a)
            if head and math.cos(a) > 0:
                # Sculpt cheek planes, brow, nose bridge/tip and chin into
                # the surface instead of using a flat portrait card.
                front = max(0, math.cos(a))**8
                nose = 8*math.exp(-((cy-66)/12)**2)*math.exp(-((x-cx)/6)**2)
                brow = 2*math.exp(-((cy-48)/5)**2)
                muzzle = 2*math.exp(-((cy-80)/8)**2)
                depth -= front*(nose+brow+muzzle)
            vertices.append(tuple(xyz(x, cy, depth)))
            weights.append(group(cy))
    for r in range(len(rings)-1):
        for j in range(sides):
            ids = [start+r*sides+j, start+r*sides+(j+1)%sides,
                   start+(r+1)*sides+(j+1)%sides, start+(r+1)*sides+j]
            # Rings proceed downwards: this winding points outwards.
            ids.reverse()
            front = math.cos(2*math.pi*(j+.5)/sides) >= 0
            uvs = []
            for idx in ids:
                x, depth, z = vertices[idx]
                px, py = x/SCALE+708, 605-z/SCALE
                ring=rings[(idx-start)//sides]
                # Keep the seam sampling inside the photographed outline.
                sample_x=ring[0]+(px-ring[0])*.88
                if head:
                    # The close-up panels provide more facial resolution.
                    if front:
                        u = 530+(px-708)*2.34
                        v = 677+(py-17)*2.67
                    else:
                        u = 1032-(px-708)*2.1
                        v = 681+(py-17)*2.67
                elif front:
                    u, v = sample_x, py
                else:
                    u, v = 1276-(sample_x-706)*.94, py
                uvs.append((u/1536, 1-v/1024) if head else inset_uv(u,v))
            faces.append(ids)
            uv_faces.append(uvs)
            face_materials.append(0)
    # End caps use the same local UV projection, hidden at garment seams.
    for r, reverse in ([(0, True), (len(rings)-1, False)] if cap else []):
        ids = [start+r*sides+j for j in range(sides)]
        if reverse:
            ids.reverse()
        faces.append(ids)
        face_materials.append(1 if sole else 0)
        uv_faces.append([inset_uv(vertices[i][0]/SCALE+708,
                          605-vertices[i][2]/SCALE) for i in ids])

def fixed(name):
    return lambda y: {name: 1.0}

def blend(upper, lower, joint, width=16):
    def result(y):
        t = max(0, min(1, (y-joint+width)/(2*width)))
        t = t*t*(3-2*t)
        return {upper: 1-t, lower: t}
    return result

def torso_weight(y):
    if y < 180:
        return blend('Chest', 'Spine', 160, 28)(y)
    return blend('Spine', 'Hips', 256, 28)(y)

add_surface([(706,100,27,18,0),(706,112,45,25,0),
 (706,127,61,29,0),(706,148,61,33,0),(706,174,59,35,0),
 (706,200,52,33,0),(706,228,51,31,0),(706,254,55,32,0),
 (706,275,58,33,0),(706,291,59,32,0)], torso_weight)
# Neck tucked into the green V-neck.
add_surface([(708,88,16,16,0),(708,100,17,17,0),(708,116,22,18,0)], fixed('Neck'))
# Sculpted head with frontal and rear close-up UVs.
add_surface([(708,17,6,7,0),(708,20,18,17,0),(708,27,26,23,0),
 (708,38,29,26,0),(708,48,28,27,0),(708,57,27,26,0),
 (708,66,25,24,0),(708,75,23,22,0),(708,84,20,20,-1),
 (708,91,16,17,-2),(708,96,10,12,-1)], fixed('Head'), head=True, sides=48)

# Pelvis and jeans. Overlapping cuffs close gaps during bending.
add_surface([(706,286,59,32,0),(706,306,60,34,1),
 (706,326,62,32,1),(706,337,64,28,1)], fixed('Hips'))
for sign, side in [(-1,'Right'), (1,'Left')]:
    def x(v): return 708+sign*v
    add_surface([(x(34),313,25,27,0),(x(35),338,30,29,0),
      (x(39),368,33,30,0),(x(43),399,30,28,-1),
      (x(46),428,27,26,-2),(x(48),446,26,25,-2),
      (x(51),469,27,25,0),(x(54),495,27,24,1),
      (x(57),523,25,22,1),(x(59),548,27,22,0),
      (x(59),563,25,21,0)],
      lambda y,s=side: blend('Hips',s+'UpLeg',338,25)(y) if y<363 else blend(s+'UpLeg',s+'Leg',438,30)(y))
    # Shoe front extends toward the viewer; white soles retain their outlines.
    add_surface([(x(59),555,20,22,0),(x(61),567,23,29,-7),
      (x(62),580,28,40,-17),(x(62),592,30,42,-18),
      (x(62),600,29,41,-18)], fixed(side+'Foot'), sole=True)
    # Short sleeves overlap the upper-arm skin at the green cuff.
    add_surface([(x(58),123,13,23,0),(x(62),134,15,25,0),
      (x(66),151,17,24,0),(x(70),171,17,22,0),
      (x(72),184,16,21,0)], blend('Chest',side+'Arm',145,23), cap=False)
    add_surface([(x(73),181,14,18,0),(x(74),197,14,18,0),
      (x(78),216,14,18,-1),(x(82),234,14,16,-2),
      (x(84),249,12,14,-2),(x(87),268,11,13,-1),
      (x(89),285,8,11,0),(x(87),298,9,10,0)],
      blend(side+'Arm', side+'ForeArm', 237, 17))
    add_surface([(x(87),294,8,10,0),(x(87),306,10,10,0),
      (x(86),317,10,9,-1),(x(85),325,8,8,-1)], fixed(side+'Hand'), sides=20)
    # Four individually modelled fingers and a thumb.
    for k in range(4):
        xc=x(80+k*4)
        end=339-abs(k-1)*2
        add_surface([(xc,320,2.6,3.5,-4),(xc,330,2.5,3.2,-5),
                     (xc-sign*1.5,end,1.8,2.5,-6)], fixed(side+'Hand'), sides=12)
    add_surface([(x(77),307,3.5,4,-4),(x(74),317,3,3,-5),
                 (x(75),326,2.3,2.6,-5)], fixed(side+'Hand'), sides=12)

mesh = bpy.data.meshes.new('MoroccoCharacterMesh')
mesh.from_pydata(vertices, [], faces)
mesh.update()
obj = bpy.data.objects.new('MoroccoCharacter', mesh)
bpy.context.collection.objects.link(obj)
obj.data.materials.append(material)
sole_material=bpy.data.materials.new('Rubber sole')
sole_material.diffuse_color=(.16,.17,.18,1)
obj.data.materials.append(sole_material)
uv = mesh.uv_layers.new(name='ReferenceProjection')
for poly, coords, mat in zip(mesh.polygons, uv_faces, face_materials):
    poly.use_smooth = True
    poly.material_index=mat
    for loop, co in zip(poly.loop_indices, coords):
        uv.data[loop].uv = co

arm = bpy.data.armatures.new('MoroccoSkeleton')
rig = bpy.data.objects.new('MoroccoRig', arm)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')

def bone(name, head, tail, parent=None):
    b = arm.edit_bones.new(name)
    b.head, b.tail = xyz(*head), xyz(*tail)
    if parent: b.parent = arm.edit_bones[parent]
    # Align each bone's X with world X for predictable sagittal swings.
    b.align_roll(Vector((0, -1, 0)))
    return b

bone('Hips',(708,320,0),(708,276,0))
bone('Spine',(708,276,0),(708,200,0),'Hips')
bone('Chest',(708,200,0),(708,118,0),'Spine')
bone('Neck',(708,118,0),(708,91,0),'Chest')
bone('Head',(708,91,0),(708,20,0),'Neck')
for sign, side in [(-1,'Right'),(1,'Left')]:
    x=lambda v:708+sign*v
    bone(side+'Shoulder',(x(15),130,0),(x(63),136,0),'Chest')
    bone(side+'Arm',(x(63),136,0),(x(82),237,-2),side+'Shoulder')
    bone(side+'ForeArm',(x(82),237,-2),(x(87),297,0),side+'Arm')
    bone(side+'Hand',(x(87),297,0),(x(85),331,-4),side+'ForeArm')
    bone(side+'UpLeg',(x(34),320,0),(x(47),438,-2),'Hips')
    bone(side+'Leg',(x(47),438,-2),(x(59),560,0),side+'UpLeg')
    bone(side+'Foot',(x(59),560,0),(x(62),590,-40),side+'Leg')
    bone(side+'ToeBase',(x(62),590,-40),(x(62),595,-55),side+'Foot')
bpy.ops.object.mode_set(mode='OBJECT')
for b in arm.bones:
    obj.vertex_groups.new(name=b.name)
for i, values in enumerate(weights):
    for name, value in values.items():
        if value > 0: obj.vertex_groups[name].add([i],value,'REPLACE')
mod = obj.modifiers.new('Skin', 'ARMATURE')
mod.object = rig
obj.parent = rig

# Four embedded in-place clips. Physics supplies the jump height in the game.
# The GIF is a visual reference, not motion capture; these cycles are authored.
scene = bpy.context.scene
scene.render.fps = 30
rig.animation_data_create()
for name, duration in [('Idle',2.0),('Walk',1.0),('Run',.66),('Jump',.64)]:
    action = bpy.data.actions.new(name)
    rig.animation_data.action = action
    frames = round(duration*30)
    for f in range(frames+1):
        t=f/frames
        for p in rig.pose.bones:
            p.rotation_mode='XYZ';p.rotation_euler=(0,0,0);p.location=(0,0,0)
        if name in ('Walk','Run'):
            phase=t*math.tau
            running=name=='Run'
            amp=.78 if running else .44
            for side, offset in [('Left',0),('Right',math.pi)]:
                s=math.sin(phase+offset)
                rig.pose.bones[side+'UpLeg'].rotation_euler.x=-amp*s
                rig.pose.bones[side+'Leg'].rotation_euler.x=max(0,-s)*(1.25 if running else .68)
                rig.pose.bones[side+'Foot'].rotation_euler.x=-max(0,-s)*.25
                rig.pose.bones[side+'Arm'].rotation_euler.x=amp*s*.65
                rig.pose.bones[side+'ForeArm'].rotation_euler.x=- (.85 if running else .17)-max(0,s)*.15
            rig.pose.bones['Hips'].location.y=.012*(1-math.cos(phase*2))
            rig.pose.bones['Chest'].rotation_euler.y=.04*math.sin(phase)
        elif name=='Jump':
            lift=math.sin(math.pi*t)**.65
            for side in ('Left','Right'):
                rig.pose.bones[side+'UpLeg'].rotation_euler.x=-.65*lift
                rig.pose.bones[side+'Leg'].rotation_euler.x=1.05*lift
                rig.pose.bones[side+'Arm'].rotation_euler.x=-.9*lift
                rig.pose.bones[side+'ForeArm'].rotation_euler.x=-.35*lift
            rig.pose.bones['Chest'].rotation_euler.x=.08*lift
        else:
            rig.pose.bones['Chest'].rotation_euler.x=.009*math.sin(t*math.tau)
        for p in rig.pose.bones:
            # align_roll makes local +X point opposite the sagittal world axis.
            p.rotation_euler.x *= -1
            p.keyframe_insert('rotation_euler', frame=f+1, group=p.name)
            if p.name=='Hips': p.keyframe_insert('location',frame=f+1,group=p.name)
    track=rig.animation_data.nla_tracks.new();track.name=name
    track.strips.new(name,1,action)
    track.mute=True
rig.animation_data.action=None
for p in rig.pose.bones:
    p.rotation_euler=(0,0,0);p.location=(0,0,0)
scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True);rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(WORK/'morocco.blend'))
bpy.ops.export_scene.gltf(filepath=str(OUT/'morocco.glb'),export_format='GLB',
    use_selection=True,export_animations=True,export_animation_mode='ACTIONS',
    export_nla_strips=True,export_force_sampling=True,export_frame_range=False,
    export_skins=True,export_morph=False,export_image_format='AUTO',
    export_materials='EXPORT',export_yup=True)

# Review renders are separate from the distributable GLB.
scene.render.engine='CYCLES';scene.cycles.samples=24
scene.world.color=(.7,.7,.7)
scene.view_settings.view_transform='Standard'
scene.render.resolution_x=640;scene.render.resolution_y=800
scene.render.resolution_percentage=100
target=Vector((0,0,.93))
for location,power,size in [((3,-4,5),450,4),((-3,-1,3),180,3),((0,3,4),350,3)]:
    bpy.ops.object.light_add(type='AREA',location=location)
    light=bpy.context.object;light.data.energy=power;light.data.shape='DISK';light.data.size=size
    light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=2.08;scene.camera=camera
for name,position in [('front',(0,-5,.95)),('three-quarter',(3,-5,1.2)),('back',(0,5,.95))]:
    camera.location=position;camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(WORK/(name+'.png'));bpy.ops.render.render(write_still=True)
camera.location=(3,-5,1.2);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
for name,frame in [('Walk',9),('Run',6),('Jump',10)]:
    rig.animation_data.action=bpy.data.actions[name]
    scene.frame_set(frame)
    scene.render.filepath=str(WORK/(name.lower()+'.png'));bpy.ops.render.render(write_still=True)
info={'vertices':len(vertices),'triangles':sum(len(f)-2 for f in faces),
      'bones':len(arm.bones),'bytes':(OUT/'morocco.glb').stat().st_size,
      'animations':['Idle','Walk','Run','Jump'],
      'note':'Approximation sculptée et texturée depuis la référence ; mouvements créés, sans capture de mouvement.'}
(WORK/'build-info.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(info))
