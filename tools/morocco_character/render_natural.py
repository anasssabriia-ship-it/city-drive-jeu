"""Render actual Three.js/Player/IK snapshots rather than idealised clip poses."""
import bpy,json,math
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/'tools/morocco_character/natural';OUT=WORK/'preview';OUT.mkdir(exist_ok=True)
data=json.loads((WORK/'runtime-poses.json').read_text());C=Matrix.Rotation(math.pi/2,4,'X')
def mat(values):return Matrix([values[i::4]for i in range(4)])
for mode in ['before','candidate']:
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(WORK/(mode+'.glb')))
    scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE');rig.animation_data_clear()
    for pb in rig.pose.bones:pb.rotation_mode='QUATERNION';pb.rotation_quaternion=(1,0,0,0);pb.location=(0,0,0);pb.scale=(1,1,1)
    bpy.context.view_layer.update()
    correction={name:(C@mat(raw)).inverted()@rig.matrix_world@rig.data.bones[name].matrix_local for name,raw in data[mode]['Idle']['bind'].items()}
    scene.render.engine='CYCLES';scene.cycles.samples=10;scene.cycles.use_denoising=True;scene.world=bpy.data.worlds.new('Studio');scene.world.color=(.55,.55,.55);scene.view_settings.view_transform='AgX'
    lights=[]
    for offset,energy,size in [((2,-3,4),300,4),((-2,1,3),180,3)]:
        bpy.ops.object.light_add(type='AREA');light=bpy.context.object;light.data.energy=energy;light.data.size=size;lights.append((light,Vector(offset)))
    bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.01));m=bpy.data.materials.new('Ground grid');m.use_nodes=True
    nodes=m.node_tree.nodes;checker=nodes.new('ShaderNodeTexChecker');checker.inputs['Color1'].default_value=(.22,.22,.22,1);checker.inputs['Color2'].default_value=(.26,.26,.26,1);checker.inputs['Scale'].default_value=2
    tex=nodes.new('ShaderNodeTexCoord');m.node_tree.links.new(tex.outputs['Object'],checker.inputs['Vector']);m.node_tree.links.new(checker.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color']);bpy.context.object.data.materials.append(m)
    bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';scene.camera=cam;scene.render.resolution_percentage=100
    inv=rig.matrix_world.inverted()
    for name,scenario in data[mode].items():
        for i,frame in enumerate(scenario['frames']):
            for bone,raw in frame['bones'].items():
                rig.pose.bones[bone].matrix=inv@C@mat(raw)@correction[bone]
                bpy.context.view_layer.update()
            base=C@Vector(frame['position']);base.z=0
            for light,offset in lights:light.location=base+offset;light.rotation_euler=(base+Vector((0,0,.9))-light.location).to_track_quat('-Z','Y').to_euler()
            views=['side'] if name in ['Walk','Jump'] else ['back'] if name=='Run' else ['front','side']
            for view in views:
                target=base+Vector((0,0,1.55 if name=='Jump' else .9));offset=Vector((5,0,.1)) if view=='side' else Vector((0,5 if view=='back' else -5,.1))
                cam.location=target+offset;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.5 if name=='Jump' else 2.12
                scene.render.resolution_x,scene.render.resolution_y=360,480;scene.render.filepath=str(OUT/f'{mode}_{name}_{i:02d}_{view}.png');bpy.ops.render.render(write_still=True)
