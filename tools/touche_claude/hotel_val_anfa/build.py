"""Hotel Club Val d'Anfa — touche Claude (derive de tools/val_anfa_v23/build.py).
Ajouts : ailes avancees de 0.6 m, piliers-enseignes saillants a pointe, bandes claustra en pilastres,
piliers d'angle arrondis, corniche/couronnement, enseignes de toit avancees et agrandies.
Sortie temporaire dans BUILDING_V2_OUTPUT_ROOT (scratchpad), puis copie par run.sh."""
import os,sys,math,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];os.environ.setdefault('BUILDING_V2_OUTPUT_ROOT','/tmp/claude-1000/-home-videtics/ce653a94-5ef2-4738-9c06-bb4ad78483c7/scratchpad/hotel_val_anfa/build');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('hotel_val_anfa');SRC=ROOT/'assets/all_new_models_v23/hotel_val_anfa';T=SRC/'textures';ann=json.loads((SRC/'facade_annotations.json').read_text());SX=ann['scale_x'];SZ=ann['scale_z']
def xr(p):return (p-195)*SX
def zr(p):return (355-p)*SZ
def measured_glass(row,col):
 m=b.mat('Baie source '+str(row)+' '+str(col),(1,1,1),.6,.03,image=T/('baie_'+str(row)+'_'+str(col)+'.jpg'));m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.10;return m
CLAUSTRA_CELL=float(os.environ.get('VAL_ANFA_CLAUSTRA_CELL','.72'))
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
stone=b.mat('Pierre ivoire hotel',(1,1,1),.91,image=T/'pierre.jpg');deck=b.mat('Toit gravillonne',(1,1,1),.94,image=T/'toit.jpg');grey=b.mat('Bandeaux gris',(1,1,1),.7,.12,image=T/'gris.jpg');pave=b.mat('Dallage hotel',(1,1,1),.9,image=T/'socle.jpg');lattice=mat('Claustras pierre ajouree',(204,198,178),.86);frame=mat('Aluminium bronze',(99,110,109),.38,.5);dark=mat('Menuiseries sombres',(39,46,44),.45,.25);alum=mat('Acier clair',(153,158,150),.35,.6);white=mat('Lettres verticales',(222,219,201),.55);joint=mat('Joints pierre',(171,167,152));black=mat('Hall dans ombre',(42,42,36));wood=mat('Menuiserie entree bois',(110,78,45));red=mat('Bordure rouge',(142,34,33));glass=b.mat('Baie bleu photo',(1,1,1),.56,.03,image=T/'baie_bleue.jpg');wideglass=b.mat('Baie centrale photo',(1,1,1),.58,.03,image=T/'baie_large.jpg');archglass=b.mat('Verre fenetre en arc',(1,1,1),.56,.03,image=T/'baie_arc.jpg');groundglass=b.mat('Vitrage derriere claustra',(1,1,1),.75,image=T/'vitrine_basse.jpg')
for m in (glass,wideglass,archglass,groundglass):m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.10
W,D,H=40,27,17.4;rows=[(4.0,6.2),(8.0,10.2),(12.0,14.2)]
# Front elevation: two three-bay wings and the broad central bands.
# Touche Claude : les deux ailes avancent de WING m devant le corps central (entre les piliers-enseignes).
WING=.6;LW,RW=11.68,27.57
def fy(x):return -WING if (x<LW or x>RW) else 0.
front=[]
rows=[(zr(bottom),zr(top)) for top,bottom in ann['rows']]
for row,(z0,z1) in enumerate(rows):
 for col,(aa,cc) in enumerate(ann['wing_ranges']+[ann['centre_range']]):
  a,c=xr(aa),xr(cc);o=fy((a+c)/2);front.append((a,c,z0,z1));b.window('Baie frontale mesuree','X',o,a,c,z0,z1,frame,measured_glass(row,col),-1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,z0,z1)
  for dz in (.1,.37,.64):b.box('Lame brise soleil mesuree',((a+c)/2,o-.20,z1-dz),(c-a+.12,.32,.055),frame,'Brise_soleil')
  for x in (a+.25,c-.25):b.box('Support lame',(x,o-.05,z1-.37),(.035,.35,.8),dark,'Brise_soleil')
# Ground-floor screens and deep main entrance.
for a,c in ((.8,4.2),(4.55,7.95),(8.3,11.7),(28.3,31.7),(32.05,35.45),(35.8,39.2)):
 front.append((a,c,.55,2.95));b.window('Vitrine rez de chaussee','X',fy(a),a,c,.55,2.95,dark,groundglass,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,.55,2.95)
front.append((15.3,25.0,.15,3.25))
b.wall('X',-.1,0,LW,.15,H,front,stone,1.0);b.wall('X',.2,LW,RW,.15,H,front,stone,.4);b.wall('X',-.1,RW,W,.15,H,front,stone,1.0)
# Grey recessed apron panels between the stacked front windows.
for aa,cc in ann['wing_ranges']:
 a,c=xr(aa),xr(cc)
 for y0,y1 in ((158,192),(222,256)):
  z0,z1=zr(y1),zr(y0);b.box('Allege grise mesuree',((a+c)/2,fy(a)-.025,(z0+z1)/2),(c-a,.05,z1-z0),grey,'Alleges')
# Arched openings are formed by a rectangular wall cut and shaped upper spandrels.
def arch(axis,fixed,a,c,z0,zspring,outward):
 r=(c-a)/2;cx=(a+c)/2;rise=r*1.25;top=zspring+rise
 def coord(s,z,depth):return (s,depth,z) if axis=='X' else (depth,s,z)
 inner=fixed-outward*.22;outer=fixed+outward*.01;pts=[(a,z0),(c,z0),(c,zspring)]+[(cx+r*math.cos(math.pi*i/24),zspring+rise*math.sin(math.pi*i/24)) for i in range(1,25)]
 uv=[((s-a)/(c-a),(z-z0)/(top-z0)) for s,z in pts];b.mesh('Verre en arc en retrait',[coord(s,z,inner) for s,z in pts],[tuple(range(len(pts)))],archglass,'Vitrages_arques',.025,uv=uv)
 # Two vertical frames and the curved upper frame.
 for s in (a,c):b.rod('Dormant fenetre arc',coord(s,z0,inner+outward*.05),coord(s,zspring,inner+outward*.05),.04,frame,'Huisseries_arquees',6)
 b.rod('Traverse fenetre arc',coord(a,z0,inner+outward*.05),coord(c,z0,inner+outward*.05),.04,frame,'Huisseries_arquees',6)
 verts=[];faces=[]
 for i in range(24):
  t=math.pi*i/24;u=math.pi*(i+1)/24;s1=cx+r*math.cos(t);s2=cx+r*math.cos(u);h1=zspring+rise*math.sin(t);h2=zspring+rise*math.sin(u);k=len(verts)
  verts.extend([coord(s1,h1,outer),coord(s2,h2,outer),coord(s2,top+.015,outer),coord(s1,top+.015,outer)]);faces.append((k,k+1,k+2,k+3))
  b.rod('Archivolte fine',coord(s1,h1,inner+outward*.05),coord(s2,h2,inner+outward*.05),.045,frame,'Huisseries_arquees',6)
 b.mesh('Ecoincons en arc',verts,faces,stone,'Ecoincons',.38)
 loc=((a+c)/2,fixed+outward*.09,z0-.09) if axis=='X' else (fixed+outward*.09,(a+c)/2,z0-.09);dims=(c-a+.28,.42,.18) if axis=='X' else (.42,c-a+.28,.18)
 b.box('Appui fenetre arc',loc,dims,grey,'Appuis_arques')
 return top
# Side wings have arched windows on all three upper floors.
for x,outward in ((0,-1),(40,1)):
 holes=[]
 for y in (2.1,6.8,11.5,16.2,20.9):
  for z0 in (4,8,12):
   top=arch('Y',x,y,y+1.55,z0,z0+1.6,outward);holes.append((y,y+1.55,z0,top))
 for y in (1,5.8,10.6,15.4,20.2):
  holes.append((y,y+3.5,.55,2.95));b.window('Baie basse laterale','Y',x,y,y+3.5,.55,2.95,dark,groundglass,outward)
 b.wall('Y',x-outward*.22,.42,D-.42,.15,H,holes,stone,.4)
# Rear elevation: small arches repeated, following the secondary views.
rear=[]
for x in (2.4,8,13.6,19.2,24.8,30.4,36):
 for z0 in (4,8,12):
  top=arch('X',D,x,x+1.4,z0,z0+1.6,1);rear.append((x,x+1.4,z0,top))
for x in (2,10,18,26,34):rear.append((x,x+3.8,.55,2.95));b.window('Baie basse arriere','X',D,x,x+3.8,.55,2.95,dark,groundglass,1)
b.wall('X',D-.2,.42,W-.42,.15,H,rear,stone,.4)
# Ornamental claustra mesh. Each bar is an actual shallow stone prism.
def screen(axis,fixed,a,c,z0,z1,cell=CLAUSTRA_CELL):
 nx=max(1,round((c-a)/cell));nz=max(1,round((z1-z0)/cell));sx=(c-a)/nx;sz=(z1-z0)/nz;verts=[];faces=[]
 def world(u,v,dep):return (u,dep,v) if axis=='X' else (dep,u,v)
 def bar(p,q,width=.026):
  d=Vector((q[0]-p[0],q[1]-p[1]));side=Vector((-d.y,d.x)).normalized()*width/2
  xy=[(p[0]+side.x,p[1]+side.y),(q[0]+side.x,q[1]+side.y),(q[0]-side.x,q[1]-side.y),(p[0]-side.x,p[1]-side.y)];k=len(verts)
  for dep in (fixed-.035,fixed+.035):verts.extend(world(u,v,dep) for u,v in xy)
  faces.extend((tuple(k+i for i in f)) for f in [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])
 for j in range(nz):
  for i in range(nx):
   u=a+(i+.5)*sx;v=z0+(j+.5)*sz;points=[]
   for k in range(16):
    angle=k*math.tau/16;r=.46 if k%2==0 else .25;points.append((u+sx*r*math.cos(angle),v+sz*r*math.sin(angle)))
   for k in range(16):bar(points[k],points[(k+1)%16])
   for dx in (-1,1):bar((u+dx*sx*.46,v),(u+dx*sx*.5,v))
   for dz in (-1,1):bar((u,v+dz*sz*.46),(u,v+dz*sz*.5))
 b.mesh('Claustra etoiles ajourees',verts,faces,lattice,'Claustras_3D')
 # Stone border around each perforated panel.
 for u in (a,c):b.box('Montant cadre claustra',(u,fixed,(z0+z1)/2) if axis=='X' else (fixed,u,(z0+z1)/2),(.08,.16,z1-z0) if axis=='X' else (.16,.08,z1-z0),stone,'Cadres_claustras')
 for z in (z0,z1):b.box('Traverse cadre claustra',((a+c)/2,fixed,z) if axis=='X' else (fixed,(a+c)/2,z),(c-a,.16,.08) if axis=='X' else (.16,c-a,.08),stone,'Cadres_claustras')
for a,c in ((.8,4.2),(4.55,7.95),(8.3,11.7),(28.3,31.7),(32.05,35.45),(35.8,39.2)):screen('X',fy(a)-.17,a,c,.62,2.88)
for x in (-.16,40.16):
 for y in (1,5.8,10.6,15.4,20.2):screen('Y',x,y,y+3.5,.62,2.88)
for x in (2,10,18,26,34):screen('X',27.16,x,x+3.8,.62,2.88)
# Full-height decorative strips, supported on a dark shallow recess.
for a,c in ((12.85,14.05),(25.25,26.45)):
 # Touche Claude : la bande devient un pilastre saillant (joues de pierre, fond sombre en retrait).
 b.box('Fond bande claustra',((a+c)/2,-.18,10.55),(c-a,.05,14.5),grey,'Fonds_claustras');screen('X',-.5,a,c,3.3,17.75,CLAUSTRA_CELL)
 for u in (a-.06,c+.06):b.box('Joue pilastre claustra',(u,-.28,10.55),(.14,.56,14.5),stone,'Pilastres')
 b.box('Chapiteau pilastre claustra',((a+c)/2,-.3,17.92),(c-a+.34,.66,.22),stone,'Pilastres')
for x,outward in ((0,-1),(40,1)):
 for y in (.45,25.45):
  b.box('Fond bande claustra angle',(x+outward*.025,y+.5,10.25),(.05,1,14.1),grey,'Fonds_claustras');screen('Y',x+outward*.15,y,y+1,3.3,17.2,CLAUSTRA_CELL)
# Vertical hotel-name banners, lettering is extruded character by character.
for x in (12.2,27.05):
 # Touche Claude : pilier-enseigne saillant (1 m) qui depasse l'acrotere et finit en pointe.
 b.box('Pilier enseigne hotel',(x,-.62,11.1),(1.12,.8,16.0),grey,'Bannieres')
 top=19.1;yb,yf=-1.02,-.22;hw=.56
 b.mesh('Pointe pilier enseigne',[(x-hw,yf,top),(x+hw,yf,top),(x+hw,yb,top),(x-hw,yb,top),(x,yb,top+.75),(x,yf,top+.75)],
  [(0,1,2,3),(3,2,4),(0,5,1),(0,3,4,5),(1,5,4,2)],grey,'Bannieres')
 b.box('Embleme pilier',(x,-1.035,18.45),(.42,.03,.42),white,'Lettres_verticales',angle=0)
 name='HOTELCLUBVALDANFA'
 for i,ch in enumerate(name):b.text('Lettre hotel verticale',ch,(x,-1.035,17.3-i*.82),.56,white,'Lettres_verticales')
# Panel joints and the upper ground-floor cornice.
for x in [i*1.6 for i in range(26)]:
 for lo,hi in ((3.25,3.9),(6.3,7.9),(10.3,11.9),(14.3,17.35)):
  b.box('Joint parement facade',(x,fy(x)-.006,(lo+hi)/2),(.012,.012,hi-lo),joint,'Joints')
for x,outward in ((0,-1),(40,1)):
 for y in [i*1.35+.5 for i in range(20)]:b.box('Joint vertical lateral',(x+outward*.017,y,10.2),(.012,.012,14.1),joint,'Joints')
 for z in (3.3,6.7,10.7,14.7):b.box('Joint horizontal lateral',(x+outward*.019,13.5,z),(.012,26,.015),joint,'Joints')
for a,c in ((-.15,LW),(LW,RW),(RW,W+.15)):b.box('Corniche rez facade',((a+c)/2,fy((a+c)/2)-.02,3.2),(c-a,.5,.25),stone,'Corniches')
for x in (0,40):b.box('Corniche rez laterale',(x,13.5,3.2),(.5,27.2,.25),stone,'Corniches')
# Recessed hotel entrance, with physical glazing, columns, frames and handles.
b.box('Plafond entree',(20.15,1.3,3.1),(9.7,3,.22),black,'Entree')
b.wall('X',2.35,15.3,25,.15,3.1,[(16.2,24.1,.2,2.9)],black,.25,'Hall')
b.window('Porte vitree hotel','X',2.2,16.2,24.1,.2,2.9,wood,groundglass,-1)
for x in (15.8,19,22,24.6):b.box('Colonne entree',(x,.9,1.55),(.24,.4,3.0),grey,'Entree')
for x in (19.9,20.35):b.rod('Poignee porte hotel',(x,1.93,1.0),(x,1.93,1.75),.025,alum,'Poignees')
for i in range(3):b.box('Marche entree',(20.2,-.55-i*.28,.18-i*.06),(9,.4,.12),stone,'Escalier')
# Flat roof, parapets and rooftop plant, guided by the aerial view.
b.box('Dalle toiture',(20,13.5,17.15),(39.7,26.7,.3),deck,'Toiture')
for z in (.12,3.35,7.2,11.2):b.box('Plancher hotel',(20,13.5,z),(39.7,26.7,.2),deck,'Planchers')
b.box('Acrotere toiture',(20,26.84,17.55),(40,.3,.65),stone,'Acroteres')
for a,c in ((0,LW),(LW,RW),(RW,W)):
 o=fy((a+c)/2);b.box('Acrotere toiture',((a+c)/2,o+.16,17.55),(c-a,.3,.65),stone,'Acroteres')
 # Couronnement : bandeau saillant sous l'acrotere + couvertine.
 b.box('Corniche couronnement',((a+c)/2,o-.12,17.1),(c-a+(.3 if o else 0),.36,.3),stone,'Corniches')
 b.box('Couvertine acrotere',((a+c)/2,o+.1,17.91),(c-a+(.1 if o else 0),.5,.08),stone,'Corniches')
for x,outward in ((0,-1),(40,1)):
 b.box('Corniche couronnement laterale',(x+outward*.12,13.2,17.1),(.36,27.0,.3),stone,'Corniches')
 b.box('Couvertine laterale',(x-outward*.05,13.5,17.91),(.5,27.2,.08),stone,'Corniches')
b.box('Corniche couronnement arriere',(20,27.12,17.1),(40.2,.36,.3),stone,'Corniches')
b.box('Couvertine arriere',(20,26.86,17.91),(40.2,.4,.08),stone,'Corniches')
# Soubassement gris fonce (plinthe) visible sur la reference sous les claustras du rez.
for a,c in ((.75,LW),(RW,39.43)):b.box('Plinthe soubassement',((a+c)/2,-WING-.07,.3),(c-a,.14,.5),grey,'Soubassement')
for x,outward in ((0,-1),(40,1)):b.box('Plinthe soubassement laterale',(x+outward*.07,13.6,.3),(.14,25.8,.5),grey,'Soubassement')
b.box('Plinthe soubassement arriere',(20,27.07,.3),(38.6,.14,.5),grey,'Soubassement')
# Piliers d'angle arrondis (angles a pans/arrondis de la reference), depassant de l'acrotere.
for x0,x1,y0,y1 in ((-.42,.75,-1.02,.35),(39.43,40.42,-1.02,.35),(-.42,.6,26.5,27.42),(39.4,40.42,26.5,27.42)):
 b.box('Pilier angle arrondi',((x0+x1)/2,(y0+y1)/2,9.2),(x1-x0,y1-y0,18.4),stone,'Piliers_angle',bevel=.32)
 b.box('Socle pilier angle',((x0+x1)/2,(y0+y1)/2,.4),(x1-x0+.1,y1-y0+.1,.8),grey,'Piliers_angle',bevel=.05)
for x in (.16,39.84):b.box('Acrotere toiture lateral',(x,13.5,17.55),(.3,26.4,.65),stone,'Acroteres')
rng=random.Random(5)
for x in (3,10,17,24,31,37):
 for y in (7,15,22):
  w=rng.uniform(1.4,2.3);d=rng.uniform(.9,1.6);h=rng.uniform(.5,1);b.box('Climatisation toiture',(x,y,17.35+h/2),(w,d,h),stone,'Equipements_toiture')
  for j in range(5):b.box('Grille climatisation',(x-w*.4+j*w*.2,y-d/2-.02,17.35+h/2),(.06,.025,h*.8),frame,'Equipements_toiture')
for x,y,w,d,h in [(16,20,6,4,2.1),(31,19,4,4,1.7)]:b.box('Cage technique toiture',(x,y,17.35+h/2),(w,d,h),stone,'Locaux_toiture')
# Three billboard faces retain the exact red source lettering.
def billboard(name,x,y,z,w,h,texture,angle=0):
 b.box('Caisson panneau '+name,(x,y,z),(w,.22,h),grey,'Enseignes_toit',angle=angle)
 m=b.mat('Panneau photo '+name,(1,1,1),.85,image=T/(texture+'.jpg'))
 ob=b.mesh('Face enseigne '+name,[(-w/2,-.125,-h/2),(w/2,-.125,-h/2),(w/2,-.125,h/2),(-w/2,-.125,h/2)],[(0,1,2,3)],m,'Faces_enseignes',uv=[(0,0),(1,0),(1,1),(0,1)]);ob.location=(x,y,z);ob.rotation_euler.z=angle
 for dx in (-w*.38,w*.38):
  xx=x+dx*math.cos(angle);yy=y+dx*math.sin(angle);b.rod('Support enseigne',(xx,yy,17.4),(xx,yy,z-h/2),.055,alum,'Charpentes_enseignes')
  b.rod('Contreventement enseigne',(xx,yy+1.6,17.4),(xx,yy,z+h*.3),.035,alum,'Charpentes_enseignes')
  b.rod('Pied enseigne',(xx,yy+1.6,17.4),(xx,yy,17.4),.035,alum,'Charpentes_enseignes')
 # Passerelle/cadre bas en treillis sous chaque panneau.
 for k in range(5):
  t=-w*.45+k*w*.225;xx=x+t*math.cos(angle);yy=y+t*math.sin(angle);b.rod('Montant treillis enseigne',(xx,yy,17.4),(xx,yy,z-h/2),.025,alum,'Charpentes_enseignes')
 b.box('Lisse treillis enseigne',(x,y,(17.4+z-h/2)/2+.2),(w*.92,.06,.06),alum,'Charpentes_enseignes',angle=angle)
 for dz in (-h*.44,h*.44):b.box('Bord panneau',(x,y-.15,z+dz),(w,.04,.045),alum,'Charpentes_enseignes',angle=angle)
billboard('Hotel Club Val Anfa',6.4,1.5,20.75,7.6,3.55,'panneau_hotel')
billboard('Change',19.6,2.2,20.9,4.6,3.7,'panneau_change')
billboard('Arabe',33.0,1.6,20.8,6.6,3.75,'panneau_arabe',-.10)
# Small planters and neutral perimeter paving, with the source's red/white kerb.
leaf=mat('Plantes entree',(55,82,29));pot=mat('Pots terre cuite',(121,87,54))
for x in (15.5,24.8):
 b.box('Pot entree',(x,-.05,.3),(.4,.4,.6),pot,'Jardinieres')
 for j in range(12):
  a=j*2.399;root=(x,-.05,.6);tip=(x+.23*math.cos(a),-.05+.23*math.sin(a),1.1+(j%3)*.15);b.mesh('Feuille plante',[root,(tip[0]-.05,tip[1],tip[2]),tip,(tip[0]+.05,tip[1],tip[2])],[(0,1,2,3)],leaf,'Vegetation',.005)
b.box('Socle hotel',(20,13.5,-.12),(43,30,.24),pave,'Socle')
for i in range(36):
 x=-1.5+(i+.5)*43/36
 for y in (-1.5,28.5):b.box('Bordure rouge blanche',(x,y,-.01),(43/36,.18,.18),red if i%2 else white,'Bordures')
for i in range(25):
 y=-1.4+(i+.5)*29.8/25
 for x in (-1.5,41.5):b.box('Bordure laterale',(x,y,-.01),(.18,29.8/25,.18),red if i%2 else white,'Bordures')
# Batch identical thin-surface modifiers before export to keep build time bounded.
for group,obs in list(b.groups.items()):
 if len(obs)<2 or not all(len(o.modifiers)==1 and o.modifiers[0].type=='SOLIDIFY' for o in obs):continue
 if len({(o.modifiers[0].thickness,o.modifiers[0].offset) for o in obs})!=1:continue
 bpy.ops.object.select_all(action='DESELECT')
 for o in obs:o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();b.groups[group]=[bpy.context.object]
b.checks=[dict(name='baie_frontale_percee',origin=[xr((209+246)/2),-1.6,zr((257+283)/2)],direction=[0,1,0],length=2,hit=False),dict(name='trumeau_frontal_solide',origin=[.5,-1.6,5],direction=[0,1,0],length=2,hit=True)]
b.export([43,30,21.7],dict(direction=(-1,-1.8,.65),detail=(20,0,8),detail_width=23),'Hotel Club Val d Anfa V2: three-storey room facades over a glazed ground level, true arched side and rear openings, geometric ornamental screens, sun-break fins, dimensional vertical name letters and source-textured rooftop boards. Scale, hidden details and room layout inferred from multi-view sheet.')
