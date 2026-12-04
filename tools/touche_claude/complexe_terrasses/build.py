"""Claude touch-up of complexe_terrasses (base: tools/complexe_terrasses_v23/build.py, Codex).
Same footprint, origin and axes. Changes: thick cantilevered dark slabs with deep noses and light
soffits, opened inclined timber slat canopy on rafters, deeper pavilion slat band with dark backing,
brown ashlar entrance pier, continuous stone planters with round topiaries, darker/fewer roof units,
warmer sampled colours.
Run: blender -b -t 4 --python build.py -- <work_dir>   (after prepare.py <work_dir>)"""
import sys,os,math,random,json
from pathlib import Path
W=Path(sys.argv[sys.argv.index('--')+1])
ROOT=Path(__file__).resolve().parents[3];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(W);sys.path.insert(0,str(ROOT/'tools'))
import bpy,bmesh
from mathutils import Vector
from building_3d_common import Building
b=Building('complexe_terrasses');T=b.out/'textures';rng=random.Random(71);ann=json.loads((b.out/'facade_annotations.json').read_text())
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
def tex(name,file,rough=.8):return b.mat(name,(1,1,1),rough,image=T/file)
stone=tex('Pierre anthracite','pierre_sombre.jpg');cream=tex('Pierre beige','pierre_claire.jpg');pave=tex('Pierre du parvis','dallage.jpg');wood=tex('Bois des brise soleil','bois.jpg');roof=tex('Dalles de toiture','toiture.jpg');glass=tex('Baies photographie RDC','baie.jpg',.52);glassup=tex('Baies photographie etages','baie_etage.jpg',.52);metal=mat('Acier noir',(40,43,39),.4,.5);rail=mat('Acier des garde corps',(131,144,134),.35,.6);vent=mat('Equipements techniques',(52,52,50),.6,.2);joint=mat('Joints',(70,68,62));soil=mat('Terre',(61,49,30));green=[mat('Feuillage '+str(i),rgb,.85) for i,rgb in enumerate([(58,88,28),(84,112,34),(104,128,40),(46,74,27)])];chair=mat('Mobilier clair',(199,187,155));glassrail=b.mat('Verre bleu garde corps',(.23,.39,.42),.18,.1,alpha=.38)
nose=tex('Nez de dalle anthracite','pierre_sombre.jpg',.7);soffit=mat('Sous face claire',(196,180,156),.85);brown=tex('Pierre brune appareillee','pierre_brune.jpg',.85);planterm=tex('Jardinieres pierre claire','jardiniere.jpg',.85);dark=mat('Panneau sombre',(30,28,26),.7);darkwood=mat('Bois sombre fond lames',(74,48,30),.8)
for m in (glass,glassup):m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
# ---- Envelope (kept from Codex): stepped levels, measured openings, side/rear openings.
levels=[(0,30,2,23,.3,4.3,stone),(0,30,3.2,23,4.3,8.4,stone),(1,13,6,22,8.4,11.9,stone),(2,11.8,9.5,21,11.9,14.9,cream)]
for level,(l,r,front,back,z0,z1,m) in enumerate(levels):
 front_holes=[]
 count=5 if level<2 else 2
 for i in range(count):
  a,end=ann['levels'][str(level)]['world_ranges'][i] if str(level) in ann['levels'] else (l+.45+i*(r-l-.9)/count,l+.45+(i+1)*(r-l-.9)/count-.28);front_holes.append((a,end,z0+.3,z1-.65))
 b.wall('X',front+.2,l,r,z0,z1,front_holes,m,.4)
 for i,(a,c,zz,top) in enumerate(front_holes):
  g=tex('Vitrage mesure '+str(level)+' '+str(i),'baie_mesuree_'+str(level)+'_'+str(i)+'.jpg',.55) if str(level) in ann['levels'] else (glass if level==0 else glassup);b.window('Vitrine facade','X',front,a,c,zz,top,metal,g,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,zz,top)
 for x,out in ((l,-1),(r,1)):
  holes=[]
  for yy in range(int(front)+1,int(back)-2,4):holes.append((yy,yy+(2.9 if out==-1 else 1.3),z0+.6,z1-.75))
  b.wall('Y',x-out*.2,front+.4,back-.4,z0,z1,holes,m,.4)
  for a,c,zz,top in holes:b.window('Baie laterale','Y',x,a,c,zz,top,metal,glassup,out)
 rear=[]
 for xx in range(int(l)+2,int(r)-2,6):rear.append((xx,xx+1.4,z0+.75,z1-1))
 b.wall('X',back-.2,l+.4,r-.4,z0,z1,rear,m,.4)
 for a,c,zz,top in rear:b.window('Fenetre service','X',back,a,c,zz,top,metal,glass,1)
 b.box('Plancher',((l+r)/2,(front+back)/2,z0),(r-l,back-front,.22),roof,'Dalles')
# ---- NEW: thick cantilevered slabs. Each slab = roof-tiled deck + deep dark nose ring (upstand
# 5 cm above the deck) + flat light soffit under the overhang, as on the reference.
NOSE=.42
def slab(l,r,y0,y1,top,bottom,wall_y,sides=(True,True),back_nose=False):
 b.box('Dalle terrasse',((l+r)/2,(y0+y1)/2,top-.15),(r-l,y1-y0,.3),roof,'Toitures')
 cap=top+.05;h=cap-bottom
 b.box('Nez de dalle',((l+r)/2,y0+NOSE/2,bottom+h/2),(r-l,NOSE,h),nose,'Nez_de_dalle')
 b.box('Couvertine nez',((l+r)/2,y0+NOSE/2,cap+.012),(r-l+.02,NOSE+.02,.024),rail,'Couvertines')
 for on,x in zip(sides,(l+NOSE/2,r-NOSE/2)):
  if on:
   b.box('Nez de dalle',(x,(y0+NOSE+y1)/2,bottom+h/2),(NOSE,y1-y0-NOSE,h),nose,'Nez_de_dalle')
   b.box('Couvertine nez',(x,(y0+NOSE+y1)/2,cap+.012),(NOSE+.02,y1-y0-NOSE,.024),rail,'Couvertines')
 if back_nose:b.box('Nez de dalle',((l+r)/2,y1-NOSE/2,bottom+h/2),(r-l-2*NOSE,NOSE,h),nose,'Nez_de_dalle')
 # Soffit only under the overhang (in front of the facade), flush with the nose bottom.
 if wall_y-(y0+NOSE)>.05:b.box('Sous face',((l+r)/2,(y0+NOSE+wall_y)/2,bottom+.025),(r-l-2*NOSE*.999,wall_y-(y0+NOSE),.05),soffit,'Sous_faces')
 # Recessed shadow joint along the nose face.
 b.box('Joint creux nez',((l+r)/2,y0-.004,bottom+h*.32),(r-l,.012,.035),dark,'Nez_de_dalle')
# Ground-floor roof: long thick band over the shop fronts (front 0.6, facade 2.2).
slab(-.8,30.8,.6,23.3,4.42,3.6,2.2)
# First floor roof: big cantilever over the left block, shallower over the right wing.
slab(-.8,13.8,1.0,23.3,8.55,7.55,3.4,(True,False))
slab(13.8,30.8,2.4,23.3,8.5,7.8,3.4,(False,True))
# Second-floor roof under the beige crown, crown cornice.
slab(.4,13.6,4.7,22.4,12.05,11.2,6.2)
slab(1.5,12.3,9.05,21.45,15.05,14.35,9.7,back_nose=True)
def glazing_edge(a,c,z):
 A=Vector((*a,z));B=Vector((*c,z));length=(B-A).length;count=math.ceil(length/1.5)
 for j in range(count):
  P=A.lerp(B,(j+.5)/count);ob=b.box('Panneau verre balcon',(P.x,P.y,z+.56),(length/count-.025,.035,1.03),glassrail,'Garde_corps_verre');ob.rotation_euler.z=math.atan2(B.y-A.y,B.x-A.x)
 for j in range(count+1):
  P=A.lerp(B,j/count);b.rod('Montant balcon',P,P+Vector((0,0,1.12)),.022,rail,'Garde_corps')
 b.rod('Lisse balcon',A+Vector((0,0,1.12)),B+Vector((0,0,1.12)),.025,rail,'Garde_corps')
def ring(l,r,y0,y1,z,sides=(True,True)):
 glazing_edge((l,y0),(r,y0),z)
 if sides[0]:glazing_edge((l,y0),(l,y1),z)
 if sides[1]:glazing_edge((r,y0),(r,y1),z)
ring(-.55,30.55,.85,3.4,4.47)
ring(-.55,13.8,1.25,6,8.6,(True,False));glazing_edge((13.8,1.25),(13.8,2.65),8.6);ring(13.8,30.55,2.65,6,8.55,(False,True))
ring(.65,13.35,4.95,9.5,12.1);ring(1.75,12.05,9.3,21.2,15.1)
glazing_edge((13.3,6.5),(30.2,6.5),8.55);glazing_edge((30.2,6.5),(30.2,23.0),8.55)
# ---- Pavilion: glass box, deeper projecting slat band with dark backing (gaps read dark).
l,r,front,back=22,35,-1.2,9.0;z0,z1=.3,4.1
for axis,fixed,start,end,out in [('X',front,l,r,-1),('Y',r,front,back,1),('Y',l,front,back,-1)]:
 holes=[(start+.3,end-.3,.55,3.7)];b.wall(axis,fixed-out*.15,start,end,z0,z1,holes,stone,.3);b.window('Pavillon vitre',axis,fixed,start+.3,end-.3,.55,3.7,metal,glass,out)
b.box('Toit pavillon',(28.5,3.9,4.12),(13.5,10.7,.25),roof,'Toitures')
b.box('Sous face pavillon',(28.6,-1.5,3.97),(13.8,.7,.06),soffit,'Sous_faces')
b.box('Fond lames pavillon',(28.5,-1.42,5.0),(13.6,.06,1.9),darkwood,'Brise_soleil_pavillon');b.box('Fond lames pavillon retour',(35.32,3.8,5.0),(.06,10.6,1.9),darkwood,'Brise_soleil_pavillon')
for k in range(11):
 zz=4.08+k*.182;b.box('Lame bois pavillon face',(28.5,-1.66,zz),(14.0,.36,.12),wood,'Brise_soleil_pavillon');b.box('Lame bois pavillon retour',(35.5,3.75,zz),(.36,10.9,.12),wood,'Brise_soleil_pavillon')
for x in (21.6,26.5,31,35.55):b.box('Ossature lames pavillon',(x,-1.5,5.0),(.08,.12,2.0),metal,'Ossature_bois')
glazing_edge((22.2,-.8),(34.8,-.8),4.3)
# ---- NEW inclined canopy: open slats tilted along the slope, carried by timber rafters, tucked
# under the right-wing slab and falling toward the street (reference: big raked louvres).
x0,x1=13.95,28.9;top=Vector((0,3.35,7.72));bot=Vector((0,-.1,5.55));d=bot-top;ang=math.atan2(-d.z,-d.y)
n=17
for j in range(n):
 P=top.lerp(bot,(j+.5)/n);ob=b.box('Lame inclinee principale',((x0+x1)/2,P.y,P.z),(x1-x0,.21,.05),wood,'Brise_soleil_incline');ob.rotation_euler.x=ang
for x in [x0+.1+k*(x1-x0-.2)/6 for k in range(7)]:
 P=(top+bot)/2;ob=b.box('Chevron auvent',(x,P.y,P.z-.12),(.12,d.length,.2),wood,'Brise_soleil_incline');ob.rotation_euler.x=ang
b.box('Poutre basse auvent',((x0+x1)/2,bot.y,bot.z-.1),(x1-x0,.16,.26),wood,'Brise_soleil_incline')
for x in (15,21.4,28):b.rod('Tirant auvent',(x,3.3,7.65),(x,-.05,5.45),.035,metal,'Ossature_bois');b.rod('Bielle auvent',(x,-.05,5.45),(x,2.0,4.45),.04,metal,'Ossature_bois')
# Pergola, sign frame and logo (kept).
for x in (14.5,21.5):
 for y in (4.8,9):b.box('Poteau pergola',(x,y,9.7),(.13,.13,2.3),wood,'Pergola')
for k in range(16):b.box('Chevron pergola',(14.5+k*7/15,6.9,10.9),(.12,4.7,.13),wood,'Pergola')
for y in (4.7,9.2):b.box('Poutre pergola',(18,y,10.75),(7.3,.14,.2),wood,'Pergola')
for x in (25.2,31.5):b.box('Montant enseigne',(x,1.2,6.7),(.09,.09,2.65),metal,'Enseigne')
for z in (5.7,6.2,6.7,7.2,7.7):b.box('Traverse enseigne',(28.35,1.2,z),(6.7,.07,.07),metal,'Enseigne')
b.box('Cadre enseigne haut',(28.35,1.2,8.0),(6.8,.1,.1),metal,'Enseigne')
logo=tex('Logo extrait reference','logo.png');logo.node_tree.links.new(logo.node_tree.nodes.get('Image Texture').outputs['Alpha'],logo.node_tree.nodes['Principled BSDF'].inputs['Alpha']);logo.surface_render_method='DITHERED'
verts=[(28.35,1.06,7.1)];uv=[(.5,.5)];faces=[]
for j in range(65):a=j*math.tau/64;verts.append((28.35+1.05*math.cos(a),1.06,7.1+1.05*math.sin(a)));uv.append((.5+.5*math.cos(a),.5+.5*math.sin(a)))
for j in range(64):faces.append((0,j+1,j+2))
b.mesh('Disque logo',verts,faces,logo,'Logo',thick=.10,uv=uv)
vs=[];fs=[]
for j in range(48):
 a=j*math.tau/48;c,s=math.cos(a),math.sin(a);vs+=[(28.35+1.1*c,1.13,7.1+1.1*s),(28.35+1.1*c,1.32,7.1+1.1*s)]
for j in range(48):k=(j+1)%48;fs.append((2*j,2*k,2*k+1,2*j+1))
b.mesh('Bague logo',vs,fs,dark,'Logo')
b.box('Pierre brune entree',(14.2,1.8,1.95),(2.4,.5,3.3),brown,'Pierre_brune')
b.box('Pierre brune entree retour',(20.9,1.8,1.95),(.9,.5,3.3),brown,'Pierre_brune')
# ---- Forecourt, steps.
b.box('Socle parvis',(17.2,10.4,-.18),(39.2,29.2,.36),pave,'Socle');b.box('Parvis haut',(17,10.8,.1),(36.9,27.1,.2),pave,'Parvis')
for i in range(5):h=.1+(5-i)*.10;b.box('Marche entree',(18.1,-.8-i*.32,h/2),(5.0,.34,h),pave,'Escaliers')
# ---- NEW vegetation: round clipped topiaries in continuous stone planters (reference look).
def ico(radius,sub=2):
 bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1);v=[tuple(x.co) for x in bm.verts];f=[[x.index for x in p.verts] for p in bm.faces];bm.free();return v,f
BALL=ico(1)
def ball(x,y,z,rad,group='Vegetation'):
 v=[(x+rad*(p[0]*(1+rng.uniform(-.07,.07))),y+rad*(p[1]*(1+rng.uniform(-.07,.07))),z+rad*.92*(p[2]*(1+rng.uniform(-.07,.07)))) for p in BALL[0]]
 ob=b.mesh('Boule taillee',v,BALL[1],green[rng.randrange(4)],group)
 for p in ob.data.polygons:p.use_smooth=True
def shrub(x,y,z,s=.55):
 v=[];f=[]
 for j in range(60):
  a=j*2.399;zz=rng.uniform(.1,.85)*s;rr=s*math.sqrt(max(.05,1-(zz/s-.35)**2));P=Vector((x+rr*.6*math.cos(a),y+rr*.6*math.sin(a),z+zz));D=Vector((math.cos(a),math.sin(a),.35))*s*.45;S=Vector((-math.sin(a),math.cos(a),0))*s*.12;i=len(v);v.extend(map(tuple,[P-D*.3,P+S,P+D,P-S,P+Vector((0,0,.07*s))]));f.extend([(i,i+1,i+4),(i+1,i+2,i+4),(i+2,i+3,i+4),(i+3,i,i+4)])
 b.mesh('Feuilles arbuste',v,f,green[rng.randrange(4)],'Vegetation')
def bed(a,c,z,width=.95,height=.55,axis='X',step=.62,std_every=3,fixed=0,rad=(.36,.46)):
 """Continuous stone planter between a and c, filled with balls and clipped standards."""
 L=c-a;mid=(a+c)/2
 loc=(mid,fixed,z+height/2) if axis=='X' else (fixed,mid,z+height/2);dims=(L,width,height) if axis=='X' else (width,L,height)
 b.box('Jardiniere continue',loc,dims,planterm,'Jardinieres')
 sl=(mid,fixed,z+height+.005) if axis=='X' else (fixed,mid,z+height+.005);sd=(L-.12,width-.12,.03) if axis=='X' else (width-.12,L-.12,.03)
 b.box('Terre jardiniere',sl,sd,soil,'Jardinieres')
 cnt=max(1,int(L/step))
 for i in range(cnt):
  t=a+(i+.5)*L/cnt;px,py=(t,fixed) if axis=='X' else (fixed,t);zt=z+height
  if std_every and i%std_every==1:
   b.rod('Tige topiaire',(px,py,zt),(px,py,zt+.75),.03,wood,'Arbres',5);ball(px,py,zt+1.0,rad[1]*.95)
  else:ball(px,py,zt+rad[0]*.7,rng.uniform(*rad))
bed(-1.0,15.3,.2,fixed=-2.35);bed(20.9,36.6,.2,fixed=-2.35)
bed(-1.0,23.0,.2,axis='Y',fixed=-1.15,width=.9,step=.9);bed(-1.3,23.0,.2,axis='Y',fixed=36.25,width=.9,step=.9)
# Low stone posts framing the entrance (reference: pale stone blocks between planters).
for x in (15.7,20.5):b.box('Borne pierre',(x,-2.35,.75),(.7,.9,1.1),planterm,'Jardinieres')
# Terrace edge planters right behind the glass, every level.
for a,c,y,z in [(.2,21.6,1.45,4.47),(.0,13.0,1.85,8.6),(14.5,24.5,3.25,8.55),(1.2,12.8,5.5,12.1),(2.4,11.4,9.9,15.1)]:bed(a,c,z,.6,.4,step=.6,std_every=4,fixed=y,rad=(.28,.36))
for x,y,z in [(25,19,8.55),(28,12,8.55),(16,17,8.55),(7,18,15.1),(4,12,15.1)]:
 b.box('Bac jardiniere',(x,y,z+.25),(1.3,1.3,.5),planterm,'Jardinieres');b.box('Terre jardiniere',(x,y,z+.51),(1.2,1.2,.035),soil,'Jardinieres');ball(x,y,z+.85,.5)
def tree(x,y,z,h):
 b.rod('Tronc arbre',(x,y,z),(x,y,z+h),.05,wood,'Arbres',7)
 for k in range(5):
  a=k*2.4;tip=(x+.55*math.cos(a),y+.55*math.sin(a),z+h-.2+k*.13);b.rod('Branche',(x,y,z+h*.6),tip,.018,wood,'Arbres',5);shrub(*tip,.55)
for x,y,z,h in [(1.5,-2.35,.75,3.4),(7,-2.35,.75,2.8),(11.5,-2.35,.75,2.4),(25,-2.35,.75,2.2),(32,-2.35,.75,2.2),(35.6,10,.75,3.1),(-1.15,10,.75,3),(25,18,8.55,1.8),(10,5.5,12.5,1.4)]:tree(x,y,z,h)
# Terrace furniture (kept), raised to the new deck heights.
for x,y,z in [(3,4.8,8.55),(6,4.8,8.55),(9,4.8,8.55),(16,6,8.55),(20,6,8.55),(25,10,8.55),(27,15,8.55),(4,12,15.05),(8,15,15.05),(25,3,4.42),(30,3,4.42)]:
 b.box('Plateau table',(x,y,z+.75),(.7,.7,.07),chair,'Mobilier');b.rod('Pied table',(x,y,z),(x,y,z+.72),.035,metal,'Mobilier')
 for dx in (-.65,.65):
  b.box('Assise chaise',(x+dx,y,z+.45),(.4,.42,.06),chair,'Mobilier');b.box('Dossier chaise',(x+dx,y+.2,z+.68),(.4,.055,.48),chair,'Mobilier')
  for ax in (-.15,.15):
   for ay in (-.15,.15):b.rod('Pied chaise',(x+dx+ax,y+ay,z),(x+dx+ax,y+ay,z+.43),.012,metal,'Mobilier',5)
for x in range(14,31,2):b.box('Joint dalle toiture',(x,15,8.554),(.012,16,.01),joint,'Joints_dalles')
for y in range(7,24,2):b.box('Joint dalle toiture',(22,y,8.554),(16,.012,.01),joint,'Joints_dalles')
for x in range(-1,37,2):b.box('Joint dallage parvis',(x,-.9,.207),(.012,1.3,.008),joint,'Joints_dalles')
# ---- Roof equipment: fewer, darker units grouped at the back (reference: black boxes), plus the
# long dark technical enclosure seen behind the right-wing terrace.
for x,y in [(18,20),(22,20),(26,20),(27.5,14)]:
 z=8.55;b.box('Climatisation',(x,y,z+.6),(1.7,1.4,1.2),vent,'Climatisation')
 for j in range(6):b.box('Grille ventilation',(x,y-.71,z+.25+j*.14),(1.45,.025,.035),metal,'Climatisation')
 for dx in (-.4,.4):
  verts=[(x+dx+.3*math.cos(a*math.tau/16),y+.3*math.sin(a*math.tau/16),z+1.21) for a in range(16)];b.mesh('Ventilateur',verts,[tuple(range(16))],dark,'Climatisation')
b.box('Local technique',(19.5,15.5,9.35),(8.5,2.2,1.6),vent,'Climatisation')
for k in range(12):b.box('Lame local technique',(15.6+k*.7,14.38,9.35),(.06,.05,1.45),metal,'Climatisation')
for x in (2.6,9.8):
 b.rod('Mat antenne',(x,19,15.05),(x,19,17.1),.04,rail,'Antennes')
 for j in range(3):b.box('Panneau antenne',(x+.16*math.cos(j*2.1),19+.16*math.sin(j*2.1),16.5),(.14,.13,1.2),vent,'Antennes')
b.box('Edicule toiture',(6.5,17.5,15.85),(3.2,2.6,1.6),cream,'Edicule');b.box('Couvertine edicule',(6.5,17.5,16.7),(3.4,2.8,.1),nose,'Edicule')
for x in (4,13,24):
 b.rod('Descente eau',(x,23.05,.4),(x,23.05,8.3),.04,rail,'Reseaux');b.box('Porte service',(x+1.8,23.025,1.45),(1,.06,2.3),metal,'Portes_service')
 for z in (2.6,5.5):b.box('Clim murale',(x+2,23.3,z),(.8,.48,.6),roof,'Reseaux')
b.checks=[dict(name='baie_facade_percee',origin=[3,1,2],direction=[0,1,0],length=2,hit=False),dict(name='pilier_solide',origin=[.15,1,2],direction=[0,1,0],length=2,hit=True)]
b.export([39.2,29.2,17.2],dict(direction=(-.3,-1,.3)),'Claude touch-up of the Codex terraced building: thick cantilevered slabs, open raked timber canopy, deeper pavilion louvres, brown stone entrance pier, continuous planters with clipped topiaries, darker roof plant.')
