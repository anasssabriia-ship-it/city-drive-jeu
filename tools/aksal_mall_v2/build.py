"""Architectural V2 reconstruction of the mall's curved volumes and roof plan."""
import os,sys,math,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/image_models_20261027/buildings_3d_v2');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('aksal_mall');T=b.out/'textures';rng=random.Random(27)
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
stone=b.mat('Pierre creme',(1,1,1),.87,image=T/'pierre.jpg');deck=b.mat('Toiture gravier',(1,1,1),.95,image=T/'toiture.jpg');tower=b.mat('Tour panneaux anthracite',(1,1,1),.65,.12,image=T/'tour.jpg');pave=b.mat('Parvis pierre',(1,1,1),.9,image=T/'sol.jpg')
steel=mat('Acier anthracite',(49,56,58),.42,.4);alum=mat('Aluminium clair',(153,160,155),.36,.65);joint=mat('Joints fonces',(93,94,87),.75);roofrim=mat('Couvertines claires',(186,183,167),.55,.3);red=mat('Bandeau rouge marocain',(184,28,35),.68);green=mat('Etoiles vertes',(0,99,62),.7);gold=mat('Metal dore tour',(176,140,58),.4,.65);white=mat('Lettrage clair',(219,216,201),.45,.2)
glass=mat('Verre bleu verriere',(62,109,128),.29,.25);glassdark=mat('Vitrage technique sombre',(41,65,73),.37,.15);oculusglass=mat('Verre oculus',(64,90,100),.26,.25)
atrium=b.mat('Vitrage atrium photographie',(1,1,1),.63,.04,image=T/'atrium.jpg');doors=b.mat('Portes entree photographie',(1,1,1),.65,.03,image=T/'portes.jpg');atrium.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
# Large rectangular mall shell, with service-side openings and recessed bays.
W,D,H=150,185,23
front=[(3,27,.25,20.7),(80,106,.25,21)]
b.wall('X',12.35,0,150,0,H,front,stone,.7)
for a,c,z0,z1 in front:
 b.window('Atrium facade','X',12,a,c,z0,z1,alum,atrium,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,z0,z1)
 for x in [a+i*2 for i in range(int((c-a)/2)+1)]:b.box('Montant atrium',(x,11.88,(z0+z1)/2),(.13,.3,z1-z0),alum,'Ossature_atriums')
 for z in (5,10,15,20):b.box('Traverse atrium',((a+c)/2,11.86,z),(c-a,.28,.10),alum,'Ossature_atriums')
for x,sgn in ((0,-1),(150,1)):
 holes=[]
 for y in (28,59,90,121,152):
  holes.append((y,y+5,0,12));b.window('Acces lateral','Y',x,y,y+5,.2,12,steel,glassdark,sgn)
 b.wall('Y',x-sgn*.35,12.7,D,0,H,holes,stone,.7)
 # Buttress blocks and vertical panel divisions.
 for y in range(16,184,15):
  b.box('Pilastre facade laterale',(x+sgn*.35,y,11.6),(1.1,2,23.2),stone,'Pilastres')
 for y in range(15,185,4):b.box('Joint panneau lateral',(x+sgn*.71,y,11.5),(.02,.035,22.6),joint,'Joints_facade')
 for z in (6,12,18):b.box('Joint horizontal lateral',(x+sgn*.715,98,z),(.025,173,.025),joint,'Joints_facade')
backholes=[]
for a,c in ((8,15),(42,48),(91,98),(127,134)):
 backholes.append((a,c,0,5.8));b.window('Porte service arriere','X',185,a,c,.15,5.8,steel,glassdark,1)
b.wall('X',184.65,0,150,0,H,backholes,stone,.7)
for x in (22,55,79,112,141):b.box('Volume technique arriere',(x,183,10),(8,8,20),stone,'Volumes_arriere')
for x in range(0,151,5):b.box('Joint arriere',(x,185.012,11.5),(.03,.025,22.8),joint,'Joints_facade')
b.box('Plancher mall',(75,98.5,.15),(150,173,.3),pave,'Planchers')
b.box('Dalle toiture',(75,98.5,22.75),(150,173,.5),deck,'Toiture')
for x in (.5,149.5):b.box('Acrotere longitudinal',(x,98.5,23.9),(1,173,1.8),stone,'Acroteres')
b.box('Acrotere arriere',(75,184.5,23.9),(150,1,1.8),stone,'Acroteres')
# Elliptical, bowed central facade; each segment carries actual trim and glass.
CX,CY,RX,RY=50,14,30,17
N=64
for i in range(N):
 a=math.pi+i*math.pi/N;c=math.pi+(i+1)*math.pi/N
 def p(t,z,r=1):return (CX+RX*r*math.cos(t),CY+RY*r*math.sin(t),z)
 for z0,z1,m,grp in ((6,17,red,'Facade_rouge'),(17,23,stone,'Facade_courbe'),(23,24.2,roofrim,'Corniches_courbes')):
  b.mesh('Panneau facade elliptique',[p(a,z0),p(c,z0),p(c,z1),p(a,z1)],[(0,1,2,3)],m,grp,.22)
 if i%2==0:
  b.rod('Joint vertical courbe',p(a,6,1.002),p(a,23,1.002),.025,joint,'Joints_facade',5)
 # Entrance leaf at the base of each paired panel segment.
 ob=b.mesh('Vitrage entree courbe',[p(a,.4),p(c,.4),p(c,5.8),p(a,5.8)],[(0,1,2,3)],doors,'Vitrages_entrees',.03,uv=[(i/N,0),((i+1)/N,0),((i+1)/N,1),(i/N,1)])
 if i%2==0:b.rod('Montant entree courbe',p(a,.25,1.003),p(a,6,1.003),.07,alum,'Huisseries',6)
 for z in (6,17,23):b.rod('Traverse facade courbe',p(a,z,1.002),p(c,z,1.002),.045,roofrim,'Corniches_courbes',6)
# Two pentagrams follow the actual curved red facade rather than a photo plane.
for t in (math.pi*1.26,math.pi*1.73):
 for i in range(5):
  points=[]
  for j in (i,(i+2)%5):
   u=j*math.tau/5+math.pi/2;delta=2.05*math.cos(u)/RX;points.append(p(t+delta,11.6+2.05*math.sin(u),1.006))
  b.rod('Etoile verte marocaine',points[0],points[1],.13,green,'Etoiles_marocaines',6)
# Tall curtain-wall atrium at the right tangent with real columns/transoms.
for a,c in ((80,93),(93,106)):
 b.window('Atrium principal','X',7,a,c,.35,22,alum,atrium,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',80,106,.35,22)
 for z in (5.5,11,16.5,21.8):b.box('Traverse grand atrium',((a+c)/2,6.85,z),(c-a,.2,.12),alum,'Ossature_atriums')
b.box('Auvent atrium',(93,7,22.6),(27,3,.7),roofrim,'Auvents')
# Ribbed service tower left of the entrance, behind the curved volume.
b.box('Cage nervuree gauche',(10,18,14),(12,12,28),steel,'Cages_techniques')
for x in [4+i*.5 for i in range(25)]:b.rod('Nervure cage',(x,11.8,2),(x,11.8,27),.10,alum,'Nervures_cage',5)
# Elliptical domed skylights: opaque coloured glass, true curved mullions.
def dome(name,x,y,rx,ry,z,rise,rings=14,segs=64):
 verts=[];faces=[]
 def pt(t,a):return Vector((x+rx*math.cos(t)*math.cos(a),y+ry*math.cos(t)*math.sin(a),z+rise*math.sin(t)))
 for j in range(rings+1):
  t=(math.pi/2-.005)*j/rings
  for i in range(segs):verts.append(tuple(pt(t,math.tau*i/segs)))
 for j in range(rings):
  for i in range(segs):a=j*segs+i;c=j*segs+(i+1)%segs;faces.append((a,c,c+segs,a+segs))
 ob=b.mesh(name,verts,faces,glass,'Verrieres_bombees',.06)
 for f in ob.data.polygons:f.use_smooth=True
 for j in range(0,rings,2):
  t=(math.pi/2-.005)*j/rings
  for i in range(segs):b.rod('Cerceau verriere',pt(t,math.tau*i/segs)+Vector((0,0,.08)),pt(t,math.tau*(i+1)/segs)+Vector((0,0,.08)),.065,alum,'Ossature_verrieres',5)
 for i in range(0,segs,2):
  a=math.tau*i/segs
  for j in range(rings):b.rod('Nervure verriere',pt((math.pi/2-.005)*j/rings,a)+Vector((0,0,.09)),pt((math.pi/2-.005)*(j+1)/rings,a)+Vector((0,0,.09)),.065,alum,'Ossature_verrieres',5)
dome('Grande verriere frontale',50,20,30,28,24.1,10.5)
dome('Verriere arriere',78,132,27,24,24.1,8.5,rings=12,segs=48)
print('STAGE: curved facade and domes complete',flush=True)
# Large truncated metallic ellipsoid and individual inset panel seams.
SX,SY,SZ=136,4,18.6;SRX,SRY,SRZ=30,24,19.2
metals=[mat('Panneau sphere '+str(i),rgb,.40,.53) for i,rgb in enumerate([(190,184,167),(189,183,166),(193,187,170),(188,182,165),(191,185,168)])]
def sp(lat,a,scale=1):return Vector((SX+SRX*math.cos(lat)*math.cos(a)*scale,SY+SRY*math.cos(lat)*math.sin(a)*scale,SZ+SRZ*math.sin(lat)*scale))
lat0,lat1=-1.00,1.13;rows,segs=28,96;verts=[];faces=[]
for j in range(rows+1):
 for i in range(segs):verts.append(tuple(sp(lat0+(lat1-lat0)*j/rows,math.tau*i/segs,.998)))
for j in range(rows):
 for i in range(segs):a=j*segs+i;c=j*segs+(i+1)%segs;faces.append((a,c,c+segs,a+segs))
ob=b.mesh('Coque continue sphere',verts,faces,metals[1],'Coque_sphere')
for f in ob.data.polygons:f.use_smooth=True
verts=[];faces=[];mi=[]
for j in range(rows):
 for i in range(segs):
  a=math.tau*(i+.025)/segs;c=math.tau*(i+.975)/segs;lo=lat0+(lat1-lat0)*(j+.025)/rows;hi=lat0+(lat1-lat0)*(j+.975)/rows;k=len(verts)
  verts.extend(tuple(sp(t,u)) for t,u in ((lo,a),(lo,c),(hi,c),(hi,a)));faces.append((k,k+1,k+2,k+3));mi.append(rng.choices(range(5),[.5,.15,.15,.1,.1])[0])
ob=b.mesh('Panneaux metalliques sphere',verts,faces,metals[0],'Panneaux_sphere')
for m in metals[1:]:ob.data.materials.append(m)
for f,i in zip(ob.data.polygons,mi):f.material_index=i;f.use_smooth=True
# Analytic ellipsoid normals preserve smooth highlights across panel seams.
normals=[]
for v in ob.data.vertices:
 co=v.co;normal=Vector(((co.x-SX)/(SRX*SRX),(co.y-SY)/(SRY*SRY),(co.z-SZ)/(SRZ*SRZ))).normalized();normals.append(tuple(normal))
ob.data.normals_split_custom_set_from_vertices(normals)
# Ocular cap inset into the shell and real radial glazing frames.
oz=SZ+SRZ*math.sin(lat1);orx=SRX*math.cos(lat1);ory=SRY*math.cos(lat1)
verts=[(SX,SY,oz+.7)]+[tuple(sp(lat1,math.tau*i/64)) for i in range(64)];b.mesh('Oculus vitre',verts,[(0,i+1,(i+1)%64+1) for i in range(64)],oculusglass,'Oculus',.04)
for i in range(64):b.rod('Cadre oculus',verts[i+1],verts[(i+1)%64+1],.10,alum,'Oculus',6)
for i in range(0,64,4):b.rod('Nervure oculus',verts[0],verts[i+1],.09,alum,'Oculus',6)
# Ring-shaped base, circulation railing and modest access doors.
for i in range(96):
 a=math.tau*i/96;c=math.tau*(i+1)/96
 def rp(t,r,z):return(SX+r*math.cos(t),SY+r*.8*math.sin(t),z)
 b.mesh('Socle annulaire sphere',[rp(a,32,0),rp(c,32,0),rp(c,32,1.7),rp(a,32,1.7)],[(0,1,2,3)],stone,'Socle_sphere',.3)
 if i%2==0:b.rod('Poteau rambarde sphere',rp(a,32,1.7),rp(a,32,3),.045,steel,'Rambarde_sphere',6)
 for z in (2.1,2.55,3):b.rod('Lisse rambarde sphere',rp(a,32,z),rp(c,32,z),.035,steel,'Rambarde_sphere',5)
for a in (math.pi*1.1,math.pi*1.65):
 pp=sp(-.83,a);b.box('Petit acces sphere',(pp.x,pp.y,3.1),(2.2,1.2,5.4),roofrim,'Acces_sphere',angle=a-math.pi/2)
# The detached tapered tower uses multiple square rings, not a scaled box.
TX,TY=-7,-25
levels=[(0,18),(27,6.4),(39.5,17.8),(46.3,21)]
ring=[]
for z,w in levels:
 for dx,dy in ((-1,-1),(1,-1),(1,1),(-1,1)):ring.append((TX+dx*w/2,TY+dy*w/2,z))
faces=[]
for j in range(len(levels)-1):
 for i in range(4):faces.append((j*4+i,j*4+(i+1)%4,(j+1)*4+(i+1)%4,(j+1)*4+i))
b.mesh('Tour evasee anthracite',ring,faces,tower,'Tour_structure',.25)
# Square tapered gold viewing-window band on all four sides.
for sideidx in range(4):
 A=Vector(ring[8+sideidx]);B=Vector(ring[8+(sideidx+1)%4]);C=Vector(ring[12+(sideidx+1)%4]);E=Vector(ring[12+sideidx]);verts=[A.lerp(B,.15).lerp(E.lerp(C,.15),.13),A.lerp(B,.85).lerp(E.lerp(C,.85),.13),A.lerp(B,.85).lerp(E.lerp(C,.85),.87),A.lerp(B,.15).lerp(E.lerp(C,.15),.87)]
 center=sum(verts,Vector())/4;out=(Vector((center.x-TX,center.y-TY,0))).normalized()*.06;verts=[tuple(v+out) for v in verts];b.mesh('Vitrage dore tour',verts,[(0,1,2,3)],gold,'Vitrages_tour',.035)
 for j in range(4):b.rod('Cadre dore tour',verts[j],verts[(j+1)%4],.06,steel,'Vitrages_tour',5)
# Panel seams below the lantern follow the taper.
for z in range(2,39,2):
 z0,w0,z1,w1=(0,18,27,6.4) if z<27 else (27,6.4,39.5,17.8);w=w0+(w1-w0)*(z-z0)/(z1-z0)
 for i in range(4):
  pts=[(TX-w/2,TY-w/2-.03,z),(TX+w/2,TY-w/2-.03,z),(TX+w/2,TY+w/2,z),(TX-w/2,TY+w/2,z)];b.rod('Joint horizontal tour',pts[i],pts[(i+1)%4],.025,joint,'Joints_tour',5)
b.box('Corniche sommet tour',(TX,TY,46.5),(22,22,.5),steel,'Tour_sommet')
b.railing((TX-10,TY-10),(TX+10,TY-10),46.8,gold,height=2,horizontal=2,group='Tour_sommet')
b.railing((TX-10,TY-10),(TX-10,TY+10),46.8,gold,height=2,horizontal=2,group='Tour_sommet')
b.text('AKSAL tour','AKSAL',(TX,TY-6.05,19.4),2.2,white,'Enseignes')
b.text('NESK tour','NESK',(TX,TY-6.85,14.8),1.75,white,'Enseignes')
b.text('Morocco Mall sommet','Morocco Mall',(TX,TY-10.7,48.6),2.05,white,'Enseignes')
# Stylised droplet lattice mark above AKSAL, formed from actual rods.
for i in range(16):
 t=i*math.tau/16;c=(i+1)*math.tau/16
 def drop(u):return(TX+1.15*math.sin(u)*(1-.45*math.cos(u)),TY-5.55,23.3+2.0*math.cos(u))
 b.rod('Embleme goutte',drop(t),drop(c),.07,white,'Enseignes',6)
for dx in (-.6,0,.6):b.rod('Treillis embleme',(TX+dx,TY-5.62,22.3),(TX-dx,TY-5.62,24.1),.035,white,'Enseignes',5)
# Golden arch over the rooftop name.
for i in range(24):
 a=math.pi*i/24;c=math.pi*(i+1)/24;b.rod('Arche doree sommet',(TX+10*math.cos(a),TY,48+4*math.sin(a)),(TX+10*math.cos(c),TY,48+4*math.sin(c)),.10,gold,'Tour_sommet',8)
print('STAGE: sphere and tower complete',flush=True)
# Secondary roofs, plant enclosures and repeated HVAC units from aerial view.
tech=mat('Equipement toiture',(180,176,160),.85);vent=mat('Grilles ventilation',(77,82,79),.65,.2)
for x in range(9,145,17):
 for y in range(50,178,17):
  if ((x-78)/32)**2+((y-132)/29)**2<1.2:continue
  w=rng.uniform(3,5.5);d=rng.uniform(2.3,4);h=rng.uniform(1.6,2.8)
  b.box('Centrale traitement air',(x,y,23+h/2),(w,d,h),tech,'Centrales_air')
  for dx in (-w*.23,w*.23):
   # Eight-sided top fan rings make equipment legible from above.
   for k in range(8):
    a=k*math.tau/8;c=(k+1)*math.tau/8;b.rod('Anneau ventilateur',(x+dx+.65*math.cos(a),y+.65*math.sin(a),23+h+.03),(x+dx+.65*math.cos(c),y+.65*math.sin(c),23+h+.03),.07,vent,'Ventilateurs',5)
  for j in range(5):b.box('Lame centrale air',(x-w/2+.2+j*(w-.4)/4,y-d/2-.03,23+h/2),(.10,.08,h*.75),vent,'Centrales_air')
  # Each unit has a short, raised rectangular duct with an elbow.
  b.box('Gaine horizontale',(x+2.4,y+1,23.75),(5,1.2,1.0),tech,'Gaines')
for y in (64,101,164):
 b.box('Lanterneau technique',(75,y,24.35),(95,5,2.7),tech,'Volumes_toiture')
 for x in range(31,122,6):b.box('Joint lanterneau',(x,y-2.53,24.3),(.04,.04,2.4),joint,'Volumes_toiture')
# Curved roof service corridors frame the roof machinery.
for cy,rx,ry in ((82,54,23),(144,55,29)):
 for i in range(56):
  a=math.tau*i/56;c=math.tau*(i+1)/56
  def cp(t,z):return(76+rx*math.cos(t),cy+ry*math.sin(t),z)
  b.mesh('Coursive courbe technique',[cp(a,23),cp(c,23),cp(c,25.2),cp(a,25.2)],[(0,1,2,3)],stone,'Coursives_toiture',.35)
# Plain pedestal retains only the building forecourt, no road or cars.
b.box('Socle batiment',(75,91,-.35),(155,194,.7),pave,'Socle')
b.box('Socle tour',(TX,TY,-.25),(24,24,.5),pave,'Socle_tour')
b.checks=[dict(name='atrium_perce',origin=[12,10,10],direction=[0,1,0],length=4,hit=False),dict(name='mur_solide',origin=[135,10,10],direction=[0,1,0],length=4,hit=True)]
print('STAGE: export',len(bpy.context.scene.objects),'objects',flush=True)
b.export([190,232,52],dict(direction=(1,-1.8,.65),detail=(72,0,20),detail_width=105),'Aksal Mall V2 from multi-view reference: curved red central facade, ribbed elliptical skylights, panelled metallic ellipsoid, detached tapered tower with golden lantern, large service shell and detailed HVAC roof. Approximate architectural reconstruction; scale and roof/service layout inferred.')
