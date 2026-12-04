"""Improve visible signs and window frames on the optimized Hi3D building."""
from pathlib import Path
import sys,bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261026/azur_hotel_v3';TEX=OUT/'refined_textures'
sys.path.insert(0,str(ROOT/'tools/buildings_image_v3'))
from process_glbs import restore_packed_images,shrink_textures
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(OUT/'azur_hotel_hi3d_v3.glb'))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box]
lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
camloc=center+Vector((4,-1.8,.55))*span;rot=(center-camloc).to_track_quat('-Z','Y').to_matrix();direction=rot@Vector((0,0,-1));ortho=span*1.2

def point(pixel,x):
 px,py=pixel;origin=camloc+rot@Vector(((px/1800-.5)*ortho,(.5-py/1200)*ortho*1200/1800,0));return origin+direction*((x-origin.x)/direction.x)

def mat(name):
 m=bpy.data.materials.new(name);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.5
 node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(TEX/(name+'.jpg')),check_existing=True);node.image.pack();m.node_tree.links.new(node.outputs['Color'],bs.inputs['Base Color']);return m

def panel(name,q,x):
 verts=[point(v,x) for v in q];me=bpy.data.meshes.new(name);me.from_pydata(verts,[],[(0,3,2,1)]);me.update();o=bpy.data.objects.new('Panneau '+name,me);bpy.context.collection.objects.link(o);me.materials.append(mat(name));uv=me.uv_layers.new(name='UVMap');mapping=[(0,1),(1,1),(1,0),(0,0)]
 for lp in me.loops:uv.data[lp.index].uv=mapping[lp.vertex_index]
 return verts
panel('hotel',[(451,539),(1310,500),(1310,551),(451,590)],3.96)
panel('smoke',[(412,684),(691,673),(691,751),(412,764)],3.25)
panel('exchange',[(975,690),(1191,679),(1191,733),(975,745)],4.38)
panel('mobile',[(1200,681),(1434,672),(1434,719),(1200,731)],4.16)
# A clean glazed strip is placed on the real 3D facade. The dark grid is added
# as actual geometry, allowing the frames to remain visible from an angle.
q=[(354,391),(1478,336),(1478,471),(354,532)]
panel('upper_glass',q,3.23)
black=bpy.data.materials.new('Cadres aluminium');black.diffuse_color=(.035,.045,.055,1);black.use_nodes=True;black.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.035,.045,.055,1)
def lerp(a,b,t):return (a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t)
def bar(a,b,width):
 a,b=point(a,3.30),point(b,3.30);delta=b-a
 bpy.ops.mesh.primitive_cube_add(size=1,location=(a+b)/2);o=bpy.context.object;o.name='Cadre de vitrage en relief';o.dimensions=(width,width,delta.length);o.rotation_euler=delta.to_track_quat('Z','Y').to_euler();bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(black)
for u in (0,.16,.215,.43,.65,.79,.85,1):bar(lerp(q[0],q[1],u),lerp(q[3],q[2],u),.08 if u in (0,1,.215,.43,.65,.85) else .04)
for v in (0,.36,.7,1):bar(lerp(q[0],q[3],v),lerp(q[1],q[2],v),.045)
restore_packed_images(OUT);shrink_textures(768)
path=OUT/'azur_hotel_affine_v3.glb';bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_apply=True,export_yup=True)
if path.stat().st_size>=10_000_000:
 shrink_textures(512);bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_apply=True,export_yup=True)
if path.stat().st_size>=10_000_000:raise RuntimeError('Fichier supérieur à 10 Mo')
print('AZUR_AFFINE',path.stat().st_size,flush=True)
