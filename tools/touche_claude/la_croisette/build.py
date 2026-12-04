"""Touche Claude — La Croisette : base Codex V2.3 + saillies (corniches, bandeaux, encadrements),
parement rayé gris/crème du RDC, textures à joints, toiture détaillée.
BUILDING_V2_OUTPUT_ROOT=<build_root> blender -b -t 4 --python build.py  (après prepare.py <build_root>)"""
import sys,os,math,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];assert os.environ.get('BUILDING_V2_OUTPUT_ROOT');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('la_croisette');T=b.out/'textures';ann=json.loads((b.out/'facade_annotations.json').read_text());S=ann['metres_per_pixel']
def measured(rect):
 a,y,c,d=rect;return ((a-30)*S,(c-30)*S,(414-d)*S,(414-y)*S)
def pane(group,i):
 m=b.mat(group+' source '+str(i),(1,1,1),.6,.03,image=T/(group+'_'+str(i)+'.jpg'));m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12;return m
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
stone=b.mat('Parement pierre creme',(1,1,1),.89,image=T/'pierre.jpg');grey=b.mat('Granit gris',(1,1,1),.85,image=T/'granit.jpg');deck=b.mat('Toiture gravillonee',(1,1,1),.95,image=T/'toit.jpg');pave=b.mat('Dallage pierre',(1,1,1),.91,image=T/'socle.jpg');frame=mat('Menuiseries gris bronze',(65,74,72),.38,.4);metal=mat('Garde corps acier gris',(106,112,108),.4,.5);chrome=mat('Metal ancre',(171,177,166),.38,.55);gold=mat('Lettres dorees',(213,147,24),.40,.5);goldframe=mat('Cadre baie doree',(164,121,59),.4,.45);joint=mat('Joints horizontaux pierre',(166,156,141));dark=mat('Porte ombre',(38,42,39));wood=mat('Poutres bois',(127,93,53));glass= b.mat('Baie gauche photo',(1,1,1),.58,.03,image=T/'baie_gauche.jpg');rightglass=b.mat('Baie droite photo',(1,1,1),.58,.03,image=T/'baie_droite.jpg');upperglass=b.mat('Rideaux etage photo',(1,1,1),.6,.03,image=T/'baie_etage.jpg');doorglass=b.mat('Porte entree photographie',(1,1,1),.6,.03,image=T/'porte_entree.jpg');goldglass=b.mat('Baie doree photographie',(1,1,1),.59,.03,image=T/'baie_or.jpg')
for m in (glass,rightglass,upperglass,doorglass,goldglass):m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
W,D,LOW,TOP=23,14,4.8,8.0
# Entire lower floor, including the lower terrace wing on the left.
front=[measured(r) for r in ann['ground']]
b.wall('X',.19,0,W,.15,LOW,front,stone,.38)
for i,(a,c,z0,z1) in enumerate(front):
 m=pane("ground",i)
 b.window('Baie facade','X',0,a,c,z0,z1,frame,m,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,z0,z1)
 if i!=3:b.box('Traverse basse baie',((a+c)/2,-.015,1.75),(c-a,.10,.055),metal,'Traverses')
# Full-height granite columns articulate the storefronts.
for x,w in [((p-30)*S,.28 if i not in (3,4,5) else .36) for i,p in enumerate(ann['pilasters']) if i<6]:
 b.box('Pilastre granit facade',(x,-.03,2.28),(w,.12,2.7),grey,'Pilastres')
# Continuous stone plinth, set in front of the walls without coplanar overlaps.
for a,c in ((-.05,10.2),(12.6,23.05)):b.box('Soubassement facade',((a+c)/2,-.045,.55),(c-a,.17,1.10),grey,'Soubassements')
for x in (-.045,23.045):b.box('Soubassement lateral',(x,7,.55),(.17,14,1.10),grey,'Soubassements')
b.box('Soubassement arriere',(11.5,14.045,.55),(22.8,.17,1.10),grey,'Soubassements')
# Lateral windows and back service doors, all with actual wall openings.
for x,sgn in ((0,-1),(23,1)):
 holes=[]
 for y in (1.1,5,9):
  holes.append((y,y+2.7,1.15,3.4));b.window('Baie laterale','Y',x,y,y+2.7,1.15,3.4,frame,glass,sgn);b.painted_uv(b.groups['Vitrages'][-1],'Y',y,y+2.7,1.15,3.4)
 b.wall('Y',x-sgn*.21,.4,13.6,.15,LOW,holes,stone,.38)
 for y in (.8,4.7,8.7,12.0):b.box('Pilastre lateral',(x+sgn*.035,y,2.28),(.12,.3,2.7),grey,'Pilastres')
back=[]
for a,c,z0,z1 in [(2,3.3,.55,3.0),(7,8.0,1.5,2.6),(13.7,15,.55,3.0),(19,20.8,1.5,2.6)]:
 back.append((a,c,z0,z1));b.window('Ouverture arriere','X',14,a,c,z0,z1,frame,upperglass,1)
b.wall('X',13.81,.4,22.6,.15,LOW,back,stone,.38)
# The front frieze carries the title, lower left wing is a usable terrace.
b.box('Frise facade',(11.5,-.035,4.13),(23.25,.43,1.32),stone,'Frises')
for x in (-.035,23.035):
 b.box('Frise laterale',(x,7,4.13),(.43,14.1,1.32),stone,'Frises')
b.box('Plancher RDC',(11.5,7,.58),(22.72,13.72,.2),deck,'Planchers');b.box('Toit terrasse bas',(11.5,7,4.65),(22.72,13.72,.2),deck,'Toitures')
# Upper block is shifted back and to the right, as shown on the aerial view.
upper=[]
for i,rect in enumerate(ann['upper']):
 a,c,z0,z1=measured(rect);upper.append((a,c,z0,z1))
 b.window('Fenetre etage mesuree','X',1.05,a,c,z0,z1,goldframe if i==4 else frame,pane('upper',i),-1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,z0,z1)
 if i==4:
  for x in (a+(c-a)/3,a+2*(c-a)/3):b.box('Meneau dore',(x,.98,(z0+z1)/2),(.045,.11,z1-z0),goldframe,'Baie_doree')
  b.box('Traverse doree',((a+c)/2,.98,(z0+z1)/2),(c-a,.11,.045),goldframe,'Baie_doree')
b.wall('X',1.24,9.5,23,4.8,8,upper,stone,.38)
for x,sgn in ((9.5,-1),(23,1)):
 holes=[]
 for y in (3.0,6.7,10.4):
  holes.append((y,y+1.2,5.1,6.8));b.window('Fenetre etage laterale','Y',x,y,y+1.2,5.1,6.8,frame,upperglass,sgn)
 b.wall('Y',x-sgn*.21,1.45,13.6,4.8,8,holes,stone,.38)
rear=[]
for x in (10.4,14.2,18.0,21):
 rear.append((x,x+1.1,5.25,6.75));b.window('Fenetre haute arriere','X',14,x,x+1.1,5.25,6.75,frame,upperglass,1)
b.wall('X',13.81,9.7,22.6,4.8,8,rear,stone,.38)
b.box('Toit terrasse haut',(16.25,7.6,7.85),(13.22,12.5,.2),deck,'Toitures')
# (Touche Claude) joints now carried by the pierre.jpg texture.
# Large dimensional gold title, traced from the provided front view.
loops=json.loads((b.out/'lettering.json').read_text());cu=bpy.data.curves.new('Titre La Croisette','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.extrude=.022;cu.bevel_depth=.005;cu.bevel_resolution=1
for loop in loops:
 if len(loop)<3:continue
 sp=cu.splines.new('POLY');sp.points.add(len(loop)-1)
 for p,(u,v) in zip(sp.points,loop):p.co=(u*6.6,v*.71,0,1)
 sp.use_cyclic_u=True
ob=bpy.data.objects.new('LA CROISETTE',cu);bpy.context.collection.objects.link(ob);ob.location=(13.35,-.276,3.99);ob.rotation_euler=(math.pi/2,0,0);ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target='MESH');b.add(bpy.context.object,'Titre La Croisette',gold,'Enseignes_3D');ob.select_set(False)
b.text('Sous titre','Restaurant - Lounge - Gelato',(16.65,-.278,3.80),.22,metal,'Enseignes_3D')
# Alternate cream/grey courses on the entrance anchor wall.
# Nautical anchor, completely geometric: eye, shank, stock, arms and flukes.
AX,AY,AZ=9.0,-.13,2.35
for i in range(24):
 a=math.tau*i/24;c=math.tau*(i+1)/24;b.rod('Anneau ancre',(AX+.13*math.cos(a),AY,AZ+.63+.13*math.sin(a)),(AX+.13*math.cos(c),AY,AZ+.63+.13*math.sin(c)),.03,chrome,'Ancre_3D',8)
b.box('Verge ancre',(AX,AY,AZ+.04),(.085,.11,1.13),chrome,'Ancre_3D');b.box('Jas ancre',(AX,AY,AZ+.30),(.68,.11,.075),chrome,'Ancre_3D')
# Broad upward-curving arms from the lower crown.
for sg in (-1,1):
 for i in range(16):
  t=i/16;u=(i+1)/16
  def ap(v):return (AX+sg*.58*v,AY,AZ-.55+.34*v*v)
  b.rod('Bras ancre',ap(t),ap(u),.048,chrome,'Ancre_3D',8)
 x=AX+sg*.58
 b.mesh('Patte ancre',[(x,AY-.035,AZ-.22),(x+sg*.14,AY-.035,AZ+.10),(x-sg*.15,AY-.035,AZ-.12)],[(0,1,2)],chrome,'Ancre_3D',.08)
for x in (8.24,9.76):
 for z in (1.55,2.75,3.27):b.rod('Boulon ancre',(x,-.03,z),(x,-.09,z),.035,chrome,'Boulons',10)
# Main door, independent metal frame, handles and stone stair treads.
for x in (10.37,11.4,12.43):b.box('Dormant porte entree',(x,-.075,1.99),(.055,.13,2.79),frame,'Porte_entree')
for x in (11.25,11.55):b.rod('Poignee entree',(x,-.17,1.3),(x,-.17,2.0),.023,chrome,'Poignees')
for i in range(4):
 h=(4-i)*.14;b.box('Marche entree',(11.4,-.24-i*.29,h/2),(3.35,.32,h),grey,'Escalier')
# Heavy square railing piers and separate horizontal metal rails.
def roofrail(a,c,z,height=.95):
 A=Vector((*a,z));B=Vector((*c,z));n=max(1,math.ceil((B-A).length/2.3))
 for i in range(n+1):
  p=A.lerp(B,i/n);b.box('Poteau carre garde corps',p+Vector((0,0,height/2)),(.18,.18,height),grey,'Poteaux_garde_corps');b.box('Chaperon poteau',p+Vector((0,0,height+.025)),(.22,.22,.05),grey,'Poteaux_garde_corps')
 for i in range(1,6):b.rod('Lisse garde corps',A+Vector((0,0,height*i/6)),B+Vector((0,0,height*i/6)),.021,metal,'Garde_corps',6)
roofrail((.25,.2),(7.6,.2),4.9);roofrail((.2,.25),(.2,13.75),4.9);roofrail((.25,13.8),(9.3,13.8),4.9)
roofrail((9.7,1.18),(22.8,1.18),8.10);roofrail((22.8,1.4),(22.8,13.75),8.10);roofrail((9.7,13.8),(22.55,13.8),8.10)
# Small left upper glazed landing and the tan pergola beam visible from the front.
b.window('Baie palier etage','X',3.3,7.65,9.3,5.0,7.8,frame,glass,-1)
b.box('Pilier palier',(7.4,3.8,6.7),(.22,.3,3.6),stone,'Palier')
b.box('Poutre bois palier',(8.45,3.8,8.15),(2.5,.3,.16),wood,'Palier')
for y in (4.1,5.0,5.9):b.box('Traverse bois palier',(8.45,y,8.14),(2.5,.12,.12),wood,'Palier')
roofrail((7.5,2.9),(9.3,2.9),4.9,.85)
# Rear stair tower/core, rooftop parapets and technical equipment.
b.wall('Y',7.4,8.4,11.8,4.75,8.8,[(9.1,11.1,5.3,7.2)],stone,.3,'Local_toit')
b.wall('Y',9.8,8.7,11.5,4.75,8.8,[],stone,.3,'Local_toit')
for y in (8.55,11.65):b.wall('X',y,7.55,9.95,4.75,8.8,[],stone,.3,'Local_toit')
b.window('Fenetre local toit','Y',7.22,9.1,11.1,5.3,7.2,frame,upperglass,-1)
b.box('Couverture local toit',(8.6,10.1,8.86),(2.9,3.6,.14),stone,'Local_toit')
for x,y in ((12.8,9.0),(16.4,10.5),(20.3,11.6)):
 b.box('Groupe technique toit',(x,y,8.48),(1.35,.95,.75),stone,'Equipements_toiture')
 for j in range(6):b.box('Grille climatisation',(x-.52+j*.208,y-.50,8.48),(.04,.035,.55),metal,'Equipements_toiture')
b.box('Gaine toiture',(15,11.5,8.28),(4.7,.7,.35),stone,'Equipements_toiture')
# Rear mechanical fixtures and rainwater pipes.
for x in (5,12,18):
 zc=3.7 if x<9.5 else 5.8  # (Touche Claude) l'unité de gauche flottait au-dessus de l'aile basse
 b.box('Climatisation murale',(x,14.21,zc),(.8,.42,.65),stone,'Equipements_facade')
 for j in range(5):b.box('Lame climatisation murale',(x-.3+j*.15,14.44,zc),(.035,.025,.45),metal,'Equipements_facade')
for x in (1.4,9.2,22):b.rod('Descente pluviale',(x,14.08,.4),(x,14.08,7.8 if x>9 else 4.6),.025,metal,'Tuyaux')
# Small wall lamps and the two front potted shrubs.
light=mat('Diffuseurs appliques',(229,216,174),.45);leaf=mat('Feuillage',(71,101,32));leaf2=mat('Feuillage clair',(101,126,43));pot=mat('Pots anthracite',(71,73,66));rng=random.Random(21)
for x in (8.0,10.0,12.8,17.3,20.2):
 b.box('Applique murale',(x,-.16,3.25),(.09,.12,.18),metal,'Luminaires');b.box('Diffuseur applique',(x,-.23,3.22),(.05,.025,.10),light,'Luminaires')
for x in (13.5,17.5):
 b.box('Pot entree',(x,-.5,.32),(.45,.45,.64),pot,'Jardinieres');b.rod('Tronc arbuste',(x,-.5,.6),(x,-.5,1.1),.025,wood,'Vegetation',6)
 for i in range(24):
  a=i*2.399;r=.23+rng.random()*.11;tip=Vector((x+r*math.cos(a),-.5+r*math.sin(a),.95+rng.random()*.55));root=Vector((x,-.5,.9));mid=root.lerp(tip,.65);side=Vector((-math.sin(a),math.cos(a),0))*.075;b.mesh('Feuille arbuste',[root,mid+side,tip,mid-side],[(0,1,2,3)],leaf if i%3 else leaf2,'Vegetation',.004)
b.box('Socle batiment',(11.5,6.6,-.12),(25.3,16.9,.24),pave,'Socle')
# ---------------------------------------------------------------------------------------------
# Touche Claude : saillies et articulation de façade d'après la planche de référence.
# ---------------------------------------------------------------------------------------------
dgrey=mat('Granit fonce corniches',(84,82,80),.7)
def slab(name,x0,x1,y0,y1,z0,z1,m,g):b.box(name,((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),m,g)
def surround(axis,face,out,a,c,z0,z1,w,dep,m,g,sill=0):
 """Encadrement saillant autour d'une baie (axis X: face=y du nu ; Y: face=x). out=-1/+1 vers l'extérieur."""
 def bx(a0,a1,p0,p1,q0,q1):
  if axis=='X':slab('Encadrement',a0,a1,min(p0,p1),max(p0,p1),q0,q1,m,g)
  else:slab('Encadrement',min(p0,p1),max(p0,p1),a0,a1,q0,q1,m,g)
 f0,f1=face-out*.03,face+out*dep
 bx(a-w,a+.03,f0,f1,z0-.02,z1+w);bx(c-.03,c+w,f0,f1,z0-.02,z1+w)
 bx(a+.03,c-.03,f0,f1-out*.005,z1-.03,z1+w)
 if sill:bx(a-w-.08,c+w+.08,f0,f1+out*.06,z0-.11,z0)
 else:bx(a+.03,c-.03,f0,f1-out*.005,z0-w,z0+.03)
# 1. RDC : appuis crème continus sous les vitrines, linteau granit, rayures gris/crème à droite.
for x0,x1 in ((-.12,10.15),(12.65,23.12)):slab('Appui continu',x0,x1,-.19,.03,1.06,1.20,stone,'Bandeaux')
slab('Linteau granit RDC',-.1,23.1,-.11,.06,3.03,3.455,grey,'Bandeaux')
for (a,c,z0,z1),i in zip(front,range(len(front))):
 if i!=3:surround('X',0,-1,a,c,z0,z1,.09,.075,dgrey,'Encadrements')
holes=sorted((a,c) for a,c,z0,z1 in front)
solid=[];cur=7.66
for a,c in holes:
 if c<=cur:continue
 if a>cur:solid.append((cur,a))
 cur=max(cur,c)
solid.append((cur,23.0))
door=front[3]
for x0,x1 in solid:
 slab('Parement granit raye',x0,x1,-.035,.0,1.20,3.03,grey,'Parement_raye')
 for zb in (1.20,1.80,2.40):slab('Bande creme rayee',x0-.004,x1+.004,-.047,-.01,zb+.03,zb+.32,stone,'Parement_raye')
slab('Parement granit raye',door[0],door[1],-.035,.0,door[3],3.03,grey,'Parement_raye')
for a,c,z0,z1 in front[4:]:
 slab('Parement granit raye',a,c,-.035,.0,1.20,z0,grey,'Parement_raye');slab('Bande creme rayee',a-.004,c+.004,-.047,-.01,1.23,1.52,stone,'Parement_raye')
# 2. Corniche de la frise (acrotère de la terrasse basse) : deux ressauts en granit.
slab('Corniche frise ressaut',-.30,23.30,-.33,.30,4.70,4.79,dgrey,'Corniches')
slab('Corniche frise',-.42,23.42,-.43,.30,4.79,4.97,dgrey,'Corniches')
for x0,x1 in ((-.30,.30),(22.70,23.30)):slab('Corniche laterale ressaut',x0,x1,.30,14.17,4.70,4.79,dgrey,'Corniches')
for x0,x1 in ((-.42,.30),(22.70,23.42)):slab('Corniche laterale',x0,x1,.30,14.25,4.79,4.97,dgrey,'Corniches')
slab('Corniche arriere',.30,22.70,13.72,14.25,4.79,4.97,dgrey,'Corniches')
slab('Bandeau bas frise',-.27,23.27,-.29,.10,3.455,3.53,dgrey,'Bandeaux')
# 3. Étage : encadrements saillants foncés, appuis, bandeau d'allège et corniche haute.
for a,c,z0,z1 in upper:surround('X',1.05,-1,a,c,z0,z1,.13,.09,dgrey,'Encadrements',sill=1)
for x,sgn in ((9.52,-1),(22.98,1)):
 for y in (3.0,6.7,10.4):surround('Y',x,sgn,y,y+1.2,5.1,6.8,.12,.08,dgrey,'Encadrements',sill=1)
for x,sgn in ((.02,-1),(22.98,1)):
 for y in (1.1,5,9):surround('Y',x,sgn,y,y+2.7,1.15,3.4,.09,.07,dgrey,'Encadrements')
slab('Corniche haute ressaut',9.40,23.10,.96,1.60,7.78,7.90,dgrey,'Corniches')
slab('Corniche haute',9.28,23.22,.84,1.60,7.90,8.10,dgrey,'Corniches')
for x0,x1 in ((9.28,9.95),(22.55,23.22)):slab('Corniche haute laterale',x0,x1,1.60,14.22,7.90,8.10,dgrey,'Corniches')
for x0,x1 in ((9.40,9.95),(22.55,23.10)):slab('Corniche haute laterale ressaut',x0,x1,1.60,14.10,7.78,7.90,dgrey,'Corniches')
slab('Corniche haute arriere',9.95,22.55,13.62,14.22,7.90,8.10,dgrey,'Corniches')
slab('Socle etage',9.40,23.10,.97,1.30,4.97,5.06,dgrey,'Bandeaux')
# 4. Toiture haute : lanterneau vitré, trappe, ventilations, avaloirs.
skyl=mat('Verre lanterneau',(70,86,92),.15,.2)
slab('Costiere lanterneau',13.0,16.2,4.4,6.6,7.95,8.30,grey,'Toiture_detail');slab('Verriere lanterneau',13.12,16.08,4.52,6.48,8.30,8.36,skyl,'Toiture_detail')
for k in range(1,4):slab('Profil lanterneau',13.0+.8*k-.02,13.0+.8*k+.02,4.52,6.48,8.30,8.39,metal,'Toiture_detail')
slab('Trappe toiture',18.6,19.6,4.0,5.0,7.95,8.18,grey,'Toiture_detail')
for x,y in ((11.2,4.0),(20.8,7.4),(17.6,12.6),(3.0,6.0),(5.5,11.0)):
 z=7.95 if x>9.5 else 4.75
 b.rod('Ventilation toiture',(x,y,z),(x,y,z+.55),.09,metal,'Toiture_detail',10);slab('Chapeau ventilation',x-.15,x+.15,y-.15,y+.15,z+.55,z+.60,metal,'Toiture_detail')
slab('Releve local terrasse basse',2.0,5.0,8.0,10.4,4.75,5.25,stone,'Toiture_detail');slab('Couvertine releve',1.95,5.05,7.95,10.45,5.25,5.31,dgrey,'Toiture_detail')
# Batch identical thin solid surfaces for efficient export.
for group,obs in list(b.groups.items()):
 if len(obs)<2 or not all(len(o.modifiers)==1 and o.modifiers[0].type=='SOLIDIFY' for o in obs):continue
 if len({(o.modifiers[0].thickness,o.modifiers[0].offset) for o in obs})!=1:continue
 bpy.ops.object.select_all(action='DESELECT')
 for o in obs:o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();b.groups[group]=[bpy.context.object]
b.checks=[dict(name='baie_facade_percee',origin=[2,-1,2.5],direction=[0,1,0],length=2,hit=False),dict(name='trumeau_solide',origin=[8,-1,2.5],direction=[0,1,0],length=2,hit=True)]
b.export([25.3,16.9,9.1],dict(direction=(-1,-1.8,.42),detail=(12,0,3.0),detail_width=17),'La Croisette V2: stepped limestone volumes, inset framed glazing, grey granite pilasters and plinth, gold source-traced title, dimensional nautical anchor, metal roof railings with stone piers, entrance stairs and rooftop plant. Scale and hidden construction details inferred from the contact sheet.')
