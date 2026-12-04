import os,sys,math,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/all_new_models_v23');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('restaurant_gusto');T=b.out/'textures';ann=json.loads((b.out/'facade_annotations.json').read_text())
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
white=b.mat('Pierre claire photo',(1,1,1),.9,image=T/'pierre_claire.jpg');stone=b.mat('Pierre anthracite photo',(1,1,1),.93,image=T/'pierre_soubassement.jpg')
steel=mat('Acier anthracite',(35,37,35),.4,.4);silver=mat('Lisses inox',(129,128,115),.35,.6);dark=mat('Interieur sombre',(28,27,24));roof=mat('Toiture terrasse',(143,140,131));wood=mat('Lames bois brun',(80,61,42));red=mat('Enseigne bordeaux',(105,24,48),.45);pave=mat('Dallage terrasse',(150,144,131));leaf=mat('Feuillage',(54,89,22));pot=mat('Bacs noirs',(45,47,44));cushion=mat('Assises taupe',(128,122,110));lamp=mat('Diffuseur chaud',(244,195,104),.4)
# Three connected volumes with shallow setbacks and different roof levels.
blocks=[(0,24,0,8.8),(24,33,-.55,8.6),(33,46,.7,7.9)]
uppermats=[b.mat('Vitrage photo '+str(i),(1,1,1),.5,.03,image=T/('baie_haut_'+str(i)+'.jpg')) for i in range(1,5)]
centreglass=b.mat('Vitrage etage centre',(1,1,1),.5,image=T/'baie_centre.jpg')
frontglass=b.mat('Vitrines interieur photo',(1,1,1),.65,image=T/'vitrines.jpg');rightglass=b.mat('Vitrines droite photo',(1,1,1),.65,image=T/'vitrine_droite.jpg')
for m in uppermats+[centreglass,frontglass,rightglass]:m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
for bi,(a,c,y,h) in enumerate(blocks):
 base=.8;upperlow,upperhigh=(4.95,7.05) if bi==0 else ((4.8,6.85) if bi==1 else (4.65,6.5))
 count=8 if bi==0 else 3 if bi==1 else 6
 margin=.5;step=(c-a-2*margin)/count;holes=[]
 for i in range(count):
  x0,x1=ann['world_ranges'][i] if bi==0 else (a+margin+i*step,a+margin+(i+1)*step-.42);holes.append((x0,x1,upperlow,upperhigh))
  if bi==0:
   # Windows lean outward at the top; physical glass and mullions follow.
   verts=[(x0,y+.10,upperlow),(x1,y+.10,upperlow),(x1,y-.27,upperhigh),(x0,y-.27,upperhigh)]
   b.mesh('Vitrage incline',verts,[(0,1,2,3)],b.mat('Vitrage individuel '+str(i),(1,1,1),.55,.03,image=T/('baie_mesuree_'+str(i)+'.jpg')),'Vitrages',.025,uv=[(0,0),(1,0),(1,1),(0,1)])
   for j in range(4):b.rod('Cadre baie incline',verts[j],verts[(j+1)%4],.055,steel,'Huisseries',4)
   for xx in (x0-.065,x1+.065):
    b.mesh('Tableau incline pierre',[(xx-.10,y-.4,upperhigh+.04),(xx+.10,y-.4,upperhigh+.04),(xx+.10,y-.02,upperlow-.04),(xx-.10,y-.02,upperlow-.04)],[(0,1,2,3)],white,'Tableaux_inclines',.16)
  else:b.window('Baie etage','X',y,x0,x1,upperlow,upperhigh,steel,centreglass,-1)
 # Storefront openings, genuinely cut through the wall.
 n=7 if bi==0 else 3 if bi==1 else 5;step2=(c-a-.8)/n
 for i in range(n):
  x0=a+.4+i*step2;x1=x0+step2-.18;holes.append((x0,x1,base+.05,3.65))
  b.window('Vitrine restaurant','X',y,x0,x1,base+.05,3.65,steel,frontglass if bi<2 else rightglass,-1)
  ob=b.groups['Vitrages'][-1];b.painted_uv(ob,'X',a,c,base+.05,3.65)
  for z in (2.4,2.9,3.28):b.box('Traverse vitrine',((x0+x1)/2,y-.025,z),(x1-x0,.07,.045),steel,'Huisseries')
 b.wall('X',y+.15,a,c,base,h,holes,white)
 b.box('Plancher batiment',((a+c)/2,5.5,.74),(c-a,11,.14),pave,'Planchers')
 b.box('Dalle toiture terrasse',((a+c)/2,5.5,h-.1),(c-a,11,.2),roof,'Toitures')
 # Thin canopy band and overhanging limestone fascia.
 b.box('Avancee facade',((a+c)/2,y-.3,3.88),(c-a,.95,.38),white,'Avancees')
 b.box('Sous face bois',((a+c)/2,y-.6,3.68),(c-a,1.6,.09),wood,'Sous_faces')
 b.railing((a+.2,y+.1),(c-.2,y+.1),h+.02,silver,height=.85,horizontal=4)
 b.railing((a+.2,10.8),(c-.2,10.8),h+.02,silver,height=.85,horizontal=4)
 # Stone facade panels with discrete thin recessed joints.
 for x in [a+.25+j*1.6 for j in range(int((c-a)/1.6)+1)]:
  for lo,hi in [(7.2,h-.05)] if bi==0 else [(6.95,h-.05)]:
   if hi>lo:b.box('Joint pierre', (x,y-.002,(lo+hi)/2),(.012,.014,hi-lo),roof,'Joints_pierre')
 # Warm downlight inserts below the overhang.
 for x in [a+1+j*2.2 for j in range(int((c-a-1)/2.2))]:b.box('Spot sous marquise',(x,y-.9,3.62),(.11,.11,.035),lamp,'Eclairage')
# Side returns and rear openings; simpler hidden elevations.
for x,sgn in ((0,-1),(46,1)):
 holes=[]
 for y in (2,5,8):
  holes.append((y,y+1.5,4.8,6.5));b.window('Fenetre retour','Y',x,y,y+1.5,4.8,6.5,steel,centreglass,sgn)
 b.wall('Y',x-sgn*.15,.25,11,.8,8.8 if x==0 else 7.9,holes,white)
for a,c,y,h in blocks:
 holes=[]
 for x in range(int(a)+1,int(c)-1,3):holes.append((x,x+1.8,4.8,6.5));b.window('Fenetre arriere','X',11,x,x+1.8,4.8,6.5,steel,centreglass,1)
 b.wall('X',10.85,a+.2,c-.2,.8,h,holes,white)
# Finish the stepped side faces between the three modules.
for x,y0,y1,z0,z1 in [(24,-.55,0,.8,8.6),(33,-.55,.7,.8,8.6)]:b.wall('Y',x,y0,y1,z0,z1,[],white)
# Raised source lettering, traced into curves and extruded into geometry.
shapes=json.loads((b.out/'lettering.json').read_text())
def logo(name,x,y,z,w,h):
 curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='2D';curve.resolution_u=1;curve.fill_mode='BOTH';curve.extrude=.035;curve.bevel_depth=.008;curve.bevel_resolution=1
 for loop in shapes[name]:
  sp=curve.splines.new('POLY');sp.points.add(len(loop)-1)
  for p,(u,v) in zip(sp.points,loop):p.co=(u*w,v*h,0,1)
  sp.use_cyclic_u=True
 ob=bpy.data.objects.new(name,curve);bpy.context.collection.objects.link(ob);ob.location=(x,y,z);ob.rotation_euler=(math.pi/2,0,0);bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.convert(target='MESH');b.add(bpy.context.object,name,red,'Enseignes_3D');ob.select_set(False)
b.box('Panneau monogramme',(14,-.11,8.14),(3.2,.35,2.8),white,'Panneaux')
logo('monogramme',12.65,-.32,7.0,2.65,2.8);logo('enseigne',10.2,-.56,4.0,5.8,1.35)
# Terrace: limestone paving, dark stone retaining face, actual central steps.
b.box('Dalle terrasse',(23,-2,.52),(46,4.5,.54),pave,'Terrasses')
for a,c in ((0,28),(30.5,46)):
 ob=b.box('Soubassement pierre',((a+c)/2,-4.27,.4),(c-a,.23,.8),stone,'Soubassements');b.painted_uv(ob,'X',a,c,0,.8)
 b.railing((a+.1,-4.3),(c-.1,-4.3),.8,silver,height=1.05,horizontal=4)
for i in range(4):b.box('Marche terrasse',(29.25,-4.85+i*.28,.1+i*.18),(2.5,.3,.2),stone,'Escalier')
b.railing((.1,-4.2),(.1,-.3),.8,steel,height=1.05,horizontal=5)
# Wooden entrance screen and shutter slats on the right.
for a,c,y,z0,z1 in [(24.3,26.7,-.68,1.0,4.6),(37,40,.55,3.65,4.35),(41,43,.55,3.65,4.2)]:
 for z in [z0+i*.13 for i in range(int((z1-z0)/.13))]:b.box('Lame bois facade',((a+c)/2,y,z),(c-a,.09,.06),wood,'Lames_bois')
menu=b.mat('Menu photographique',(1,1,1),.8,image=T/'menu.jpg');b.box('Cadre menu',(23.3,-.2,2.3),(.72,.12,1.5),wood,'Menu')
b.mesh('Carte du menu',[(22.99,-.27,1.62),(23.61,-.27,1.62),(23.61,-.27,2.98),(22.99,-.27,2.98)],[(0,1,2,3)],menu,'Menu',uv=[(0,0),(1,0),(1,1),(0,1)])
# Roof pergolas, terrace tables and actual chairs.
def pergola(x,y,w,d,z):
 for dx in (-w/2,w/2):
  for dy in (-d/2,d/2):b.box('Montant pergola',(x+dx,y+dy,z+1.1),(.12,.12,2.2),steel,'Pergolas')
 for dy in (-d/2,d/2):b.box('Poutre pergola',(x,y+dy,z+2.2),(w+.35,.16,.18),steel,'Pergolas')
 for j in range(int(w/.45)+1):b.box('Lame pergola',(x-w/2+j*.45,y,z+2.35),(.14,d+.55,.12),wood,'Pergolas')
pergola(28.3,3,7,4,8.6);pergola(37.5,5.5,6,4,7.9)
def chair(x,y,z,angle=0):
 b.box('Assise fauteuil',(x,y,z+.46),(.52,.52,.13),cushion,'Mobilier',angle=angle)
 b.box('Dossier fauteuil',(x,y+.23,z+.78),(.52,.09,.58),cushion,'Mobilier',angle=angle)
 for dx in (-.21,.21):
  for dy in (-.21,.21):b.rod('Pied fauteuil',(x+dx,y+dy,z),(x+dx,y+dy,z+.45),.014,steel,'Mobilier',6)
def table(x,y,z):
 b.box('Plateau table',(x,y,z+.79),(.9,.7,.07),wood,'Mobilier',.02);b.rod('Pied table',(x,y,z),(x,y,z+.77),.035,steel,'Mobilier')
 for dx in (-.6,.6):chair(x+dx,y,z)
for x in (3,7,11,15,19,26,33,37,41):table(x,-2.8,.8)
for x in (26,29,35,38):table(x,3,8.65 if x<33 else 7.95)
# Potted plants: separate stems and leaves, avoiding photo cutout billboards.
def planter(x,y,z,sz=.6):
 b.box('Bac vegetal',(x,y,z+.4),(sz,sz,.8),pot,'Jardinieres',.025)
 for j in range(16):
  a=j*2.399;tip=(x+.43*math.cos(a),y+.43*math.sin(a),z+1+.55*(j%5)/5);root=(x,y,z+.75)
  b.rod('Tige plante',root,tip,.008,wood,'Vegetation',5)
  b.mesh('Feuille plante',[root,(tip[0]-.06,tip[1],tip[2]),(tip[0],tip[1],tip[2]+.16),(tip[0]+.06,tip[1],tip[2])],[(0,1,2,3)],leaf,'Vegetation',.004)
for x in (.8,5,12,18,22,26,31,35,39,44.5):planter(x,-3.4,.8)
for x in (26,31,35,39,44):planter(x,1,8.65 if x<33 else 7.95)
# Wall lights with separate metal caps and warm underside.
for x,y,z in [(5,0,4.5),(19,0,4.55),(22.5,0,4.55),(28,-.55,4.25),(35,.7,4.15),(39,.7,4.15),(43,.7,4.15)]:
 b.box('Applique murale',(x,y-.16,z),(.4,.25,.22),steel,'Eclairage');b.box('Lumiere applique',(x,y-.2,z-.13),(.3,.18,.035),lamp,'Eclairage')
b.checks=[dict(name='baie_etage_percee',origin=[1,-1,6],direction=[0,1,0],length=2,hit=False),dict(name='mur_solide',origin=[.1,-1,6],direction=[0,1,0],length=2,hit=True)]
b.export([46,15.5,11.0],dict(direction=(-.8,-2,.48),detail=(14,-1,4),detail_width=23),'Restaurant Gusto V2: limestone volumes, inclined real glazing, inset storefronts, source-traced raised lettering, stone terrace, stairs, railings, rooftop pergolas and furniture. Rear, scale and hidden details estimated from a single view.')
