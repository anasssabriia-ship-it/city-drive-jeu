import sys,os,math,random,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/all_new_models_v23');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('complexe_terrasses');T=b.out/'textures';rng=random.Random(71);ann=json.loads((b.out/'facade_annotations.json').read_text())
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
def tex(name,file,rough=.8):return b.mat(name,(1,1,1),rough,image=T/file)
stone=tex('Pierre anthracite','pierre_sombre.jpg');cream=tex('Pierre beige','pierre_claire.jpg');pave=tex('Pierre du parvis','dallage.jpg');wood=tex('Bois des brise soleil','bois.jpg');roof=tex('Dalles de toiture','toiture.jpg');glass=tex('Baies photographie RDC','baie.jpg',.52);glassup=tex('Baies photographie etages','baie_etage.jpg',.52);metal=mat('Acier noir',(40,43,39),.4,.5);rail=mat('Acier des garde corps',(131,144,134),.35,.6);vent=mat('Equipements techniques',(65,67,62));soil=mat('Terre',(61,49,30));green=[mat('Feuillage '+str(i),rgb) for i,rgb in enumerate([(63,91,30),(91,115,35),(115,133,43),(46,76,29)])];chair=mat('Mobilier clair',(199,187,155));glassrail=b.mat('Verre bleu garde corps',(.23,.39,.42),.18,.1,alpha=.38)
for m in (glass,glassup):m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
# Lower envelope and successive setbacks, reconstructed from the aerial image.
levels=[(0,30,2,23,.3,4.3,stone),(0,30,3.2,23,4.3,8.4,stone),(1,13,6,22,8.4,11.9,stone),(2,11.8,9.5,21,11.9,14.9,cream)]
for level,(l,r,front,back,z0,z1,m) in enumerate(levels):
 front_holes=[]
 count=5 if level<2 else 2
 for i in range(count):
  a,end=ann['levels'][str(level)]['world_ranges'][i] if str(level) in ann['levels'] else (l+.45+i*(r-l-.9)/count,l+.45+(i+1)*(r-l-.9)/count-.28);front_holes.append((a,end,z0+.3,z1-.65))
 b.wall('X',front+.2,l,r,z0,z1,front_holes,m,.4)
 for i,(a,c,zz,top) in enumerate(front_holes):
  g=tex('Vitrage mesure '+str(level)+' '+str(i),'baie_mesuree_'+str(level)+'_'+str(i)+'.jpg',.55) if str(level) in ann['levels'] else (glass if level==0 else glassup);b.window('Vitrine facade','X',front,a,c,zz,top,metal,g,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,zz,top)
 # Left elevation has broad glazing. Right and back are quieter service facades.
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
 b.box('Dalle terrasse',((l+r)/2,(front+back)/2,z1-.08),(r-l+.45,back-front+.45,.3),roof,'Toitures')
 # Opaque perimeter bands have real thickness and texture panel joints.
 b.box('Bandeau facade',((l+r)/2,front-.12,z1-.38),(r-l+.5,.35,.7),m,'Bandeaux')
 for xx in range(int(l),int(r)+1,2):b.box('Joint vertical pierre',(xx,front-.302,z1-.38),(.014,.013,.66),metal,'Joints_parement')
# Balconies on successive setbacks, with transparent panes and a metal top rail.
def glazing_edge(a,c,z):
 A=Vector((*a,z));B=Vector((*c,z));length=(B-A).length;count=math.ceil(length/1.5)
 for j in range(count):
  P=A.lerp(B,(j+.5)/count);ob=b.box('Panneau verre balcon',(P.x,P.y,z+.56),(length/count-.025,.035,1.03),glassrail,'Garde_corps_verre');ob.rotation_euler.z=math.atan2(B.y-A.y,B.x-A.x)
 for j in range(count+1):
  P=A.lerp(B,j/count);b.rod('Montant balcon',P,P+Vector((0,0,1.12)),.022,rail,'Garde_corps')
 b.rod('Lisse balcon',A+Vector((0,0,1.12)),B+Vector((0,0,1.12)),.025,rail,'Garde_corps')
for l,r,y0,y1,z in [(-.6,30.6,.8,3.2,4.3),(-.5,30.4,2.4,6,8.4),(.6,13.4,5.1,9.5,11.9),(1.8,12,9.1,21.3,14.9)]:
 if z<14:b.box('Balcon en saillie',((l+r)/2,(y0+y1)/2,z-.14),(r-l,y1-y0,.28),roof,'Balcons')
 glazing_edge((l,y0),(r,y0),z);glazing_edge((l,y0),(l,y1),z);glazing_edge((r,y0),(r,y1),z)
# Roof terrace beyond the left tower.
glazing_edge((13.3,6.5),(30.2,6.5),8.4);glazing_edge((30.2,6.5),(30.2,23.2),8.4)
# Low glass pavilion at the front-right, wrapped in projecting timber slats.
l,r,front,back=22,35,-1.2,9.0;z0,z1=.3,4.1
for axis,fixed,start,end,out in [('X',front,l,r,-1),('Y',r,front,back,1),('Y',l,front,back,-1)]:
 holes=[(start+.3,end-.3,.55,3.7)];b.wall(axis,fixed-out*.15,start,end,z0,z1,holes,stone,.3);b.window('Pavillon vitre',axis,fixed,start+.3,end-.3,.55,3.7,metal,glass,out)
b.box('Toit pavillon',(28.5,3.9,4.12),(13.5,10.7,.25),roof,'Toitures')
for k in range(10):
 zz=4.05+k*.18;b.box('Lame bois pavillon face',(28.5,-1.57,zz),(13.8,.16,.115),wood,'Brise_soleil_pavillon');b.box('Lame bois pavillon retour',(35.38,3.8,zz),(.16,10.9,.115),wood,'Brise_soleil_pavillon')
for x in (21.9,26.5,31,35.3):b.box('Ossature lames pavillon',(x,-1.43,4.85),(.08,.1,1.9),metal,'Ossature_bois')
glazing_edge((22.2,-.8),(34.8,-.8),4.3)
# Long tapered inclined brise-soleil: individual slats, changing reach and elevation.
for j in range(20):
 t=j/19;zz=8.35-2.7*t;yy=2.8-2.5*t;left=8.8+1.7*t;right=28.8-1.2*t
 b.box('Lame inclinee principale',((left+right)/2,yy,zz),(right-left,.17,.12),wood,'Brise_soleil_incline')
for x in (9,15,21,28):b.rod('Support auvent incline',(x,2.9,8.45),(x,.1,5.65),.05,metal,'Ossature_bois')
# Pergola with real beams on the upper terrace.
for x in (14.5,21.5):
 for y in (4.8,9):b.box('Poteau pergola',(x,y,9.55),(.13,.13,2.3),wood,'Pergola')
for k in range(16):b.box('Chevron pergola',(14.5+k*7/15,6.9,10.75),(.12,4.7,.13),wood,'Pergola')
for y in (4.7,9.2):b.box('Poutre pergola',(18,y,10.60),(7.3,.14,.2),wood,'Pergola')
# Sign scaffold and textured medallion on the low terrace.
for x in (25.2,31.5):b.box('Montant enseigne',(x,1.2,6.7),(.09,.09,2.65),metal,'Enseigne')
for z in (5.7,6.2,6.7,7.2,7.7):b.box('Traverse enseigne',(28.35,1.2,z),(6.7,.07,.07),wood,'Enseigne')
logo=tex('Logo extrait reference','logo.png');logo.node_tree.links.new(logo.node_tree.nodes.get('Image Texture').outputs['Alpha'],logo.node_tree.nodes['Principled BSDF'].inputs['Alpha']);logo.surface_render_method='DITHERED'
verts=[(28.35,1.06,7.1)];uv=[(.5,.5)];faces=[]
for j in range(65):a=j*math.tau/64;verts.append((28.35+1.05*math.cos(a),1.06,7.1+1.05*math.sin(a)));uv.append((.5+.5*math.cos(a),.5+.5*math.sin(a)))
for j in range(64):faces.append((0,j+1,j+2))
b.mesh('Disque logo',verts,faces,logo,'Logo',thick=.10,uv=uv)
# Entry, steps, planted retaining beds and tiled terrace grounds.
b.box('Socle parvis',(17.2,10.4,-.18),(39.2,29.2,.36),pave,'Socle');b.box('Parvis haut',(17,10.8,.1),(36.9,27.1,.2),pave,'Parvis')
for i in range(5):h=.1+(5-i)*.10;b.box('Marche entree',(18.1,-.8-i*.32,h/2),(5.0,.34,h),pave,'Escaliers')
# Low mesh shrubs use many curved leaves, without photograph cutouts.
def shrub(x,y,z,s=.55):
 v=[];f=[]
 for j in range(100):
  a=j*2.399;zz=rng.uniform(.1,.85)*s;rr=s*math.sqrt(max(.05,1-(zz/s-.35)**2));P=Vector((x+rr*.6*math.cos(a),y+rr*.6*math.sin(a),z+zz));D=Vector((math.cos(a),math.sin(a),.35))*s*.45;S=Vector((-math.sin(a),math.cos(a),0))*s*.12;i=len(v);v.extend(map(tuple,[P-D*.3,P+S,P+D,P-S,P+Vector((0,0,.07*s))]));f.extend([(i,i+1,i+4),(i+1,i+2,i+4),(i+2,i+3,i+4),(i+3,i,i+4)])
 b.mesh('Feuilles arbuste',v,f,green[rng.randrange(4)],'Vegetation')
def planter(x,y,z,w=1.1,d=.7):
 b.box('Bac jardiniere',(x,y,z+.25),(w,d,.5),stone,'Jardinieres');b.box('Terre jardiniere',(x,y,z+.51),(w-.1,d-.1,.035),soil,'Jardinieres');shrub(x,y,z+.52,min(w*.6,.7))
for x in [i*1.3-.3 for i in range(28)]:
 if 15.4<x<20.7:continue
 planter(x,-2.35,.2,1.15,.8)
for y in range(1,24,2):planter(36,y,.2,1,1.5);planter(-1,y,.2,1,1.5)
for z,y,l,r in [(4.3,1.15,.6,15),(8.4,3.05,1,28),(11.9,5.7,2,12),(14.9,10,2.6,11)]:
 for x in range(int(l),int(r),3):planter(x,y,z,.9,.55)
for x,y,z in [(25,19,8.4),(28,12,8.4),(16,17,8.4),(7,18,14.9),(4,12,14.9),(28,4,4.3)]:planter(x,y,z,1.3,1.3)
def tree(x,y,z,h):
 b.rod('Tronc arbre',(x,y,z),(x,y,z+h),.045,wood,'Arbres',7)
 for k in range(5):
  a=k*2.4;tip=(x+.55*math.cos(a),y+.55*math.sin(a),z+h-.2+k*.13);b.rod('Branche',(x,y,z+h*.6),tip,.018,wood,'Arbres',5);shrub(*tip,.55)
for x,y,z,h in [(1,-1,.4,3),(7,-1,.4,2.4),(25,-2,.4,2),(34,10,.4,3.1),(-1,10,.4,3),(25,18,8.4,1.8),(10,5.7,11.9,1.4)]:tree(x,y,z,h)
# Tables, chairs and balustrade terrace furniture at multiple real elevations.
for x,y,z in [(3,4.8,8.4),(6,4.8,8.4),(9,4.8,8.4),(16,6,8.4),(20,6,8.4),(25,10,8.4),(27,15,8.4),(4,12,14.9),(8,15,14.9),(25,3,4.3),(30,3,4.3)]:
 b.box('Plateau table',(x,y,z+.75),(.7,.7,.07),chair,'Mobilier');b.rod('Pied table',(x,y,z),(x,y,z+.72),.035,metal,'Mobilier')
 for dx in (-.65,.65):
  b.box('Assise chaise',(x+dx,y,z+.45),(.4,.42,.06),chair,'Mobilier');b.box('Dossier chaise',(x+dx,y+.2,z+.68),(.4,.055,.48),chair,'Mobilier')
  for ax in (-.15,.15):
   for ay in (-.15,.15):b.rod('Pied chaise',(x+dx+ax,y+ay,z),(x+dx+ax,y+ay,z+.43),.012,metal,'Mobilier',5)
# Physical tile joints on the exposed rooftop and forecourt.
for x in range(14,31,2):b.box('Joint dalle toiture',(x,15,8.479),(.012,16,.01),vent,'Joints_dalles')
for y in range(7,24,2):b.box('Joint dalle toiture',(22,y,8.479),(16,.012,.01),vent,'Joints_dalles')
for x in range(-1,37,2):b.box('Joint dallage parvis',(x,-2.9,.207),(.012,1.7,.008),vent,'Joints_dalles')
# Air conditioning rooftop equipment, fans, pipes and rear service hardware.
for x,y in [(16,12),(22,13),(27,19),(18,20),(25,8),(5,18)]:
 z=14.9 if x<12 else 8.4;b.box('Climatisation',(x,y,z+.65),(1.7,1.5,1.3),vent,'Climatisation')
 for j in range(7):b.box('Grille ventilation',(x,y-.76,z+.25+j*.12),(1.45,.025,.035),metal,'Climatisation')
 for dx in (-.4,.4):
  for j in range(12):a=j*math.tau/12;b.rod('Grille ventilateur',(x+dx,y,z+1.32),(x+dx+.28*math.cos(a),y+.28*math.sin(a),z+1.32),.009,metal,'Climatisation',5)
for x in (2,9.8):
 b.rod('Mat antenne',(x,19,14.9),(x,19,17.1),.04,rail,'Antennes')
 for j in range(3):b.box('Panneau antenne',(x+.16*math.cos(j*2.1),19+.16*math.sin(j*2.1),16.5),(.14,.13,1.2),vent,'Antennes')
for x in (4,13,24):
 b.rod('Descente eau',(x,23.05,.4),(x,23.05,8.3),.04,rail,'Reseaux');b.box('Porte service',(x+1.8,23.025,1.45),(1,.06,2.3),metal,'Portes_service')
 for z in (2.6,5.5):b.box('Clim murale',(x+2,23.3,z),(.8,.48,.6),roof,'Reseaux')
b.checks=[dict(name='baie_facade_percee',origin=[3,1,2],direction=[0,1,0],length=2,hit=False),dict(name='pilier_solide',origin=[.15,1,2],direction=[0,1,0],length=2,hit=True)]
b.export([39.2,29.2,17.2],dict(direction=(1,-1.6,.65)),'Terraced contemporary commercial building, reconstructed from multi-view collage. Four stepped levels, actual recessed windows, glass balconies, inclined timber sunshades, low glass pavilion with timber wrap, circular source sign, roof furniture, pergola, HVAC, antennas and geometric planting. Dimensions, hidden details and planting inferred.')
