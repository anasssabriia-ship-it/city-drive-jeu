"""Prepare the supplied Pershing Hi3D model for Godot with the V3 budget.
Keeps the source mesh and UV/material maps; source geometry is not rebuilt.
"""
import json,sys
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[2]
SOURCE=Path('/home/videtics/Images/3DGenerator-complexe-commercial-moderne-isol-png.glb')
OUT=ROOT/'assets/image_models_20261026/pershing_hi3d_v3'
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'tools/buildings_image_v3'))
from process_glbs import restore_packed_images,shrink_textures,reduce_meshes
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not meshes: raise RuntimeError('GLB source vide')
for o in meshes:
 if o.name=='Cube' and len(o.data.polygons)==6 and all(abs(float(x)-2)<1e-4 for x in o.dimensions):bpy.data.objects.remove(o,do_unlink=True)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
source_tri=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshes)
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)])
scale=45.0/max(hi.x-lo.x,hi.y-lo.y);center=(lo+hi)/2
for ob in meshes:
 world=ob.matrix_world.copy();ob.parent=None;ob.matrix_world=Matrix.Translation(Vector((-center.x*scale,-center.y*scale,-lo.z*scale))) @ Matrix.Scale(scale,4) @ world
bpy.context.view_layer.update()
restore_packed_images(OUT)
textures=shrink_textures(1024)
meshes,_=reduce_meshes(240000)
path=OUT/'pershing_hi3d_v3.glb'
def export():
 bpy.ops.object.select_all(action='DESELECT')
 for ob in meshes:ob.select_set(True)
 bpy.context.view_layer.objects.active=meshes[0]
 bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_apply=True,export_yup=True)
export()
for limit in (768,512):
 if path.stat().st_size<10_000_000: break
 shrink_textures(limit);export()
for i in range(3):
 if path.stat().st_size<10_000_000: break
 for ob in meshes:
  mod=ob.modifiers.new('V3 limite de taille','DECIMATE');mod.ratio=.8;mod.use_collapse_triangulate=True
  bpy.context.view_layer.objects.active=ob;bpy.ops.object.modifier_apply(modifier=mod.name)
 export()
if path.stat().st_size>=10_000_000:raise RuntimeError('Export supérieur à 10 Mo')
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box];dims=[max(v[i] for v in pts)-min(v[i] for v in pts) for i in range(3)]
info={'source':str(SOURCE),'reference':'../pershing_v3/reference/pershing.png','bytes':path.stat().st_size,'source_triangles':source_tri,'triangles':sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshes),'estimated_dimensions_metres':dims,'estimated_length_metres':45.0,'source_textures_first_resize':textures,'final_textures':[{'name':i.name,'dimensions':list(i.size)} for i in bpy.data.images if i.size[0] and i.size[1]],'notes':'Mesh and textures from supplied Hi3D; simplified for Godot. Absolute size estimated; not reconstructed from reference.'}
(OUT/'model_info.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
print('RESULT',json.dumps(info,ensure_ascii=False),flush=True)
