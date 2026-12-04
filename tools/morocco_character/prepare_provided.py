"""Optimize and skin the user's real PBR model, preserving its UV layout.

Blender -b --python tools/morocco_character/prepare_provided.py
The original model and texture files are never changed.
"""
import bpy
import bmesh
import json
import sys
import math
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parents[2]
SOURCE=Path('/home/videtics/Téléchargements/a13a6e42-8d72-4490-927b-143363169ca7 (1)')
sys.path.insert(0,str(Path(__file__).parent))
from gif_animation import animate_from_gif
WORK=ROOT/'tools/morocco_character/provided'
WORK.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE/'base_basic_pbr.glb'))
obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
obj.name='MoroccoProvidedMesh'
bpy.ops.object.select_all(action='DESELECT');obj.select_set(True)
bpy.context.view_layer.objects.active=obj
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
points=[obj.matrix_world@v.co for v in obj.data.vertices]
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
scale=1.8/(hi.z-lo.z)
center=Vector(((lo.x+hi.x)/2,0,lo.z))
turn=Matrix.Rotation(math.radians(-23),3,'Z')
for v,p in zip(obj.data.vertices,points):v.co=turn@((p-center)*scale)+Vector((.012,.03,0))
obj.parent=None;obj.matrix_world.identity()

before=len(obj.data.polygons)
# Weld positional duplicates before reduction; UV seams remain loop data.
bm=bmesh.new();bm.from_mesh(obj.data)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000015)
bm.to_mesh(obj.data);bm.free()
dec=obj.modifiers.new('Game mesh reduction','DECIMATE')
dec.ratio=min(1,24000/max(1,len(obj.data.polygons)))
dec.use_collapse_triangulate=True
bpy.ops.object.modifier_apply(modifier=dec.name)
for p in obj.data.polygons:p.use_smooth=True
print('GEOMETRY',before,'->',len(obj.data.polygons),flush=True)

# Retain the supplied PBR maps. PNG normals avoid JPEG block artifacts.
# 1k maps are sufficient for a lightweight third-person character.
mat=obj.data.materials[0]
images={}
for node in mat.node_tree.nodes:
    if node.type=='TEX_IMAGE' and node.image:
        image=node.image
        if image.name in images:continue
        image.scale(1024,1024)
        color=image.colorspace_settings.name=='sRGB'
        image.file_format='JPEG' if color else 'PNG'
        image.filepath_raw=str(WORK/(image.name.replace('/','_')+('.jpg' if color else '.png')))
        image.save();image.pack()
        images[image.name]=list(image.size)

# Load the joint layout; the motions below are rebuilt from the user's GIF.
with bpy.data.libraries.load(str(ROOT/'tools/morocco_character/output/morocco.blend'),link=False) as (src,dst):
    dst.objects=['MoroccoRig']
    dst.actions=[n for n in src.actions if n in ('Idle','Walk','Run','Jump')]
rig=dst.objects[0]
bpy.context.collection.objects.link(rig)
rig.animation_data_clear()
for p in rig.pose.bones:p.rotation_euler=(0,0,0);p.location=(0,0,0)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for side,elbow,wrist,fingers in [
 ('Right',(-.269,.04,1.13),(-.28,0,.94),(-.265,-.035,.79)),
 ('Left',(.24,.01,1.13),(.255,-.075,.94),(.205,-.115,.79))]:
    bones=rig.data.edit_bones
    bones[side+'Arm'].tail=elbow
    bones[side+'ForeArm'].head=elbow;bones[side+'ForeArm'].tail=wrist
    bones[side+'Hand'].head=wrist;bones[side+'Hand'].tail=fingers
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
bpy.context.view_layer.objects.active=obj
# The source welds a fingertip to the jeans across a UV seam. Split that
# seam, keeping both surfaces, and prevent hand/leg weight interpolation.
diffuse=next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.colorspace_settings.name=='sRGB')
pixels=list(diffuse.pixels);width,height=diffuse.size
bm=bmesh.new();bm.from_mesh(obj.data)
uv_layer=bm.loops.layers.uv.active
deform=bm.verts.layers.deform.verify()
skin_faces=set();jean_faces=set()
for face in bm.faces:
    center=face.calc_center_median()
    if not (-.34<center.x<-.13 and .70<center.z<.90):continue
    rgb=[]
    for loop in face.loops:
        uv=loop[uv_layer].uv
        idx=4*(min(height-1,max(0,int(uv.y*height)))*width+min(width-1,max(0,int(uv.x*width))))
        rgb.append(pixels[idx:idx+3])
    r,g,b=[sum(c[i] for c in rgb)/len(rgb) for i in range(3)]
    if r>b and r<g*2:skin_faces.add(face)
    else:jean_faces.add(face)
seams=[edge for edge in bm.edges if any(f in skin_faces for f in edge.link_faces) and any(f in jean_faces for f in edge.link_faces)]
bmesh.ops.split_edges(bm,edges=seams)
hand_group=obj.vertex_groups['RightHand'].index
leg_group=obj.vertex_groups['RightUpLeg'].index
for face in skin_faces:
    for v in face.verts:
        v[deform].clear();v[deform][hand_group]=1
for face in jean_faces:
    for v in face.verts:
        v[deform].clear();v[deform][leg_group]=1
bm.to_mesh(obj.data);bm.free()
print('CONTACT UV SEAMS',len(seams),flush=True)
bpy.ops.object.vertex_group_limit_total(limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
unweighted=sum(1 for v in obj.data.vertices if not v.groups or sum(g.weight for g in v.groups)<.99)
if unweighted:raise RuntimeError(f'Automatic skinning left {unweighted} vertices unweighted')
animations=animate_from_gif(rig)
scene=bpy.context.scene;scene.render.fps=50;scene.frame_set(1)
# A few degenerate triangles remain at the ends of the generated UV weld.
# Remove only contact-region faces that stretch abnormally in the real poses.
contact_faces=set()
for clip in ('Walk','Run','Jump','GIFReference'):
    action=bpy.data.actions[clip];rig.animation_data.action=action
    for frame in range(1,int(action.frame_range[1])+1,7):
        scene.frame_set(frame)
        evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        for face in obj.data.polygons:
            ids=list(face.vertices)
            if not all(.68<obj.data.vertices[i].co.z<.95 and obj.data.vertices[i].co.x<-.13 for i in ids):continue
            for a,b in zip(ids,ids[1:]+ids[:1]):
                rest=(obj.data.vertices[a].co-obj.data.vertices[b].co).length
                posed=(evaluated.vertices[a].co-evaluated.vertices[b].co).length
                if posed>.08 and posed>rest*5:contact_faces.add(face.index)
bm=bmesh.new();bm.from_mesh(obj.data);bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[bm.faces[i] for i in contact_faces],context='FACES')
bm.to_mesh(obj.data);bm.free()
rig.animation_data.action=None
for p in rig.pose.bones:p.rotation_quaternion=(1,0,0,0);p.location=(0,0,0)
scene.frame_set(1)
print('DEGENERATE CONTACT FACES',len(contact_faces),flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(WORK/'morocco_pbr.blend'))
bpy.ops.export_scene.gltf(filepath=str(WORK/'morocco_pbr.glb'),export_format='GLB',
    use_selection=True,export_animations=True,export_animation_mode='ACTIONS',
    export_force_sampling=True,export_frame_range=False,export_anim_slide_to_zero=True,export_skins=True,
    export_morph=False,export_image_format='AUTO',export_yup=True)

scene.render.engine='CYCLES';scene.cycles.samples=24
scene.world.color=(.5,.5,.5);scene.view_settings.view_transform='Standard'
scene.render.resolution_x=700;scene.render.resolution_y=900;scene.render.resolution_percentage=100
target=Vector((0,0,.93))
for location,power,size in [((3,-4,5),330,4),((-3,-1,3),130,3),((0,3,4),250,3)]:
    bpy.ops.object.light_add(type='AREA',location=location)
    light=bpy.context.object;light.data.energy=power;light.data.shape='DISK';light.data.size=size
    light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();camera=bpy.context.object
camera.data.type='ORTHO';camera.data.ortho_scale=2.08;scene.camera=camera
for name,position in [('front',(0,-5,.95)),('three-quarter',(3,-5,1.2)),('back',(0,5,.95))]:
    camera.location=position;camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(WORK/(name+'.png'));bpy.ops.render.render(write_still=True)
camera.location=(3,-5,1.2);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
for name,frame in [('Walk',15),('Run',8),('Jump',15),('GIFReference',71)]:
    rig.animation_data.action=bpy.data.actions[name];scene.frame_set(frame)
    scene.render.filepath=str(WORK/(name.lower()+'.png'));bpy.ops.render.render(write_still=True)
info={'source':str(SOURCE/'base_basic_pbr.glb'),'source_faces':before,
      'vertices':len(obj.data.vertices),'triangles':len(obj.data.polygons),
      'bones':len(rig.data.bones),'unweighted_vertices':unweighted,'textures':images,
      'bytes':(WORK/'morocco_pbr.glb').stat().st_size,'animations':animations,
      'motion_source':'gif-motion.json','separated_contact_edges':len(seams),
      'removed_degenerate_contact_faces':len(contact_faces)}
(WORK/'build-info.json').write_text(json.dumps(info,indent=2)+'\n')
print(json.dumps(info),flush=True)
