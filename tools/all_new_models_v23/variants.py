"""Derive variants from the revised primary GLBs, never from stale originals.

All variants are standard embedded GLB. Draco is not required by these files.
Only the dense Hi3D body is decimated; measured panels and frames are preserved.
"""
from pathlib import Path
import json,sys,struct,hashlib,shutil
import bpy
from mathutils import Vector
R=Path(__file__).resolve().parents[2];O=R/'assets/all_new_models_v23';M=json.load(open(O/'inventaire.json'));jobs=json.load(open(Path(__file__).parent/'jobs.json'));report=[]
for it in M['items']:
 if not it['variants']:continue
 j=next(x for x in jobs if x['key']==it['key']);d=O/it['key'];primary=d/j['glb'];vp=d/'validation.json'
 if (d/'_IN_PROGRESS').exists() or not vp.exists():raise RuntimeError('Primary not ready: '+it['key'])
 pv=json.load(open(vp));assert hashlib.sha256(primary.read_bytes()).hexdigest()==pv['sha256'] and all(pv['checks'].values())
 j['variant_outputs']=[]
 for src in it['variants']:
  old=Path(src);prefix='R_' if old.stem=='west_la_restaurant_v2' else ('S_' if old.stem=='auto_nejma_showroom_v2' else None)
  if '/godot_test/' in src:
   p=d/'godot_test'/old.name;p.parent.mkdir(exist_ok=True);shutil.copy2(primary,p);method='copie_identique_du_principal_revise'
  else:
   bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(primary));bpy.context.view_layer.update();mesh=[o for o in bpy.context.scene.objects if o.type=='MESH']
   if prefix:
    keep=[ob for ob in mesh if ob.name.startswith(prefix)];assert keep
    pts=[ob.matrix_world@Vector(p) for ob in keep for p in ob.bound_box];lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);offset=Vector((-(lo.x+hi.x)/2,-(lo.y+hi.y)/2,-lo.z))
    for ob in keep:ob.location+=offset
    p=d/old.name;method='batiment_separe_revise_centre'
   else:
    keep=mesh;p=d/(old.stem.replace('_high_draco','_leger_v23')+'.glb');method='textures_768_corps_hi3d_65pct_details_conserves'
    for im in bpy.data.images:
     if max(im.size)>768:
      ratio=768/max(im.size);im.scale(max(1,round(im.size[0]*ratio)),max(1,round(im.size[1]*ratio)));im.pack()
    for ob in mesh:
     if ob.name.startswith('3DGenerator') and len(ob.data.polygons)>60000:
      bpy.context.view_layer.objects.active=ob;dec=ob.modifiers.new('Corps Hi3D allege','DECIMATE');dec.ratio=.65;bpy.ops.object.modifier_apply(modifier=dec.name)
   bpy.ops.object.select_all(action='DESELECT')
   for ob in keep:ob.select_set(True)
   bpy.context.view_layer.objects.active=keep[0];bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',use_selection=True,export_apply=True,export_yup=True)
  raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);assert not g.get('extensionsRequired');assert all('bufferView' in im for im in g.get('images',[]))
  bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));meshes=[ob for ob in bpy.context.scene.objects if ob.type=='MESH'];assert meshes
  if prefix:assert all(ob.name.startswith(prefix) for ob in meshes)
  rel=str(p.relative_to(R));j['variant_outputs'].append(rel);report.append(dict(key=it['key'],previous=src,output=rel,method=method,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),primary_sha256=pv['sha256'],images=len(g.get('images',[])),reimport_valid=True));print('VARIANT',rel,len(raw),flush=True)
 (O/'variants_validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');(Path(__file__).parent/'jobs.json').write_text(json.dumps(jobs,indent=2,ensure_ascii=False)+'\n')
print('VARIANTS_COMPLETED',len(report),flush=True)
