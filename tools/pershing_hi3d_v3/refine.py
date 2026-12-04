"""Improve specific Pershing signs and their frames on the V3 Hi3D mesh."""
import json,sys
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'assets/image_models_20261026/pershing_hi3d_v3/pershing_hi3d_v3.glb'
OUT=ROOT/'assets/image_models_20261026/pershing_hi3d_affine';TEX=OUT/'textures'
sys.path.insert(0,str(ROOT/'tools/buildings_image_v3'))
from process_glbs import restore_packed_images,shrink_textures
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(SRC))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box]
lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
# This camera matches avant_refinement.png. Screen points locate the existing
# physical signs; the resulting objects are fixed geometry in the GLB.
camloc=center+Vector((4,-1.8,.55))*span;rot=(center-camloc).to_track_quat('-Z','Y').to_matrix();direction=rot@Vector((0,0,-1));ortho=span*1.2

def on_plane(pixel,normal,offset):
 x,y=pixel;origin=camloc+rot@Vector(((x/1800-.5)*ortho,(.5-y/1200)*ortho*1200/1800,0))
 t=(offset-normal.dot(origin))/normal.dot(direction)
 return origin+direction*t

def material(name,color,rough=.8,image=None):
 m=bpy.data.materials.new(name);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough
 if image:
  im=bpy.data.images.load(str(TEX/(image+'.jpg')),check_existing=True);im.pack();node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=im;m.node_tree.links.new(node.outputs['Color'],bs.inputs['Base Color'])
 return m
metal=material('Contours droits des enseignes',(.025,.028,.03),.6)

def add_strip(label,a,b,r,mat):
 delta=b-a
 bpy.ops.mesh.primitive_cube_add(size=1,location=(a+b)/2);o=bpy.context.object;o.name=label;o.dimensions=(r*2,r*2,delta.length);o.rotation_euler=delta.to_track_quat('Z','Y').to_euler();bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
 mod=o.modifiers.new('Arête nette légèrement adoucie','BEVEL');mod.width=r*.20;mod.segments=2;bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name)

def panel(name,q,normal,offset,frame=True):
 n=normal.normalized();offset=offset/normal.length
 verts=[on_plane(v,n,offset)+n*.05 for v in q]
 mat=material('Photographie '+name,(.8,.8,.8),.7,name)
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],[(0,3,2,1)]);me.update();obj=bpy.data.objects.new('Enseigne nette '+name,me);bpy.context.collection.objects.link(obj);obj.data.materials.append(mat)
 uv=me.uv_layers.new(name='UVMap');mapping=[(0,1),(1,1),(1,0),(0,0)]
 for lp in me.loops:uv.data[lp.index].uv=mapping[lp.vertex_index]
 if frame:
  for i in range(4):add_strip('Cadre '+name,verts[i],verts[(i+1)%4],.025,metal)
# Recreate the clean lettering on top of the original modeled sign panels.
# The large billboard lies in a different plane than the storefront.
panel('billboard',[(345,175),(633,204),(633,447),(345,417)],Vector((.4,-.92,0)),.4*(-6.04)-.92*(-15.54)+.5,True)
panel('pershing',[(714,598),(951,596),(951,640),(714,641)],Vector((1,0,0)),7.72,True)
panel('exchange',[(566,869),(688,864),(688,913),(566,916)],Vector((1,0,0)),7.43,False)
panel('ellys',[(695,862),(834,855),(834,904),(695,912)],Vector((1,0,0)),7.28,False)
panel('oliver',[(842,850),(1046,841),(1046,888),(842,902)],Vector((1,0,0)),7.09,False)
panel('croisette',[(1394,837),(1564,834),(1564,873),(1394,878)],Vector((1,0,0)),6.5,False)
# Free texture space for the six new panels and keep output below 10 MB.
restore_packed_images(OUT);shrink_textures(768)
path=OUT/'pershing_hi3d_affine.glb';bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_apply=True,export_yup=True)
if path.stat().st_size>=10_000_000:
 shrink_textures(512);bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_apply=True,export_yup=True)
if path.stat().st_size>=10_000_000:raise RuntimeError('Fichier supérieur à 10 Mo')
print('AFFINE',path.stat().st_size,flush=True)
