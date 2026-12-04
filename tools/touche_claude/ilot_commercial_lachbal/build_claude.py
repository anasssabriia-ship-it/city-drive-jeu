"""Touche Claude : ilot_commercial_lachbal = V2.3 de Codex + profondeur (marquises, nez de dalles,
corniches, stores toile profonds bombés, casquettes rouges, colonnes de terrasse d'angle).
Lancer : blender -b -t 4 --python build_claude.py  (LACHBAL_TMP = dossier de sortie temporaire)."""
import sys,os,math,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];SRC=ROOT/'assets/all_new_models_v23/ilot_commercial_lachbal'
os.environ['BUILDING_V2_OUTPUT_ROOT']=os.environ['LACHBAL_TMP'];sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('ilot_commercial_lachbal');T=SRC/'textures';ann=json.loads((SRC/'facade_annotations.json').read_text())
def measured_material(prefix,i):
 m=b.mat(prefix+' '+str(i),(1,1,1),.62,.025,image=T/(prefix+'_'+str(i)+'.jpg'));m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.10;return m
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
white=b.mat('Enduit blanc casse',(1,1,1),.90,image=T/'enduit.jpg');roof=b.mat('Toiture gravillon',(1,1,1),.94,image=T/'toit.jpg');pave=b.mat('Pierre de socle',(1,1,1),.90,image=T/'socle.jpg');cloth=b.mat('Toile des stores',(1,1,1),.92,image=T/'store.jpg');black=b.mat('Bardage anthracite',(1,1,1),.62,.10,image=T/'anthracite.jpg');blue=mat('Bleu Israa',(0,112,161),.70);red=mat('Rouge restaurant',(174,34,30),.72);frame=mat('Aluminium noir',(33,37,35),.39,.45);bronze=mat('Cadres bronze',(148,132,97),.4,.5);grey=mat('Equipements gris',(145,147,137));gold=mat('Lettres Halak dorees',(205,153,59),.43,.38);letters=mat('Lettres cafe ivoire',(232,225,207),.55);steel=mat('Acier galvanise',(130,138,135),.38,.65);wood=mat('Mobilier et structure bois',(95,73,49));dark=mat('Ombre technique',(29,32,29))
glassrail=b.mat('Verre garde corps',(.28,.43,.42),.22,.10,alpha=.28)
glass={}
for key in ('vitre_cafe','vitre_cafe_cote','vitre_lounge','vitre_rouge','vitre_haute','vitre_claire'):
 glass[key]=b.mat(key,(1,1,1),.61,.025,image=T/(key+'.jpg'));glass[key].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.10
# Glazing with deliberate mullion spacing, rather than an overly dense grid.
def glazed(name,axis,fixed,a,c,z0,z1,m,outward=-1,step=2.0,mframe=None):
 mframe=mframe or frame;before=len(b.groups['Huisseries']);b.window(name,axis,fixed,a,c,z0,z1,mframe,m,outward)
 for ob in list(b.groups['Huisseries'][before:]):
  if 'meneau' in ob.name:b.groups['Huisseries'].remove(ob);bpy.data.objects.remove(ob,do_unlink=True)
 n=max(1,round((c-a)/step));inner=fixed-outward*.13
 for i in range(1,n):
  u=a+(c-a)*i/n;loc=(u,inner,(z0+z1)/2) if axis=='X' else (inner,u,(z0+z1)/2);dims=(.055,.10,z1-z0) if axis=='X' else (.10,.055,z1-z0);b.box('Meneau fixe',loc,dims,mframe,'Huisseries')
 ob=b.groups['Vitrages'][-1];b.painted_uv(ob,axis,a,c,z0,z1);return ob
# Ground-floor shops, independent colour panels and true cut-through windows.
shops=[(0,4.5,white,'vitre_claire'),(4.5,6.3,blue,'vitre_lounge'),(6.3,9.6,black,'vitre_lounge'),(9.6,13.3,red,'vitre_rouge'),(13.3,25,black,'vitre_cafe')]
for a,c,m,key in shops:
 holes=[(a+.18,c-.18,.25,3.22)];b.wall('X',.18,a,c,.15,4.65,holes,m,.36)
 glazed('Vitrine commerce','X',0,a+.18,c-.18,.25,3.22,glass[key],step=2.2,mframe=red if a==9.6 else frame)
 if a>0 and a<13.3:
  for x in (a+.35,a+.95):b.rod('Poignee porte boutique',(x,-.14,1.0),(x,-.14,1.7),.018,steel,'Poignees')
# Side shopfronts and white rear service shell.
for x,outward in ((0,-1),(25,1)):
 holes=[(.45,4.1,.25,3.22),(4.4,8.1,.25,3.22),(8.4,12.2,.25,3.22)]
 for a,c,z0,z1 in holes:glazed('Vitrine cote','Y',x,a,c,z0,z1,glass['vitre_cafe_cote' if x==25 else 'vitre_claire'],outward,step=2.0)
 b.wall('Y',x-outward*.20,.38,12.7,.15,4.65,holes,black if x==25 else white,.36)
 b.wall('Y',x-outward*.20,12.7,15.62,.15,10.5,[(13.2,14.2,1,2.4),(13.3,14.3,5.0,6.2),(13.3,14.3,8.5,9.6)],white,.36)
 for a,c,z0,z1 in [(13.2,14.2,1,2.4),(13.3,14.3,5,6.2),(13.3,14.3,8.5,9.6)]:glazed('Baie service laterale','Y',x,a,c,z0,z1,glass['vitre_claire'],outward,step=3)
rear=[]
for a,c in ((2,3.2),(8,9.3),(15,16.3)):
 rear.append((a,c,.25,2.6));glazed('Porte de service','X',16,a,c,.25,2.6,glass['vitre_claire'],1,step=3)
 for lo,hi in ((5.0,6.3),(8.4,9.7)):
  rear.append((a,c,lo,hi));glazed('Fenetre arriere','X',16,a,c,lo,hi,glass['vitre_claire'],1,step=3)
b.wall('X',15.82,.38,24.62,.15,10.5,rear,white,.36)
# Floors inset from the external wall faces to avoid coplanar edges.
for z in (.15,4.64):b.box('Plancher ilot',(12.5,8,z),(24.7,15.7,.24),roof,'Planchers')
# White upper-left shop and bright blue vertical strip.
for a,c,m,h in ((0,4.5,white,9.35),(4.5,6.3,blue,10.1),(6.3,9.6,black,10.8),(9.6,13.3,red,11.85)):
 fronty=.25 if a<9.6 else .48
 holes=[(a+.22,c-.22,4.95,7.25)]
 if a==4.5:holes=[(4.92,5.90,5.7,6.8)]
 if a==9.6:holes=[]
 if a==6.3:holes.append((a+.20,c-.20,8.25,h-.2))
 b.wall('X',fronty+.18,a,c,4.65,h,holes,m,.36)
 for aa,cc,z0,z1 in holes:glazed('Baie premier etage','X',fronty,aa,cc,z0,z1,glass['vitre_lounge' if a>=6.3 else 'vitre_claire'],step=1.6)
 if a==6.3:
  glazed('Baie haute gauche','X',1.0,a+.20,c-.20,8.25,h-.2,glass['vitre_haute'],step=1.7)
  # Real opening in the inset upper facade.
  b.wall('X',1.18,a,c,7.65,h,[(a+.20,c-.20,8.25,h-.2)],m,.36,group='Facades_hautes')
 b.box('Toiture bloc gauche',((a+c)/2,8,h-.12),(c-a-.16,15.7,.24),roof,'Toitures')
# Balcony/fascia at cafe: open terrace in front of an inset first-floor facade.
b.box('Bandeau cafe facade',(19.15,-.04,3.99),(11.85,.4,1.32),black,'Bandeaux')
b.box('Bandeau cafe cote',(25.05,6.15,3.99),(.4,12.5,1.32),black,'Bandeaux')
b.box('Dalle balcon cafe',(19.15,1.05,4.68),(12.0,2.6,.20),roof,'Balcons');b.box('Dalle balcon retour',(24.0,7.35,4.68),(2.5,10.2,.20),roof,'Balcons')
first=[(13.75,17,4.9,7.25),(17.3,20.55,4.9,7.25),(20.85,23.0,4.9,7.25)]
b.wall('X',2.47,13.3,23.2,4.7,7.65,first,black,.34)
for a,c,z0,z1 in first:glazed('Baie cafe etage','X',2.3,a,c,z0,z1,glass['vitre_cafe'],step=2.0)
sidefirst=[(3.0,6.7,4.9,7.25),(7.0,10.7,4.9,7.25)]
b.wall('Y',22.63,2.7,12.5,4.7,7.65,sidefirst,black,.34)
for a,c,z0,z1 in sidefirst:glazed('Cafe etage cote','Y',22.8,a,c,z0,z1,glass['vitre_cafe_cote'],1,step=2.0)
# Upper charcoal corner volume, genuinely glazed above the balcony canopy.
upper=[(a,c,8.9,11.65) for a,c in ann['world_ranges']]
b.wall('X',2.67,13.3,23.2,7.7,11.95,upper,black,.34)
for i,(a,c,z0,z1) in enumerate(upper):glazed('Verriere haute cafe mesuree','X',2.5,a,c,z0,z1,measured_material('front_mesuree',i),step=1.7)
sideup=[(3.0,6.4,8.9,11.65),(6.65,10.05,8.9,11.65),(10.3,13.2,8.9,11.65)]
b.wall('Y',23.03,2.85,13.6,7.7,11.95,sideup,black,.34)
for i,(a,c,z0,z1) in enumerate(sideup):glazed('Verriere haute laterale mesuree','Y',23.2,a,c,z0,z1,measured_material('cote_mesuree',i),1,step=1.7)
b.wall('X',13.43,13.3,23.2,7.7,11.95,[(17.2,18.4,9.0,10.2)],black,.34)
glazed('Fenetre arriere volume cafe','X',13.6,17.2,18.4,9.0,10.2,glass['vitre_claire'],1,step=3)
b.box('Toit haut cafe',(18.25,8.0,11.85),(9.7,10.8,.2),roof,'Toitures')
b.box('Colonne noire arriere',(23.5,14.68,6.2),(3.0,2.7,12.4),black,'Volume_arriere')
# Tan fascia canopy over the balcony wraps the corner with real thickness.
b.box('Marquise balcon front',(19.5,.75,7.71),(12.8,3.5,.22),cloth,'Marquises');b.box('Marquise balcon cote',(24.25,7.95,7.71),(3.3,10.9,.22),cloth,'Marquises')
# Retombée (bandeau de rive) de la marquise, enveloppant l'angle.
b.box('Rive marquise front',(19.535,-1.0,7.60),(12.87,.14,.52),cloth,'Marquises');b.box('Rive marquise cote',(25.9,6.235,7.60),(.14,14.33,.52),cloth,'Marquises')
b.box('Sous-face marquise',(19.5,.75,7.585),(12.6,3.3,.03),dark,'Marquises');b.box('Sous-face marquise cote',(24.25,7.95,7.585),(3.1,10.7,.03),dark,'Marquises')
for x in (13.5,17.0,20.6,23.0):b.box('Poteau marquise balcon',(x,2.12,6.2),(.10,.10,2.95),bronze,'Poteaux_balcon')
for x,y in ((13.45,-.35),(19.3,-.35),(25.33,-.35),(25.33,5.6),(25.33,12.3)):b.box('Poteau rive marquise',(x,y,6.21),(.09,.09,2.82),bronze,'Poteaux_balcon')
# Bronze framed green glass railing, each panel is separate geometry.
def glass_railing(a,c,z):
 A=Vector((*a,z));B=Vector((*c,z));n=max(1,math.ceil((B-A).length/1.8))
 for i in range(n+1):
  p=A.lerp(B,i/n);b.rod('Montant bronze balcon',p,p+Vector((0,0,.90)),.023,bronze,'Garde_corps',6)
 for i in range(n):
  p=A.lerp(B,i/n);q=A.lerp(B,(i+1)/n);b.mesh('Verre balcon',[p,q,q+Vector((0,0,.88)),p+Vector((0,0,.88))],[(0,1,2,3)],glassrail,'Verres_balcons',.010)
 for zz in (.02,.9):b.rod('Lisse bronze balcon',A+Vector((0,0,zz)),B+Vector((0,0,zz)),.023,bronze,'Garde_corps',6)
glass_railing((13.4,-.12),(25.12,-.12),4.79);glass_railing((25.12,-.12),(25.12,12.3),4.79)
b.railing((6.4,-.02),(9.5,-.02),4.78,frame,height=.82,horizontal=4);b.railing((9.7,-.02),(13.2,-.02),4.78,red,height=.82,horizontal=4)
b.railing((.2,-.02),(4.4,-.02),4.78,steel,height=.82,horizontal=3)
# Actual physical print panels and projecting sign boxes.
def photo_panel(name,x,z,w,h,file,matbody,y=-.11):
 b.box(name+' caisson',(x,y,z),(w,.20,h),matbody,'Caissons_enseignes')
 m=b.mat(name+' photographie',(1,1,1),.80,image=T/(file+'.jpg'))
 b.mesh(name+' face',[(x-w/2+.03,y-.106,z-h/2+.03),(x+w/2-.03,y-.106,z-h/2+.03),(x+w/2-.03,y-.106,z+h/2-.03),(x-w/2+.03,y-.106,z+h/2-.03)],[(0,1,2,3)],m,'Panneaux_photographiques',uv=[(0,0),(1,0),(1,1),(0,1)])
photo_panel('ISRAA',5.4,3.97,1.90,1.35,'israa',blue)
photo_panel('Logo restaurant rouge',11.45,3.97,3.6,1.35,'logo_rouge',red)
photo_panel('Menus etage',11.45,6.3,3.38,1.85,'plats_etage',white,y=.38)
photo_panel('Menus toiture',11.45,10.25,3.38,2.60,'plats_haut',white,y=.38)
# Red projecting caps and facade strips around both food-photo panels.
for z in (7.40,11.87):b.box('Casquette rouge',(11.45,-.13,z),(4.0,1.36,.26),red,'Casquettes_rouges')
b.mesh('Fronton rouge incline',[(9.45,-.81,12.0),(13.45,-.81,12.0),(13.45,.55,12.55),(9.45,.55,12.55)],[(0,1,2,3)],red,'Casquettes_rouges',.12)
for x in (9.64,13.25):b.box('Montant rouge facade',(x,.0,8.4),(.18,.9,7.0),red,'Montants_rouges')
# Clean dimensional typography on the cafe and lounge signs.
b.text('Cafe','Café',(18.85,-.258,4.39),.32,letters,'Enseignes_3D')
b.text('AL OU LACHBAL','AL OU LACHBAL',(18.85,-.258,3.82),.67,letters,'Enseignes_3D')
b.box('Caisson Halak',(7.95,-.08,3.98),(3.32,.27,1.35),black,'Caissons_enseignes')
fontpath=Path('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf')
font=bpy.data.fonts.load(str(fontpath)) if fontpath.exists() else None
for txt,z in [('HALAK',4.28),('LOUNGE',3.72)]:
 cu=bpy.data.curves.new(txt,'FONT');cu.body=txt;cu.size=.60;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=.015;cu.bevel_depth=.002
 if font:cu.font=font
 ob=bpy.data.objects.new(txt,cu);bpy.context.collection.objects.link(ob);ob.location=(7.95,-.24,z);ob.rotation_euler=(math.pi/2,0,0);ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target='MESH');b.add(bpy.context.object,txt,gold,'Enseignes_3D');ob.select_set(False)
# Separate sloping canvas awnings at street level, including their valances.
# Stores toile profonds (2,1 m) légèrement bombés, raccord en croupe à l'angle, coffres et bras.
F1,F2=(26.17,-1.35),(27.12,-2.4)
b.mesh('Store cafe facade',[(13.2,-.28,3.30),(25.22,-.28,3.30),(F1[0],F1[1],3.0),(13.2,F1[1],3.0),(F2[0],F2[1],2.55),(13.2,F2[1],2.55)],[(0,3,2,1),(3,5,4,2)],cloth,'Stores',.03)
b.mesh('Store cafe lateral',[(25.22,-.28,3.30),(25.22,12.6,3.30),(F1[0],12.6,3.0),(F1[0],F1[1],3.0),(F2[0],12.6,2.55),(F2[0],F2[1],2.55)],[(0,1,2,3),(3,2,4,5)],cloth,'Stores',.03)
b.box('Lambrequin facade',(20.16,F2[1],2.41),(13.92,.04,.28),cloth,'Stores')
b.box('Lambrequin lateral',(F2[0],5.1,2.41),(.04,15.0,.28),cloth,'Stores')
b.rod('Coffre store facade',(13.2,-.36,3.36),(25.2,-.36,3.36),.10,steel,'Mecanismes_stores',10)
b.rod('Coffre store lateral',(25.3,-.28,3.36),(25.3,12.6,3.36),.10,steel,'Mecanismes_stores',10)
for x in (13.4,17.0,20.6,24.6):b.rod('Bras de store',(x,-.12,2.3),(x,F2[1]+.12,2.6),.025,steel,'Mecanismes_stores',6)
for y in (3.0,7.5,12.3):b.rod('Bras de store',(25.1,y,2.3),(F2[0]-.12,y,2.6),.025,steel,'Mecanismes_stores',6)
# Rooftop terrace and shade structures on the white/blue left wing.
glass_railing((.2,.35),(6.1,.35),9.50)
for x in (.2,6.1):
 for y in (4,12):b.box('Poteau terrasse haute',(x,y,10.55),(.08,.08,2.1),frame,'Pergolas')
for y in (4,12):b.box('Poutre ombriere',(3.15,y,11.61),(6.25,.14,.12),frame,'Pergolas')
for j in range(18):b.box('Lame ombriere',(3.15,4+j*8/17,11.68),(6.4,.12,.07),frame,'Pergolas')
b.mesh('Couverture terrasse gauche',[(.1,4,11.65),(3.8,4,11.65),(3.8,12,11.3),(.1,12,11.3)],[(0,1,2,3)],black,'Couverture_terrasse',.05)
# Rooftop rear parapets and small service rooms.
b.box('Toiture arriere',(12.5,14,10.42),(24.7,3.7,.2),roof,'Toitures')
for y in (15.83,):b.box('Acrotere arriere',(12.5,y,10.8),(25,.30,.65),white,'Acroteres')
for x in (.16,24.84):b.box('Acrotere retour',(x,14.2,10.8),(.30,3.25,.65),white,'Acroteres')
for x,y,w,d,h in [(7.2,13.8,3.0,3,1.8),(18.3,13.8,2.7,2.8,1.3)]:
 fy=y-d/2-.02
 b.wall('X',fy+.15,x-w/2,x+w/2,10.55,10.55+h,[(x-w*.35,x+w*.35,10.9,11.5)],white,.30,'Locaux_toiture')
 b.wall('X',y+d/2-.15,x-w/2+.3,x+w/2-.3,10.55,10.55+h,[],white,.30,'Locaux_toiture')
 for xx in (x-w/2+.15,x+w/2-.15):b.wall('Y',xx,fy+.32,y+d/2-.32,10.55,10.55+h,[],white,.30,'Locaux_toiture')
 b.box('Couverture local technique',(x,y,10.58+h),(w+.12,d+.12,.12),white,'Locaux_toiture')
 glazed('Fenetre local technique','X',fy,x-w*.35,x+w*.35,10.9,11.5,glass['vitre_claire'],step=3)
for x,y,z in [(1.5,13.8,10.8),(4,13.8,10.8),(10,13.8,10.8),(13,14,10.8),(20.8,13.5,12.6)]:
 b.box('Climatisation toiture',(x,y,z),(.95,.7,.65),grey,'Climatisation')
 for j in range(5):b.box('Grille climatiseur',(x-.37+j*.185,y-.37,z),(.035,.025,.46),frame,'Climatisation')
for x in (2,6,10,15,21,24):
 b.box('Climatisation arriere',(x,16.23,3.3),(.8,.40,.65),white,'Climatisation')
 for j in range(5):b.box('Lame unite arriere',(x-.30+j*.15,16.45,3.3),(.03,.025,.45),frame,'Climatisation')
for x,z in ((2.8,10.8),(24.0,12.3)):
 b.rod('Conduit cheminee',(x,14.7,z),(x,14.7,z+1.2),.12,grey,'Cheminees',10);b.rod('Chapeau conduit',(x,14.7,z+1.23),(x,14.7,z+1.33),.19,frame,'Cheminees',10)
for x in (1.2,9.1,20.6,24):
 b.rod('Descente eau pluviale',(x,16.08,.2),(x,16.08,10.2),.026,grey,'Tuyaux')
# Real cafe tables and chairs on the open first-floor terrace.
seat=mat('Sieges cafe',(117,91,57))
def table(x,y,z):
 b.box('Plateau table',(x,y,z+.77),(.72,.65,.06),wood,'Mobilier');b.rod('Pied table',(x,y,z),(x,y,z+.74),.035,frame,'Mobilier')
 for dx in (-.55,.55):
  b.box('Assise chaise',(x+dx,y,z+.4),(.42,.44,.10),seat,'Mobilier');b.box('Dossier chaise',(x+dx,y+.18,z+.72),(.42,.07,.55),seat,'Mobilier')
  for dy in (-.16,.16):b.rod('Pied chaise',(x+dx,y+dy,z),(x+dx,y+dy,z+.36),.015,frame,'Mobilier',6)
for x in (15.4,18.8,22.0):table(x,1.15,4.79)
for y in (5,8.7,11.3):table(24,y,4.79)
# Low-poly potted shrubs at the cafe and the blue shopfront.
leaf=mat('Feuillage',(65,95,31));pot=mat('Bacs taupe',(137,121,91));rng=random.Random(23)
for x,y in ((13.7,-.6),(24.9,-.6),(26,5.5),(4.6,-.35),(14.1,.7),(24.4,11.8)):
 z=4.8 if y>0 and x<25 else .15;b.box('Pot arbuste',(x,y,z+.25),(.48,.48,.5),pot,'Jardinieres')
 for i in range(15):
  a=i*2.399;tip=Vector((x+.26*math.cos(a),y+.26*math.sin(a),z+.7+rng.random()*.4));root=Vector((x,y,z+.5));mid=root.lerp(tip,.6);side=Vector((-math.sin(a),math.cos(a),0))*.06;b.mesh('Feuille arbuste',[root,mid+side,tip,mid-side],[(0,1,2,3)],leaf,'Vegetation',.004)
# Fixtures, blue storefront pillar and a narrow perimeter stone base.
for x in (4.55,6.2):b.box('Pilastre bleu boutique',(x,-.08,1.7),(.18,.24,3.2),blue,'Piliers_boutiques')
for x in (9.7,13.15):b.box('Pilastre rouge boutique',(x,-.09,1.7),(.15,.24,3.2),red,'Piliers_boutiques')
for x in (5,8.8,13,22):b.box('Applique facade',(x,-.16,3.1),(.08,.13,.17),frame,'Luminaires')
b.box('Plinthe basse facade',(12.5,-.03,.12),(25.12,.12,.24),pave,'Plinthes')
for xx in (-.03,25.03):b.box('Plinthe basse laterale',(xx,8,.12),(.12,16.05,.24),pave,'Plinthes')
b.box('Plinthe basse arriere',(12.5,16.03,.12),(24.9,.12,.24),pave,'Plinthes')
b.box('Socle ilot',(12.5,7.3,-.10),(28.7,19.6,.20),pave,'Socle')
# --- Touche Claude : profondeur supplémentaire ---
# Nez de dalle saillant au-dessus du bandeau du café (porte le garde-corps vitré).
b.box('Nez de dalle cafe',(19.33,-.22,4.72),(12.25,.50,.16),black,'Bandeaux');b.box('Nez de dalle cafe cote',(25.20,6.32,4.72),(.50,12.58,.16),black,'Bandeaux')
# Corniche débordante sur le volume haut anthracite du café.
b.box('Corniche volume haut',(18.3,7.8,12.10),(10.6,11.6,.30),black,'Acroteres')
b.box('Couvertine corniche',(18.3,7.8,12.27),(10.7,11.7,.04),steel,'Acroteres')
# Nez de dalles et couvertines des boutiques blanche/bleue/noire de gauche.
b.box('Nez de dalle gauche',(4.8,-.075,4.65),(9.6,.65,.18),white,'Bandeaux')
b.box('Bandeau etage gauche',(4.8,.05,7.49),(9.6,.40,.14),white,'Bandeaux')
for a,c,h,m in ((-.1,4.55,9.35,white),(4.5,6.3,10.1,blue),(6.3,9.6,10.8,black)):
 b.box('Couvertine boutique',((a+c)/2,.35,h+.07),(c-a+.1,.55,.16),m,'Acroteres')
# Colonnes fines de la terrasse d'angle (rez-de-chaussée ouvert).
for x,y in ((16.9,-.32),(20.5,-.32),(24.85,-.32),(25.28,4.25),(25.28,8.25)):
 b.box('Colonne terrasse angle',(x,y,1.74),(.22,.22,3.18),black,'Piliers_boutiques')
# Join identical thin surfaces before their single modifier application.
for group,obs in list(b.groups.items()):
 if len(obs)<2 or not all(len(o.modifiers)==1 and o.modifiers[0].type=='SOLIDIFY' for o in obs):continue
 if len({(o.modifiers[0].thickness,o.modifiers[0].offset) for o in obs})!=1:continue
 bpy.ops.object.select_all(action='DESELECT')
 for o in obs:o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();b.groups[group]=[bpy.context.object]
b.checks=[dict(name='vitrine_cafe_percee',origin=[18,-1,2],direction=[0,1,0],length=2,hit=False),dict(name='pilier_rouge_solide',origin=[9.7,-1,2],direction=[0,1,0],length=2,hit=True)]
b.export([28.7,19.6,13.7],dict(direction=(1,-1.8,.42),detail=(17,0,4),detail_width=19),'Commercial block V2 with white/blue/red/charcoal shops, ISRAA and food-photo panels, dimensional HALAK LOUNGE and AL OU LACHBAL signs, recessed storefronts, open wrapped cafe terrace with glass railing, canvas awnings and rooftop service equipment. Scale, rear plan and hidden details inferred from multi-view reference.')
