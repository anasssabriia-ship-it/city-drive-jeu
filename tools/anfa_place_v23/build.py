"""Anfa Place: full architectural mesh, relief cladding and detailed roof/site."""
import os,sys,math,random,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/all_new_models_v23');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('anfa_place');T=b.out/'textures';rng=random.Random(2801);ann=json.loads((b.out/'facade_annotations.json').read_text())
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
def tex(name,file,rough=.85):return b.mat(name,(1,1,1),rough,image=T/file)
stone=tex('Pierre ocre sable','pierre.jpg');pave=tex('Dallage calcaire','dallage.jpg');roof=tex('Gravier toiture','gravier.jpg');white=tex('Murets blancs','enduit.jpg');granite=tex('Granit service','granit.jpg');soil=tex('Terre','terre.jpg');frame=mat('Menuiserie bronze',(47,57,49),.4,.45);steel=mat('Acier technique',(98,105,100),.4,.5);dark=mat('Parement technique',(64,68,63));metal=mat('Mobilier anthracite',(49,55,49),.4,.4);letter=mat('Lettres metal blanc',(220,221,207),.36,.5);roofglass=mat('Verriere bleu petrole',(47,83,91),.29,.22)
glass=tex('Vitrage facade photographie','vitrage.jpg',.45);entry=tex('Entree photographie','entree.jpg',.45)
for m in (glass,entry):m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.16
stonevariants=[mat('Pierre chevrons '+str(i),rgb) for i,rgb in enumerate([(157,116,72),(181,140,92),(146,105,66),(172,129,83),(189,148,100)])]
greens=[mat('Vegetation '+str(i),rgb) for i,rgb in enumerate([(49,79,28),(76,102,30),(98,118,39),(65,94,35),(113,130,45)])];trunkmat=mat('Ecorce palmier',(112,98,71));blueflower=mat('Fleurs bleues',(107,158,206));whiteflower=mat('Fleurs blanches',(223,228,205));yellowflower=mat('Fleurs jaunes',(181,170,49))
W,D,H=144,82,13.5
# Three elevations have actual, deep window bays separated by thick stone fins.
front=[]
for a,c in ann['world_ranges']:
 front.extend([(a,c,.65,5.5),(a,c,6.0,11.5)])
b.wall('X',.35,0,W,.25,H,front,stone,.7)
for index,(a,c,z0,z1) in enumerate(front):
 pane=tex('Baie source '+str(index),'baie_mesuree_'+str(index//2)+'_'+str(index%2)+'.jpg',.5)
 b.window('Baie facade longue','X',0,a,c,z0,z1,frame,pane,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,z0,z1)
 # Deep stone reveals and external vertical fins; independent projecting mesh.
 if z0<1:
  b.box('Ailette pierre',(a-.5,-.48,6.85),(.55,1.65,13.2),stone,'Ailettes')
 b.box('Linteau bronze',((a+c)/2,-.05,z1+.18),(c-a,.22,.38),dark,'Bandeaux')
left=[]
for y in range(17,68,7):left.extend([(y,y+4.7,.65,5.5),(y,y+4.7,6,11.5)])
b.wall('Y',.35,.7,D-.7,.25,H,left,stone,.7)
for a,c,z0,z1 in left:
 b.window('Baie facade ouest','Y',0,a,c,z0,z1,frame,glass,-1)
 if z0<1:b.box('Ailette ouest',(-.48,a-.5,6.85),(1.65,.55,13.2),stone,'Ailettes')
# The main entrance on the short east elevation is set back 1.6 metres.
entryA,entryB=46,70
b.wall('Y',W-.35,.7,D-.7,.25,H,[(entryA,entryB,.25,11.4)],stone,.7)
b.wall('Y',W-1.65,entryA,entryB,.25,11.4,[(entryA+.55,entryB-.55,.35,10.8)],granite,.35)
b.window('Grande entree','Y',W-1.8,entryA+.55,entryB-.55,.35,10.8,frame,entry,1);b.painted_uv(b.groups['Vitrages'][-1],'Y',entryA+.55,entryB-.55,.35,10.8)
for yy in (entryA+.4,entryB-.4):b.box('Tableau entree',(W-.8,yy,5.8),(2,.6,11.6),stone,'Porche')
b.box('Linteau monumental entree',(W-.85,58,12),(2.5,25.2,1.65),stone,'Porche')
# Service elevation: sparse real doors and windows, dark equipment enclosure.
rear=[]
for x in (9,28,48,72,94,119,135):rear.append((x,x+2.8,.3,4.1))
b.wall('X',D-.35,.7,W-.7,.25,H,rear,granite,.7)
for a,c,z0,z1 in rear:b.window('Porte service','X',D,a,c,z0,z1,frame,dark,1)
for x in (15,40,67,101,132):
 b.box('Gaine technique arriere',(x,D+.3,6),(2,1.5,12),granite,'Gaines_service')
 for zz in (2,6,10):b.box('Trappe service',(x+.1,D+1.08,zz),(1.3,.06,.7),dark,'Gaines_service')
b.box('Plancher centre commercial',(72,41,.3),(142.6,80.6,.6),pave,'Planchers')
# Roof deck has a true opening under the central barrel skylights.
for x0,x1,y0,y1 in [(0,42,0,D),(112,W,0,D),(42,112,0,30),(42,112,44,D)]:b.box('Dalle toiture',((x0+x1)/2,(y0+y1)/2,H-.18),(x1-x0,y1-y0,.36),roof,'Toiture')
for yy in (.35,D-.35):b.box('Acrotere longitudinal',(72,yy,H+.35),(W,.7,.7),stone if yy<1 else granite,'Acroteres')
for xx in (.35,W-.35):b.box('Acrotere lateral',(xx,41,H+.35),(.7,D,.7),stone,'Acroteres')
# Relief chevrons: physical thin stone strips on a mesh, not a facade decal.
def relief(axis,fixed,start,end,height=13.3):
 vertices=[];faces=[];indices=[]
 def world(u,z,d):return (u,fixed-d,z) if axis=='X' else (fixed+d,u,z)
 def bar(a,c,z,zz,shade):
  if min(z,zz)<.4 or max(z,zz)>height:return
  du,dz=c-a,zz-z;L=math.hypot(du,dz);offu=-dz/L*.032;offz=du/L*.032;v=len(vertices)
  for depth in (.015,.065):
   for u,h in [(a+offu,z+offz),(c+offu,zz+offz),(c-offu,zz-offz),(a-offu,z-offz)]:vertices.append(world(u,h,depth))
  for q in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:faces.append(tuple(v+i for i in q));indices.append(shade)
 u=start
 while u<end-.2:
  width=min(2.1,end-u);mid=u+width/2
  for k in range(79):
   z=.45+k*.165;rise=width*.33;shade=rng.randrange(len(stonevariants));bar(u+.025,mid,z,z+rise,shade);bar(mid,u+width-.025,z+rise,z,shade)
  u+=width
 ob=b.mesh('Chevrons pierre en relief',vertices,faces,stonevariants[0],'Chevrons_'+axis)
 for m in stonevariants[1:]:ob.data.materials.append(m)
 for f,i in zip(ob.data.polygons,indices):f.material_index=i
relief('X',-.012,0,30);relief('X',-.012,130,144)
relief('Y',W+.012,.4,43);relief('Y',W+.012,72,81.6)
# Left blind areas mirror the physical relief without double faces.
# This side is exterior towards negative X, therefore build at fixed 0 then mirror relief depths.
prior=set(bpy.data.objects);relief('Y',-.012,.5,15);relief('Y',-.012,72,81.5)
for ob in set(bpy.data.objects)-prior:
 for v in ob.data.vertices:v.co.x=-abs(v.co.x)
# Stone expansion joints and roof flashings across blind areas.
for axis,fixed,start,end in [('X',-.10,0,30),('X',-.10,130,144),('Y',144.10,0,44),('Y',144.10,72,82)]:
 for u in range(int(start),int(end),3):
  loc=(u,fixed,H/2) if axis=='X' else (fixed,u,H/2);dims=(.02,.025,H-.3) if axis=='X' else (.025,.02,H-.3);b.box('Joint facade',loc,dims,dark,'Joints_pierre')
# Barrel vaults: real bowed segmented glass panels, ribs and end glazing.
for lo,hi in [(42.1,63.8),(64.2,88.8),(89.2,111.9)]:
 cy=37;ry=6.85;rise=2.25;nseg=20;steps=max(4,round((hi-lo)/2));verts=[];faces=[]
 for j in range(steps+1):
  x=lo+(hi-lo)*j/steps
  for k in range(nseg+1):t=math.pi*k/nseg;verts.append((x,cy-ry*math.cos(t),H+.15+rise*math.sin(t)))
 for j in range(steps):
  for k in range(nseg):i=j*(nseg+1)+k;faces.append((i,i+1,i+nseg+2,i+nseg+1))
 b.mesh('Verre voute',verts,faces,roofglass,'Verrieres',thick=.045)
 for j in range(steps+1):
  x=lo+(hi-lo)*j/steps
  for k in range(nseg):
   a=verts[j*(nseg+1)+k];c=verts[j*(nseg+1)+k+1];b.rod('Arc verriere',a,c,.035,steel,'Ossature_verrieres',6)
 for k in (0,5,10,15,20):b.rod('Panne verriere',verts[k],verts[steps*(nseg+1)+k],.04,steel,'Ossature_verrieres',6)
 for x in (lo,hi):
  v=[(x,cy,H+.15)]+[(x,cy-ry*math.cos(math.pi*k/nseg),H+.15+rise*math.sin(math.pi*k/nseg)) for k in range(nseg+1)]
  b.mesh('Pignon verriere',v,[(0,k+1,k+2) for k in range(nseg)],roofglass,'Verrieres')
# Recessed rooftop plant rooms and access stair enclosures.
for x,y,w,d,h in [(16,15,13,10,2.6),(29,61,15,11,2.7),(116,64,16,9,2.4),(120,18,10,9,2.3),(70,66,16,9,2.1),(91,16,12,9,2.2)]:
 b.box('Local technique toit',(x,y,H+h/2),(w,d,h),white,'Locaux_toiture');b.box('Toit local',(x,y,H+h+.10),(w+.3,d+.3,.20),roof,'Locaux_toiture')
 for j in range(8):b.box('Persienne local',(x-w/2-.025,y,H+.4+j*.2),(.04,d*.6,.065),dark,'Persiennes')
 b.box('Porte acces toit',(x,y-d/2-.025,H+1),(1.1,.08,2),dark,'Locaux_toiture')
# HVAC, plinths, real fan rings and grille slats, plus rectangular ducts.
for row,y in enumerate((9,23,55,73)):
 for col,x in enumerate(range(9,140,13)):
  if any(abs(x-a)<w/2+2 and abs(y-c)<d/2+2 for a,c,w,d,h in [(16,15,13,10,2.6),(29,61,15,11,2.7),(116,64,16,9,2.4),(120,18,10,9,2.3),(70,66,16,9,2.1),(91,16,12,9,2.2)]):continue
  ww=3+rng.random()*1.3;dd=2.1+rng.random();hh=1.2+rng.random()*.8
  b.box('Socle clim',(x,y,H+.16),(ww+.5,dd+.5,.32),pave,'HVAC');b.box('Centrale clim',(x,y,H+.32+hh/2),(ww,dd,hh),white if col%3 else steel,'HVAC')
  for k in range(6):b.box('Grille clim',(x,y-dd/2-.025,H+.50+k*(hh-.3)/6),(ww-.3,.04,.055),dark,'Grilles_HVAC')
  for xx in (x-ww*.23,x+ww*.23):
   zz=H+.34+hh
   for k in range(16):a=k*math.tau/16;c=(k+1)*math.tau/16;b.rod('Anneau ventilateur',(xx+.52*math.cos(a),y+.52*math.sin(a),zz),(xx+.52*math.cos(c),y+.52*math.sin(c),zz),.022,dark,'Ventilateurs',5)
   for k in range(6):a=k*math.tau/6;b.rod('Pale ventilateur',(xx,y,zz),(xx+.46*math.cos(a),y+.46*math.sin(a),zz),.04,dark,'Ventilateurs',5)
for x in (37,55,103):
 for y0,y1 in [(7,28),(46,76)]:
  b.box('Gaine rectangulaire',(x,(y0+y1)/2,H+.8),(1.2,y1-y0,.8),steel,'Conduits')
  for y in range(y0,y1,3):b.box('Collier gaine',(x,y,H+.8),(1.28,.08,.86),dark,'Conduits')
for x in range(10,140,9):
 for y in (28,47):b.box('Lanterneau ponctuel',(x,y,H+.25),(1.5,1.3,.5),white,'Lanterneaux');b.box('Verre lanterneau',(x,y,H+.52),(1.25,1.05,.06),roofglass,'Lanterneaux')
# Parvis, real planted retaining beds, ramps and public furniture. No full roads.
b.box('Socle ilot',(72,41,-.25),(165,103,.5),pave,'Socle')
for x,y,w,d in [(72,-6,161,10),(72,88,161,8),(-6,41,10,83),(150,41,10,83)]:b.box('Trottoir',(x,y,.10),(w,d,.2),pave,'Parvis')
for y in (-10.7,92.5):b.box('Bordure calcaire',(72,y,.08),(164,.25,.36),white,'Bordures')
for x in (-10.2,154.3):b.box('Bordure calcaire',(x,41,.08),(.25,102,.36),white,'Bordures')
def bed(x,y,w,d,z=.2):
 b.box('Muret massif',(x,y,z+.35),(w,d,.7),pave,'Massifs');b.box('Terre vegetale',(x,y,z+.71),(w-.25,d-.25,.035),soil,'Massifs')
for x in range(3,144,12):bed(x,-3.2,10.5,3.3)
for y in range(4,82,12):bed(-3.2,y,3.3,10.2)
for y in (5,20,35,76):bed(148,y,4,10)
for x in (15,43,73,103,132):bed(x,86,18,3)
# White raised terraces behind the landscape, seen in the panoramic view.
for x,w in [(12,22),(42,28),(77,22),(107,24)]:b.box('Muret blanc arriere massif',(x,-.9,1.0),(w,.4,1.7),white,'Murets_blancs')
# Entry stairs and accessible ramp on east facade.
for k in range(4):h=.2+(4-k)*.15;b.box('Marche entree',(145.3+k*.45,58,h/2),(.47,23.4,h),pave,'Escaliers')
b.mesh('Rampe PMR',[(145,42,.2),(152,42,.2),(152,51,.2),(145,51,.2),(145,42,.8),(152,42,.2),(152,51,.2),(145,51,.8)],[(0,1,2,3),(4,7,6,5),(0,4,5,1),(3,2,6,7),(0,3,7,4)],pave,'Rampe')
for y in (42,51):
 for j in range(6):
  t=j/5;x=145+7*t;z=.8-.6*t;b.rod('Poteau rampe',(x,y,z),(x,y,z+.95),.025,steel,'Rampe_garde_corps')
 for dz in (.45,.95):b.rod('Lisse rampe inclinee',(145,y,.8+dz),(152,y,.2+dz),.022,steel,'Rampe_garde_corps')
# Native 3D roof letters on the entrance side.
ob=b.text('Lettres ANFA PLACE MALL','ANFA PLACE MALL',(144.45,25,14.6),2.45,letter,'Enseignes',side=True);ob.data.update()
# Source logo is supported by a separate shallow sign surface.
logo=tex('Logo Anfa extrait','logo.png',.5);node=logo.node_tree.nodes.get('Image Texture');logo.node_tree.links.new(node.outputs['Alpha'],logo.node_tree.nodes['Principled BSDF'].inputs['Alpha']);logo.surface_render_method='DITHERED'
b.mesh('Logo Anfa entree',[(144.39,33,4.7),(144.39,43.5,4.7),(144.39,43.5,11.5),(144.39,33,11.5)],[(0,1,2,3)],logo,'Logo',thick=.035,uv=[(0,0),(1,0),(1,1),(0,1)])
# Pylon with source-derived individual tenant logos on its actual raised volume.
tot=tex('Logos enseignes totem','totem.jpg',.6);b.box('Totem enseignes',(150,16,6.2),(1.1,3.2,12.4),white,'Totem');b.box('Socle totem',(150,16,.35),(2,4,.7),pave,'Totem')
b.mesh('Face totem',[(150.565,14.5,.6),(150.565,17.5,.6),(150.565,17.5,12.2),(150.565,14.5,12.2)],[(0,1,2,3)],tot,'Totem',uv=[(0,0),(1,0),(1,1),(0,1)])
# Public lighting, bollards, benches and paving joints.
for x in range(0,145,16):
 for y in (-8.6,90):
  b.rod('Mat eclairage',(x,y,.2),(x,y,10),.075,metal,'Lampadaires',8);b.rod('Potence',(x,y,10),(x+1.8,y,10),.055,metal,'Lampadaires',6);b.box('Lanterne',(x+1.7,y,9.93),(1,.3,.14),metal,'Lampadaires')
for y in range(7,82,16):
 for x in (-8.5,152.5):b.rod('Mat eclairage lateral',(x,y,.2),(x,y,9.5),.075,metal,'Lampadaires',8);b.box('Lanterne laterale',(x,y+.6,9.5),(.3,1.7,.14),metal,'Lampadaires')
for x in range(-5,153,4):
 for y in (-9,91):b.rod('Borne',(x,y,.2),(x,y,1.2),.095,steel,'Bornes',8)
for y in range(0,84,4):
 for x in (-9,153):b.rod('Borne laterale',(x,y,.2),(x,y,1.2),.095,steel,'Bornes',8)
for x in (14,39,69,98,124):
 for y in (-7,88):
  for k in range(5):b.box('Lame banc',(x,y+k*.11,.68),(2.5,.085,.09),stonevariants[1],'Bancs')
  for xx in (x-.85,x+.85):b.box('Pied banc',(xx,y+.22,.4),(.13,.5,.5),metal,'Bancs')
for x in range(-8,155,2):b.box('Joint trottoir',(x,-7.2,.207),(.012,5.6,.008),granite,'Joints_sol')
print('ARCHITECTURE READY',flush=True)

# Detailed geometric planting, adapted from the saved tropical villa pipeline.
leafmats=[mat("Palme verte "+str(i),rgb) for i,rgb in enumerate([(42,72,27),(57,86,30),(72,102,34),(91,116,40),(108,128,48),(47,84,36),(78,111,49)])];stemmat=mat("Tiges palmes",(78,94,40));bark=b.mat("Ecorce annulee",(1,1,1),.95,image=T/"ecorce.jpg");silverleaf=mat("Agaves",(116,139,116))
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


# Palm trees belong to the landscaped mall plot, without cars or road meshes.
for x in range(4,143,14):palm(x,-3.1,rng.uniform(7,10.4),2.9,fronds=25,pairs=20,radius=.18)
for y in range(6,82,13):palm(-3.1,y,rng.uniform(7.3,10),2.7,fronds=24,pairs=19,radius=.18)
for y in (5,20,35,76):palm(148,y,rng.uniform(8,10.5),3,fronds=26,pairs=20,radius=.2)
for x in (16,43,74,104,133):palm(x,86,rng.uniform(6.5,8),2.6,fronds=22,pairs=18,radius=.16)
for x,y in [(2,-3),(26,-3),(62,-3),(97,-3),(137,-3),(-3,17),(-3,57),(148,5),(148,76)]:fan_palm(x+2,y,1.4,1.6)
for x,y in [(10,-3),(34,-3),(49,-3),(76,-3),(110,-3),(129,-3),(-3,26),(-3,68),(148,30),(148,78)]:rosette(x,y,1.1)
# Dense rounded foliage clumps: ellipsoids built as individual folded leaves.
def shrub(x,y,z,rx=.8,ry=.65,h=.8,flowers=False):
 verts=[];faces=[];mi=[]
 for j in range(80):
  az=j*2.399;zz=rng.uniform(-.8,1);radius=math.sqrt(1-zz*zz);P=Vector((x+rx*radius*math.cos(az),y+ry*radius*math.sin(az),z+h*(.5+.5*zz)));side=Vector((-math.sin(az),math.cos(az),0))*.15;along=Vector((math.cos(az),math.sin(az),.35))*.24;base=len(verts);verts.extend(map(tuple,[P-along,P+side,P+along,P-side,P+Vector((0,0,.06))]));shade=rng.randrange(5)
  for f in [(0,1,4),(1,2,4),(2,3,4),(3,0,4)]:faces.append(tuple(base+i for i in f));mi.append(shade)
 ob=b.mesh('Feuilles massif',verts,faces,greens[0],'Arbustes')
 for m in greens[1:]:ob.data.materials.append(m)
 for f,i in zip(ob.data.polygons,mi):f.material_index=i
 if flowers:
  vv=[];ff=[]
  for j in range(28):
   a=j*2.399;r=math.sqrt(rng.random());cx=x+rx*r*math.cos(a);cy=y+ry*r*math.sin(a);cz=z+h*(.5+.5*math.sqrt(1-r*r))+.025
   for petal in range(5):
    aa=petal*math.tau/5;start=len(vv);vv.extend([(cx,cy,cz),(cx+.10*math.cos(aa-.35),cy+.10*math.sin(aa-.35),cz+.025),(cx+.10*math.cos(aa+.35),cy+.10*math.sin(aa+.35),cz+.025)]);ff.append((start,start+1,start+2))
  b.mesh('Fleurs de massif',vv,ff,blueflower if flowers==1 else whiteflower,'Fleurs')
for x in range(0,146,3):
 shrub(x,-3.9,.94,.9,.65,.75,1 if x%9 else 2)
 shrub(x,-2.1,.94,.7,.5,.65)
for y in range(2,82,3):
 shrub(-3.9,y,.94,.65,.9,.9,1 if y%2 else 2)
 if not 40<y<72:shrub(148,y,.94,1.3,.9,.9,1)
for x in range(7,140,3):shrub(x,86,.94,1,.7,.85)
# Small topiary trees between taller palms.
for x in (19,47,82,117):
 b.rod('Tronc topiaire',(x,-3,.94),(x,-3,3.1),.055,trunkmat,'Topiaires',7);shrub(x,-3,2.9,.7,.7,.9)
# End view corners have fuller cycads and flowering beds.
for x,y in [(140,-3),(147,4),(-3,4),(-3,78)]:
 for j in range(4):a=j*1.57;shrub(x+1.4*math.cos(a),y+1.4*math.sin(a),.94,1.1,1.0,1.0,1 if j%2 else 2)
# Additional fine relief on the projecting facade fins.
for a,c in ann['world_ranges']:relief('X',-1.31,a-.76,a-.24)
# A low interior ceiling completes the recessed entrance without a full mall interior.
b.box('Plafond porche',(142.9,58,11.35),(2.1,23.5,.20),dark,'Porche')
# Additional small rooftop extractors and cable trays, avoiding rooms and skylights.
rooms=[(16,15,13,10),(29,61,15,11),(116,64,16,9),(120,18,10,9),(70,66,16,9),(91,16,12,9)]
for yy in (17,33,50,64):
 for xx in range(6,140,8):
  x=xx+rng.uniform(-1,1);y=yy+rng.uniform(-.8,.8)
  if 40<x<114 and 28<y<46:continue
  if any(abs(x-a)<w/2+1.2 and abs(y-c)<d/2+1.2 for a,c,w,d in rooms):continue
  w=rng.uniform(1.1,2.0);d=rng.uniform(.9,1.6);hh=rng.uniform(.35,.75)
  b.box('Petit caisson toiture',(x,y,H+hh/2+.12),(w,d,hh),white,'Petits_equipements')
  for k in range(4):b.box('Fente extracteur',(x,y-d/2-.012,H+.18+k*hh/5),(w*.8,.025,.035),dark,'Petits_equipements')
  b.box('Chapeau extracteur',(x,y,H+hh+.17),(w+.14,d+.14,.10),steel,'Petits_equipements')
for y in (5,78):
 b.box('Chemin de cables',(72,y,H+.16),(135,.35,.20),steel,'Reseaux_toiture')
 for x in range(6,140,6):b.box('Support chemin cables',(x,y,H+.09),(.35,.7,.18),pave,'Reseaux_toiture')
# Fill the planted beds between the feature palms with continuous low masses.
for i in range(79):
 x=.5+i*1.8
 shrub(x,-3.1,.94,.95,.72,rng.uniform(.70,1),1 if i%3 else 2)
for y in range(3,81,2):shrub(-3.1,y,.94,.8,.9,.8,1 if y%3 else 2)
for y in (5,20,35,76):
 for j in range(4):shrub(148,y-3+j*2,.94,1.2,.9,.9,1)

b.checks=[dict(name='baie_longue_percee',origin=[(ann['world_ranges'][0][0]+ann['world_ranges'][0][1])/2,-2,3],direction=[0,1,0],length=3,hit=False),dict(name='mur_aveugle_solide',origin=[10,-2,3],direction=[0,1,0],length=3,hit=True),dict(name='entree_percee',origin=[146,57,4],direction=[-1,0,0],length=4,hit=False)]
print('EXPORTING',len(bpy.context.scene.objects),flush=True)
b.export([165,103,17],dict(direction=(1,-1.6,.7),detail=(144,48,6),detail_width=65),'Anfa Place Mall V2: multi-view architectural reconstruction, long recessed glazed elevations and projecting stone fins, blind herringbone cladding made of physical raised strips, monumental east entrance, raised roof letters, source-derived logo and tenant pylon, true roof openings under bowed skylights, detailed rooftop plant/ducts/grilles/fans, landscaped public forecourt with geometric palms, cycads and blue-white flowers. Dimensions, plant locations and hidden details estimated; opaque photographic glazing, no complete shopping interior.')
