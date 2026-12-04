"""Control renders of actual game assets; no Electron lighting or city-wide streaming/postprocessing."""
import bpy,json,math,sys,os
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/corniche_review_20261109';MODE=os.environ.get('REVIEW_MODE','after');DEST=OUT/MODE;DEST.mkdir(exist_ok=True)
C=Matrix.Rotation(math.pi/2,4,'X');bpy.ops.wm.read_factory_settings(use_empty=True)
def imported(file,matrix=None):
 path=OUT/'before'/file if MODE=='before'and (OUT/'before'/file).exists() else ROOT/file
 previous=set(bpy.context.scene.objects);bpy.ops.import_scene.gltf(filepath=str(path));objects=set(bpy.context.scene.objects)-previous
 if matrix:
  transform=C@Matrix([matrix[i::4]for i in range(4)])@C.inverted()
  for ob in objects:
   if ob.parent not in objects:ob.matrix_world=transform@ob.matrix_world
 return objects
for file in ['assets/corniche_ain_diab.glb','assets/corniche_ain_diab_sud.glb','assets/rond_point_megarama.glb']+[f'assets/corniche_elargie/{kind}_{k}.glb'for kind in ['route','mur']for k in range(4)]:imported(file)
# Real instantiated furniture geometry exported from buildStreetProps, not a replacement model.
bpy.ops.import_scene.gltf(filepath=str(OUT/f'furniture-{MODE}.glb'))
# Recognisable endpoints and Opera with the actual authored placement matrices.
edits=json.loads((ROOT/'assets/godot/edits.json').read_text());moves=json.loads((ROOT/'assets/corniche_elargie/moves.json').read_text())['moves']
for a in edits['added']:
 if not any(key in a['url']for key in ['megarama.glb','hotel_val_anfa_3d_v2.glb','opra_casablanca_v3.glb']):continue
 matrix=list(a['matrix'])
 for move in moves:
  if a['url']==move['url']and math.hypot(move['at'][0]-matrix[12],move['at'][1]-matrix[14])<1:matrix[12]+=move['by'][0];matrix[14]+=move['by'][1]
 imported(a['url'],matrix)
# Final requested vegetation: source PALMLOW3 at the actual authored positions.
if MODE=='after':
 previous=set(bpy.context.scene.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/plants/corniche_pack_tall.glb'));imported_objects=set(bpy.context.scene.objects)-previous
 lod0=bpy.data.objects.get('lod0');parts=[o for o in imported_objects if o.type=='MESH'and o in lod0.children_recursive]
 templates=[(o.data.copy(),o.matrix_world.copy())for o in parts]
 for ob in list(imported_objects):bpy.data.objects.remove(ob,do_unlink=True)
 height=json.loads((OUT/'palm-report.json').read_text())['selected']['height_m']
 for palm in json.loads((OUT/'vegetation.json').read_text())['palms']:
  transform=Matrix.Translation(C@Vector(palm['position']))@Matrix.Rotation(palm['yaw'],4,'Z')@Matrix.Scale(palm['height']/height,4)
  for data,matrix in templates:
   ob=bpy.data.objects.new('Selected_tall_palm',data);bpy.context.collection.objects.link(ob);ob.matrix_world=transform@matrix
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=8;scene.cycles.use_denoising=True;scene.view_settings.view_transform='AgX';scene.world=bpy.data.worlds.new('Review world');scene.world.color=(.55,.55,.55)
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=2;sun.rotation_euler=(.35,-.45,-.2)
bpy.ops.object.camera_add();camera=bpy.context.object;scene.camera=camera;camera.data.clip_end=10000
scene.render.resolution_x=1000;scene.render.resolution_y=700;scene.render.resolution_percentage=100
plan=json.loads((ROOT/'tools/corniche_elargie/route_plan.json').read_text());shots=[]
def capture(name,point,offset,scale=None):
 target=C@Vector(point);camera.location=target+C@Vector(offset);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO'if scale else 'PERSP';camera.data.lens=42
 if scale:camera.data.ortho_scale=scale
 scene.render.filepath=str(DEST/(name+'.png'));bpy.ops.render.render(write_still=True);shots.append({'name':name,'target_game':point,'camera_offset_game':offset,'scope':__doc__})
# Close controls: same cameras and lights for both versions.
from mathutils import Vector
capture('detail_banc_promenade',[-3770.5,.55,859],[3,2,3],5)
# Actual bench bounds determine a guaranteed nearby view, rather than a guessed coordinate.
benches=[o for o in scene.objects if o.type=='MESH'and o.name.startswith('cad_bancs')];bench=benches[0]
verts=[bench.matrix_world@v.co for v in bench.data.vertices];anchor=min(verts,key=lambda v:abs(v.x+3770));point=C.inverted()@anchor;capture('detail_banc',list(point+Vector((0,.35,0))),[2.5,1.8,3],4.8)
# A bin and tall pole from the actual merged mesh; choose a base vertex near the middle.
for key,label,size in [('cad_poubelles','detail_poubelle',2.7),('cad_lampes_poteaux','detail_borne_lumineuse',6)]:
 ob=next(o for o in scene.objects if o.type=='MESH'and o.name.startswith(key));points=[C.inverted()@(ob.matrix_world@v.co)for v in ob.data.vertices];base=min(v.y for v in points);p=min((v for v in points if v.y<base+.01),key=lambda v:abs(v.x+3770));p.y+=.5 if key=='cad_poubelles'else 1.9;capture(label,list(p),[2.5,1.5,3],size)
capture('detail_banc_deplace',[-4228.21,.55,1218.38],[3,3,3],7)
if MODE=='after':
 for number,station in enumerate([2,120,240,360,480,600,720,840,960,1080,1200,1320,1408]):
  x,z=plan['p'][station];nx,nz=plan['n'][station];capture(f'parcours_{number:02d}_{station:04d}m',[x,.1,z],[nx*40,55,nz*40],125)
(DEST/'scope.json').write_text(json.dumps(shots,indent=2)+'\n')
