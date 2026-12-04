"""Michwate Fes restaurant: V2 geometry from the multi-view reference."""
import os,sys,math,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/all_new_models_v23');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('michwate_fes');T=b.out/'textures';ann=json.loads((b.out/'facade_annotations.json').read_text());SX=ann['front_width_m']/ann['front_width_px']
def xf(p):return (p-ann['front_origin_x'])*SX
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
cream=b.mat('Enduit creme',(1,1,1),.9,image=T/'enduit.jpg');wood=b.mat('Bois brun fonce',(1,1,1),.69,image=T/'bois.jpg');deck=b.mat('Toiture gravillonee',(1,1,1),.96,image=T/'toit.jpg');stone=b.mat('Socle pierre grise',(1,1,1),.89,image=T/'pierre.jpg');dark=mat('Menuiseries sombres',(35,34,28),.42,.35);alum=mat('Aluminium des fenetres',(133,139,132),.4,.5);white=mat('Encadrements creme',(212,204,184));shutter=mat('Volets roulants clairs',(207,204,191));steel=mat('Acier ventilation',(113,117,110),.53,.4);black=mat('Interieur conduits',(22,23,21));brick=mat('Cheminees brunes',(103,63,43));strap=mat('Cerclage cheminees',(153,133,95),.5,.35);letter=mat('Lettres enseignes creme',(237,221,181),.45);letter.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(*lin((235,207,145)),1);letter.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.18
warm=mat('Diffuseurs chauds',(247,196,106),.4);warm.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(*lin((255,184,65)),1);warm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.5
frontglass=b.mat('Vitrine interieure photographie',(1,1,1),.60,.03,image=T/'vitrine_principale.jpg');rightglass=b.mat('Vitrine droite photographie',(1,1,1),.60,.03,image=T/'vitrine_droite.jpg');sideglass=b.mat('Vitrine laterale photographie',(1,1,1),.61,.03,image=T/'vitrine_laterale.jpg');roofglass=b.mat('Fenetre local toiture',(1,1,1),.6,.03,image=T/'vitre_toit.jpg')
for m in (frontglass,rightglass,sideglass,roofglass):m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.1
W,D=15.2,13
# Ground-floor walls are physically pierced around the shopfront and service doors.
front=[(xf(a),xf(c),.28,3.32) for a,t,c,d in ann['ground']]
b.wall('X',.18,0,W,.15,3.5,front,wood,.36)
for i,(a,c,z0,z1) in enumerate(front):
 b.window('Vitrine facade','X',0,a,c,z0,z1,dark,b.mat('Vitrine source '+str(i),(1,1,1),.6,.03,image=T/('vitrine_mesuree_'+str(i)+'.jpg')),-1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,z0,z1)
for x,outward in ((0,-1),(W,1)):
 holes=[]
 for y in (.45,3.45,6.45):
  holes.append((y,y+2.6,.28,3.32));b.window('Vitrine laterale','Y',x,y,y+2.6,.28,3.32,dark,sideglass,outward);b.painted_uv(b.groups['Vitrages'][-1],'Y',y,y+2.6,.28,3.32)
 b.wall('Y',x-outward*.2,.38,9.4,.15,3.5,holes,wood,.36)
 b.wall('Y',x-outward*.2,9.4,12.62,.15,3.5,[(10.1,11.3,.2,2.8)],cream,.36)
 b.window('Fenetre technique basse','Y',x,10.1,11.3,.2,2.8,alum,roofglass,outward)
rear=[(6.0,7.25,.15,2.6)];b.wall('X',12.82,.38,14.82,.15,3.5,rear,cream,.36)
b.box('Porte de service arriere',(6.625,12.99,1.38),(1.25,.055,2.45),shutter,'Portes_service');b.rod('Poignee service',(7,13.04,1.05),(7,13.04,1.45),.018,dark,'Poignees')
b.box('Plancher bas',(7.6,6.5,.14),(14.95,12.75,.28),stone,'Planchers');b.box('Plancher etage',(7.6,6.5,3.49),(14.95,12.75,.24),deck,'Planchers')
# Heavy stained-timber corner pillars and a continuous fascia.
for x in (.08,(front[0][1]+front[1][0])/2,(front[1][1]+front[2][0])/2,15.12):b.box('Pilier bois facade',(x,-.04,1.88),(.22,.28,3.45),wood,'Piliers_bois')
b.box('Fascia bois facade',(7.6,-.02,3.94),(15.55,.5,1.18),wood,'Fascias')
for x in (-.02,15.22):b.box('Fascia bois laterale',(x,4.6,3.94),(.5,9.7,1.18),wood,'Fascias')
# Fine real horizontal cladding grooves.
for z in [3.4+i*.075 for i in range(16)]:
 b.box('Joint lame facade',(7.6,-.276,z),(15.5,.008,.011),dark,'Joints_bois')
 for x in (-.276,15.476):b.box('Joint lame lateral',(x,4.6,z),(.008,9.65,.011),dark,'Joints_bois')
# The original French and Arabic contours are extruded into separate signs.
loops=json.loads((b.out/'lettering.json').read_text())
def traced_sign(key,x,y,z,w,h):
 curve=bpy.data.curves.new(key,'CURVE');curve.dimensions='2D';curve.fill_mode='BOTH';curve.resolution_u=1;curve.extrude=.018;curve.bevel_depth=.004;curve.bevel_resolution=1
 for loop in loops[key]:
  if len(loop)<3:continue
  sp=curve.splines.new('POLY');sp.points.add(len(loop)-1)
  for p,(u,v) in zip(sp.points,loop):p.co=(u*w,v*h,0,1)
  sp.use_cyclic_u=True
 ob=bpy.data.objects.new(key,curve);bpy.context.collection.objects.link(ob);ob.location=(x,y,z);ob.rotation_euler=(math.pi/2,0,0);ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target='MESH');b.add(bpy.context.object,'Enseigne '+key,letter,'Enseignes_3D');ob.select_set(False)
traced_sign('francais',xf(303),-.30,3.64,(522-303)*SX,.79);traced_sign('arabe',xf(598),-.30,3.52,(806-598)*SX,.93)
# Entry leaf, metallic handles and shallow stone steps.
for x in (front[0][0]+.04,front[0][1]-.04):b.box('Dormant porte entree',(x,-.08,1.65),(.055,.12,2.7),dark,'Porte_entree')
b.box('Traverse porte entree',((front[0][0]+front[0][1])/2,-.08,3.0),(front[0][1]-front[0][0],.12,.06),dark,'Porte_entree')
b.rod('Poignee porte principale',(front[0][1]-.17,-.17,1.12),(front[0][1]-.17,-.17,1.85),.022,alum,'Poignees')
for i in range(2):b.box('Marche facade',(7.6,-.44-i*.22,.17-i*.07),(15.65,.24,.14),stone,'Escalier')
# Upper volume has asymmetric setbacks, recessed shutters and narrow service windows.
volumes=[(0,6.5,3.0,13,6.9),(6.5,15.2,1.7,13,7.55)]
for idx,(a,c,y0,y1,h) in enumerate(volumes):
 cfg=ann['upper'][idx];ll,tt,rr,dd=cfg['plane'];aa,yy,cc,bb=cfg['rect'];xa,xb=cfg['world_x'];za,zb=cfg['world_z'];win=(xa+(xb-xa)*(aa-ll)/(rr-ll),xa+(xb-xa)*(cc-ll)/(rr-ll),za+(zb-za)*(dd-bb)/(dd-tt),za+(zb-za)*(dd-yy)/(dd-tt))
 b.wall('X',y0+.18,a,c,3.5,h,[win],cream,.36)
 lo,hi,z0,z1=win;b.window('Fenetre volet avant','X',y0,lo,hi,z0,z1,white,shutter,-1)
 # The actual shutter leaf is recessed; shallow horizontal seams are geometry.
 for z in [z0+.07+j*.055 for j in range(int((z1-z0-.12)/.055))]:b.box('Lame volet roulant',((lo+hi)/2,y0+.10,z),(hi-lo-.10,.018,.013),shutter,'Volets_roulants')
 for x in (lo-.09,hi+.09):b.box('Encadrement volet vertical',(x,y0-.04,(z0+z1)/2),(.16,.24,z1-z0+.32),white,'Encadrements')
 for z in (z0-.09,z1+.09):b.box('Encadrement volet horizontal',((lo+hi)/2,y0-.055,z),(hi-lo+.32,.27,.16),white,'Encadrements')
 holes=[]
 for x in (a+.7,c-1.7):holes.append((x,x+.9,5.15,6.25));b.window('Fenetre arriere etage','X',13,x,x+.9,5.15,6.25,alum,roofglass,1)
 b.wall('X',12.82,a+.2,c-.2,3.5,h,holes,cream,.36)
 b.box('Dalle terrasse toiture',((a+c)/2,(y0+y1)/2,h-.1),(c-a-.16,y1-y0-.16,.2),deck,'Toitures')
 for yy in (y0+.12,y1-.12):b.box('Acrotere toiture',((a+c)/2,yy,h+.2),(c-a+.04,.25,.5),cream,'Acroteres')
for x,y0,h,outward in ((0,3,6.9,-1),(15.2,1.7,7.55,1)):
 holes=[(4.5,5.8,5,6.2),(9,10.5,5.0,6.1)]
 b.wall('Y',x-outward*.20,y0+.38,12.62,3.5,h,holes,cream,.36)
 for a,c,z0,z1 in holes:b.window('Fenetre etage laterale','Y',x,a,c,z0,z1,white,roofglass,outward)
 b.box('Acrotere lateral',(x-outward*.12,(y0+13)/2,h+.2),(.24,13-y0-.52,.5),cream,'Acroteres')
b.wall('Y',6.66,1.7,3,3.5,7.55,[],cream,.32)
b.wall('Y',6.66,3,12.62,6.9,7.55,[],cream,.32,'Raccord_toiture')
# A glazed enclosed service room projects from the right upper side.
b.box('Appui volume lateral vitre',(15.45,8.6,4.9),(1.25,3.3,.22),cream,'Loggia_laterale')
b.window('Baie loggia laterale','Y',16.0,7,10.2,5,7.1,dark,sideglass,1)
b.box('Toit loggia',(15.3,8.6,7.25),(1.9,3.6,.22),cream,'Loggia_laterale')
# Roller shutters have a single continuous leaf rather than window mullions.
for ob in list(b.groups.get('Huisseries',[])):
 if ob.name.startswith('Fenetre volet avant meneau'):
  b.groups['Huisseries'].remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
# Rooftop lookout: true windows in three exposed sides.
a,c,y0,y1,z0,z1=1.5,5.3,7.8,11.6,7.0,9.2
b.wall('X',y0+.15,a,c,z0,z1,[(1.9,3.1,7.9,8.85),(3.35,4.95,7.9,8.85)],cream,.3,'Local_toit')
for lo,hi in ((1.9,3.1),(3.35,4.95)):b.window('Fenetre belvedere','X',y0,lo,hi,7.9,8.85,alum,roofglass,-1)
for x,outward in ((a,-1),(c,1)):
 b.wall('Y',x-outward*.17,y0+.32,y1-.32,z0,z1,[(8.3,10.9,7.9,8.85)],cream,.3,'Local_toit');b.window('Baie cote belvedere','Y',x,8.3,10.9,7.9,8.85,alum,roofglass,outward)
b.wall('X',y1-.15,a,c,z0,z1,[],cream,.3,'Local_toit');b.box('Couverture belvedere',((a+c)/2,(y0+y1)/2,9.25),(4,4,.16),cream,'Local_toit')
# Big grey screen around rooftop plant.
b.box('Fond grille technique',(6.8,8.5,7.75),(2.9,1.8,1.45),steel,'Technique_toit')
for x in [5.38+j*.08 for j in range(36)]:b.box('Grille fine toiture',(x,7.57,7.75),(.022,.045,1.4),alum,'Technique_toit')
for z in [7.08+j*.08 for j in range(18)]:b.box('Traverse grille technique',(6.8,7.55,z),(2.9,.035,.018),alum,'Technique_toit')
# Air-conditioning units aligned on the right roof and on the rear wall.
for y in (3.5,5.3,7.1,8.9,10.7):
 b.box('Climatisation toit',(12.7,y,7.99),(1.1,1.1,.72),white,'Climatisation')
 for j in range(6):b.box('Grille climatiseur',(12.7-.44+j*.176,y-.57,7.99),(.035,.025,.52),steel,'Climatisation')
 b.box('Socle climatiseur',(12.7,y,7.63),(1.2,1.2,.12),steel,'Climatisation')
for x in (9,11,13):
 b.box('Climatisation arriere',(x,13.18,4.7),(1.1,.5,.8),white,'Climatisation')
 for i in range(6):b.box('Lame climatiseur arriere',(x-.45+i*.18,13.45,4.7),(.035,.025,.6),steel,'Climatisation')
# Two brick ventilation stacks, each with a pair of bent open hoods.
for x,y in ((14.0,3.8),(14.0,11.3)):
 b.box('Cheminee extraction',(x,y,8.9),(.72,.85,2.7),brick,'Cheminees')
 for z in (7.65,8.2,8.75,9.3,9.85,10.2):b.box('Cerclage cheminee',(x,y,z),(.76,.89,.045),strap,'Cheminees')
 for dx in (-.22,.22):
  xx=x+dx;b.rod('Tube vertical hotte',(xx,y,9.9),(xx,y,10.45),.15,steel,'Tubes_extraction',12)
  for i in range(8):
   a=i*math.pi/16;c=(i+1)*math.pi/16
   def p(t):return(xx,y-.3*(1-math.cos(t)),10.45+.3*math.sin(t))
   b.rod('Coude extraction',p(a),p(c),.15,dark,'Tubes_extraction',12)
  # Hollow-looking mouth with a dark inset and a small metal rim.
  yy=y-.3;zz=10.75
  b.rod('Bouche hotte',(xx,yy-.22,zz),(xx,yy,zz),.15,dark,'Tubes_extraction',12)
  for j in range(16):
   a=j*math.tau/16;c=(j+1)*math.tau/16;b.rod('Bord bouche hotte',(xx+.15*math.cos(a),yy-.23,zz+.15*math.sin(a)),(xx+.15*math.cos(c),yy-.23,zz+.15*math.sin(c)),.018,steel,'Tubes_extraction',6)
# Wooden pergola dining area beside the main facade.
for x in (-4.1,-.12):
 for y in (.0,6.5):b.box('Poteau pergola',(x,y,2.1),(.14,.14,4.0),wood,'Pergola')
for y in (-.05,6.55):b.box('Poutre pergola',(-2.1,y,4.1),(4.3,.18,.25),wood,'Pergola')
for x in (-4.1,-.12):b.box('Poutre laterale pergola',(x,3.25,4.1),(.18,6.85,.25),wood,'Pergola')
for i in range(26):b.box('Solive pergola',(-2.1,-.05+i*6.6/25,4.26),(4.4,.08,.075),wood,'Pergola')
# Rear outdoor technical cage is open wooden louver geometry.
for z in [.3+i*.115 for i in range(34)]:
 b.box('Lame cage arriere',(1.0,13.75,z),(3.1,.075,.05),wood,'Cage_bois')
 for x in (-.5,2.5):b.box('Lame retour cage',(x,12.75,z),(.075,2.0,.05),wood,'Cage_bois')
for x in (-.5,2.5):b.box('Montant cage',(x,13.75,2.15),(.1,.1,4),dark,'Cage_bois')
# Real external dining furniture under the pergola.
seat=mat('Assises restaurant',(108,83,47))
for y in (1.5,4.6):
 b.box('Table pergola',(-2.2,y,1.04),(1.1,.8,.09),wood,'Mobilier');b.rod('Pied table',(-2.2,y,.3),(-2.2,y,1.0),.035,dark,'Mobilier')
 for x in (-3.05,-1.3):
  b.box('Assise chaise',(x,y,.71),(.48,.48,.1),seat,'Mobilier');b.box('Dossier chaise',(x,y+.21,1.03),(.48,.07,.56),seat,'Mobilier')
  for dx in (-.18,.18):
   for dy in (-.18,.18):b.rod('Pied chaise',(x+dx,y+dy,.3),(x+dx,y+dy,.69),.016,dark,'Mobilier',6)
# Planters with small shrubs on the pergola front.
leaf=mat('Feuillage',(63,95,29));leaf2=mat('Feuillage clair',(98,122,46));pot=mat('Bacs brun',(73,61,41));rng=random.Random(13)
for x in (-3.7,-2.5,-1.3):
 b.box('Jardiniere pergola',(x,-.02,.53),(.85,.55,.5),pot,'Jardinieres')
 for i in range(22):
  a=i*2.399;r=.2+rng.random()*.15;tip=Vector((x+r*math.cos(a),-.02+r*math.sin(a),.9+rng.random()*.55));root=Vector((x,-.02,.8));mid=root.lerp(tip,.65);side=Vector((-math.sin(a),math.cos(a),0))*.07
  b.mesh('Feuille arbuste',[root,mid+side,tip,mid-side],[(0,1,2,3)],leaf if i%3 else leaf2,'Vegetation',.004)
# Source-matched wall lighting, drainpipes, small utility boxes and fascia spots.
for x in (.3,2.2,7.7,15.1):
 b.box('Applique facade',(x,-.19,3.18),(.10,.12,.13),dark,'Luminaires');b.box('Diffuseur applique',(x,-.23,3.09),(.065,.07,.04),warm,'Luminaires')
for x in (1.0,4.5,7.8,10.4,13.8):
 b.rod('Bras spot enseigne',(x,-.1,4.55),(x,-.45,4.55),.018,dark,'Luminaires');b.box('Spot enseigne',(x,-.45,4.49),(.08,.13,.07),dark,'Luminaires');b.box('Lumiere spot',(x,-.45,4.445),(.06,.1,.02),warm,'Luminaires')
for x in (.5,7.3,14.5):
 b.box('Applique arriere',(x,13.02,3.2),(.08,.12,.14),dark,'Luminaires');b.box('Diffuseur arriere',(x,13.1,3.15),(.05,.03,.06),warm,'Luminaires')
for x in (1.2,8.4,14.4):
 b.rod('Descente eau pluviale',(x,13.08,.3),(x,13.08,7.1),.025,white,'Tuyaux')
 for z in (1,3,5,6.8):b.box('Collier descente',(x,13.06,z),(.08,.08,.035),steel,'Tuyaux')
b.box('Coffret service',(10.5,13.05,2.4),(.32,.15,.4),white,'Service')
b.box('Socle batiment',(5.55,6.6,.02),(21.2,15.2,.2),stone,'Socle')
b.box('Plancher pergola',(-2.15,3.25,.24),(4.7,7.1,.22),stone,'Socle')
# Batch identical Solidify surfaces before export.
for group,obs in list(b.groups.items()):
 if len(obs)<2 or not all(len(o.modifiers)==1 and o.modifiers[0].type=='SOLIDIFY' for o in obs):continue
 if len({(o.modifiers[0].thickness,o.modifiers[0].offset) for o in obs})!=1:continue
 bpy.ops.object.select_all(action='DESELECT')
 for o in obs:o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();b.groups[group]=[bpy.context.object]
b.checks=[dict(name='vitrine_percee',origin=[5,-1,2],direction=[0,1,0],length=2,hit=False),dict(name='pilier_solide',origin=[.1,-1,2],direction=[0,1,0],length=2,hit=True)]
b.export([21.2,15.2,11.0],dict(direction=(1,-1.8,.50),detail=(8,0,2.5),detail_width=15),'Michwate Fes V2: recessed storefronts, timber fascia and pergola, French and Arabic source-traced dimensional lettering, stepped cream upper volumes with real shutter recesses, rooftop lookout, ventilation stacks, HVAC, service cage and planter terrace. Scale and hidden details estimated from multi-view reference.')
