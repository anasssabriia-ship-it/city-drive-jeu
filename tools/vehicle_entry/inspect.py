"""Actual entry-controller skeleton snapshots and the runtime-partitioned BMW."""
import bpy,json,math,os
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'tools/vehicle_entry';OUT=Path(os.environ.get('ENTRY_RENDER_OUT',str(P/'deformation_fix'/'after')));OUT.mkdir(exist_ok=True)
data=json.loads(Path(os.environ.get('ENTRY_POSES',str(P/'poses.json'))).read_text());C=Matrix.Rotation(math.pi/2,4,'X')
def mat(values):return Matrix([values[i::4]for i in range(4)])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.environ.get('ENTRY_CHARACTER',str(ROOT/'assets/characters/morocco/morocco.glb')))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');actor=[o for o in bpy.context.scene.objects if o.type=='MESH'];rig.animation_data_clear()
for pb in rig.pose.bones:pb.rotation_mode='QUATERNION';pb.rotation_quaternion=(1,0,0,0);pb.location=(0,0,0);pb.scale=(1,1,1)
bpy.context.view_layer.update();correction={name:(C@mat(raw)).inverted()@rig.matrix_world@rig.data.bones[name].matrix_local for name,raw in data['bind'].items()};inv=rig.matrix_world.inverted()
bpy.ops.import_scene.gltf(filepath=str(P/'car-preview.glb'));door=bpy.data.objects['EntryDriverDoor'];door.rotation_mode='QUATERNION'
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True
scene.world=bpy.data.worlds.new('Studio');scene.world.color=(.55,.55,.55);scene.view_settings.view_transform='AgX'
for where,power,size in [((2,-3,6),650,5),((-3,2,4),500,4)]:
    bpy.ops.object.light_add(type='AREA',location=where);light=bpy.context.object;light.data.energy=power;light.data.size=size;light.rotation_euler=(Vector((0,0,1))-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.01));m=bpy.data.materials.new('Studio floor');m.diffuse_color=(.22,.22,.22,1);bpy.context.object.data.materials.append(m)
bpy.ops.object.camera_add(location=(5.5,5.5,3.2));cam=bpy.context.object;cam.rotation_euler=(Vector((.55,.15,.9))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=6.5;scene.camera=cam
scene.render.resolution_x=600;scene.render.resolution_y=700;scene.render.resolution_percentage=100
selected=[18,24,32,38,42,46,50,53]
for o in scene.objects:
    if o.type=='MESH' and o not in actor:o.hide_render=True
cam.location=(5,5,3);cam.data.ortho_scale=2.2

for i in selected:
    frame=data['frames'][i]
    center=C@Vector(frame['position'])+Vector((0,0,.85));cam.location=center+Vector((3,4,1));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    for name,raw in frame['bones'].items():rig.pose.bones[name].matrix=inv@C@mat(raw)@correction[name];bpy.context.view_layer.update()
    for o in actor:o.hide_render=not frame['visible']
    door.rotation_quaternion=Quaternion((0,0,1),frame['doorAngle']);bpy.context.view_layer.update()
    scene.render.filepath=str(OUT/f'frame_{i:03d}.png');bpy.ops.render.render(write_still=True)
