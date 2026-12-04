import os,sys,math,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/all_new_models_v23');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('residence_toits_rouges');T=b.out/'textures';ann=json.loads((b.out/'facade_annotations.json').read_text());S=ann['metres_per_pixel']
def xr(p):return (p-20)*S
def zr(p):return (355-p)*S
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
white=b.mat('Enduit ivoire photo',(1,1,1),.9,image=T/'enduit.jpg');trim=mat('Pierre creme',(209,202,184));steel=mat('Metal gris bronze',(71,75,70),.45,.45);black=mat('Portail anthracite',(48,49,47),.65);grey=mat('Pierre grise du porche',(75,76,73),.8);floor=mat('Dallage creme',(170,164,147),.9);roofdeck=mat('Terrasse etancheite',(157,148,132),.95);wood=mat('Pergola bois dore',(157,117,55));glass=b.mat('Verre garde corps',(0.2,.35,.37),.25,.1,alpha=.22)
floral=[b.mat('Vitrage fleuri '+str(i),(1,1,1),.58,.02,image=T/(n+'.jpg')) for i,n in enumerate(('baie_fleurie','baie_fleurie_etroite'))];upper=b.mat('Vitrage des logements',(1,1,1),.4,image=T/'baie_etage.jpg');door=b.mat('Porte entree photo',(1,1,1),.68,image=T/'porte_entree.jpg')
for m in floral+[upper,door]:m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
# Rectangular base. The contact sheet supplies all four elevations.
W,D,H=44,21,4.7
b.box('Dalle basse',(22,10.5,.08),(44,21,.16),floor,'Planchers')
front=[]
for i,(a,top,c,bottom) in enumerate(ann['windows']):
 lo,hi=xr(a),xr(c);front.append((lo,hi,.72,3.98));g=b.mat('Vitrage source individuel '+str(i),(1,1,1),.6,.02,image=T/('baie_mesuree_'+str(i)+'.jpg'));g.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12;b.window('Grande baie mesuree','X',0,lo,hi,.72,3.98,steel,g,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',lo,hi,.72,3.98)
front.append((xr(716),xr(879),.15,4.65))
b.wall('X',.15,0,44,.15,H,front,white)
# Side glazed halls, rear and secondary side with smaller real windows.
for x,sgn in ((0,-1),(44,1)):
 holes=[]
 for y in (1.1,4.8,8.5,12.2,15.9):
  holes.append((y,y+2.8,.72,3.98));b.window('Baie laterale','Y',x,y,y+2.8,.72,3.98,steel,floral[0],sgn);ob=b.groups['Vitrages'][-1];b.painted_uv(ob,'Y',y,y+2.8,.72,3.98)
 b.wall('Y',x-sgn*.15,.3,D,.15,H,holes,white)
rear=[]
for x in range(2,43,3):
 rear.append((x,x+1.15,1.5,3.15));b.window('Fenetre arriere','X',D,x,x+1.15,1.5,3.15,steel,upper,1)
b.wall('X',D-.15,.3,43.7,.15,H,rear,white)
# Strong continuous cornices and usable roof terrace.
b.box('Dalle terrasse haute',(22,10.5,4.65),(44.25,21.25,.22),roofdeck,'Toitures_terrasses')
for z,h in [(4.2,.14),(4.6,.2)]:
 b.box('Corniche avant',(22,-.12,z),(44.4,.35,h),white,'Corniches')
 for x in (0,44):b.box('Corniche laterale',(x,10.5,z),(.35,21.3,h),white,'Corniches')
b.box('Corniche arriere',(22,21.08,4.6),(44.4,.35,.2),white,'Corniches')
# Low terrace parapets and transparent glass infills in separate 3D frames.
for a,c in ((.2,16.8),(23.5,43.8)):
 b.box('Acrotere avant',((a+c)/2,.12,4.97),(c-a,.23,.55),white,'Acroteres')
 b.railing((a,.10),(c,.10),5.15,steel,height=.6,horizontal=1)
 n=math.ceil((c-a)/2)
 for i in range(n):
  lo=a+(c-a)*i/n;hi=a+(c-a)*(i+1)/n
  b.mesh('Verre terrasse avant',[(lo,.12,5.17),(hi,.12,5.17),(hi,.12,5.72),(lo,.12,5.72)],[(0,1,2,3)],glass,'Garde_corps_vitres',.012)
for x in (.12,43.88):
 b.box('Acrotere lateral',(x,10.5,4.97),(.23,20.7,.55),white,'Acroteres');b.railing((x,.3),(x,20.7),5.15,steel,height=.6,horizontal=1)
b.box('Acrotere arriere',(22,20.9,4.97),(43.8,.23,.55),white,'Acroteres');b.railing((.3,20.9),(43.7,20.9),5.15,steel,height=.6,horizontal=1)
# Recessed main entrance enclosed by a deep charcoal portal.
outer=ann['portal']['outer'];inner=ann['portal']['inner'];left,right=xr(outer[0]),xr(outer[2]);il,ir=xr(inner[0]),xr(inner[2]);height=zr(outer[1]);clear=zr(inner[1]);cx=(left+right)/2
b.box('Jambage portail gauche',((left+il)/2,-.5,height/2),(il-left,1.25,height),grey,'Porche')
b.box('Jambage portail droit',((ir+right)/2,-.5,height/2),(right-ir,1.25,height),grey,'Porche')
b.box('Linteau portail',(cx,-.5,(height+clear)/2),(right-left,1.25,height-clear),grey,'Porche')
b.box('Plafond porche',((il+ir)/2,1.15,clear-.1),(ir-il,3.1,.18),grey,'Porche')
b.box('Mur fond porche',((il+ir)/2,2.75,2.5),(ir-il,.22,5),black,'Fond_porche')
b.window('Porte principale','X',2.6,il+.1,ir-.1,.8,3.8,steel,door,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',il+.1,ir-.1,.8,3.8)
for x in (cx-.12,cx+.12):b.rod('Poignee portail',(x,2.35,1.8),(x,2.35,2.5),.022,steel,'Poignees')
for z in [3.95+i*.09 for i in range(8)]:b.box('Lame grille porche',(cx,2.4,z),(ir-il,.09,.055),steel,'Lames_porche')
for i in range(6):b.box('Marche entree',(cx,-2.15+i*.38,.07+i*.15),(ir-il+.4,.4,.14),trim,'Escalier')
# Upper apartments are separate volumes surrounded by terraces.
pavilions=[(10.0,4.5,7.4,5.2,7.5,True),(30.0,4.6,6.0,5.0,7.3,True),(40.0,4.7,5.6,5.0,7.65,True),(6.8,15.4,6.0,5.2,6.5,True),(23.5,15.4,6.8,5.3,6.5,True),(35.5,15.5,6,5.2,7.0,True),(4,9.8,5.5,3.6,7.45,False),(15,9.0,6.2,4.2,7.65,False)]
for idx,(x,y,w,d,h,tiled) in enumerate(pavilions):
 z0=4.77;holes=[(x-w/2+.5,x+w/2-.5,z0+.2,h-.55)]
 b.wall('X',y-d/2+.12,x-w/2,x+w/2,z0,h,holes,white,.24,'Pavillons_etage')
 b.window('Baie logement','X',y-d/2,holes[0][0],holes[0][1],holes[0][2],holes[0][3],steel,upper,-1)
 for xx in (x-w/2+.12,x+w/2-.12):b.wall('Y',xx,y-d/2+.24,y+d/2,z0,h,[],white,.24,'Pavillons_etage')
 b.wall('X',y+d/2-.12,x-w/2,x+w/2,z0,h,[],white,.24,'Pavillons_etage')
 b.box('Couvertine logement',(x,y,h),(w+.2,d+.2,.18),white,'Toits_pavillons')
 # Gold window canopy and projecting shade slats.
 b.box('Auvent logement',(x,y-d/2-.65,h-.45),(w-.5,1.6,.12),wood,'Auvents')
 for j in range(6):b.box('Solive auvent',(x-w/2+.45+j*(w-.9)/5,y-d/2-.6,h-.35),(.09,1.7,.12),wood,'Auvents')
# Repeated barrel tile geometry follows each sloping hip roof.
tilemats=[mat('Tuile terre cuite '+str(i),rgb,.9) for i,rgb in enumerate([(171,64,36),(185,72,40),(153,51,30),(192,80,46),(171,58,32)])]
rng=random.Random(22)
def tile_roof(x,y,w,d,z,rise):
 corners=[Vector((x-w/2,y-d/2,z)),Vector((x+w/2,y-d/2,z)),Vector((x+w/2,y+d/2,z)),Vector((x-w/2,y+d/2,z))];peak=Vector((x,y,z+rise));verts=[];faces=[];indices=[]
 # A closed under-roof prevents light leaks between overlapping tiles.
 b.mesh('Support toiture tuiles',[tuple(p) for p in corners]+[tuple(peak)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,2,1,0)],tilemats[2],'Supports_toitures',.06)
 for fi in range(4):
  A,B=corners[fi],corners[(fi+1)%4];normal=(B-A).cross(peak-A).normalized()
  rows=max(8,int((peak-(A+B)/2).length/.27))
  for row in range(rows):
   t0=row/rows;t1=min(.995,(row+1.12)/rows);cols=max(1,round((B-A).length*(1-t0)/.23))
   for col in range(cols):
    u0=col/cols;u1=(col+1)/cols;offset=len(verts)
    for t in (t0,t1):
     for k in range(5):
      u=u0+(u1-u0)*k/4;p=A.lerp(B,u).lerp(peak,t)+normal*(.028+.05*math.sin(math.pi*k/4));verts.append(tuple(p))
    shade=rng.randrange(len(tilemats))
    for k in range(4):faces.append((offset+k,offset+k+1,offset+6+k,offset+5+k));indices.append(shade)
 ob=b.mesh('Tuiles galbees individuelles',verts,faces,tilemats[0],'Tuiles_3D')
 for m in tilemats[1:]:ob.data.materials.append(m)
 for f,i in zip(ob.data.polygons,indices):f.material_index=i
 for corner in corners:b.rod('Arete faitiere',corner+Vector((0,0,.08)),peak+Vector((0,0,.08)),.065,tilemats[1],'Faitieres',8)
for x,y,w,d,h,tiled in pavilions:
 if tiled:tile_roof(x,y,w+.6,d+.6,h+.13,min(w,d)*.43)
tile_roof(cx,1.6,right-left,6.4,height+.08,zr(16)-height-.08)
# Roof equipment and pergolas seen from the rear/high views.
for x,y in [(3,16),(15,17),(29,16),(41,15),(19,12)]:
 b.box('Groupe climatisation',(x,y,5.1),(1,.65,.62),trim,'Climatisation')
 for k in range(7):b.box('Grille groupe climatisation',(x-.4+k*.13,y-.34,5.1),(.045,.035,.43),steel,'Climatisation')
for x in (4,17,32,41):
 y=10.7
 for dx in (-1.6,1.6):
  for dy in (-1.2,1.2):b.box('Poteau pergola',(x+dx,y+dy,5.8),(.08,.08,2.1),wood,'Pergolas')
 for j in range(8):b.box('Traverse pergola',(x-1.6+j*3.2/7,y,6.9),(.09,2.6,.08),wood,'Pergolas')
# Rear wall mounted air-conditioning units.
for x in (3,9,16,29,36,41):
 b.box('Climatisation murale',(x,21.2,1.1),(.72,.38,.55),trim,'Climatisation')
 for j in range(5):b.box('Lame climatisation',(x,21.41,.9+j*.09),(.59,.025,.025),steel,'Climatisation')
# Front stone fence with square piers, lanterns and bronze balusters.
lantern=mat('Verre lanterne',(181,162,115),.4)
for a,c,n in [(.1,16.5,4),(23.9,43.9,5)]:
 b.box('Socle cloture',((a+c)/2,-2.7,.15),(c-a,.55,.3),trim,'Cloture')
 step=(c-a)/n
 for i in range(n+1):
  x=a+i*step;b.box('Pilier cloture',(x,-2.7,.8),(.58,.62,1.6),white,'Piliers');b.box('Chaperon pilier',(x,-2.7,1.63),(.7,.74,.12),trim,'Piliers')
  b.box('Lanterne',(x,-2.7,1.91),(.18,.18,.32),lantern,'Lanternes');b.box('Chapeau lanterne',(x,-2.7,2.1),(.25,.25,.08),steel,'Lanternes')
  for dx in (-.1,.1):
   for dy in (-.1,.1):b.rod('Montant lanterne',(x+dx,-2.7+dy,1.75),(x+dx,-2.7+dy,2.08),.012,steel,'Lanternes',6)
 for i in range(n):
  lo=a+i*step+.3;hi=a+(i+1)*step-.3
  for z in (.42,1.37):b.rod('Lisse cloture',(lo,-2.7,z),(hi,-2.7,z),.036,steel,'Ferronnerie')
  for j in range(max(2,int((hi-lo)/.18))):
   x=lo+(hi-lo)*(j+.5)/max(2,int((hi-lo)/.18));b.rod('Balustre cloture',(x,-2.7,.44),(x,-2.7,1.35),.026,steel,'Ferronnerie',6)
   b.mesh('Ornement fer forge',[(x-.07,-2.7,.83),(x,-2.7,1.09),(x+.07,-2.7,.83),(x,-2.7,.63)],[(0,1,2,3)],steel,'Ferronnerie',.022)
b.checks=[dict(name='grande_baie_percee',origin=[(xr(48)+xr(114))/2,-1,2],direction=[0,1,0],length=2,hit=False),dict(name='trumeau_solide',origin=[.1,-1,2],direction=[0,1,0],length=2,hit=True)]
b.export([44,24,10.4],dict(direction=(-1,-1.8,.75),detail=(20,-.2,4),detail_width=19),'Residence V2 reconstructed from a multi-view contact sheet: glazed halls, recessed portal, tiled hip roofs with curved tile geometry, upper apartments, terraces, fences and equipment. Dimensions and unseen details estimated; source views are not fully geometrically consistent.')
