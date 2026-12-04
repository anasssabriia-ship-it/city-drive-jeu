"""Tropical villa V2, with fully geometric pinnate palms and broad-leaf planting."""
import sys,os,math,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/image_models_20261027/buildings_3d_v2');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('villa_tropicale');T=b.out/'textures';rng=random.Random(52)
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
stone=b.mat('Pierre grise horizontale',(1,1,1),.88,image=T/'pierre_grise.jpg');white=b.mat('Enduit blanc casse',(1,1,1),.9,image=T/'enduit.jpg');roof=b.mat('Toit terrasse',(1,1,1),.95,image=T/'toiture.jpg');pave=b.mat('Dallage clair',(1,1,1),.92,image=T/'dallage.jpg');grass=b.mat('Gazon',(1,1,1),.95,image=T/'gazon.jpg');bark=b.mat('Ecorce des palmiers',(1,1,1),.96,image=T/'ecorce.jpg');hedge=b.mat('Haie feuillage photo',(1,1,1),.91,image=T/'haie.jpg')
black=mat('Portail anthracite',(33,37,35),.64,.15);metal=mat('Menuiseries bronze noir',(53,57,49),.4,.35);joint=mat('Joints pierre grise',(79,85,80));gatejoint=mat('Joints portail',(66,70,65));alum=mat('Metal clair',(133,141,134),.4,.55);soil=mat('Terre des massifs',(57,49,33));stemmat=mat('Tiges vegetales',(72,93,39));wood=mat('Branches et troncs',(113,92,59));glass=b.mat('Baie photographique',(1,1,1),.58,.03,image=T/'vitrage_villa.jpg');glass.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.1
leafmats=[mat('Feuille tropicale '+str(i),rgb,.86) for i,rgb in enumerate([(42,72,27),(57,86,30),(72,102,34),(91,116,40),(108,128,48),(47,84,36),(78,111,49)])];silverleaf=mat('Agaves gris vert',(111,136,122),.82)
# Main stone-clad villa and its genuinely recessed panoramic window.
main=[(12.7,26.2,1.45,4.15)];b.wall('X',5.25,11,31,.3,5.85,main,stone,.5)
b.window('Baie panoramique villa','X',5.0,12.7,26.2,1.45,4.15,metal,glass,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',12.7,26.2,1.45,4.15)
# Deliberate large panes, five mullions rather than a fine default grid.
for o in list(b.groups['Huisseries']):
 if 'meneau' in o.name:b.groups['Huisseries'].remove(o);bpy.data.objects.remove(o,do_unlink=True)
for x in (15.0,17.2,19.4,21.6,23.8):b.box('Meneau baie principale',(x,5.10,2.8),(.055,.11,2.65),metal,'Huisseries')
b.box('Linteau en retrait',(19.5,5.15,4.32),(14,.7,.28),stone,'Auvent_baie')
sideholes=[(7,9.8,1.4,3.9),(11,13.5,1.4,3.9)]
b.wall('Y',30.75,5.5,14.5,.3,5.85,sideholes,stone,.5)
for a,c,z0,z1 in sideholes:b.window('Baie laterale','Y',31,a,c,z0,z1,metal,glass,1);b.painted_uv(b.groups['Vitrages'][-1],'Y',a,c,z0,z1)
rearholes=[(13,16,1.4,3.8),(20,23,1.4,3.8),(27,29,.4,3.0)]
b.wall('X',14.75,11.5,30.5,.3,5.85,rearholes,white,.5)
for a,c,z0,z1 in rearholes:b.window('Baie arriere','X',15,a,c,z0,z1,metal,glass,1)
b.wall('Y',11.25,5.5,14.5,.3,5.85,[(8,10,.5,3.4)],white,.5);b.window('Porte jardin','Y',11,8,10,.5,3.4,metal,glass,-1)
b.box('Plancher villa',(21,10,.27),(19.7,9.7,.26),pave,'Planchers');b.box('Toit principal',(21,10,5.69),(19.7,9.7,.3),roof,'Toitures')
# Cladding grain follows the real elongated stone courses on each vertical face.
for o in list(b.groups['Murs'])+b.groups['Auvent_baie']:
 if not any(s.material==stone for s in o.material_slots):continue
 uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap')
 for f in o.data.polygons:
  for li in f.loop_indices:
   v=o.data.vertices[o.data.loops[li].vertex_index].co+o.location;u=v.x if abs(f.normal.y)>.5 else v.y;uv.data[li].uv=(u/5.5,v.z/.70)
# Foundations meet the ground and support the visible wall bases.
b.box('Soubassement maison',(21,10,.15),(20.1,10.1,.30),pave,'Soubassements')
# Fine physical cladding joints accentuate the horizontal facade band.
for z in [4.45+i*.14 for i in range(10)]:b.box('Joint pierre facade',(21,4.988,z),(19.8,.016,.012),joint,'Joints_pierre')
for z in [.55+i*.22 for i in range(24)]:b.box('Joint pierre lateral',(31.015,10,z),(.016,9.7,.012),joint,'Joints_pierre')
# Lower white rear wings, inferred from the aerial view.
for x0,x1,y0,y1,h in [(4,14,10,17,4.7),(2.5,17,15.5,19,4.15)]:
 holes=[(x0+1.2,x0+3.3,1.2,3.4),(x1-3.6,x1-1.2,1.2,3.4)]
 b.wall('X',y0+.18,x0,x1,.3,h,holes,white,.36)
 for a,c,z0,z1 in holes:b.window('Baie aile blanche','X',y0,a,c,z0,z1,metal,glass,-1)
 b.wall('X',y1-.18,x0+.4,x1-.4,.3,h,[],white,.36)
 for x in (x0+.18,x1-.18):b.wall('Y',x,y0+.4,y1-.4,.3,h,[],white,.36)
 b.box('Soubassement aile blanche',((x0+x1)/2,(y0+y1)/2,.15),(x1-x0+.1,y1-y0+.1,.30),white,'Soubassements')
 b.box('Toit aile blanche',((x0+x1)/2,(y0+y1)/2,h-.1),(x1-x0-.16,y1-y0-.16,.2),roof,'Toitures')
 for yy in (y0+.15,y1-.15):b.box('Acrotere aile blanche',((x0+x1)/2,yy,h+.2),(x1-x0,.28,.5),white,'Acroteres')
for x in (14.5,20.5,27.0):
 b.box('Souche de ventilation',(x,11.5,6.10),(.6,.65,.5),white,'Ventilations');b.box('Chapeau souche',(x,11.5,6.39),(.75,.8,.1),alum,'Ventilations')
# Front privacy wall and discreet side/rear boundaries.
b.box('Mur blanc principal',(16.9,.10,1.35),(22.8,.3,2.7),white,'Cloture')
b.box('Mur blanc bas gauche',(2.75,.10,.55),(5.5,.4,1.1),stone,'Cloture')
for x in (.15,33.85):b.box('Mur limite lateral',(x,9.4,1.18),(.3,18.3,2.35),white,'Cloture')
b.box('Mur limite arriere',(17,18.75,1.18),(33.4,.3,2.35),white,'Cloture')
# Small stepped retaining panels visible through the plants.
for x,w,h in [(18.0,2.3,1.15),(21.2,1.7,.85)]:b.box('Muret gris du massif',(x,-.42,h/2),(w,.28,h),stone,'Murets_massifs')
# Dark pedestrian/garage gate, six separate shallow leaves/lines and real handles.
for x in (28.55,33.1):b.box('Pilier portail',(x,-.02,1.65),(.55,.65,3.3),white,'Portail')
b.box('Portail sombre',(30.82,-.08,1.47),(3.98,.16,2.94),black,'Portail')
for z in (.48,.96,1.44,1.92,2.40):b.box('Joint horizontal portail',(30.82,-.166,z),(3.92,.018,.015),gatejoint,'Portail')
b.box('Serrure portail',(29.12,-.182,1.40),(.08,.035,.18),alum,'Poignees');b.rod('Poignee portail',(29.18,-.21,1.20),(29.18,-.21,1.57),.018,alum,'Poignees')
for i in range(2):h=(2-i)*.09;b.box('Marche portail',(30.82,-.52-i*.35,h/2),(4.25,.4,h),pave,'Escalier')
light=mat('Diffuseurs muraux',(226,211,168),.45)
for x in (28.55,33.1):b.box('Applique portail',(x,-.37,2.15),(.16,.12,.22),black,'Luminaires');b.box('Diffuseur applique',(x,-.44,2.12),(.10,.025,.11),light,'Luminaires')
for x in (15.3,21,26.7):b.box('Applique facade pierre',(x,4.91,4.85),(.10,.12,.12),alum,'Luminaires')
# Ground beds and a narrow grass verge; no road surface is included.
b.box('Socle parcelle',(17,7.6,-.16),(36.4,25.8,.32),pave,'Socle')
for loc,dims in [((14,-.95,.1),(28,2.15,.20)),((17,2.6,.1),(33,4.6,.20)),((4.5,9,.1),(7,11,.20)),((32.5,10,.1),(2.6,13,.20))]:b.box('Terre massif',loc,dims,soil,'Massifs')
b.box('Passage interieur portail',(30.82,2.5,.22),(3.8,5.4,.08),pave,'Passage_portail')
b.box('Bande gazon avant',(14,-3.05,.035),(29,1.3,.07),grass,'Gazon')
b.box('Bordure trottoir',(17,-4.1,.03),(36.2,.18,.24),white,'Bordures')
print('STAGE architecture complete',flush=True)
# Smooth ringed trunks, curved rachises, and folded individual pinnate leaflets.
def palm(x,y,h,L,fronds=22,pairs=21,radius=.18,high=False,group_override=None):
 group=group_override or ('Palmiers_hauts' if high else 'Palmiers_jardin');verts=[];faces=[];uv=[];rings=max(12,int(h/.27));ns=12
 for j in range(rings+1):
  t=j/rings;r=radius*(1-.40*t)*(1+.045*(j%2));cx=x+.12*math.sin(t*1.5);cy=y+.06*math.sin(t*2.1)
  for k in range(ns+1):a=k*math.tau/ns;verts.append((cx+r*math.cos(a),cy+r*math.sin(a),.2+h*t));uv.append((k/ns,h*t/.75))
 for j in range(rings):
  for k in range(ns):a=j*(ns+1)+k;faces.append((a,a+1,a+ns+2,a+ns+1))
 ob=b.mesh('Tronc palme',verts,faces,bark,'Troncs_'+group,uv=uv)
 for f in ob.data.polygons:f.use_smooth=True
 root=Vector((x+.12*math.sin(1.5),y+.06*math.sin(2.1),h+.2));lv=[];lf=[];mi=[];rv=[];rf=[]
 for j in range(fronds):
  a=j*2.399+rng.uniform(-.08,.08);d=Vector((math.cos(a),math.sin(a),0));side=Vector((-math.sin(a),math.cos(a),0));length=L*rng.uniform(.82,1.14);lift=rng.uniform(.3,.6)
  if j<fronds*.22:elev=rng.uniform(.75,1.2);drop=rng.uniform(.3,.55)
  elif j<fronds*.72:elev=rng.uniform(.25,.70);drop=rng.uniform(.8,1.3)
  else:elev=rng.uniform(-.10,.20);drop=rng.uniform(1.1,1.5)
  drop*=min(1.0,length/2.0)
  def path(t):
   p=root+d*(length*math.cos(elev)*t)+Vector((0,0,length*math.sin(elev)*t+lift*math.sin(math.pi*t)-drop*t*t))
   if group_override=='Fougeres':p.z=max(.18,p.z)
   return p
  # A continuous slender 4-sided rachis is much lighter than separate cylinders.
  offset=len(rv)
  for k in range(9):
   t=k/8;p=path(t);w=.032*(1-.82*t)
   for q in (side*w,Vector((0,0,w)),side*(-w),Vector((0,0,-w))):rv.append(tuple(p+q))
  for k in range(8):
   for m in range(4):aa=offset+k*4+m;bb=offset+k*4+(m+1)%4;rf.append((aa,bb,bb+4,aa+4))
  for k in range(pairs):
   t=.13+.85*(k+.5)/pairs;p=path(t);ll=length*.30*(math.sin(math.pi*t)**.6)*rng.uniform(.85,1.08)
   for sg in (-1,1):
    tip=p+side*(sg*ll)+d*(ll*.34)+Vector((0,0,-ll*.4));mid=p.lerp(tip,.52);width=.045*(1-.35*t);cross=d*width;ridge=mid+Vector((0,0,.022));base=len(lv)
    lv.extend(map(tuple,[p,mid+cross,tip,mid-cross,ridge]));shade=rng.choices(range(7),[2,3,3,2,1,2,1])[0]
    for f in [(0,1,4),(1,2,4),(2,3,4),(3,0,4)]:lf.append(tuple(base+i for i in f));mi.append(shade)
 b.mesh('Rachis des palmes',rv,rf,stemmat,'Rachis_'+group)
 ob=b.mesh('Folioles individuelles',lv,lf,leafmats[0],'Feuillage_'+group)
 for m in leafmats[1:]:ob.data.materials.append(m)
 for f,i in zip(ob.data.polygons,mi):f.material_index=i
# Foreground Washingtonia and taller royal palms behind the wall.
for p in [(2.2,-2.55,10.8,2.6,.24),(7.0,-2.50,14.2,2.9,.28),(.8,1.1,9.2,2.5,.22)]:palm(p[0],p[1],p[2],p[3],fronds=34,pairs=27,radius=p[4],high=True)
for x,y,h,L in [(10,2.6,7.2,2.6),(17,3.2,7.0,2.5),(30.4,7.3,8.5,2.8),(5,13,6.5,2.3),(32,13.5,6.5,2.4)]:palm(x,y,h,L,fronds=30,pairs=25,radius=.17)
# Areca groups: several slim stems and lower, denser crowns.
for x,y in [(6.8,2.4),(19,1.7),(4.2,10),(31.7,11.0)]:
 for dx,dy,hh in [(-.35,-.1,3.5),(.20,.25,4.6),(.45,-.25,4.0)]:palm(x+dx,y+dy,hh,1.65,fronds=24,pairs=22,radius=.075)
# Fan palms: pleated radial leaf surfaces, with physical stems.
def fan_palm(x,y,h=1.0,r=1.0):
 b.rod('Tronc palmier eventail',(x,y,.15),(x,y,h),.16,bark,'Palmiers_eventail',8);v=[];f=[];midx=[]
 for j in range(22):
  a=j*2.399;d=Vector((math.cos(a),math.sin(a),0));side=Vector((-math.sin(a),math.cos(a),0));base=Vector((x,y,h));P=base+d*r*.85+Vector((0,0,.2+rng.random()*.3));up=(d*.45+Vector((0,0,.88))).normalized();R=r*rng.uniform(.65,.95)
  b.rod('Petiole eventail',base,P,.018,stemmat,'Palmiers_eventail',5)
  for k in range(20):
   aa=-1.15+k*2.3/20;bb=-1.15+(k+1)*2.3/20;A=P+(up*math.cos(aa)+side*math.sin(aa))*R;B=P+(up*math.cos(bb)+side*math.sin(bb))*R;M=(A+B)/2+d*.05;k0=len(v);v.extend(map(tuple,[P,A,B,M]));f.extend([(k0,k0+1,k0+3),(k0,k0+3,k0+2)]);midx.extend([j%7,(j+2)%7])
 ob=b.mesh('Eventails plisses',v,f,leafmats[0],'Palmiers_eventail')
 for m in leafmats[1:]:ob.data.materials.append(m)
 for face,i in zip(ob.data.polygons,midx):face.material_index=i
for x,y,h,r in [(12,-.75,1.0,1.7),(17,-.95,1.1,1.9),(20.2,.2,.9,1.6),(3.5,2,.5,1.0),(25,3.5,.7,1.0)]:fan_palm(x,y,h,r)
# Broad Strelitzia/banana leaves with curved midribs and a folded blade surface.
def banana(x,y,h=4.5):
 for j in range(8):
  a=j*2.399;d=Vector((math.cos(a),math.sin(a),0));side=Vector((-math.sin(a),math.cos(a),0));elev=rng.uniform(.65,1.28);L=h*rng.uniform(.45,.62);base=Vector((x+.12*math.cos(a),y+.12*math.sin(a),h*rng.uniform(.35,.48)))
  b.rod('Tige strelitzia',(x,y,.2),base,.045,stemmat,'Bananiers',7);v=[];f=[]
  for k in range(11):
   t=k/10;C=base+d*(L*math.cos(elev)*t)+Vector((0,0,L*math.sin(elev)*(t-.20*t*t*t)));w=.44*(math.sin(math.pi*t)**.65)
   if k>5 and k%3==0:w*=.74
   for u in (-1,-.5,0,.5,1):v.append(tuple(C+side*(u*w)+Vector((0,0,-abs(u)*.07))))
  for k in range(10):
   for q in range(4):ii=k*5+q;f.append((ii,ii+1,ii+6,ii+5))
  ob=b.mesh('Grande feuille courbe',v,f,leafmats[(j+2)%7],'Bananiers')
  for face in ob.data.polygons:face.use_smooth=True
for x,y,h in [(5.4,.9,4.7),(8.3,1.5,4.2),(25.2,2.1,5.2),(28.0,5,4.4),(3.0,9.5,3.8),(30,12,4.6)]:banana(x,y,h)
# Silver-green agave rosettes and dense, low groundcover.
def rosette(x,y,s=.8):
 v=[];f=[]
 for j in range(25):
  a=j*2.399;d=Vector((math.cos(a),math.sin(a),0));side=Vector((-math.sin(a),math.cos(a),0));offset=len(v);L=s*rng.uniform(.7,1.15)
  for k in range(6):
   t=k/5;p=Vector((x,y,.18))+d*L*t+Vector((0,0,s*(.35*math.sin(math.pi*t)+.18*t)));w=s*.12*math.sin(math.pi*t)
   for u in (-1,0,1):v.append(tuple(p+side*u*w+Vector((0,0,-abs(u)*.025))))
  for k in range(5):
   for q in range(2):i=offset+k*3+q;f.append((i,i+1,i+4,i+3))
 b.mesh('Rosette agave',v,f,silverleaf,'Agaves')
for x,y,s in [(2,-1.25,.7),(9,-1.5,.65),(14.2,-1.3,.65),(22.5,-1.2,.9),(26.8,-1.1,.65),(31,3,.75),(3,5,.8)]:rosette(x,y,s)
# Clipped hedges with actual volume and a source leaf texture, not flat cutouts.
for x,y,w,d,h in [(24.0,-.25,2.6,.65,1.3),(27.5,.1,.7,1.1,2.3),(.8,5.5,1.0,3.0,1.5),(7.0,5.8,2.3,1.4,1.1),(32.2,14,1.2,2.3,1.3)]:
 b.box('Haie taillee',(x,y,h/2+.14),(w,d,h),hedge,'Haies',bevel=.10)
# Low tussock leaves break up bare soil between the feature plants.
v=[];f=[]
for j in range(180):
 x=rng.uniform(.2,27.2);y=rng.uniform(-1.75,-.3)
 if 10.5<x<13.4 or 15.2<x<18.8:continue
 for k in range(5):
  a=rng.random()*math.tau;L=rng.uniform(.20,.45);base=len(v);root=Vector((x,y,.2));tip=root+Vector((L*.6*math.cos(a),L*.6*math.sin(a),L));side=Vector((-math.sin(a),math.cos(a),0))*.018;v.extend(map(tuple,[root-side,root+side,tip]));f.append((base,base+1,base+2))
b.mesh('Herbes basses',v,f,leafmats[1],'Couvre_sol')
# Rounded shrubs and medium trees fill the side and rear garden.
for x,y,h in [(1.5,7,2.8),(6,16,3.5),(8.7,17,3.0),(32,16,2.5),(27,16.6,2.2),(11,3.5,1.1)]:
 b.rod('Tronc arbuste',(x,y,.2),(x,y,h*.7),.08,wood,'Arbustes',7);verts=[];faces=[]
 for zz,r in ((h*.45,.55),(h*.72,1.0),(h*.92,.72),(h,.12)):
  for j in range(12):a=j*math.tau/12;rr=r*rng.uniform(.85,1.1);verts.append((x+rr*math.cos(a),y+rr*math.sin(a),zz))
 for k in range(3):
  for j in range(12):i=k*12+j;c=k*12+(j+1)%12;faces.append((i,c,c+12,i+12))
 b.mesh('Couronne arbuste',verts,faces,hedge,'Arbustes')
# Low pinnate fern-like clumps fill the foreground between the feature plants.
for i in range(29):
 palm(.6+i*.93,-1.2+rng.uniform(-.25,.25),.22,rng.uniform(.65,.85),fronds=14,pairs=12,radius=.025,group_override='Fougeres')
# Irregular, rounded leaf-textured shrubs fill the understorey rather than bare earth.
for j in range(90):
 if j<66:x=rng.uniform(.6,27.8);y=rng.uniform(.5,4.4)
 else:x=rng.uniform(.5,27.0);y=rng.uniform(-1.6,-.3)
 rx=rng.uniform(.35,.72);ry=rng.uniform(.30,.62);hh=rng.uniform(.45,1.1);verts=[];faces=[];uv=[];nr,ns=8,12
 for row in range(nr):
  lat=-math.pi/2+math.pi*(row+.5)/nr
  for k in range(ns):
   a=k*math.tau/ns;rr=math.cos(lat)*rng.uniform(.90,1.08);verts.append((x+rx*rr*math.cos(a),y+ry*rr*math.sin(a),.18+hh*.5+hh*.5*math.sin(lat)));uv.append((k/ns*2,row/(nr-1)*2))
 for row in range(nr-1):
  for k in range(ns):i=row*ns+k;c=row*ns+(k+1)%ns;faces.append((i,c,c+ns,i+ns))
 faces.append(tuple(reversed(range(ns))));faces.append(tuple((nr-1)*ns+k for k in range(ns)))
 ob=b.mesh('Massif arbustif dense',verts,faces,hedge,'Sous_bois',uv=uv)
 for face in ob.data.polygons:face.use_smooth=True
# One understated street lamp from the reference, attached to the verge.
b.rod('Mat lampadaire',(1,-3.3,.0),(1,-3.3,6.2),.055,black,'Lampadaire',8);b.rod('Potence lampadaire',(1,-3.3,6.2),(-.3,-3.3,6.2),.04,black,'Lampadaire',8);b.box('Lanterne lampadaire',(-.3,-3.3,5.95),(.25,.25,.42),black,'Lampadaire')
# Bake bevels only on the few hedge volumes; vegetation is already mesh geometry.
b.checks=[dict(name='baie_panorama_percee',origin=[18,4,3],direction=[0,1,0],length=2,hit=False),dict(name='mur_pierre_solide',origin=[11.7,4,3],direction=[0,1,0],length=2,hit=True)]
print('STAGE export',len(bpy.context.scene.objects),'objects',flush=True)
b.export([36.4,25.8,17.8],dict(direction=(.7,-1.8,.18),detail=(22,1,3),detail_width=26),'Tropical villa V2: horizontally stone-clad house with actual recessed panoramic glazing, white rear wings, boundary wall, dark gate and detailed geometric planting: ringed trunks, curved rachises, folded palm leaflets, fan palms, broad Strelitzia leaves, agaves and hedges. Hidden architecture and planting layout inferred from multi-view collage.')
