"""Extension locale du Val d'Anfa suivant le tracé vert du 31 octobre, caméra parcours #07.
Blender -b -t 4 --python build.py. Ne modifie pas les placements.
"""
import sys,math,json
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
from mathutils.geometry import tessellate_polygon
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tools'))
import os
os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/models_touche_claude')
from building_3d_common import Building
OUT=ROOT/'assets/models_touche_claude/val_anfa_emprise_verte';OUT.mkdir(exist_ok=True,parents=True)
b=Building('val_anfa_emprise_verte')
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/models_touche_claude/hotel_val_anfa/hotel_val_anfa_claude.glb'))
original=list(bpy.context.scene.objects)
def material(prefix):return next(m for m in bpy.data.materials if m.name.startswith(prefix))
stone=material('Pierre ivoire hotel');deck=material('Toit gravillonne');grey=material('Bandeaux gris');frame=material('Aluminium bronze');glass=material('Verre fenetre en arc');groundglass=material('Vitrage derriere claustra')
# Réutilisation des détails du GLB source: géométrie, matériaux et UV, sans les redessiner.
bpy.context.view_layer.update()
source_by_name={o.name:o for o in original if o.type=='MESH'}
def template(names,lo,hi):
 parts=[]
 for name in names:
  ob=source_by_name[name];me=ob.data;coords=[ob.matrix_world@v.co for v in me.vertices];uv=me.uv_layers.active;selected={}
  for face in me.polygons:
   if not all(all(lo[j]-1e-4<=coords[i][j]<=hi[j]+1e-4 for j in range(3)) for i in face.vertices):continue
   mat=me.materials[face.material_index];part=selected.setdefault(mat.name,{'material':mat,'vertices':[],'faces':[],'uv':[]});ids=[]
   for li in face.loop_indices:
    ids.append(len(part['vertices']));part['vertices'].append(tuple(coords[me.loops[li].vertex_index]));part['uv'].append(tuple(uv.data[li].uv) if uv else (0.,0.))
   part['faces'].append(tuple(ids))
  parts.extend(selected.values())
 assert parts,(names,lo,hi)
 return parts
module_meshes={}
def place_template(parts,name,convert):
 # Maillage partagé: mêmes UV et matériaux sur toutes les copies, sans multiplier le fichier GLB.
 origin=Vector(convert((0,0,0)));ex=Vector(convert((1,0,0)))-origin;ey=Vector(convert((0,1,0)))-origin;ez=Vector(convert((0,0,1)))-origin
 T=Matrix(((ex.x,ey.x,ez.x,origin.x),(ex.y,ey.y,ez.y,origin.y),(ex.z,ey.z,ez.z,origin.z),(0,0,0,1)))
 for i,part in enumerate(parts):
  key=(id(parts),i)
  if key not in module_meshes:
   ob=b.mesh(name,part['vertices'],part['faces'],part['material'],'Extension_details_source',uv=part['uv']);module_meshes[key]=ob.data
  else:
   ob=bpy.data.objects.new(name,module_meshes[key]);bpy.context.collection.objects.link(ob)
  ob['source_module_instance']=True;ob.matrix_world=T
ground_module=template(['Claustras_3D','Cadres_claustras'],(.7,-.9,.55),(4.3,-.65,2.95))
vertical_module=template(['Claustras_3D','Fonds_claustras','Pilastres'],(12.6,-.7,3.2),(14.3,.1,18.1))
ac_module=template(['Equipements_toiture'],(1.5,5.8,17.3),(4.5,8.2,19.2))
roof_room_module=template(['Locaux_toiture'],(12.9,17.9,17.3),(19.1,22.1,19.6))
source_modules_stats={}
for key,parts in [('claustra_rdc',ground_module),('pilastre_claustra',vertical_module),('climatisation',ac_module),('local_technique',roof_room_module)]:source_modules_stats[key]=sum(len(p['faces']) for p in parts)
# Sens horaire: façade d'origine inchangée entre x=0 et x=40, y=0.
points=[(0.0, 0.0), [-13.593470095237535, 14.318360870551714], [-52.47455737957716, 92.05621903162546], [-39.605778421351715, 96.21905020965096], [33.993275059526695, 41.988989961411335], [43.41151860597574, 50.62501309112167], [57.66418652117136, 30.29847864898693], [41.778670014817635, 3.4296004438738237], (40.0, 0.0)]
# Retrait de 1,25 m pour garder corniches et socles à l'intérieur des bordures.
traced_points=list(points);inset=1.25
edges=[Vector((c[0]-a[0],c[1]-a[1])) for a,c in zip(points,points[1:]+points[:1])]
normals=[Vector((e.y,-e.x)).normalized() for e in edges]
points=[]
for i,p in enumerate(traced_points):
 a,c=normals[i-1],normals[i];det=a.x*c.y-a.y*c.x
 points.append((p[0]+inset*(c.y-a.y)/det,p[1]+inset*(a.x-c.x)/det))
# Extension: vraies ouvertures en arc, même rythme et mêmes matériaux que les côtés existants.
def arch(a,c,z0):
 r=(c-a)/2;cx=(a+c)/2;spring=z0+1.6;top=spring+r*1.25
 pts=[(a,z0),(c,z0),(c,spring)]+[(cx+r*math.cos(math.pi*i/24),spring+r*1.25*math.sin(math.pi*i/24)) for i in range(1,25)]
 b.mesh('Extension verre arc',[(s,-.22,z) for s,z in pts],[tuple(range(len(pts)))],glass,'Extension_vitrages',.025,[( (s-a)/(c-a),(z-z0)/(top-z0)) for s,z in pts])
 for s in (a,c):bar('Extension dormant arc',(s,-.17,z0),(s,-.17,spring),.04,frame,'Extension_menuiseries',6)
 bar('Extension traverse arc',(a,-.17,z0),(c,-.17,z0),.04,frame,'Extension_menuiseries',6)
 verts=[];faces=[]
 for i in range(24):
  t=math.pi*i/24;u=math.pi*(i+1)/24;s1=cx+r*math.cos(t);s2=cx+r*math.cos(u);h1=spring+r*1.25*math.sin(t);h2=spring+r*1.25*math.sin(u);k=len(verts)
  verts.extend([(s1,.01,h1),(s2,.01,h2),(s2,.01,top+.015),(s1,.01,top+.015)]);faces.append((k,k+1,k+2,k+3));bar('Extension archivolte',(s1,-.17,h1),(s2,-.17,h2),.045,frame,'Extension_menuiseries',6)
 b.mesh('Extension ecoincon',verts,faces,stone,'Extension_murs',.38)
 b.box('Extension appui arc',(cx,.09,z0-.09),(c-a+.28,.42,.18),grey,'Extension_appuis')
 return top
def wall_holes(L,holes):
 xs=sorted(set([0,L]+[v for h in holes for v in h[:2] if 0<v<L]));zs=sorted(set([.15,17.4]+[v for h in holes for v in h[2:] if .15<v<17.4]));verts=[];faces=[]
 for a,c in zip(xs,xs[1:]):
  for low,high in zip(zs,zs[1:]):
   if any(h[0]<(a+c)/2<h[1] and h[2]<(low+high)/2<h[3] for h in holes):continue
   k=len(verts);verts.extend([(x,y,z) for z in (low,high) for y in (-.4,0.) for x in (a,c)])
   faces.extend(tuple(k+i for i in f) for f in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)])
 b.mesh('Extension mur perce',verts,faces,stone,'Extension_murs',uv=[(x/3,z/3) for x,y,z in verts])
frameverts=[];framefaces=[]
def bar(name,a,c,r,mat,group,sides=6):
 # Profil bronze de section carrée, réuni par façade.
 a,c=Vector(a),Vector(c);d=(c-a).normalized();side=d.cross(Vector((0,1,0))).normalized()*r;depth=Vector((0,r,0));k=len(frameverts)
 frameverts.extend(tuple(v) for end in (a,c) for v in (end-side-depth,end+side-depth,end+side+depth,end-side+depth))
 framefaces.extend(tuple(k+i for i in f) for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
window_count=0
for index,(A,B) in enumerate(zip(points,points[1:])):
 frameverts=[];framefaces=[];before=set(bpy.context.scene.objects);dx,dy=B[0]-A[0],B[1]-A[1];L=math.hypot(dx,dy);holes=[]
 count=max(1,int((L-1.6)/4.7));spacing=(L-1.6)/count
 for k in range(count):
  center=.8+(k+.5)*spacing;a,c=center-.775,center+.775
  if a<.5 or c>L-.5:continue
  for z in (4.,8.,12.):holes.append((a,c,z,arch(a,c,z)));window_count+=1
  # Baies basses cadrées dans la pierre, avec vitrage en retrait.
  a,c=max(.4,center-1.45),min(L-.4,center+1.45);holes.append((a,c,.65,2.95));b.window('Extension baie RDC','X',0,a,c,.65,2.95,frame,groundglass,1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,.65,2.95)
 # Grilles ajourées copiées du rez-de-chaussée existant, avec leurs cadres et leurs UV.
  place_template(ground_module,'Extension claustra source',lambda v,a=a,c=c: (a+(v[0]-.8)*(c-a)/3.4,-v[1]-.6,v[2]))
 wall_holes(L,holes)
 # Bandes verticales et pilastres provenant du modèle source, entre les travées.
 bands=[1.1,L-1.1] if L>8 else []
 bands += [.8+(j+1)*spacing for j in range(2,count-1,3)]
 for center in bands:place_template(vertical_module,'Extension pilastre source',lambda v,center=center:(center+v[0]-13.45,-v[1],v[2]))
 # Joints du parement au pas de la façade latérale source; arrêtés aux ouvertures.
 jointverts=[];jointfaces=[]
 def joint_box(a,c,low,high):
  k=len(jointverts);jointverts.extend([(x,y,z) for z in (low,high) for y in (.01,.022) for x in (a,c)]);jointfaces.extend(tuple(k+i for i in f) for f in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)])
 for j in range(1,int(L/1.35)):
  x=j*1.35;zs=sorted(set([3.35,17.35]+[z for a,c,low,high in holes if a-.02<x<c+.02 for z in (low,high)]))
  for low,high in zip(zs,zs[1:]):
   if not any(a-.02<x<c+.02 and lo<(low+high)/2<hi for a,c,lo,hi in holes):joint_box(x-.006,x+.006,low,high)
 for z in (3.3,6.7,10.7,14.7):
  xs=sorted(set([.2,L-.2]+[v for a,c,low,high in holes if low<z<high for v in (max(.2,a),min(L-.2,c))]))
  for a,c in zip(xs,xs[1:]):
   if not any(lo<z<hi and start<(a+c)/2<end for start,end,lo,hi in holes):joint_box(a,c,z-.0075,z+.0075)
 b.mesh('Extension joints parement',jointverts,jointfaces,material('Joints pierre'),'Extension_joints')
 b.box('Extension corniche rez',(L/2,0,3.2),(L,.5,.25),stone,'Extension_bandeaux')
 b.mesh('Extension profils bronze',frameverts,framefaces,frame,'Extension_menuiseries')
 for label,dep,z,h,mat in [('Plinthe',.07,.3,.5,grey),('Corniche',.12,17.1,.3,stone),('Acrotere',-.16,17.55,.65,stone),('Couvertine',-.1,17.91,.08,stone)]:b.box('Extension '+label,(L/2,dep,z),(L,.4,h),mat,'Extension_bandeaux')
 T=Matrix.Translation(Vector((A[0],A[1],0)))@Matrix.Rotation(math.atan2(dy,dx),4,'Z')
 bpy.context.view_layer.update()
 for ob in set(bpy.context.scene.objects)-before:ob.matrix_world=T@ob.matrix_world
# Dalle concave: la partie d'origine reste légèrement au-dessus, sans faces coplanaires.
def prism(name,xy,low,high,mat,group):
 n=len(xy);vs=[(x,y,z) for z in (low,high) for x,y in xy];poly=[Vector((x,y,0)) for x,y in xy];tris=tessellate_polygon([poly]);lookup={tuple(v):i for i,v in enumerate(poly)};fs=[]
 for tri in tris:
  ids=[v if isinstance(v,int) else lookup[tuple(v)] for v in tri]
  if (poly[ids[1]]-poly[ids[0]]).cross(poly[ids[2]]-poly[ids[0]]).z<0:ids.reverse()
  fs.extend([tuple(reversed(ids)),tuple(i+n for i in ids)])
 fs.extend((i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n));ob=b.mesh(name,vs,fs,mat,group)
 uv=ob.data.uv_layers.new(name='UVMap')
 for p in ob.data.polygons:
  for li in p.loop_indices:
   co=ob.data.vertices[ob.data.loops[li].vertex_index].co;uv.data[li].uv=(co.x/3,co.y/3)
 return ob
roof=prism('Dalle des nouvelles ailes',points,16.98,17.25,deck,'Extension_toiture')
# Toiture: même densité et mêmes modules techniques que sur le bâtiment source.
def inside(x,y):
 hit=False
 for A,B in zip(points,points[1:]+points[:1]):
  if (A[1]>y)!=(B[1]>y) and x<(B[0]-A[0])*(y-A[1])/(B[1]-A[1])+A[0]:hit=not hit
 return hit
rooftop_units=0
for row in range(12):
 y=6+row*8.
 for col in range(15):
  x=-50+col*7.5+(3.75 if row%2 else 0.)
  if -2<x<42 and -2<y<29:continue
  if not all(inside(x+dx,y+dy) for dx,dy in [(-2,-2),(2,-2),(2,2),(-2,2)]):continue
  if any(abs(x-a)<5 and abs(y-c)<4 for a,c in [(-28,65),(-10,48),(45,27)]):continue
  place_template(ac_module,'Extension climatisation source',lambda v,x=x,y=y:(x+v[0]-3,y+v[1]-7,v[2]-.05));rooftop_units+=1
for x,y in [(-28,65),(-10,48),(45,27)]:place_template(roof_room_module,'Extension edicule source',lambda v,x=x,y=y:(x+v[0]-16,y+v[1]-20,v[2]-.05))
# Regroupement par matériau uniquement pour les ajouts: le modèle d'origine reste intact.
extra=[o for o in bpy.context.scene.objects if o not in original and o.type=='MESH']
for ob in extra:
 bpy.context.view_layer.objects.active=ob
 for mod in list(ob.modifiers):bpy.ops.object.modifier_apply(modifier=mod.name)
# Dépliage des parties minérales nouvelles: UV distinctes pour parements, tableaux et dessus.
# Les modules source et les vitrages conservent strictement leurs UV originales.
for ob in bpy.context.scene.objects:
 if ob in original or ob.type!='MESH' or ob.name.startswith(('Extension claustra source','Extension pilastre source','Extension climatisation source','Extension edicule source','Extension verre arc','Extension baie RDC vitrage')):continue
 if not ob.data.materials or ob.data.materials[0] not in (stone,deck,grey):continue
 uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name='UVMap')
 for face in ob.data.polygons:
  axis=max(range(3),key=lambda j:abs(face.normal[j]))
  for li in face.loop_indices:
   co=ob.data.vertices[ob.data.loops[li].vertex_index].co
   xy=(co.x,co.y) if axis==2 else ((co.x,co.z) if axis==1 else (co.y,co.z))
   uv.data[li].uv=(xy[0]/3.,xy[1]/3.)
by_material={}
for ob in extra:
 if ob.get('source_module_instance'):continue
 by_material.setdefault(ob.data.materials[0].name,[]).append(ob)
for name,obs in by_material.items():
 bpy.ops.object.select_all(action='DESELECT')
 for ob in obs:ob.select_set(True)
 bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();obs[0].name='ValAnfa_extension_'+name
bpy.ops.object.select_all(action='SELECT');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'hotel_val_anfa_emprise_verte.blend'))
bpy.ops.export_scene.gltf(filepath=str(OUT/'hotel_val_anfa_emprise_verte.glb'),export_format='GLB',use_selection=True,export_yup=True)

for ob in bpy.context.scene.objects:
 if ob.type=='MESH':ob.data.calc_loop_triangles()
triangles=sum(len(o.data.loop_triangles) for o in bpy.context.scene.objects if o.type=='MESH')
area=abs(sum(a[0]*c[1]-a[1]*c[0] for a,c in zip(points,points[1:]+points[:1])))/2
json.dump({'footprint_local_blender':points,'traced_footprint_local_blender':traced_points,'setback_m':inset,'footprint_area_m2':area,'existing_body_area_m2':1080,'new_arched_windows':window_count,'height_body_unchanged_m':17.4,'source_modules':source_modules_stats,'rooftop_units_from_source':rooftop_units,'uv_mapping_revision':2,'triangles':triangles},open(OUT/'validation.json','w'),indent=2)
# Collision pleine de l'emprise bâtie, sans agrandir l'enveloppe au-delà du contour.
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(OUT/'sauvegarde_avant/hotel_val_anfa_3d_v2.collision.glb'))
collision_mat=b.mat('Collision',(.5,.5,.5))
prism('ValAnfa_collision_emprise',points,.15,17.4,collision_mat,'Collision')
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(OUT/'hotel_val_anfa_emprise_verte.collision.glb'),export_format='GLB',use_selection=True,export_yup=True)
print('DONE',area,window_count)
