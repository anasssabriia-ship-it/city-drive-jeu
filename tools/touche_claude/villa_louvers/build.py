"""Touche Claude: villa_louvers revisited (copy of tools/villa_louvers_v2/build.py).
Changes: whiter render / darker wood (recoloured textures), louver screen as a deep
cantilevered wooden box wrapping three sides, recessed ground floor under it,
stronger timber portal standing forward with a pergola roof, projecting white
frame around the upper left glazing, grey podium walls."""
import os,sys,math,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];os.environ['BUILDING_V2_OUTPUT_ROOT']=os.environ.get('VL_TMP','/tmp/claude-1000/-home-videtics/ce653a94-5ef2-4738-9c06-bb4ad78483c7/scratchpad/villa_louvers/build');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('villa_louvers');T=ROOT/'assets/image_models_20261027/buildings_3d_v2/villa_louvers/textures';T2=Path(__file__).resolve().parent/'textures'
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
white=b.mat('Enduit blanc fin',(1,1,1),.9,image=T2/'enduit.jpg');stone=b.mat('Pierre grise entree',(1,1,1),.85,image=T2/'pierre.jpg');deck=b.mat('Dallage terrasse',(1,1,1),.86,image=T2/'dallage.jpg');roof=b.mat('Couverture claire',(1,1,1),.6,.15,image=T2/'toiture.jpg');wood=b.mat('Bois brun fonce veine',(1,1,1),.6,image=T2/'bois.jpg');grey=mat('Beton gris podium',(188,188,186),.92);soffit=mat('Sous face bois sombre',(70,50,38),.7);dark=mat('Acier anthracite',(35,39,37),.4,.4);alum=mat('Aluminium garde corps',(128,145,142),.3,.65)
glass=b.mat('Verre clair des garde corps',(.32,.48,.48),.22,.08,alpha=.24);shadow=mat('Interieur sombre',(43,46,42));warm=mat('Diffuseurs chauds',(241,214,157),.45);leaf=mat('Feuillage vert',(63,97,29));leaf2=mat('Feuillage clair',(98,125,40));soil=mat('Terre jardiniere',(53,45,30));pot=mat('Bacs sombres',(64,65,59))
curtain=b.mat('Baies rideaux photographiques',(1,1,1),.61,.03,image=T/'rideaux.jpg');narrow=b.mat('Baie etroite photographique',(1,1,1),.6,.03,image=T/'vitre_etroite.jpg');lowglass=b.mat('Porte rez de jardin',(1,1,1),.64,image=T/'porte_basse.jpg')
for m in (curtain,narrow,lowglass):m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
# Raised left main volume, and double-height right volume behind the timber screen.
blocks=[(0,8.3,4,15,8.7),(8.3,16,1.2,12.5,9.6)];GY=2.3
for idx,(a,c,y0,y1,h) in enumerate(blocks):
 if idx==0:holes=[(1,3.1,.25,2.85),(4.1,7.65,.25,2.85),(1.0,7.55,3.7,6.45)]
 else:holes=[(9.1,12.6,.25,2.85),(13.1,15.4,.25,2.85),(9.1,15.35,3.8,8.75)]
 if idx==0:
  b.wall('X',y0+.15,a,c,.15,h,holes,white,.3)
 else:
  # Ground floor set back 1.1 m: the upper storeys and louver box cantilever over it.
  b.wall('X',GY+.15,a,c,.15,3.36,holes[:2],white,.3);b.wall('X',y0+.15,a,c,3.36,h,holes[2:],white,.3)
 for lo,hi,z0,z1 in holes:
  yy=GY if (idx==1 and z0<3) else y0
  b.window('Baie facade','X',yy,lo,hi,z0,z1,dark,curtain if z0>3 else lowglass,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',lo,hi,z0,z1)
 # Rear elevation windows for each storey.
 holes=[]
 for x in (a+.8,a+(c-a)*.57):
  for z in (.7,3.85,6.9):
   if z+1.65<h-.3:holes.append((x,x+1.15,z,z+1.65));b.window('Fenetre arriere','X',y1,x,x+1.15,z,z+1.65,dark,narrow,1);b.painted_uv(b.groups['Vitrages'][-1],'X',x,x+1.15,z,z+1.65)
 b.wall('X',y1-.15,a,c,.15,h,holes,white,.3)
 b.box('Dalle rez de chaussee',((a+c)/2,(y0+y1)/2,.10),(c-a-.16,y1-y0-.16,.2),deck,'Planchers')
 b.box('Toiture terrasse',((a+c)/2,(y0+y1)/2,h-.1),(c-a-.16,y1-y0-.16,.2),deck,'Toitures')
 # Deep floor plate and ceiling above the ground floor.
 b.box('Plancher etage',((a+c)/2,(y0+y1)/2,3.25),(c-a-.16,y1-y0-.16,.22),white,'Planchers')
# Outer lateral walls, each genuinely pierced by narrow windows.
for x,y0,y1,h,outward in ((0,4,15,8.7,-1),(16,1.2,12.5,9.6,1)):
 holes=[]
 for y in (y0+1.2,y0+4.2,y0+7.1):
  for z in (.8,4.0,6.9):
   if outward>0 and z<3 and y<2.6:continue  # under the cantilever, now an open porch
   if z+1.65<h-.25:
    holes.append((y,y+.9,z,z+1.65));b.window('Fenetre laterale','Y',x,y,y+.9,z,z+1.65,dark,narrow,outward);b.painted_uv(b.groups['Vitrages'][-1],'Y',y,y+.9,z,z+1.65)
 if outward>0:
  b.wall('Y',x-outward*.17,GY+.15,y1-.32,.15,3.36,[q for q in holes if q[2]<3 and q[0]>GY],white,.3)
  b.wall('Y',x-outward*.17,y0+.32,y1-.32,3.36,h,[q for q in holes if q[2]>3],white,.3)
 else:b.wall('Y',x-outward*.17,y0+.32,y1-.32,.15,h,holes,white,.3)
# Join the two volumes only where their exterior return remains visible.
b.wall('Y',8.15,GY,4,.15,3.36,[],white,.3);b.wall('Y',8.15,1.2,4,3.36,9.6,[(2.4,3.35,4,6.3)],white,.3)
# Thick white soffit edge marking the cantilever, and a slim recessed pier.
b.box('Rive dalle porte a faux',(12.15,1.2,3.2),(7.9,.3,.34),white,'Planchers');b.box('Sous face porte a faux',(12.15,1.75,3.06),(7.7,1.1,.04),soffit,'Planchers');b.box('Pilier en retrait',(12.85,2.1,1.6),(.35,.35,3.2),white,'Murs')
b.window('Fenetre retour central','Y',8.3,2.4,3.35,4,6.3,dark,narrow,1)
# White terrace box and parapets under the left balcony.
b.wall('X',.85,0,8.4,.15,3.15,[(5.4,7.65,.15,2.75)],white,.3,'Murs')
b.wall('Y',.15,1,4,.15,3.15,[],white,.3,'Murs')
b.wall('Y',8.25,1,4,.15,3.15,[],white,.3,'Murs')
b.window('Porte avant en retrait','X',.7,5.4,7.65,.15,2.75,dark,lowglass,-1)
b.painted_uv(b.groups['Vitrages'][-1],'X',5.4,7.65,.15,2.75)
b.rod('Poignee porte avant',(7.35,.58,1.0),(7.35,.58,1.6),.02,alum,'Poignees')
# Keep a real recessed door in the small forward return instead of a painted wall.
# The front terrace slab projects ahead of the upper windows.
b.box('Dalle balcon gauche',(4.2,2.3,3.35),(8.8,3.6,.26),white,'Balcons')
b.box('Jardiniere sous balcon',(2.8,.45,2.55),(5.6,.6,1.2),white,'Jardinieres')
b.box('Terre jardiniere balcon',(2.8,.45,3.16),(5.3,.45,.08),soil,'Jardinieres')
# Separate glazing sheets, posts, rails and standoffs.
def railing(a,c,z,height=1.05):
 A=Vector((*a,z));B=Vector((*c,z));length=(B-A).length;n=max(1,math.ceil(length/1.5));d=(B-A).normalized();off=Vector((-d.y,d.x,0))*.025
 for i in range(n+1):
  p=A.lerp(B,i/n);b.rod('Poteau inox balcon',p,p+Vector((0,0,height)),.022,alum,'Garde_corps')
 for i in range(n):
  p=A.lerp(B,i/n)+off;q=A.lerp(B,(i+1)/n)+off
  b.mesh('Panneau verre balcon',[p,q,q+Vector((0,0,height-.06)),p+Vector((0,0,height-.06))],[(0,1,2,3)],glass,'Verres_balcons',.012)
 b.rod('Main courante balcon',A+Vector((0,0,height)),B+Vector((0,0,height)),.025,alum,'Garde_corps')
railing((.1,.6),(8.5,.6),3.5);railing((8.5,.6),(8.5,3.7),3.5)
# Roof terraces have white lower parapets with glass above.
for a,c,y,z in ((.15,8.15,4.1,8.7),(8.5,15.85,1.35,9.6)):
 b.box('Acrotere toiture',((a+c)/2,y,z+.3),(c-a,.23,.6),white,'Acroteres')
 if a>1:railing((a,y),(c,y),z+.6,.65)
for x,y0,y1,z in ((.12,4.2,14.8,8.7),(15.88,1.5,12.3,9.6)):
 b.box('Acrotere lateral',(x,(y0+y1)/2,z+.3),(.24,y1-y0,.6),white,'Acroteres');railing((x,y0),(x,y1),z+.6,.65)
# Three long vertical timber portals articulate the left front.
# Plants are low-poly leaves and branches rather than billboards.
rng=random.Random(9)
def plant(x,y,z,scale=.7,tropical=False):
 for i in range(12 if tropical else 18):
  a=i*2.399;r=scale*(.4+rng.random()*.3);h=scale*(.5+rng.random());root=Vector((x,y,z));tip=Vector((x+r*math.cos(a),y+r*math.sin(a),z+h));mid=root.lerp(tip,.65)+Vector((0,0,scale*.3));side=Vector((-math.sin(a),math.cos(a),0))*scale*(.14 if tropical else .06)
  b.rod('Tige vegetale',root,mid,.009*scale,wood,'Vegetation',5)
  b.mesh('Feuille tropicale' if tropical else 'Feuille arbuste',[tuple(root.lerp(tip,.2)),tuple(mid+side),tuple(tip),tuple(mid-side)],[(0,1,2,3)],leaf if i%3 else leaf2,'Vegetation',.005)
def potted(x,y,z,scale=.7):
 b.box('Pot plante',(x,y,z+.23),(.5,.5,.46),pot,'Pots',.025);plant(x,y,z+.46,scale)
# Timber portal: thick posts standing forward on the terrace, a top beam above the
# roofline and a slatted pergola roof running back to the roof terrace.
for x in (.9,3.9,7.5):
 b.box('Montant bois double hauteur',(x,2.55,6.84),(.36,.45,6.72),wood,'Portiques_bois')
 b.box('Retour portique bois',(x,4.75,10.05),(.3,4.4,.3),wood,'Portiques_bois')
b.box('Traverse haute portique',(4.2,2.55,10.0),(7.3,.45,.4),wood,'Portiques_bois')
for i in range(11):b.box('Solive portique',(1.15+i*.62,4.75,10.27),(.1,4.6,.14),wood,'Portiques_bois')
# Projecting white frame around the upper left glazing (breaks the flat wall).
b.box('Cadre blanc saillant haut',(4.27,3.72,6.65),(7.15,.75,.4),white,'Murs')
for x in (.85,7.7):b.box('Cadre blanc saillant cote',(x,3.72,5.0),(.3,.75,3.1),white,'Murs')
b.box('Sous face cadre',(4.27,3.72,6.44),(6.55,.7,.03),soffit,'Murs')
# Louver screen: a deep wooden box cantilevered 1.9 m ahead of the first floor,
# wrapping the front, the right side and the left return, over a recessed ground floor.
X0,X1,YF,YB,Z0,Z1,YR=8.45,16.75,-.62,1.2,3.3,9.4,4.7
b.box('Caisson lames dessous',((X0+X1)/2,(YF+YB)/2,Z0+.08),(X1-X0+.1,YB-YF,.16),wood,'Brise_soleil')
b.box('Caisson lames dessus',((X0+X1)/2,(YF+YB)/2,Z1-.08),(X1-X0+.1,YB-YF,.16),wood,'Brise_soleil')
for z in (Z0+.08,Z1-.08):b.box('Caisson lames retour droit',(16.32,(YB+YR)/2,z),(.9,YR-YB,.16),wood,'Brise_soleil')
b.box('Sous face caisson',((X0+X1)/2,(YF+YB)/2,Z0-.005),(X1-X0,YB-YF-.1,.01),soffit,'Brise_soleil')
n=6
for i in range(n+1):
 x=X0+(X1-X0)*i/n;b.box('Ailette verticale caisson',(x,YF+.05,(Z0+Z1)/2),(.12,.3,Z1-Z0-.3),soffit,'Ossature_bois')
for y in (YF+.05,2.0,YR-.05):b.box('Ailette retour droit',(X1-.05,y,(Z0+Z1)/2),(.34,.09,Z1-Z0-.3),soffit,'Ossature_bois')
for y in (YF+.05,.55,YB):b.box('Ailette retour gauche',(X0+.03,y,(Z0+Z1)/2),(.2,.09,Z1-Z0-.3),soffit,'Ossature_bois')
k=0;z=Z0+.3
while z<Z1-.25:
 ob=b.box('Lame bois horizontale facade',((X0+X1)/2,YF+.12,z),(X1-X0,.15,.07),wood,'Brise_soleil');ob.rotation_euler.x=math.radians(-10)
 ob=b.box('Lame bois retour droit',(X1-.12,(YF+YR)/2,z),(.15,YR-YF,.07),wood,'Brise_soleil');ob.rotation_euler.y=math.radians(10)
 ob=b.box('Lame bois retour gauche',(X0+.08,(YF+YB)/2,z),(.15,YB-YF,.07),wood,'Brise_soleil');ob.rotation_euler.y=math.radians(-10)
 z+=.2
# Balconies inside the box: white slabs and glass railings seen between the blades.
b.box('Balcon interieur caisson',((X0+X1)/2,(YF+YB)/2,6.5),(X1-X0-.4,YB-YF-.3,.2),white,'Balcons')
for zz in (Z0+.16,6.6):railing((X0+.35,YF+.45),(X1-.4,YF+.45),zz);railing((X1-.4,YF+.45),(X1-.4,YR-.3),zz)
for x in (10.2,13.4,15.6):potted(x,.05,Z0+.16,.55)
b.box('Terrasse sous porte a faux',(12.4,(YF-.6+YB)/2,.06),(8.5,YB-YF+.6,.12),deck,'Planchers')
# Roof pavilion and half-barrel canopy, open at both ends.
b.wall('X',8.35,2.4,7.2,8.7,10.15,[(3,6.6,8.9,10.1)],white,.3,'Local_toit')
b.wall('X',13.65,2.4,7.2,8.7,10.15,[],white,.3,'Local_toit')
for x in (2.55,7.05):b.wall('Y',x,8.5,13.5,8.7,10.15,[],white,.3,'Local_toit')
b.window('Baie local toit','X',8.2,3,6.6,8.9,10.1,dark,curtain,-1)
verts=[];faces=[];N=48
for yy in (8,14):
 for i in range(N+1):
  a=math.pi*i/N;verts.append((4.8+2.8*math.cos(a),yy,10.1+1.75*math.sin(a)))
for i in range(N):faces.append((i,N+1+i,N+2+i,i+1))
ob=b.mesh('Couverture cintree',verts,faces,roof,'Toiture_courbe',.14)
for f in ob.data.polygons:f.use_smooth=True
for yy in (7.98,14.02):
 for i in range(N):
  a=math.pi*i/N;c=math.pi*(i+1)/N;b.rod('Rive cintree claire',(4.8+2.85*math.cos(a),yy,10.1+1.80*math.sin(a)),(4.8+2.85*math.cos(c),yy,10.1+1.80*math.sin(c)),.045,white,'Nervures_toit',8)
for j in range(9):
 yy=8+j*.75
 for i in range(24):
  a=math.pi*i/24;c=math.pi*(i+1)/24;b.rod('Nervure couverture',(4.8+2.81*math.cos(a),yy,10.1+1.77*math.sin(a)),(4.8+2.81*math.cos(c),yy,10.1+1.77*math.sin(c)),.018,alum,'Nervures_toit',6)
# Two pergolas, roof chimney, flue, satellite dish and terrace furniture.
def pergola(x,y,w,d,z):
 for dx in (-w/2,w/2):
  for dy in (-d/2,d/2):b.box('Poteau pergola',(x+dx,y+dy,z+1),(.12,.12,2),wood,'Pergolas')
 for dy in (-d/2,d/2):b.box('Poutre pergola',(x,y+dy,z+2),(w+.25,.18,.2),wood,'Pergolas')
 for i in range(10):b.box('Solive pergola',(x-w/2+i*w/9,y,z+2.1),(.12,d+.25,.16),wood,'Pergolas')
pergola(4.7,6.2,5.5,3.2,8.7);pergola(12.8,8.5,5,3.4,9.6)
b.box('Souche cheminee',(8,11.5,10.7),(.7,.8,2.1),white,'Cheminees');b.box('Chapeau cheminee',(8,11.5,11.84),(1.0,1.1,.16),roof,'Cheminees');b.box('Ouverture cheminee',(8,11.05,11.55),(.55,.03,.25),dark,'Cheminees')
b.rod('Mat antenne',(1.8,13,9),(1.8,13,12.4),.035,alum,'Antenne',8)
# Dish is a shallow concave paraboloid mesh, not a flat card.
verts=[(0,0,0)];faces=[]
for j in range(1,9):
 r=j*.11
 for i in range(32):a=i*math.tau/32;verts.append((r*math.cos(a),r*math.sin(a),.32*r*r))
for i in range(32):faces.append((0,1+i,1+(i+1)%32))
for j in range(7):
 for i in range(32):a=1+j*32+i;c=1+j*32+(i+1)%32;faces.append((a,c,c+32,a+32))
o=b.mesh('Parabole satellite',verts,faces,roof,'Parabole',.02);o.location=(1.8,11.6,10.3);o.rotation_euler=(math.radians(58),0,math.radians(-25));b.rod('Support parabole',(1.8,11.6,8.8),(1.8,11.6,10.2),.035,alum,'Parabole')
seat=mat('Coussins terrasse',(158,152,134))
for x,y,z in [(11,5,9.75),(14.3,5,9.75)]:
 b.box('Assise canape',(x,y,z+.35),(1.5,.8,.35),seat,'Mobilier');b.box('Dossier canape',(x,y+.35,z+.72),(1.5,.16,.65),seat,'Mobilier')
b.box('Table basse',(12.6,3.5,10.12),(1.7,.8,.12),wood,'Mobilier')
# Perimeter garden wall, pedestrian gate and stone entrance marker.
b.box('Mur limite gauche',(-1.45,6.65,1.25),(.3,18.7,2.5),grey,'Cloture');b.box('Mur fond',(8,16.1,1.2),(19,.3,2.4),grey,'Cloture')
b.box('Mur facade gauche',(1.55,-2.85,1.2),(5.7,.3,2.4),grey,'Cloture');b.box('Mur facade droit',(13,-2.85,.6),(8.6,.3,1.2),grey,'Cloture')
b.box('Pilier entree pierre',(4.72,-2.85,1.5),(.8,.65,3),stone,'Portail');b.box('Pilier entree blanc',(8.2,-2.85,1.5),(.35,.45,3),white,'Portail')
for z in (.18,2.52):b.box('Cadre portail',(6.45,-2.86,z),(2.65,.14,.12),dark,'Portail')
for i in range(32):b.box('Barreau portail',(5.15+i*2.55/31,-2.86,1.35),(.035,.10,2.3),dark,'Portail')
b.rod('Poignee portail',(7.57,-2.97,1.1),(7.57,-2.97,1.65),.02,alum,'Poignees')
# Recessed warm wall sconce on the stone gatepost and real downlight inserts.
b.box('Applique entree',(4.72,-3.2,1.95),(.17,.12,.5),dark,'Luminaires');b.box('Diffuseur applique',(4.72,-3.27,1.95),(.08,.02,.39),warm,'Luminaires')
for x,y,z in [(2,3.7,6.52),(5.8,3.7,6.52),(10,1.75,3.02),(14,1.75,3.02),(3.0,4.5,8.5)]:b.box('Spot encastre',(x,y,z),(.12,.12,.035),warm,'Luminaires')
for x in (.8,1.8,3.0,4.3,5.2):plant(x,.45,3.2,.5)
for x,y,z in [(1.6,3.6,3.5),(7,3.5,3.5),(10,2,9.65),(15,2,9.65),(14,10,9.65),(.5,12,8.75)]:potted(x,y,z)
for x in (10,10.8,11.6):plant(x,-1.8,.3,1.4,True)
b.box('Jardiniere tropicale',(10.8,-1.9,.18),(3,.7,.36),white,'Jardinieres')
b.box('Socle parcelle',(8,6.5,-.12),(20,20,.24),deck,'Socle')
b.checks=[dict(name='baie_gauche_percee',origin=[5,3,5],direction=[0,1,0],length=2,hit=False),dict(name='mur_gauche_solide',origin=[.3,3,5],direction=[0,1,0],length=2,hit=True)]
b.export([20,20,12.5],dict(direction=(-1,-1.6,.65),detail=(10,1.5,6),detail_width=13),'Modern villa V2: stepped white volumes, inset windows, timber louver screen, glazed terraces, tall wooden portals, curved roof canopy, rooftop pergolas, chimney, dish and garden wall. Scale and hidden construction details inferred from multi-view sheet.')
