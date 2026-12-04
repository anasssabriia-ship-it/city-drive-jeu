"""Mediatheque Hassan II complex, V2 reconstruction from the contact sheet."""
import sys,os,math,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/image_models_20261027/buildings_3d_v2');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('mediatheque_hassan_ii');T=b.out/'textures';rng=random.Random(19)
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
cream=b.mat('Enduit ivoire',(1,1,1),.91,image=T/'enduit.jpg');carved=b.mat('Pierre ocre sculptee',(1,1,1),.85,image=T/'pierre_sculptee.jpg');roof=b.mat('Toiture claire',(1,1,1),.95,image=T/'toit.jpg');pave=b.mat('Dallage etoile',(1,1,1),.93,image=T/'dallage_etoile.jpg');mosaic=b.mat('Parvis mosaique photographique',(1,1,1),.92,image=T/'mosaique_parvis.jpg');glass=b.mat('Verre sombre de la reference',(1,1,1),.56,.04,image=T/'verre_tour.jpg');glass.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
frame=mat('Menuiserie bronze',(88,78,54),.4,.45);gold=mat('Laiton ancien',(137,113,57),.4,.6);dark=mat('Inscriptions sombres',(55,53,44));water=mat('Eau des bassins',(41,77,65),.3,.15);grass=mat('Pelouses',(75,105,46));soil=mat('Terre',(70,57,37));leaf=mat('Feuillage vert',(45,82,35));leaf2=mat('Feuillage clair',(82,110,42));trunk=mat('Troncs',(112,88,53));metal=mat('Ferronneries gris vert',(79,91,83),.46,.4);white=mat('Pierre claire des bordures',(211,201,175));grid=b.mat('Verrieres quadrillees',(1,1,1),.48,.22,image=T/'verriere_quadrillee.jpg');frise=b.mat('Frise zellige',(1,1,1),.82,image=T/'frise_zellige.jpg')
# Geometric horseshoe/pointed arches; rectangular wall cuts are filled to the curve.
def arch_points(cx,r,zspring,rise,n=14):
 right=[]
 for i in range(n+1):
  t=i/n;u=1-t;x=r*(.88*u*u*u+3*1.35*u*u*t+3*.55*u*t*t);z=zspring+rise*(3*.32*u*u*t+3*.85*u*t*t+t*t*t);right.append((cx+x,z))
 return right+[(2*cx-x,z) for x,z in reversed(right[:-1])]
def portal(axis,fixed,cx,width,z0,spring,rise,outward=-1,glazed=False,ornate=False):
 r=width/2;top=spring+rise;outer=1.065*r;path=arch_points(cx,r,spring,rise);inner=fixed-outward*.30
 def co(u,z,depth):return (u,depth,z) if axis=='X' else (depth,u,z)
 # Side spandrels follow each ascending half of the arch, leaving an open passage.
 right=path[:15];verts=[];faces=[]
 for sg in (1,-1):
  boundary=[(cx+sg*.88*r,z0)]+[(cx+sg*(u-cx),z) for u,z in right]
  for (u1,z1),(u2,z2) in zip(boundary,boundary[1:]):
   k=len(verts);side=cx+sg*outer;verts.extend([co(u1,z1,fixed),co(side,z1,fixed),co(side,z2,fixed),co(u2,z2,fixed)])
   face=(k,k+1,k+2,k+3)
   if (axis=='X' and sg != -outward) or (axis=='Y' and sg != outward):face=tuple(reversed(face))
   faces.append(face)
 b.mesh('Ecoincons arc outrepassé',verts,faces,cream,'Ecoincons',.5)
 # Door/window behind the actual cut; arcade bays deliberately remain open.
 if glazed:
  poly=[(cx-.88*r,z0),(cx+.88*r,z0)]+path
  b.mesh('Vitrage cintre en retrait',[co(u,z,inner) for u,z in poly],[tuple(range(len(poly)))],glass,'Vitrages_arques',.025,uv=[((u-(cx-outer))/(2*outer),(z-z0)/(top-z0)) for u,z in poly])
  for zz in (z0+(spring-z0)*.48,spring):b.rod('Traverse bronze baie',co(cx-.88*r,zz,inner+outward*.05),co(cx+.88*r,zz,inner+outward*.05),.035,frame,'Menuiseries',6)
  for xx in (cx-r*.32,cx+r*.32):b.rod('Meneau bronze baie',co(xx,z0,inner+outward*.05),co(xx,top-rise*.1,inner+outward*.05),.035,frame,'Menuiseries',6)
 # Attached columns, stepped capitals and arch moulding, all in volume.
 curve=[(cx+.88*r,z0)]+path+[(cx-.88*r,z0)]
 for A,B in zip(curve,curve[1:]):b.rod('Moulure arc pierre',co(A[0],A[1],fixed+outward*.10),co(B[0],B[1],fixed+outward*.10),.11 if ornate else .075,carved,'Moulures_arcs',4)
 for sg in (-1,1):
  xx=cx+sg*(r*1.03)
  b.rod('Colonne fine arcade',co(xx,z0,fixed+outward*.10),co(xx,spring-.18,fixed+outward*.10),.105 if not ornate else .15,carved,'Colonnes',8)
  for zz,w,h in ((z0+.1,.4,.2),(spring-.1,.48,.22)):
   pos=co(xx,zz,fixed+outward*.1);dims=(w,.45,h) if axis=='X' else (.45,w,h);b.box('Base chapiteau arcade',pos,dims,carved,'Chapiteaux')
 return (cx-outer,cx+outer,z0,top)
def facade(axis,fixed,start,end,z0,h,centres,width=3.0,spring=5.0,rise=2.5,outward=-1,glazed=False,upper=False):
 holes=[portal(axis,fixed,c,width,z0,spring,rise,outward,glazed) for c in centres]
 b.wall(axis,fixed-outward*.25,start,end,z0,h,holes,cream,.5)
 # Frieze and stepped cornice above the row of arches.
 loc=((start+end)/2,fixed+outward*.06,h-.25) if axis=='X' else (fixed+outward*.06,(start+end)/2,h-.25);dims=(end-start,.48,.35) if axis=='X' else (.48,end-start,.35);b.box('Corniche de galerie',loc,dims,carved if upper else cream,'Corniches')
def roof_block(name,x0,x1,y0,y1,h):
 b.box(name,((x0+x1)/2,(y0+y1)/2,h-.12),(x1-x0-.12,y1-y0-.12,.24),roof,'Toitures')
 for yy in (y0+.15,y1-.15):b.box('Acrotere galerie',((x0+x1)/2,yy,h+.28),(x1-x0,.3,.65),cream,'Acroteres')
 for xx in (x0+.15,x1-.15):b.box('Acrotere retour',(xx,(y0+y1)/2,h+.28),(.3,y1-y0-.6,.65),cream,'Acroteres')
def hall(name,x0,x1,y0,y1,h,front_centres,back_glazed=True):
 facade('X',y0,x0,x1,.35,h,front_centres,width=3.2,spring=5.2,rise=2.8,glazed=True)
 facade('X',y1,x0+.5,x1-.5,.35,h,front_centres,width=3.2,spring=5.2,rise=2.8,outward=1,glazed=back_glazed)
 for x,sgn in ((x0,-1),(x1,1)):
  centres=[y0+(y1-y0)*.33,y0+(y1-y0)*.72];facade('Y',x,y0+.5,y1-.5,.35,h,centres,width=2.5,spring=5.2,rise=2.5,outward=sgn,glazed=True)
 roof_block(name,x0,x1,y0,y1,h)
# Main mediatheque tower, with three richly framed entrances on two street sides.
TH=26.0
front=[portal('X',0,c,w,.35,5.6 if c!=10 else 6.2,2.9 if c!=10 else 3.5,-1,True,True) for c,w in ((4.2,3.2),(10,4.0),(15.8,3.2))]
front.append(portal('X',0,10,4.7,15.3,20.6,3.8,-1,True,True))
front.extend([(5.9,6.35,18,22.4),(13.65,14.1,18,22.4)])
b.wall('X',.3,0,20,.15,TH,front,cream,.6)
left=[portal('Y',0,c,3.1,.35,5.4,2.8,-1,True,True) for c in (3.5,9.5,15.5)]
left.append(portal('Y',0,9.5,4.5,15.3,20.6,3.8,-1,True,True));b.wall('Y',.32,.65,18.35,.15,TH,left,cream,.6)
# Secondary faces are properly closed but simpler than the two principal elevations.
facade('X',19,.65,19.35,.35,TH,[4.5,10,15.5],width=3.0,spring=5.5,rise=2.9,outward=1,glazed=True)
facade('Y',20,.65,18.35,.35,TH,[3.8,10,16],width=3,spring=5.5,rise=2.9,outward=1,glazed=True)
roof_block('Toit tour principale',0,20,0,19,TH)
# Stepped crown seen above the landmark tower, with nested service terraces.
b.box('Couronnement etage toiture',(10,11,26.5),(13.0,10.5,1.0),cream,'Couronnement_tour')
b.box('Couronnement haut toiture',(10.8,12.5,27.35),(9.4,7.4,.7),cream,'Couronnement_tour')
for xx in (6.2,15.4):b.box('Souche haute toiture',(xx,14.8,27.9),(.9,1.2,.45),cream,'Couronnement_tour')
# Tall decorated window surrounds use local photo detail on real projecting stone.
deco=b.mat('Sculpture locale fenetre',(1,1,1),.86,image=T/'decoration_fenetre.jpg')
for a,c,z0,z1 in [(6.3,7.5,14.9,24.8),(12.5,13.7,14.9,24.8),(6.3,13.7,24.1,25.4)]:
 ob=b.box('Panneau sculpture fenetre',((a+c)/2,-.12,(z0+z1)/2),(c-a,.24,z1-z0),deco,'Sculptures_tour');b.painted_uv(ob,'X',6.3,13.7,14.9,25.4)
# Carved fan motifs above the main window and corbels below its balcony.
for dx in (-1.5,0,1.5):
 for i in range(12):
  a=math.pi*i/12;c=math.pi*(i+1)/12;b.rod('Eventail sculpte',(10+dx+.75*math.cos(a),-.31,24.2+.45*math.sin(a)),(10+dx+.75*math.cos(c),-.31,24.2+.45*math.sin(c)),.045,carved,'Sculptures_tour',5)
b.box('Balcon fenetre principale',(10,-.35,15.05),(5.6,.85,.35),carved,'Balcon_tour')
for x in (8,9.2,10.8,12):b.box('Console balcon tour',(x,-.15,14.7),(.22,.6,.45),carved,'Balcon_tour')
# The street-side tower window carries the same sculpted surround and corbels.
for a,c,z0,z1 in [(5.8,7.0,14.9,24.8),(12.0,13.2,14.9,24.8),(5.8,13.2,24.1,25.4)]:
 ob=b.box('Sculpture fenetre laterale',(-.12,(a+c)/2,(z0+z1)/2),(.24,c-a,z1-z0),deco,'Sculptures_tour');b.painted_uv(ob,'Y',5.8,13.2,14.9,25.4)
b.box('Balcon fenetre laterale',(-.35,9.5,15.05),(.85,5.5,.35),carved,'Balcon_tour')
for y in (7.5,8.7,10.3,11.5):b.box('Console balcon lateral',(-.15,y,14.7),(.6,.22,.45),carved,'Balcon_tour')
# Nested raised stone curves connect the central doorway to its tall ornament neck.
for axis,fixed,cx,spring in [('X',-.02,10,6.2),('Y',-.02,9.5,5.4)]:
 for r in (2.4,2.62):
  path=arch_points(cx,r,spring,4.2)
  for A,B in zip(path,path[1:]):
   if axis=='X':p=(A[0],fixed-.10,A[1]);q=(B[0],fixed-.10,B[1])
   else:p=(fixed-.10,A[0],A[1]);q=(fixed-.10,B[0],B[1])
   b.rod('Archivolte monumentale',p,q,.085,carved,'Sculptures_tour',5)
# The ornament neck links the entrance crown to the upper window.
b.box('Axe ornemental vertical',(10,-.11,12.7),(.30,.22,4.8),carved,'Sculptures_tour')
for x in (9.64,10.36):b.rod('Filet ornement vertical',(x,-.24,10.2),(x,-.24,15.1),.045,carved,'Sculptures_tour',5)
for x in (6.12,13.88):
 b.box('Fente verticale',(x,-.035,20.2),(.45,.08,4.4),dark,'Fentes_tour')
 for dx in (-.3,.3):b.box('Encadrement fente',(x+dx,-.10,20.2),(.15,.2,4.65),carved,'Fentes_tour')
# Tower name and source Arabic inscription, on the real facade.
b.text('Fondation inscription','FONDATION DE LA MOSQUEE\nHASSAN II DE CASABLANCA',(4.9,-.05,12.8),.38,dark,'Inscriptions')
b.text('La Mediatheque','LA MEDIATHEQUE',(4.9,-.05,11.7),.58,dark,'Inscriptions')
arabic=b.mat('Inscription arabe source',(1,1,1),.9,image=T/'inscription_arabe.png')
arabic.surface_render_method='DITHERED';arabic.node_tree.links.new(next(n for n in arabic.node_tree.nodes if n.type=='TEX_IMAGE').outputs['Alpha'],arabic.node_tree.nodes['Principled BSDF'].inputs['Alpha'])
b.mesh('Inscription arabe',[(13.0,-.018,11.4),(18.7,-.018,11.4),(18.7,-.018,14),(13.0,-.018,14)],[(0,1,2,3)],arabic,'Inscriptions',uv=[(0,0),(1,0),(1,1),(0,1)])
# Zellige bands at the base of the tower, with local mouldings.
for a,c in ((.2,2.3),(6,7.7),(12.2,14.1),(17.5,19.8)):
 ob=b.box('Frise zellige tour',((a+c)/2,-.07,4.1),(c-a,.14,.75),frise,'Zelliges');b.painted_uv(ob,'X',a,c,3.725,4.475)
# Left outer two-storey wing. Ground and upper arches face the gardens and street.
centres=[23+i*5.0 for i in range(14)]
for x,sgn in ((0,-1),(8,1)):
 holes=[]
 for cy in centres:
  holes.append(portal('Y',x,cy,3.2,.35,5.1,2.8,sgn,True))
  holes.append(portal('Y',x,cy,2.55,10.2,12.4,2.5,sgn,True))
 b.wall('Y',x-sgn*.25,19.6,93.4,.2,15.6,holes,cream,.5)
roof_block('Toiture aile exterieure',0,8,19,94,15.6)
# Low central galleries, open through their horseshoe arcade rows.
for x0,x1,h in ((20,28,9.0),(92,100,9.5)):
 for x,sgn in ((x0,-1),(x1,1)):facade('Y',x,19.6,93.4,.35,h,centres,width=3.2,spring=5.15,rise=2.7,outward=sgn,glazed=False)
 roof_block('Toit galerie jardins',x0,x1,19,94,h)
 for y in (19.25,93.75):b.wall('X',y,x0+.5,x1-.5,.35,h,[(x0+2.2,x1-2.2,.35,7.8)],cream,.5)
 # Gridded roof panels, separated into six real raised frames.
 for yy in (25,37,49,61,73,85):
  b.box('Cadre verriere toiture',((x0+x1)/2,yy,h+.15),(6.2,8.2,.26),carved,'Cadres_verrieres')
  b.mesh('Verriere quadrillee',[(x0+.95,yy-4,h+.30),(x1-.95,yy-4,h+.30),(x1-.95,yy+4,h+.30),(x0+.95,yy+4,h+.30)],[(0,1,2,3)],grid,'Verrieres_toiture',.045,uv=[(0,0),(1,0),(1,1),(0,1)])
# Front arcade returns and the two larger rear pavilions.
hall('Aile frontale gauche',20,40,4,14,9.3,[23.3,28,32.7,37.0])
hall('Aile frontale droite',78,110,5,16,9.3,[82,87.6,93.2,98.8,104.4])
hall('Pavillon arriere gauche',0,40,94,108,13.0,[5,11,17,23,29,35])
hall('Pavillon arriere droit',78,110,94,108,12.6,[82,88,94,100,106])
# Courtyard cross passages link each garden compartment.
for x0,x1,yy in ((8,20,49),(28,40,49),(78,92,49)):
 facade('X',yy,x0,x1,.35,8.7,[x0+(x1-x0)*.25,x0+(x1-x0)*.75],width=3.0,spring=5.0,rise=2.7,glazed=False)
 roof_block('Traverse jardin',x0,x1,yy,yy+4.0,8.7)
# Front cloister pillars and roof merlons along the central plaza side.
for x in (28,92):
 for y in (20,35,50,65,80,94):
  b.box('Pilastre galerie',(x,y,5.0),(.7,.85,9.8),cream,'Pilastres')
  b.box('Chaperon pilastre',(x,y,10.0),(1.1,1.15,.22),carved,'Chaperons')
# Roof gardens on the two rear pavilions.
for x0,x1,h in ((0,40,13),(78,110,12.6)):
 cx=(x0+x1)/2;b.box('Jardin haut',(cx,101,h+.18),(14,5,.28),grass,'Jardins_hauts')
 for yy in (98.3,103.7):b.box('Bordure jardin haut',(cx,yy,h+.4),(15,.35,.6),cream,'Jardins_hauts')
 for xx in (cx-7.5,cx+7.5):b.box('Retour jardin haut',(xx,101,h+.4),(.35,5.4,.6),cream,'Jardins_hauts')
 # Narrow ornamental glazed roof lights beside the planted roof square.
 for xx in (cx-11,cx+11):b.box('Lanterneau pavillon',(xx,101,h+.24),(2.8,6,.2),grid,'Verrieres_toiture')
print('STAGE architecture complete',flush=True)
# Paving footprint and the large open central esplanade.
b.mesh('Socle du complexe',[(-2,-5,.15),(3,-10,.15),(106,-10,.15),(114,-3,.15),(114,108,.15),(109,112,.15),(-2,112,.15)],[(0,1,2,3,4,5,6)],pave,'Socle',.45,uv=[(x/12,y/12) for x,y in [(-2,-5),(3,-10),(106,-10),(114,-3),(114,108),(109,112),(-2,112)]])
# Raised gallery floors meet the arch bases and provide a foundation over the plinth.
for x0,x1,y0,y1 in [(0,20,0,19),(0,8,19,94),(20,28,19,94),(92,100,19,94),(20,40,4,14),(78,110,5,16),(0,40,94,108),(78,110,94,108),(8,20,49,53),(28,40,49,53),(78,92,49,53)]:
 b.box('Sol et emmarchement galerie',((x0+x1)/2,(y0+y1)/2,.25),(x1-x0+.18,y1-y0+.18,.20),pave,'Sols_galeries')
# Local UV repeats use the reference ornamental paving as a material, not a facade photo.
plazav=[(40,14,.18),(47,9,.18),(72,15,.18),(78,25,.18),(78,92,.18),(70,101,.18),(58,96,.18),(44,101,.18),(40,94,.18)]
b.mesh('Parvis central mosaique',plazav,[tuple(range(len(plazav)))],mosaic,'Parvis',.12,uv=[((x-40)/16,(y-10)/20) for x,y,z in plazav])
b.mesh('Axe de passage',[(53,-9,.19),(63,-9,.19),(63,98,.19),(53,98,.19)],[(0,1,2,3)],mosaic,'Parvis',.08,uv=[(0,0),(1,0),(1,8),(0,8)])
# Main garden beds, paths, edging and little fountains.
gardens=[(8.7,19.3,20,47),(8.7,19.3,54,92),(28.7,39.3,15,47),(28.7,39.3,54,92),(78.7,91.3,17,47),(78.7,91.3,54,92),(101,110,17,91)]
for x0,x1,y0,y1 in gardens:
 b.box('Pelouse jardin',((x0+x1)/2,(y0+y1)/2,.22),(x1-x0,y1-y0,.20),grass,'Pelouses')
 for xx in (x0-.15,x1+.15):b.box('Bordure jardin',(xx,(y0+y1)/2,.27),(.22,y1-y0+.4,.3),cream,'Bordures_jardin')
 for yy in (y0-.15,y1+.15):b.box('Retour bordure jardin',((x0+x1)/2,yy,.27),(x1-x0,.22,.3),cream,'Bordures_jardin')
 b.box('Chemin jardin',((x0+x1)/2,(y0+y1)/2,.34),(1.25,y1-y0,.035),pave,'Chemins')
# Fountains are low octagonal pools with visible water and an inset rim.
for x,y in ((14,34),(34,72),(85,34),(85,73)):
 verts=[]
 for r,z in ((1.65,.4),(1.40,.4),(1.65,.15),(1.40,.15)):
  for i in range(8):a=i*math.tau/8;verts.append((x+r*math.cos(a),y+r*math.sin(a),z))
 faces=[]
 for i in range(8):j=(i+1)%8;faces.extend([(i,j,8+j,8+i),(i,16+i,16+j,j),(8+i,8+j,24+j,24+i)])
 b.mesh('Bassin octogonal',verts,faces,carved,'Bassins');b.mesh('Eau bassin',[(x+1.38*math.cos(i*math.tau/8),y+1.38*math.sin(i*math.tau/8),.3) for i in range(8)],[tuple(range(8))],water,'Bassins')
# Palms and trees remain actual low-poly geometry, never image cutouts.
def palm(x,y,z,h):
 b.rod('Tronc palmier',(x,y,z),(x+.15,y,z+h),.14,trunk,'Palmiers',8)
 for i in range(12):
  a=i*math.tau/12;root=Vector((x+.15,y,z+h));mid=root+Vector((1.0*math.cos(a),1.0*math.sin(a),.5));tip=root+Vector((2.1*math.cos(a),2.1*math.sin(a),-.7));side=Vector((-math.sin(a),math.cos(a),0))*.25
  b.mesh('Palme', [root,mid+side,tip,mid-side],[(0,1,2,3)],leaf if i%3 else leaf2,'Palmiers',.008)
def tree(x,y,z,h):
 b.rod('Tronc arbre',(x,y,z),(x,y,z+h*.65),.12,trunk,'Arbres',8)
 # Irregular low-poly canopy, staggered rings instead of a billboard.
 verts=[];faces=[]
 for zz,r in ((z+h*.4,.6),(z+h*.68,1.3),(z+h*.90,1.0),(z+h,0.25)):
  for i in range(9):a=i*math.tau/9;rr=r*(.85+rng.random()*.25);verts.append((x+rr*math.cos(a),y+rr*math.sin(a),zz))
 for j in range(3):
  for i in range(9):a=j*9+i;c=j*9+(i+1)%9;faces.append((a,c,c+9,a+9))
 b.mesh('Couronne arbre',verts,faces,leaf if rng.random()>.3 else leaf2,'Arbres')
for x0,x1,y0,y1 in gardens:
 for yy in range(int(y0)+3,int(y1)-1,7):
  for xx in (x0+2,x1-2):
   if rng.random()<.38:palm(xx,yy,.35,rng.uniform(5,7))
   else:tree(xx,yy,.35,rng.uniform(3,4.5))
for x,y in ((20,99),(94,100),(2,98),(108,98)):palm(x,y,13.5 if x<40 else 13.1,3)
# A few conical shrubs beside the entrance tower.
for x in (2,5,15,18):
 for y in (20,23):tree(x,y,.2,2.2)
# Perimeter parapet and traditional lamps along the plaza borders.
def fence(A,B):
 a=Vector((*A,.15));c=Vector((*B,.15));n=max(1,math.ceil((c-a).length/4))
 b.beam('Muret peripherique',a+Vector((0,0,.25)),c+Vector((0,0,.25)),.45,.5,cream,'Cloture')
 for i in range(n+1):
  p=a.lerp(c,i/n);b.box('Borne peripherique',p+Vector((0,0,.5)),(.5,.5,1.0),cream,'Cloture')
 b.rod('Lisse peripherique',a+Vector((0,0,1.0)),c+Vector((0,0,1.0)),.045,metal,'Cloture',6)
for A,B in [((-1,-5),(3,-9)),((3,-9),(51,-9)),((65,-9),(106,-9)),((106,-9),(113,-3)),((113,-3),(113,108)),((113,108),(108,111)),((108,111),(-1,111)),((-1,111),(-1,-5))]:fence(A,B)
def lamp(x,y,h=4.5):
 b.rod('Mat lampadaire',(x,y,.2),(x,y,h),.055,metal,'Lampadaires',8)
 for dx in (-.18,.18):
  b.box('Lanterne',(x+dx,y,h+.2),(.22,.22,.45),carved,'Lampadaires')
  for zz in (h-.03,h+.45):b.box('Chapeau lanterne',(x+dx,y,zz),(.30,.30,.08),gold,'Lampadaires')
for x in (42,76):
 for y in range(18,96,13):lamp(x,y)
for x in range(3,110,12):lamp(x,-7,4.0)
# Benches on the garden paths, and a small amount of roof equipment.
for x,y in ((17,30),(17,65),(31,39),(31,77),(88,31),(88,69),(104,50)):
 b.box('Banc jardin',(x,y,.65),(2,.55,.18),carved,'Mobilier')
 for dx in (-.7,.7):b.box('Pied banc',(x+dx,y,.35),(.22,.4,.5),cream,'Mobilier')
for x,y,z in ((5,7,26.4),(14,12,26.4),(4,31,16.0),(4,63,16.0),(24,57,9.5),(96,72,10.0)):
 b.box('Equipement technique',(x,y,z+.4),(1.6,1.2,.8),cream,'Equipements_toiture')
 for j in range(5):b.box('Grille technique',(x-.65+j*.325,y-.63,z+.4),(.05,.025,.6),frame,'Equipements_toiture')
# Thin surfaces with identical settings can be joined before their single solidify.
for group,obs in list(b.groups.items()):
 if len(obs)<2 or not all(len(o.modifiers)==1 and o.modifiers[0].type=='SOLIDIFY' for o in obs):continue
 if len({(o.modifiers[0].thickness,o.modifiers[0].offset) for o in obs})!=1:continue
 bpy.ops.object.select_all(action='DESELECT')
 for o in obs:o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();b.groups[group]=[bpy.context.object]
b.checks=[dict(name='porte_tour_percee',origin=[10,-1,4],direction=[0,1,0],length=2,hit=False),dict(name='mur_tour_solide',origin=[1,-1,12],direction=[0,1,0],length=2,hit=True)]
print('STAGE export',len(bpy.context.scene.objects),'objects',flush=True)
b.export([116,122,28.2],dict(direction=(-1,-1.4,.85),detail=(10,2,13),detail_width=33),'Mediatheque Hassan II V2: inferred courtyard-wing plan from aerial reference, tall ornamented library tower, actual horseshoe arches and open garden galleries, inset glazing, limestone/ochre mouldings, gridded roof panels, planted courts, patterned plaza and perimeter fixtures. Scale, concealed rooms and fine decoration approximate.')
