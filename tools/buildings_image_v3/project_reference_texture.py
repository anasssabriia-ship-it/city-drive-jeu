"""Camera-project source photographs onto the visible mesh surfaces of V3 GLBs."""
import argparse
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2]
PRESETS={
 'opra': dict(direction=(.87,-.44,.22), box=(.008,.99,.06,.92), skip=[]),
 'bab_atlas': dict(direction=(.90,-.38,.23), box=(.07,.95,.02,.99), skip=[]),
 'eurolux': dict(direction=(.72,-.60,.35), box=(.05,.96,.06,.88), skip=[(.0,.27,.0,.99),(.36,.56,.18,.89)]),
}
def run(key,source_glb,reference,out_glb):
 preset=PRESETS[key]
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(source_glb))
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
 world_verts=[];world_faces=[];offsets={};face_offsets={}
 for ob in meshes:
  start=len(world_verts);offsets[ob.name]=start
  world_verts.extend(ob.matrix_world@v.co for v in ob.data.vertices)
  face_offsets[ob.name]=len(world_faces)
  world_faces.extend([tuple(start+i for i in p.vertices) for p in ob.data.polygons])
 tree=BVHTree.FromPolygons(world_verts,world_faces,all_triangles=False)
 center=sum(world_verts,Vector())/len(world_verts);camera_to=Vector(preset['direction']).normalized()
 camera_loc=center+camera_to*max(max(v[i] for v in world_verts)-min(v[i] for v in world_verts) for i in range(3))*3
 quat=(-camera_to).to_track_quat('-Z','Y');right=quat@Vector((1,0,0));up=quat@Vector((0,1,0))
 tolerance=max(1e-4,max(max(v[i] for v in world_verts)-min(v[i] for v in world_verts) for i in range(3))*1e-5)
 model_span=max(max(v[i] for v in world_verts)-min(v[i] for v in world_verts) for i in range(3))
 min_face_area=model_span*model_span*1e-8
 visible=[]
 for ob in meshes:
  start=offsets[ob.name]
  normal_matrix=ob.matrix_world.to_3x3().inverted().transposed()
  for poly in ob.data.polygons:
   world_normal=(normal_matrix@poly.normal).normalized()
   # Only outward-facing surfaces can receive the photograph. Using abs() here
   # also painted the backs of thin walls, railings and roof shells.
   if world_normal.dot(camera_to)<.88:continue
   # Avoid projecting onto narrow parts (billboard trusses, railings, fins).
   # Those parts keep the source GLB material and the large façade panels get
   # the photo texture.
   if poly.area*max(ob.matrix_world.to_scale())**2<min_face_area:continue
   coords=[world_verts[start+i] for i in poly.vertices]
   face_center=sum(coords,Vector())/len(coords);ray=face_center-camera_loc;dist=ray.length
   hit=tree.ray_cast(camera_loc,ray/dist,dist+tolerance)
   global_face=face_offsets[ob.name]+poly.index
   if hit[0] is None or hit[3] < dist-tolerance or hit[2] != global_face:continue
   visible.append((ob,poly,coords))
 projected=[((p-center).dot(right),(p-center).dot(up)) for _,_,coords in visible for p in coords]
 sx0=min(x for x,y in projected);sx1=max(x for x,y in projected);sy0=min(y for x,y in projected);sy1=max(y for x,y in projected)
 img=bpy.data.images.load(str(reference),check_existing=False)
 img.scale(1024,max(1,round(1024*img.size[1]/img.size[0])))
 mat=bpy.data.materials.new('V3 photo projection | '+key);mat.use_nodes=True
 nodes=mat.node_tree.nodes;bsdf=nodes.get('Principled BSDF');bsdf.inputs['Roughness'].default_value=.82;bsdf.inputs['Metallic'].default_value=0
 tex=nodes.new('ShaderNodeTexImage');tex.image=img;tex.label='Reference photo projected onto visible surfaces'
 mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color']);img.pack()
 assigned=0;skipped=0
 for ob,poly,coords in visible:
  uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name='UVMap')
  ucenter=((sum((p-center).dot(right) for p in coords)/len(coords)-sx0)/(sx1-sx0))
  vcenter=((sum((p-center).dot(up) for p in coords)/len(coords)-sy0)/(sy1-sy0))
  x0,x1,y0,y1=preset['box'];u=x0+ucenter*(x1-x0);v=y0+vcenter*(y1-y0)
  if any(a<=u<=b and c<=v<=d for a,b,c,d in preset['skip']):skipped+=1;continue
  for loop,world in zip(poly.loop_indices,coords):
   U=x0+(((world-center).dot(right)-sx0)/(sx1-sx0))*(x1-x0)
   V=y0+(((world-center).dot(up)-sy0)/(sy1-sy0))*(y1-y0)
   uv.data[loop].uv=(U,V)
  if mat.name not in [m.name for m in ob.data.materials]:ob.data.materials.append(mat)
  poly.material_index=len(ob.data.materials)-1;assigned+=1
 bpy.ops.object.select_all(action='SELECT')
 bpy.ops.export_scene.gltf(filepath=str(out_glb),export_format='GLB',use_selection=True,export_apply=True,export_yup=True)
 print('PHOTO_UV',key,'visible_faces',len(visible),'textured_faces',assigned,'kept_original',skipped,'output',out_glb,flush=True)
if __name__=='__main__':
 argv=__import__('sys').argv;argv=argv[argv.index('--')+1:] if '--' in argv else []
 p=argparse.ArgumentParser();p.add_argument('--key',choices=PRESETS,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args(argv)
 run(a.key,a.source.resolve(),a.reference.resolve(),a.output.resolve())
