import sys,os,math,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/image_models_20261027/buildings_3d_v2');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('showroom_byd');T=b.out/'textures'
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
clad=b.mat('Aluminium composite anthracite',(1,1,1),.55,.18,image=T/'anthracite.jpg');steel=mat('Menuiseries noires',(28,31,32),.36,.45);alum=mat('Aluminium portes',(151,158,157),.33,.65);white=mat('Colonnes ivoire',(207,209,203));letter=mat('Logo BYD blanc',(238,240,237),.35,.18);joint=mat('Joints panneaux',(32,34,36));deck=b.mat('Toit gravillonne',(1,1,1),.95,image=T/'toit.jpg');paving=b.mat('Dallage beige',(1,1,1),.92,image=T/'dallage.jpg');service=mat('Equipements gris',(153,153,145));dark=mat('Dessous sombre',(38,41,42));glass={}
for name in ('avant_haut','avant_bas','cote_haut','cote_bas'):
 glass[name]=b.mat('Vitrage photographique '+name,(1,1,1),.57,.03,image=T/('vitrage_'+name+'.jpg'));glass[name].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.1
W,D,H=18,13,8.8
# Solid spandrels and lintels; all showroom apertures remain real holes.
front=[]
for z0,z1 in ((.25,3.65),(4.5,7.65)):
 for a,c in ((.35,3.65),(3.9,7.2),(7.45,10.75),(11,14.3),(14.55,17.65)):front.append((a,c,z0,z1))
b.wall('X',.16,0,W,.15,H,front,clad,.32)
left=[]
for z0,z1 in ((.25,3.65),(4.5,7.65)):
 for a,c in ((.35,4.25),(4.5,8.4),(8.65,12.65)):left.append((a,c,z0,z1))
b.wall('Y',.16,0,D,.15,H,left,clad,.32)
# Right glazed elevation, as shown in the contact sheet.
right=[]
for z0,z1 in ((.25,3.65),(4.5,7.65)):
 for a,c in ((.35,4.25),(4.5,8.4),(8.65,12.65)):right.append((a,c,z0,z1))
b.wall('Y',W-.16,0,D,.15,H,right,clad,.32)
back=[(2.2,3.25,.15,2.4),(14.3,15.6,.15,2.4)];b.wall('X',D-.16,0,W,.15,H,back,clad,.32)
for a,c,lo,hi in back:b.box('Porte de service',((a+c)/2,D-.02,(lo+hi)/2),(c-a,.06,hi-lo),service,'Portes_service');b.rod('Poignee service',(a+.15,D+.04,1),(a+.15,D+.04,1.3),.018,steel,'Poignees')
# Photo textures are local to inset panes, never projected over the whole building.
for a,c,z0,z1 in front:
 m=glass['avant_bas' if z0<1 else 'avant_haut'];b.window('Baie showroom facade','X',0,a,c,z0,z1,steel,m,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',.35,17.65,z0,z1)
for x,outward,holes in ((0,-1,left),(18,1,right)):
 for a,c,z0,z1 in holes:
  m=glass['cote_bas' if z0<1 else 'cote_haut'];b.window('Baie showroom laterale','Y',x,a,c,z0,z1,steel,m,outward);b.painted_uv(b.groups['Vitrages'][-1],'Y',.35,12.65,z0,z1)
# Double entrance door framed in satin aluminium over the existing central bay.
for x in (11.75,13.55):b.box('Dormant porte',(x,-.05,1.58),(.065,.13,2.85),alum,'Entree')
b.box('Traverse porte',(12.65,-.05,3.03),(1.86,.13,.07),alum,'Entree');b.box('Meneau porte',(12.65,-.06,1.58),(.045,.12,2.85),alum,'Entree')
for x in (12.51,12.78):b.rod('Poignee porte vitree',(x,-.16,1.1),(x,-.16,1.9),.022,alum,'Poignees')
b.box('Seuil entree',(12.65,-.24,.14),(2.15,.65,.12),service,'Entree')
# Separate external cladding fasciae and regular panel joints.
for z,h in ((.12,.24),(4.05,.85),(8.25,1.1)):
 b.box('Bandeau facade',(9,-.12,z),(18.35,.36,h),clad,'Bandeaux')
 for x in (0,18):b.box('Bandeau lateral',(x,6.5,z),(.36,13.3,h),clad,'Bandeaux')
for x in [i*2.25 for i in range(9)]:
 for lo,hi in ((3.65,4.48),(7.72,8.78)):
  b.box('Joint vertical facade',(x,-.307,(lo+hi)/2),(.015,.009,hi-lo),joint,'Joints')
for x in (-.187,18.187):
 for y in [i*2.16 for i in range(7)]:
  for lo,hi in ((3.65,4.48),(7.72,8.78)):b.box('Joint vertical lateral',(x,y,(lo+hi)/2),(.009,.015,hi-lo),joint,'Joints')
for z in (2.2,4.4,6.6,8.65):b.box('Joint horizontal arriere',(9,D+.006,z),(17.9,.01,.014),joint,'Joints')
for x in [i*2.25 for i in range(9)]:b.box('Joint vertical arriere',(x,D+.008,4.4),(.012,.01,8.6),joint,'Joints')
# White structural columns sit behind the glazing rather than covering the glass.
for x in (1.1,5.7,10.3,16.5):
 for y in (1.2,7,11.5):
  for z in (1.95,6.05):b.box('Poteau structurel',(x,y,z),(.34,.34,3.75),white,'Colonnes')
b.box('Plancher bas',(9,6.5,.10),(18,13,.2),service,'Planchers');b.box('Plancher etage',(9,6.5,4.05),(17.9,12.9,.2),white,'Planchers');b.box('Dalle toit',(9,6.5,8.43),(18,13,.2),deck,'Toitures')
# Rear and side parapets, flat roof seams and service volumes.
for x in (.12,17.88):b.box('Acrotere lateral',(x,6.5,8.73),(.22,13,.55),service,'Acroteres')
b.box('Acrotere arriere',(9,12.88,8.73),(18,.22,.55),service,'Acroteres')
for x in [2+i*2 for i in range(8)]:b.box('Joint toiture',(x,6.5,8.537),(.012,12.7,.006),service,'Joints_toiture')
for y in (2,4,6,8,10,12):b.box('Joint toiture',(9,y,8.538),(17.8,.012,.006),service,'Joints_toiture')
for x,y,w,d,h in [(10,9,2.8,2,1.25),(13.7,9.2,1.3,1.1,1.2),(5,11,1.1,.85,.75)]:
 b.box('Groupe technique toit',(x,y,8.55+h/2),(w,d,h),service,'Equipements_toiture')
 for j in range(7):b.box('Grille ventilation toit',(x-w*.4+j*w*.8/6,y-d/2-.02,8.55+h/2),(.035,.04,h*.8),steel,'Equipements_toiture')
for x in (3.5,8,15):b.rod('Evacuation toiture',(x,12,8.5),(x,12,8.85),.06,service,'Equipements_toiture',8)
# Elevated corner sign box, with source-traced white lettering on two faces.
b.box('Socle enseigne haute',(2.3,1.65,9.15),(4.3,2.9,.85),dark,'Totem')
b.box('Caisson enseigne haute',(2.3,1.65,10.45),(4.8,3.3,2.1),clad,'Totem',.025)
loops=json.loads((b.out/'logo.json').read_text())
def logo(name,x,y,z,w,h,angle=0):
 curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='2D';curve.fill_mode='BOTH';curve.extrude=.025;curve.bevel_depth=.004;curve.bevel_resolution=1
 for loop in loops:
  if len(loop)<3:continue
  s=curve.splines.new('POLY');s.points.add(len(loop)-1)
  for p,(u,v) in zip(s.points,loop):p.co=(u*w,v*h,0,1)
  s.use_cyclic_u=True
 ob=bpy.data.objects.new(name,curve);bpy.context.collection.objects.link(ob);ob.location=(x,y,z);ob.rotation_euler=(math.pi/2,0,angle);ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target='MESH');b.add(bpy.context.object,name,letter,'Logos_3D');ob.select_set(False)
logo('BYD caisson avant',.43,-.027,10.05,3.8,.88)
logo('BYD caisson lateral',-.126,2.9,10.05,2.6,.88,-math.pi/2)
logo('BYD bandeau entree',11.2,-.325,3.77,3.5,.62)
# Interior ceiling bars provide real depth behind the photographic glazing.
light=mat('Rubans LED',(232,230,218),.4)
for z in (3.6,7.6):
 for x in (2,6,10,14):b.box('Luminaire interieur',(x,5.3,z),(2.5,.045,.045),light,'Eclairage')
# Narrow building plinth, no road or external vehicles.
b.box('Dallage peripherique',(9,6.4,-.09),(20,15,.18),paving,'Socle')
for x in range(-1,20):b.box('Joint dallage facade',(x,-.75,.006),(.012,1.2,.008),service,'Dallage')
for y in range(0,14):
 for x in (-.65,18.65):b.box('Joint dallage lateral',(x,y,.006),(1.2,.012,.008),service,'Dallage')
b.checks=[dict(name='baie_percee',origin=[1,-1,2],direction=[0,1,0],length=2,hit=False),dict(name='bandeau_solide',origin=[1,-1,4.1],direction=[0,1,0],length=2,hit=True)]
b.export([20,15,11.5],dict(direction=(-1,-1.6,.6),detail=(11,-.2,3.8),detail_width=12),'BYD showroom V2 from multi-view reference: two-storey inset glazed facades, anthracite panel cladding, dimensional source-traced logos, glazed door and handles, corner sign box, roof parapets and equipment. Interior cars remain photographic; hidden dimensions estimated.')
