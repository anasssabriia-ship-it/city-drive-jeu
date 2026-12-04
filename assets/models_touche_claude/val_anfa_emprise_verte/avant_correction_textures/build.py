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
 wall_holes(L,holes)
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
# Deux édicules techniques discrets sur la nouvelle toiture.
for x,y in [(-28,65),(-10,48),(45,27)]:
 b.box('Extension local technique',(x,y,18.1),(4,3,1.7),stone,'Extension_technique')
 for k in range(4):b.box('Extension grille technique',(x-1.3+k*.85,y-1.52,18.1),(.35,.04,.75),frame,'Extension_technique')
# Regroupement par matériau uniquement pour les ajouts: le modèle d'origine reste intact.
extra=[o for o in bpy.context.scene.objects if o not in original and o.type=='MESH']
for ob in extra:
 bpy.context.view_layer.objects.active=ob
 for mod in list(ob.modifiers):bpy.ops.object.modifier_apply(modifier=mod.name)
by_material={}
for ob in extra:by_material.setdefault(ob.data.materials[0].name,[]).append(ob)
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
json.dump({'footprint_local_blender':points,'traced_footprint_local_blender':traced_points,'setback_m':inset,'footprint_area_m2':area,'existing_body_area_m2':1080,'new_arched_windows':window_count,'height_body_unchanged_m':17.4,'triangles':triangles},open(OUT/'validation.json','w'),indent=2)
# Collision pleine de l'emprise bâtie, sans agrandir l'enveloppe au-delà du contour.
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(OUT/'sauvegarde_avant/hotel_val_anfa_3d_v2.collision.glb'))
collision_mat=b.mat('Collision',(.5,.5,.5))
prism('ValAnfa_collision_emprise',points,.15,17.4,collision_mat,'Collision')
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(OUT/'hotel_val_anfa_emprise_verte.collision.glb'),export_format='GLB',use_selection=True,export_yup=True)
print('DONE',area,window_count)
