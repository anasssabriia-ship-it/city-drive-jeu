"""Hôtel Bellevue built using the architectural geometry V2 helpers."""
import os,sys,math,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUTROOT=ROOT/'assets/all_new_models_v23';os.environ['BUILDING_V2_OUTPUT_ROOT']=str(OUTROOT)
sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('hotel_bellevue');T=b.out/'textures';annotations=json.loads((b.out/'facade_annotations.json').read_text())
def sphere(name,loc,radius,mat,group):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=radius,location=loc)
 return b.add(bpy.context.object,name,mat,group)
b.sphere=sphere

def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
white=b.mat('Enduit blanc ivoire',lin((231,230,222)),.87);trim=b.mat('Beton clair',lin((211,210,199)),.8)
blue=b.mat('Bleu Bellevue',lin((0,100,160)),.48,.12);letters=b.mat('Lettres bleues',lin((0,64,127)),.45)
alum=b.mat('Aluminium',lin((155,165,163)),.32,.55);glass=b.mat('Verre bleu sombre',lin((38,66,79)),.28,.12)
sand=b.mat('Pierre calcaire beige',lin((204,179,137)),.86);dark=b.mat('Interieur ombre',lin((25,28,27)),.91)
roof=b.mat('Etancheite toiture',lin((145,146,141)),.94);pink=b.mat('Chapeaux roses',lin((191,117,158)),.84)
wood=b.mat('Portes bois',lin((72,43,25)),.65);paving=b.mat('Dallage beige',lin((198,191,176)),.88)
# Two meeting street elevations. Dimensions estimated from the photograph.
W,D,H=18,20,12.2
front_holes=[(7.6+9.95*a,7.6+9.95*c,z,z+1.5) for name,z in [('fenetres_avant_haut',7.6),('fenetres_avant_bas',4.4)] for a,c in annotations[name]['intervals']]+[(12.4,17.6,.35,3.35),(1.2,11.8,.6,2.3)]
b.wall('X',.15,0,W,.15,H,front_holes,white)
side_holes=[(.5+16.6*a,.5+16.6*c,z,z+1.5) for name,z in [('fenetres_droite_haut',7.6),('fenetres_droite_bas',4.4)] for a,c in annotations[name]['intervals']]+[(3.0,9.2,.2,2.85),(10.1,13.7,.65,2.15),(15,17.5,.65,2.15)]
b.wall('Y',W-.15,0,D,.15,12.2,side_holes,white)
b.wall('Y',.15,.3,D,.15,H,[(3,4.4,4.4,5.9),(8,9.4,7.6,9.1)],white)
for y in (3,8):b.window('Fenetre retour','Y',0,y,y+1.4,4.4 if y==3 else 7.6,5.9 if y==3 else 9.1,alum,glass,outward=-1)
backholes=[]
for x in (2,5.5,9,12.5):
 for z in (4.4,7.6):backholes.append((x,x+2,z,z+1.5));b.window('Fenetre arriere','X',D,x,x+2,z,z+1.5,alum,glass,1)
b.wall('X',D-.15,.3,W-.3,.15,12.2,backholes,white)
# Local rectified photo textures on inset glass, retaining all surrounding geometry.
def band(axis,fixed,a,c,z0,z1,filename,count,outward):
 mat=b.mat(filename,(1,1,1),.56,.02,image=T/(filename+'.jpg'));mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
 for i,(u,v) in enumerate(annotations[filename]['intervals']):
  lo=a+(c-a)*u;hi=a+(c-a)*v
  pane=b.mat(filename+' measured '+str(i),(1,1,1),.56,.02,image=T/(filename+'_'+str(i)+'.jpg'));pane.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
  b.window('Baie Bellevue mesuree','X' if axis=='X' else 'Y',fixed,lo,hi,z0,z1,alum,pane,outward)
  ob=b.groups['Vitrages'][-1];b.painted_uv(ob,axis,lo,hi,z0,z1)
  # Continuous blue projecting sills and slightly proud lintel frames.
 b.box('Appui bleu',((a+c)/2,fixed+outward*.07,z0-.055) if axis=='X' else (fixed+outward*.07,(a+c)/2,z0-.055),(c-a,.22,.10) if axis=='X' else (.22,c-a,.10),blue,'Appuis')
band('X',0,7.6,17.55,7.6,9.1,'fenetres_avant_haut',8,-1)
band('X',0,7.6,17.55,4.4,5.9,'fenetres_avant_bas',8,-1)
band('Y',18,.5,17.1,7.6,9.1,'fenetres_droite_haut',10,1)
band('Y',18,.5,17.1,4.4,5.9,'fenetres_droite_bas',10,1)
# Ceramic strips between the front windows.
zellige=b.mat('Mosaique bleue photo',(1,1,1),.83,image=T/'zellige.jpg')
for x in [7.6+9.95*u for u in (.249,.65,.976)]:
 for z in (4.4,7.6):
  ob=b.box('Panneau zellige',(x,-.045,z+.75),(.38,.06,1.5),zellige,'Zellige');b.painted_uv(ob,'X',x-.19,x+.19,z,z+1.5)
# Flat roofs, stepped parapets and rooftop service cores.
b.box('Plancher',(9,10,.08),(18,20,.16),trim,'Planchers')
b.box('Toiture principale',(7.4,10,11.95),(14.8,20,.18),roof,'Toitures')
b.box('Toiture aile droite',(16.4,10,11.95),(3.2,20,.18),roof,'Toitures')
# Roof slabs meet edge to edge, avoiding coplanar surfaces.
for y,z in ((0,12.25),(20,12.25)) :b.box('Couvertine toiture',(9,y,z),(18.2,.13,.08),trim,'Acroteres')
b.box('Couvertine aile droite',(18.02,10,12.3),(.15,20.2,.08),trim,'Acroteres')
for y,h in ((16.9,12.9),(19.2,12.65)):
 b.box('Volume vertical toiture',(17.65,y,h/2),(.9,1.15,h),white,'Cages_techniques')
b.box('Cage technique haute',(13,10.2,12.8),(3.4,3.2,1.7),white,'Cages_techniques')
for x in (10.1,13.8):
 b.rod('Conduit toiture',(x,3,12),(x,3,13.2),.09,alum,'Cheminees',10);b.box('Chapeau conduit',(x,3,13.25),(.3,.3,.08),alum,'Cheminees')
# Main dimensional lettering, separate rounded blue sign boxes.
b.text('hotel bellevue facade','hotel bellevue',(11.7,-.2,10.65),1.04,letters)
for name,z in [('hotel',9.5),('terrasse',7.6),('restaurant',5.7),('cafeteria',3.8)]:
 b.box('Enseigne bleue '+name,(3.4,-.28,z),(5.2,.57,1.04),blue,'Caissons_enseignes',.13)
 mat=b.mat('Texte photo '+name,(1,1,1),.8,image=T/(name+'.jpg'))
 b.mesh('Face enseigne '+name,[(.95,-.584,z-.43),(5.9,-.584,z-.43),(5.9,-.584,z+.43),(.95,-.584,z+.43)],[(0,1,2,3)],mat,'Textes_enseignes',uv=[(0,0),(1,0),(1,1),(0,1)])
# Lobby under a projecting canopy, with actual inset doors and columns.
b.window('Entree vitree','X',0,12.4,17.6,.35,3.35,alum,glass,-1)
for x in (13.8,15.1):b.rod('Poignee entree',(x,-.02,1.2),(x,-.02,1.85),.023,alum,'Poignees')
b.box('Dalle porche hotel',(15,-1.1,3.55),(6.5,2.7,.3),trim,'Entree')
for x in (12.3,17.5):b.rod('Colonne porche',(x,-2.1,.15),(x,-2.1,3.4),.14,alum,'Entree',16)
b.text('hotel bellevue porche','hotel bellevue',(15,-2.48,4.02),.57,letters)
for i in range(3):b.box('Marche entree',(15,-2.6-i*.26,.1+(2-i)*.07),(5.8,.45,.14),trim,'Escalier')
# Grilles blue on the ground floor openings.
b.window('Baie basse avant','X',0,1.2,11.8,.6,2.3,blue,glass,-1)
for x in [1.25+i*.38 for i in range(28)]:b.rod('Grille avant',(x,-.09,.6),(x,-.09,2.3),.017,blue,'Grilles',6)
for z in (.7,1.1,1.5,1.9,2.25):b.rod('Traverse grille',(1.2,-.09,z),(11.8,-.09,z),.018,blue,'Grilles',6)
for a,c in ((10.1,13.7),(15,17.5)):
 b.window('Fenetre restaurant','Y',18,a,c,.65,2.15,blue,glass,1)
 for y in [a+i*.35 for i in range(int((c-a)/.35)+1)]:b.rod('Grille restaurant',(18.08,y,.65),(18.08,y,2.15),.016,blue,'Grilles',6)
 for z in (.7,1.05,1.4,1.75,2.1):b.rod('Traverse grille restaurant',(18.08,a,z),(18.08,c,z),.016,blue,'Grilles',6)
# Restaurant wooden double doors and a curved blue canvas awning.
for a,c in ((3,5.9),(6.2,9.2)):
 b.window('Porte restaurant','Y',18,a,c,.2,2.85,wood,glass,1)
 b.box('Seuil restaurant',(18.05,(a+c)/2,.14),(.32,c-a,.12),sand,'Restaurant')
 for y in (a+.75,c-.75):b.rod('Poignee restaurant',(18.04,y,.95),(18.04,y,1.45),.022,alum,'Poignees')
# Cross section: half rounded fall from wall to outside.
for i in range(12):
 a=i*math.pi/24;c=(i+1)*math.pi/24
 def p(t,y):return (18+1.25*math.sin(t),y,2.95+.8*math.cos(t))
 b.mesh('Store restaurant arrondi',[p(a,2.6),p(a,9.7),p(c,9.7),p(c,2.6)],[(0,1,2,3)],blue,'Store_restaurant',.025)
store=b.mat('Lettrage restaurant photo',(1,1,1),.8,image=T/'restaurant_store.jpg')
b.mesh('Bandeau restaurant',[(19.27,2.6,2.95),(19.27,9.7,2.95),(19.27,9.7,3.48),(19.27,2.6,3.48)],[(0,1,2,3)],store,'Store_restaurant',uv=[(0,0),(1,0),(1,1),(0,1)])
for i in range(30):
 y=2.6+i*7.1/30;b.mesh('Festons toile',[(19.28,y,2.99),(19.28,y+7.1/30,2.99),(19.28,y+7.1/60,2.88)],[(0,1,2)],blue,'Store_restaurant',.012)
# Recessed ventilation grille at the far end of the right wall.
b.box('Grille ventilation sombre',(18.17,18.6,6.2),(.03,1.8,3.3),dark,'Ventilation')
for z in [4.6+i*.13 for i in range(26)]:b.box('Lame ventilation',(18.21,18.6,z),(.08,1.78,.045),alum,'Ventilation')
# Courtyard only, no street. Stone wall with separate blue metal bars.
b.box('Parvis hotel',(10,-2.3,-.08),(21,5.2,.16),paving,'Parvis')
for a,c in ((0,10.5),(14.4,23)):
 b.box('Muret calcaire',((a+c)/2,-5.0,.35),(c-a,.24,.7),sand,'Cloture')
 b.railing((a,-5),(c,-5),.7,blue,'Cloture_bleue',height=1,horizontal=4)
 for x in [a+i*1.9 for i in range(int((c-a)/1.9)+1)]:
  b.box('Pilier pierre cloture',(x,-5,1),(.32,.38,2),sand,'Piliers')
  b.sphere('Globe luminaire',(x,-5,2.16),.13,white,'Luminaires')
# Two carved entrance markers with source labels and pink caps.
for x,label in ((10.7,'totem_panneau'),(14.1,'entree_panneau')):
 b.box('Pilier entree',(x,-5.05,1.65),(.95,.85,3.3),sand,'Piliers_entree',.025)
 verts=[(x+dx,-5.05+dy,3.3) for dx,dy in ((-.6,-.55),(.6,-.55),(.6,.55),(-.6,.55))]+[(x,-5.05,3.9)]
 b.mesh('Chapeau rose',verts,[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,2,1,0)],pink,'Piliers_entree')
 mat=b.mat(label,(1,1,1),.87,image=T/(label+'.jpg'))
 b.mesh('Panneau entree',[(x-.39,-5.49,.8),(x+.39,-5.49,.8),(x+.39,-5.49,2.98),(x-.39,-5.49,2.98)],[(0,1,2,3)],mat,'Panneaux_entree',uv=[(0,0),(1,0),(1,1),(0,1)])
 for dx in (-.44,.44):b.box('Encadrement pilier',(x+dx,-5.51,1.9),(.035,.035,2.5),trim,'Piliers_entree')
# Draped flags, each a curved cloth mesh with stitched colour stripes.
flag_specs=[('USA',[(177,20,37),(245,242,233)],'stripe'),('France',[(12,52,135),(239,238,227),(195,25,43)],'vertical'),('Europe',[(11,48,140)],'europe'),('Algerie',[(15,117,69),(239,238,229)],'vertical'),('Maroc',[(188,23,37)],'maroc'),('Italie',[(11,129,76),(238,236,225),(193,29,41)],'vertical')]
for idx,(name,colors,kind) in enumerate(flag_specs):
 x=4.8+idx*.87;y=-2.1;top=6.1+idx*.32
 b.rod('Mat drapeau '+name,(x,y,0),(x,y,top),.028,alum,'Drapeaux',10);b.sphere('Boule mat',(x,y,top+.07),.075,trim,'Drapeaux')
 mats=[b.mat(name+str(i),lin(rgb),.9) for i,rgb in enumerate(colors)]
 nx,nz=12,20;verts=[]
 for iz in range(nz+1):
  t=iz/nz
  for ix in range(nx+1):
   u=ix/nx;verts.append((x-.02-u*.64*(.65+.35*t),y-.03-.12*math.sin(u*8+t*5)*u,top-.18-t*2.9-.1*u))
 faces=[]
 for iz in range(nz):
  for ix in range(nx):
   a=iz*(nx+1)+ix;faces.append((a,a+1,a+nx+2,a+nx+1))
 ob=b.mesh('Toile drapeau '+name,verts,faces,mats[0],'Drapeaux',.006)
 for m in mats[1:]:ob.data.materials.append(m)
 for face in ob.data.polygons:
  ix=face.index%nx;iz=face.index//nx
  face.material_index=(iz%2 if kind=='stripe' else min(len(mats)-1,ix*len(mats)//nx))
 if kind=='maroc':
  green=b.mat('Etoile verte Maroc',lin((0,100,51)),.9)
  points=[(x-.33+.13*math.sin(i*4*math.pi/5),y-.19,top-1.6+.13*math.cos(i*4*math.pi/5)) for i in range(5)]
  for i in range(5):b.rod('Etoile Maroc',points[i],points[(i+1)%5],.009,green,'Drapeaux',5)
# Simplified potted plants beside the entrance; no palm or cars.
leaf=b.mat('Feuillage',lin((54,94,28)),.94)
for x in (12.4,17.6):
 b.box('Jardiniere',(x,-2.5,.37),(.7,.7,.74),white,'Jardinieres')
 for j in range(14):
  ang=j*math.tau/14;root=(x,-2.5,.7);tip=(x+.5*math.cos(ang),-2.5+.5*math.sin(ang),1+.35*math.sin(j*2.1)**2)
  b.mesh('Feuille', [root,(tip[0]-.07,tip[1],tip[2]),(tip[0],tip[1],tip[2]+.12),(tip[0]+.07,tip[1],tip[2])],[(0,1,2,3)],leaf,'Vegetation',.005)
b.checks=[dict(name='baie_avant_percee',origin=[9,-1,8.3],direction=[0,1,0],length=1.5,hit=False),dict(name='pilier_avant_mesure',origin=[7.6+9.95*.25,-1,8.3],direction=[0,1,0],length=1.5,hit=True),dict(name='mur_avant_solide',origin=[3,-1,8.3],direction=[0,1,0],length=2,hit=True)]
b.export([18,20,13.25],dict(direction=(1,-1.7,.29),detail=(15,-.5,3),detail_width=12),'Hotel Bellevue V2: real openings, inset photo-textured windows, canopy entrance, rounded restaurant awning, blue dimensional signs, flags and stone entrance fence. Hidden elevations and scale estimated.')
