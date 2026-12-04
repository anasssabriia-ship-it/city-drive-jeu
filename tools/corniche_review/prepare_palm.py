"""Select the tallest of the user's three palms, bake its foot, and make shared texture LODs."""
import bpy,json,math,struct,io,copy
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/corniche_review_20261109';SOURCE=Path('/home/videtics/Téléchargements/palm_tree_pack_lowpoly.glb');DEST=ROOT/'assets/plants/corniche_pack_tall.glb'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(SOURCE))
measurements=[]
for name in ['PALMLOW','PALMLOW2','PALMLOW3']:
 parent=bpy.data.objects.get(name);parts=[o for o in bpy.context.scene.objects if o.type=='MESH'and o in parent.children_recursive];points=[o.matrix_world@v.co for o in parts for v in o.data.vertices];measurements.append({'name':name,'height_m':max(p.z for p in points)-min(p.z for p in points)})
selected=max(measurements,key=lambda row:row['height_m']);parent=bpy.data.objects[selected['name']];parts=[o for o in bpy.context.scene.objects if o.type=='MESH'and o in parent.children_recursive]
trunk=next(o for o in parts if 'trunk'in o.name.lower());points=[trunk.matrix_world@v.co for v in trunk.data.vertices];zmin=min(p.z for p in points);bottom=[p for p in points if p.z<zmin+.025];foot=sum(bottom,Vector())/len(bottom);foot.z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices);transform=Matrix.Translation(-foot)
for o in parts:o.data=o.data.copy();o.data.transform(transform@o.matrix_world)
for o in parts:o.parent=None;o.matrix_world.identity()
for o in list(bpy.context.scene.objects):
 if o not in parts:bpy.data.objects.remove(o,do_unlink=True)
# Resize data maps to 512, keep the frond alpha silhouette at 1024.
for image in bpy.data.images:
 if image.type!='IMAGE':continue
 limit=1024 if tuple(image.size)==(1024,1024)else 512
 w,h=image.size
 if max(w,h)>limit:image.scale(round(w*limit/max(w,h)),round(h*limit/max(w,h)))
for m in bpy.data.materials:
 if 'Frond'in m.name:
  m.name='corniche_palm_leaves';m.surface_render_method='DITHERED'
# Use the original source silhouette close up; reduce solid trunk/crown farther
# away while retaining complete foliage cards at all three levels.
levels=[]
for level,ratio in enumerate([1,.5,.22]):
 root=bpy.data.objects.new(f'lod{level}',None);bpy.context.collection.objects.link(root);triangles=0
 for source in parts:
  obj=source if level==0 else source.copy()
  if level:obj.data=source.data.copy();bpy.context.collection.objects.link(obj)
  obj.parent=root
  if level and 'Frond'not in obj.name:
   bpy.context.view_layer.objects.active=obj;modifier=obj.modifiers.new('Distant solid geometry','DECIMATE');modifier.ratio=ratio;modifier.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier=modifier.name)
  triangles+=sum(len(p.vertices)-2 for p in obj.data.polygons)
 levels.append({'level':level,'triangles':triangles})
marker=bpy.data.objects.new('foot',None);bpy.context.collection.objects.link(marker)
bpy.ops.export_scene.gltf(filepath=str(DEST),export_format='GLB',export_image_format='AUTO',export_animations=False)
report={'source':str(SOURCE),'source_bytes':SOURCE.stat().st_size,'measurements':measurements,'selected':selected,'output':str(DEST.relative_to(ROOT)),'output_bytes':DEST.stat().st_size,'levels':levels,'height_policy':'19 m normally; 25 m for existing tall palms, preserving placements; one selected source model'}
(OUT/'palm-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
