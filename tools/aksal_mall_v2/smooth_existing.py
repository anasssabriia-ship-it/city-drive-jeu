"""Apply the analytic panel normals to an already built V2 blend."""
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/aksal_mall'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'aksal_mall_3d_v2.blend'))
o=bpy.data.objects['Panneaux_sphere'];normals=[]
for v in o.data.vertices:
 co=o.matrix_world@v.co;n=Vector(((co.x-136)/900,(co.y-4)/576,(co.z-18.6)/(19.2**2))).normalized();normals.append(tuple(o.matrix_world.to_3x3().transposed()@n))
for f in o.data.polygons:f.use_smooth=True
o.data.normals_split_custom_set_from_vertices(normals)
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
for i,rgb in enumerate([(190,184,167),(189,183,166),(193,187,170),(188,182,165),(191,185,168)]):
 m=bpy.data.materials.get('Panneau sphere '+str(i));col=(*lin(rgb),1);m.diffuse_color=col;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=col
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(OUT/'aksal_mall_3d_v2.glb'),export_format='GLB',use_selection=True,export_apply=True,export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'aksal_mall_3d_v2.blend'))
