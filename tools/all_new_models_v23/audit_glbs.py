"""Read-only geometry audit. Does NOT mark a model revised or export copies."""
from pathlib import Path
import sys,json
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/all_new_models_v23';manifest=json.loads((OUT/'inventaire.json').read_text());report=[]
for item in manifest['items']:
 try:
  bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(ROOT/item['primary']));bpy.context.view_layer.update()
  meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];points=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box]
  entry=dict(key=item['key'],geometry_groups=[o.name for o in meshes],triangles=sum(len(f.vertices)-2 for o in meshes for f in o.data.polygons),dimensions=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)],materials=len(bpy.data.materials),images=len(bpy.data.images),status='audite_pas_encore_reconstruit')
 except Exception as e:entry=dict(key=item['key'],status='audit_echec',error=str(e))
 report.append(entry);(OUT/'audit_geometrie.json').write_text(json.dumps(report,indent=2)+'\n');print('AUDITED',item['key'],flush=True)
