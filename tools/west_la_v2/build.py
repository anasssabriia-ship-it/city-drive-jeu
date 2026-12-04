"""West L.A restaurant and Auto Nejma showroom, architectural V2."""
import sys,os,math,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/image_models_20261027/buildings_3d_v2');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('west_la_complex');T=b.out/'textures';owner='R';original_add=b.add
def owned_add(obj,name,material,group):return original_add(obj,name,material,owner+'_'+group)
b.add=owned_add
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
brick=b.mat('Brique rouge brun',(1,1,1),.9,image=T/'briques.jpg');concrete=b.mat('Beton pierre claire',(1,1,1),.9,image=T/'beton.jpg');metal=b.mat('Aluminium argente',(1,1,1),.35,.55,image=T/'metal.jpg');deck=b.mat('Toiture gravier',(1,1,1),.95,image=T/'toiture.jpg');wood=b.mat('Bois restaurant',(1,1,1),.72,image=T/'bois.jpg');black=mat('Structure acier noir',(25,28,27),.42,.4);bronze=mat('Lames bronze clair',(117,110,90),.4,.55);cream=mat('Enduit creme',(214,208,191));dark=mat('Facade Auto Nejma bleu nuit',(20,33,41),.58,.12);chrome=mat('Chrome etoile',(179,190,192),.22,.85);white=mat('Lettres blanches',(235,232,216),.45);soil=mat('Terre',(48,41,26));leaf=mat('Feuillage',(45,83,27));leaf2=mat('Feuillage clair',(80,113,36));glass=b.mat('Garde corps vitres',(.25,.41,.40),.24,.12,alpha=.26)
restglass=b.mat('Restaurant vitrines photo',(1,1,1),.62,.03,image=T/'restaurant_vitrines.jpg');upperglass=b.mat('Vitrages etage',(1,1,1),.57,.03,image=T/'restaurant_etage.jpg');showglass=b.mat('Vitrages Auto Nejma',(1,1,1),.58,.03,image=T/'showroom_vitrines.jpg');showupper=b.mat('Vitrages showroom haut',(1,1,1),.62,.03,image=T/'showroom_haut.jpg')
for m in (restglass,upperglass,showglass,showupper):m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
orange=mat('Lettres WEST orange',(255,112,30),.5);orange.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(*lin((255,90,12)),1);orange.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=2.2
bulb=mat('Ampoules chaudes',(255,196,106),.4);bulb.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(*lin((255,154,50)),1);bulb.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=2.8
# The restaurant sits on a raised brick terrace.
b.box('Socle restaurant',(11,13,.25),(25,29,.5),concrete,'Socle')
b.box('Plancher terrasse',(11,11,1.15),(24,25,.5),wood,'Terrasses')
b.box('Soubassement briques',(11,-1.1,.65),(24,.4,1.3),brick,'Soubassements')
for x in (-1,23):b.box('Retour soubassement',(x,11,.65),(.35,24.3,1.3),brick,'Soubassements')
# Two storefront storeys, with actual cut-through walls and inset glass.
for y,z0,z1 in ((3.2,1.45,4.65),(5.0,5.1,7.75)):
 holes=[]
 for i in range(6):
  a=.5+i*3.5;c=a+3.15;holes.append((a,c,z0,z1));b.window('Baie restaurant','X',y,a,c,z0,z1,black,restglass if z0<2 else upperglass,-1);b.painted_uv(b.groups['R_Vitrages'][-1],'X',.5,21.15,z0,z1)
 b.wall('X',y+.16,0,22,z0-.2,z1+.35,holes,black,.32)
for x,outward in ((0,-1),(22,1)):
 holes=[]
 for y in (7,11.5,16,20):
  for z in (1.45,5.1):
   holes.append((y,y+3.8,z,z+2.65));b.window('Baie laterale restaurant','Y',x,y,y+3.8,z,z+2.65,black,restglass,outward);b.painted_uv(b.groups['R_Vitrages'][-1],'Y',y,y+3.8,z,z+2.65)
 b.wall('Y',x-outward*.17,5.35,24.5,1.2,8.1,holes,black,.32)
b.wall('X',24.35,.3,21.7,1.2,8.1,[],brick,.3)
for z in (4.88,8.0):b.box('Dalle restaurant',(11,14,z),(21.8,19.7,.22),black,'Planchers')
# Cantilever canopy and the continuous row of warm bulbs.
b.box('Grande marquise',(11,2.2,4.9),(24,3,.22),black,'Marquises')
b.box('Marquise retour',(23,10,4.9),(2,13,.22),black,'Marquises')
for x in [i*.24-.5 for i in range(97)]:b.box('Ampoule marquise',(x,.66,4.75),(.075,.075,.18),bulb,'Eclairage')
for y in [3.4+i*.24 for i in range(55)]:b.box('Ampoule marquise retour',(24.02,y,4.75),(.075,.075,.18),bulb,'Eclairage')
for x in (.1,5.5,11,16.5,22):b.box('Poteau terrasse',(x,2.75,3),(.13,.13,3.5),black,'Structure_terrasses')
b.railing((-.6,-.3),(22.7,-.3),1.4,black,height=1,horizontal=3)
b.railing((22.7,-.3),(22.7,13.5),1.4,black,height=1,horizontal=3)
# Upper black glazed corner with orange dimensional signs.
b.box('Bandeau noir etage',(11,4.8,7.9),(22.5,.5,.38),black,'Bandeaux')
b.text('WEST L.A principal','WEST L.A',(13.1,4.75,6.65),1.18,orange,'Enseignes')
b.text('CAFE RESTAURANT','CAFE & RESTAURANT',(13.1,4.73,5.77),.31,orange,'Enseignes')
b.text('WEST L.A retour','WEST L.A',(22.23,10.9,6.65),1.12,orange,'Enseignes',side=True)
b.text('CAFE retour','CAFE & RESTAURANT',(22.25,10.9,5.78),.30,orange,'Enseignes',side=True)
# Brick upper apartments, stepped pillars and terrace parapets.
upperholes=[(1.1,4.8,8.55,11.6),(6.1,10.2,8.55,11.6),(11.7,16.1,8.55,11.6),(17.6,20.7,8.55,11.6)]
b.wall('X',8.15,0,22,8.1,12.7,upperholes,brick,.3)
for a,c,z0,z1 in upperholes:
 b.window('Baie appartements','X',8,a,c,z0,z1,black,upperglass,-1);b.painted_uv(b.groups['R_Vitrages'][-1],'X',a,c,z0,z1)
for x,sgn in ((0,-1),(22,1)):
 holes=[]
 for y in (10,15,20):holes.append((y,y+2.3,8.6,11.5));b.window('Baie haute laterale','Y',x,y,y+2.3,8.6,11.5,black,upperglass,sgn)
 b.wall('Y',x-sgn*.17,8.35,24.15,8.1,12.7,holes,brick,.3)
b.wall('X',24.15,.3,21.7,8.1,12.7,[],brick,.3)
for x,w,h in [(1.1,1.3,13.7),(6.0,1.2,13.5),(11.3,1.25,14.0),(17.0,1.2,13.6),(21,1.5,13.0)]:
 b.box('Pilier brique saillant',(x,7.9,(8.1+h)/2),(w,.65,h-8.1),brick,'Briques_etage')
 b.box('Chaperon pilier',(x,7.9,h+.07),(w+.2,.85,.14),cream,'Briques_etage')
b.box('Toit restaurant',(11,16.2,12.65),(21.7,15.7,.2),deck,'Toiture')
for x in (1,5,9,13,17,21):
 b.box('Acrotere toiture',(x,24,13.3),(3.5,.4,1.25),cream,'Acroteres')
for x,y in [(3,19),(8,20),(15,18),(19,22)]:
 b.box('Machine toiture',(x,y,13.2),(1.8,1.2,.9),cream,'Equipements_toiture')
 b.box('Grille machine',(x,y-.62,13.25),(1.5,.04,.6),black,'Equipements_toiture')
# Stepped cream rooftop service volumes visible on the contact sheet.
for x,y,w,d,h in [(3.5,18,3.2,3.8,1.35),(8.5,18,4.1,3.4,1.1),(14,19,3.7,2.8,1.6),(19,21,2.5,2,1.0)]:
 b.box('Volume blanc toiture',(x,y,12.8+h/2),(w,d,h),cream,'Volumes_toiture')
 b.box('Couvertine volume toiture',(x,y,12.8+h+.05),(w+.12,d+.12,.1),metal,'Volumes_toiture')
# Glazed railings and rooftop canopy; lower dining terrace furniture.
def glassrail(a,c,z):
 b.railing(a,c,z,black,height=1.0,horizontal=1)
 A=Vector((*a,z+.05));B=Vector((*c,z+.05));b.mesh('Garde corps verre',[A,B,B+Vector((0,0,.9)),A+Vector((0,0,.9))],[(0,1,2,3)],glass,'Verres_balcons',.012)
glassrail((.1,5.2),(21.9,5.2),8.15);glassrail((21.9,5.2),(21.9,18),8.15)
for x,y,z,r in [(3,5.7,8.2,2.4),(7,5.7,8.2,2.2),(22.3,17,5.0,2.2)]:b.umbrella(x,y,z,r,wood,black,square=True)
seat=mat('Fauteuils sombres',(65,57,43))
def table(x,y,z):
 b.box('Plateau table',(x,y,z+.75),(.75,.75,.08),wood,'Mobilier');b.rod('Pied table',(x,y,z),(x,y,z+.72),.045,black,'Mobilier')
 for dx in (-.65,.65):
  b.box('Assise fauteuil',(x+dx,y,z+.4),(.45,.5,.12),seat,'Mobilier');b.box('Dossier fauteuil',(x+dx,y+.2,z+.73),(.45,.07,.55),seat,'Mobilier')
for x in (2,5.5,9,12.5,16,19.5):table(x,1.1,1.4)
for x in (2.5,6,10,14):table(x,6.4,8.15)
# Restaurant windows have external black arched frames on the terrace side.
for x in (3,7):
 for i in range(20):
  a=math.pi*i/20;c=math.pi*(i+1)/20;b.rod('Arc baie terrasse',(x+1.6*math.cos(a),5.0,6+1.5*math.sin(a)),(x+1.6*math.cos(c),5.0,6+1.5*math.sin(c)),.055,black,'Arcs_terrasse')
print('STAGE restaurant complete',flush=True)
# Stadium-shaped showroom, with rounded front and rear ends.
owner='S';CX=44.5;L,R=31,58;FY,BY=10,28;RX=13.5;FRY,BRY=10,8
contour=[]
for i in range(49):
 a=math.pi+i*math.pi/48;contour.append((CX+RX*math.cos(a),FY+FRY*math.sin(a)))
for i in range(1,13):contour.append((R,FY+(BY-FY)*i/12))
for i in range(1,49):
 a=math.pi*i/48;contour.append((CX+RX*math.cos(a),BY+BRY*math.sin(a)))
for i in range(1,12):contour.append((L,BY-(BY-FY)*i/12))
N=len(contour)
for i in range(N):
 j=(i+1)%N;A=contour[i];B=contour[j];front=i<48
 def strip(name,z0,z1,m,g):return b.mesh(name,[(A[0],A[1],z0),(B[0],B[1],z0),(B[0],B[1],z1),(A[0],A[1],z1)],[(0,1,2,3)],m,g,.06,uv=[(i/48 if front else (i-48)/(N-48),0),((i+1)/48 if front else (i+1-48)/(N-48),0),((i+1)/48 if front else (i+1-48)/(N-48),1),(i/48 if front else (i-48)/(N-48),1)])
 # Genuine glazed lower envelope with independent frames.
 ob=strip('Vitrage showroom courbe',.25,4.25,showglass,'Vitrages_courbes')
 if ob.data.uv_layers.active is None:
  uv=ob.data.uv_layers.new(name='UVMap')
  for k,co in enumerate([(i/N,0),(j/N,0),(j/N,1),(i/N,1)]):uv.data[k].uv=co
 if i%2==0:b.rod('Montant showroom',(A[0],A[1],.2),(A[0],A[1],4.3),.055,black,'Ossature')
 b.rod('Traverse vitrine basse',(A[0],A[1],4.28),(B[0],B[1],4.28),.065,black,'Ossature')
 # Lower silver fascia rises into a swooping solid tail at the right front.
 swoop=0
 if front:swoop=3.4*(max(0,(i/48-.60)/.40)**2)
 low=4.85+swoop
 strip('Bandeau bas metallique',4.25,low,metal,'Habillage_argente')
 strip('Vitrage etage showroom',low,9.4,showupper,'Vitrages_etage')
 strip('Bandeau haut metallique',9.4,10.45,metal,'Habillage_argente')
 # The horizontal screen is an open lattice following the curved facade.
 for row in range(27):
  z=5.02+row*.16
  if z<low+.03:continue
  # Offset away from facade to avoid baked/physical surfaces intersecting.
  mid=Vector(((A[0]+B[0])/2,(A[1]+B[1])/2,0));normal=Vector((B[1]-A[1],A[0]-B[0],0)).normalized()*.12
  aa=Vector((A[0],A[1],z))+normal;bb=Vector((B[0],B[1],z))+normal;b.rod('Lame horizontale aluminium',aa,bb,.028,bronze,'Brise_soleil',5)
 if i%4==0:b.rod('Montant ecran',(A[0],A[1],low),(A[0],A[1],9.4),.04,black,'Ossature')
# Roof and upper terrace glass railing follow the entire outline.
b.mesh('Dalle toit showroom',[(x,y,10.4) for x,y in contour],[tuple(range(N))],deck,'Toiture',.25)
b.mesh('Plancher showroom',[(x,y,.1) for x,y in contour],[tuple(range(N))],concrete,'Planchers',.2)
for i in range(N):
 A=contour[i];B=contour[(i+1)%N]
 if i%4==0:b.rod('Poteau verre toit',(A[0],A[1],10.48),(A[0],A[1],11.25),.025,chrome,'Garde_corps')
 b.mesh('Verre peripherique toit',[(A[0],A[1],10.48),(B[0],B[1],10.48),(B[0],B[1],11.25),(A[0],A[1],11.25)],[(0,1,2,3)],glass,'Verres_toit',.008)
# Dark lower fascia and two clear framed doors at the main entrance.
for i in range(48):
 A=contour[i];B=contour[i+1];b.rod('Bandeau noir entree',(A[0],A[1],4.26),(B[0],B[1],4.26),.19,dark,'Bandeau_noir',6)
for x in (42.5,44.5,46.5):b.box('Dormant porte showroom',(x,10-10*math.sqrt(1-((x-44.5)/13.5)**2)-.07,1.65),(.06,.12,3.0),chrome,'Portes')
b.box('Traverse porte showroom',(44.5,-.02,3.15),(4.06,.12,.07),chrome,'Portes')
for x in (44.3,44.7):b.rod('Poignee showroom',(x,-.13,1.05),(x,-.13,1.85),.02,chrome,'Poignees')
b.box('Plaque Auto Nejma',(54.1,2.8,4.85),(3.3,.18,.9),dark,'Enseignes',angle=.72)
b.text('Auto Nejma facade','Auto Nejma',(54.18,2.71,4.85),.48,white,'Enseignes',angle=.72)
# Rooftop pergola and round canopy.
for x in (35,54):
 for y in (12,29):b.box('Poteau pergola showroom',(x,y,11.55),(.11,.11,2.2),black,'Pergola_toit')
for y in (12,29):b.box('Poutre pergola showroom',(44.5,y,12.7),(19.5,.16,.16),black,'Pergola_toit')
for j in range(22):b.box('Solive pergola showroom',(35+j*19/21,20.5,12.8),(.52,17.8,.1),wood,'Pergola_toit')
for i in range(48):
 a=math.tau*i/48;c=math.tau*(i+1)/48
 b.mesh('Toit circulaire salon',[(39,9,12.6),(39+4*math.cos(a),9+3*math.sin(a),11.8),(39+4*math.cos(c),9+3*math.sin(c),11.8)],[(0,1,2)],metal,'Auvent_rond',.05)
# The circular canopy is supported by columns, with radial underside ribs.
b.rod('Support auvent circulaire',(39,9,10.45),(39,9,12.55),.09,black,'Auvent_rond')
for dx,dy in ((-2.3,-1.6),(2.3,-1.6),(-2.3,1.6),(2.3,1.6)):
 b.rod('Poteau auvent rond',(39+dx,9+dy,10.45),(39+dx,9+dy,11.83),.055,black,'Auvent_rond')
for i in range(12):
 a=i*math.tau/12;b.rod('Nervure auvent rond',(39,9,12.52),(39+3.95*math.cos(a),9+2.95*math.sin(a),11.76),.04,black,'Auvent_rond')
# Mercedes three-pointed star, modelled as chrome spokes and circular tube.
def mercedes(x,y,z,r,group):
 for i in range(64):
  a=math.tau*i/64;c=math.tau*(i+1)/64;b.rod('Cercle etoile',(x+r*math.sin(a),y,z+r*math.cos(a)),(x+r*math.sin(c),y,z+r*math.cos(c)),r*.035,chrome,group,8)
 for i in range(3):
  a=i*math.tau/3;tip=Vector((x+r*.94*math.sin(a),y-.025,z+r*.94*math.cos(a)));side=Vector((math.cos(a),0,-math.sin(a)))*r*.12
  b.mesh('Branche etoile',[(x,y-.05,z),tuple(Vector((x,y,z))+side),tuple(tip),tuple(Vector((x,y,z))-side)],[(0,1,2),(0,2,3)],chrome,group,.035)
b.rod('Mat etoile toit',(33.8,4.5,10.4),(33.8,4.5,13.1),.14,chrome,'Etoile_toit');mercedes(33.8,4.5,14.7,1.65,'Etoile_toit')
# Freestanding front pylon.
b.box('Totem Auto Nejma',(37.5,-2.0,4.6),(2.5,.5,8.5),black,'Totem')
for x in (36.22,38.78):b.box('Cadre totem',(x,-2.27,4.6),(.06,.07,8.6),chrome,'Totem')
mercedes(37.5,-2.29,7.3,.65,'Totem')
b.text('Auto Nejma totem','Auto Nejma',(37.5,-2.3,1.8),.33,white,'Totem')
b.box('Socle showroom',(44.5,17.5,-.17),(30,40,.34),concrete,'Socle')
# Small roof technical units on the rear side.
for x,y in ((37,30),(48,29),(53,24)):
 b.box('Machine toit showroom',(x,y,10.85),(2,1.3,.8),metal,'Equipements_toiture')
 for j in range(6):b.box('Lame machine',(x-.8+j*.32,y-.67,10.85),(.06,.03,.55),black,'Equipements_toiture')
print('STAGE showroom complete',flush=True)
# Gardens and simple 3D shrubs assigned to each building, for separate exports.
rng=random.Random(12)
def shrub(x,y,z,s=.55):
 for i in range(10):
  a=i*2.399;tip=Vector((x+s*.55*math.cos(a),y+s*.55*math.sin(a),z+s*(.5+rng.random()*.5)));root=Vector((x,y,z));mid=root.lerp(tip,.6);side=Vector((-math.sin(a),math.cos(a),0))*s*.14
  b.mesh('Feuille jardin',[root,mid+side,tip,mid-side],[(0,1,2,3)],leaf if i%3 else leaf2,'Vegetation',.004)
def palm(x,y,z,h):
 b.rod('Tronc palmier',(x,y,z),(x+.12,y,z+h),.13,wood,'Palmiers',8)
 for i in range(11):
  a=i*math.tau/11;root=Vector((x+.12,y,z+h));end=Vector((x+1.6*math.cos(a),y+1.6*math.sin(a),z+h-.45));mid=root.lerp(end,.5)+Vector((0,0,.45));side=Vector((-math.sin(a),math.cos(a),0))*.22
  b.mesh('Palme',[root,mid+side,end,mid-side],[(0,1,2,3)],leaf,'Palmiers',.008)
owner='R'
for a,c in ((-1,9),(12,23)):
 b.box('Jardiniere brique',((a+c)/2,-1.8,.65),(c-a,1.0,1.3),brick,'Jardins')
 for i in range(int((c-a)/.55)):shrub(a+.3+i*.55,-1.8,1.3,.7)
for x in (1,4,7,13,16,19,22):
 shrub(x,-.7,1.5,1.3);b.box('Applique brique',(x,-2.33,.65),(.15,.04,.28),bulb,'Eclairage')
for x,y,h in ((-1,12,7),(3,24,8),(19,25,9)):palm(x,y,0,h)
for x,y,z in ((2,5.5,8.2),(19,5.5,8.2),(22.5,18,5.2),(4,19,13)):shrub(x,y,z,.9)
for x in (2,5,8,13,16,20):
 verts=[];faces=[]
 for z,r in [(1.45,.18),(2.0,.42),(2.6,.29),(3.3,.05)]:
  for j in range(9):a=j*math.tau/9;verts.append((x+r*math.cos(a),-.65+r*math.sin(a),z))
 for k in range(3):
  for j in range(9):a=k*9+j;c=k*9+(j+1)%9;faces.append((a,c,c+9,a+9))
 b.mesh('Arbuste persistant',verts,faces,leaf,'Vegetation')
owner='S'
for i in range(42):
 a=math.pi+i*math.pi/41;x=CX+15.4*math.cos(a);y=10+12.0*math.sin(a)
 shrub(x,y,.35,.7)
 if i<41:
  c=math.pi+(i+1)*math.pi/41;A=(x,y);B=(CX+15.4*math.cos(c),10+12*math.sin(c));b.beam('Muret jardin showroom',(*A,.32),(*B,.32),.25,.64,concrete,'Jardins')
for x,y in ((31,3),(58,7),(58,24)):palm(x,y,0,4.5)
# Common separation wall and descending drive between buildings.
owner='C'
b.mesh('Mur separation montant',[(26.82,-.5,0),(27.18,-.5,0),(27.18,30.5,0),(26.82,30.5,0),(26.82,-.5,1.2),(27.18,-.5,1.2),(27.18,30.5,7.2),(26.82,30.5,7.2)],[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],concrete,'Mur_central')
b.box('Socle central',(26.75,15,-.15),(5.3,32,.3),concrete,'Socle')
for y in (2,6,10,14,18):b.box('Applique separation',(27.2,y,1.4),(.045,.12,.25),bulb,'Eclairage')
# Validate walls using restaurant openings; showroom envelope is separately grouped.
b.checks=[dict(name='baie_restaurant_percee',origin=[2,2,3],direction=[0,1,0],length=2,hit=False),dict(name='trumeau_restaurant_solide',origin=[.1,2,3],direction=[0,1,0],length=2,hit=True)]
# Join disjoint panels with identical solidify settings before applying the
# modifier once. This preserves each panel's thickness and UVs while avoiding
# hundreds of dependency-graph updates during export.
for group,obs in list(b.groups.items()):
 if len(obs)<2 or not all(len(o.modifiers)==1 and o.modifiers[0].type=='SOLIDIFY' for o in obs):continue
 signatures={(o.modifiers[0].thickness,o.modifiers[0].offset) for o in obs}
 if len(signatures)!=1:continue
 bpy.ops.object.select_all(action='DESELECT')
 for o in obs:o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();b.groups[group]=[bpy.context.object]
print('STAGE export',len(bpy.context.scene.objects),'objects',flush=True)
b.export([64,43,16.5],dict(direction=(.7,-1.8,.65),detail=(31,5,6),detail_width=55),'West L.A complex V2: brick restaurant with glazed terraces, dimensional orange signs and warm bulbs; curved Auto Nejma showroom with real horizontal louver screen, silver swooping fascia and modelled three-pointed emblems. Dimensions, landscaping and hidden details inferred from the multi-view sheet.')
# Independent copies are centred at their own local origins for easy Godot placement.
parts=[]
for prefix,key,origin in [('R_','west_la_restaurant',Vector((11,12,0))),('S_','auto_nejma_showroom',Vector((44.5,18,0)))]:
 bpy.ops.object.select_all(action='DESELECT');objects=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(prefix)]
 for o in objects:o.select_set(True);o.location-=origin
 path=b.out/(key+'_v2.glb');bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_apply=True,export_yup=True)
 for o in objects:o.location+=origin
 parts.append(dict(file=path.name,origin_original=list(origin)))
(b.out/'parts.json').write_text(json.dumps(parts,indent=2)+'\n')
