"""Inhabited apartment blocks and a genuinely open concrete/brick construction site."""
import sys,os,math,random,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/image_models_20261028/buildings_3d_v2');sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('ilot_residentiel_chantier_v2_3');T=b.out/'textures';rng=random.Random(617)
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
def tex(name,file,rough=.85):return b.mat(name,(1,1,1),rough,image=T/file)
white=tex('Enduit blanc vieilli','enduit_blanc.jpg');beige=tex('Enduit beige vieilli','enduit_beige.jpg');worn=tex('Enduit gris use','enduit_use.jpg');concrete=tex('Beton brut','beton.jpg');brick=tex('Maconnerie briques','brique.jpg');pave=tex('Socle discret','dallage.jpg');roof=tex('Toit plat','toit.jpg');shutter=tex('Tablier volet','volet.jpg');awning=tex('Toile store','store.jpg');glasses=[tex('Vitrage sombre','vitre_sombre.jpg',.6),tex('Rideaux blancs vitrage','vitre_rideau.jpg',.6),tex('Vitrage bleu clair','vitre_bleue.jpg',.6),tex('Rideau appartement','rideau_blanc.jpg',.6)];shop=tex('Interieur commerce photographie','magasin.jpg',.6);door=tex('Porte commerce photographie','porte_commerce.jpg',.65)
frame=mat('Menuiseries aluminium',(156,162,156),.42,.45);steel=mat('Fer et echafaudages',(111,115,106),.48,.6);dark=mat('Ombre ouverture',(40,42,40));rust=mat('Acier rouille',(123,77,47));blue=mat('Bandeau bleu commerce',(37,76,117));green=mat('Devanture verte',(60,137,45));brickend=mat('Terre cuite chant',(165,91,63));linen=[mat('Linge '+str(i),rgb) for i,rgb in enumerate([(191,190,175),(157,34,65),(59,76,136),(227,221,208),(76,57,97)])];timber=mat('Planches chantier',(139,115,77));pipe=mat('Tuyaux',(133,134,125));chip=mat('Enduit ecaille',(114,111,100))
for m in glasses+[shop,door]:m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.09
# Window cavities with separate metal frames, sills and shutter slats.
def window(name,axis,fixed,a,c,z0,z1,kind=0,roll=0,out=-1):
 b.window(name,axis,fixed,a,c,z0,z1,frame,glasses[kind%4],out);b.painted_uv(b.groups['Vitrages'][-1],axis,a,c,z0,z1)
 loc=((a+c)/2,fixed+out*.07,z0-.07) if axis=='X' else (fixed+out*.07,(a+c)/2,z0-.07);dims=(c-a+.15,.32,.12) if axis=='X' else (.32,c-a+.15,.12);b.box('Appui fenetre',loc,dims,worn,'Appuis')
 if roll:
  height=(z1-z0)*roll;top=z1
  for j in range(max(1,int(height/.09))):
   zz=top-.045-j*.09;loc=((a+c)/2,fixed+out*.045,zz) if axis=='X' else (fixed+out*.045,(a+c)/2,zz);dims=(c-a,.05,.075) if axis=='X' else (.05,c-a,.075);b.box('Lame volet roulant',loc,dims,shutter,'Volets')
  loc=((a+c)/2,fixed+out*.02,z1+.10) if axis=='X' else (fixed+out*.02,(a+c)/2,z1+.1);dims=(c-a+.12,.18,.20) if axis=='X' else (.18,c-a+.12,.20);b.box('Coffre volet',loc,dims,worn,'Volets')
def railing(x0,x1,y,z,h=.9):b.railing((x0,y),(x1,y),z,steel,'Garde_corps',height=h,horizontal=3)
def linen_piece(x,y,z,w=.7,h=.85,seed=0):
 verts=[];faces=[]
 for j in range(7):
  u=j/6
  for k in range(6):v=k/5;verts.append((x+(u-.5)*w,y+.055*math.sin(u*math.pi*5)+.07*v*v,z-v*h+.04*math.sin(u*8)))
 for j in range(6):
  for k in range(5):i=j*6+k;faces.append((i,i+6,i+7,i+1))
 b.mesh('Linge suspendu',verts,faces,linen[seed%len(linen)],'Linge',thick=.004)
# Three separate inhabited envelopes, with different floor rhythms and roof heights.
from v2_reference_facade import FacadeReference
ref=FacadeReference(b.out/'facade_annotations.json');measure=ref.data;S=ref.scale;px=ref.x;pz=ref.z
blocks=[]
for idx,c in enumerate(measure['blocks']):
 l,r=map(px,c['bounds']);top=pz(c['roof_y']);gap=pz(c['rows'][-1][1])+-.55;count=len(c['rows']);fh=(top-.75-gap)/count
 blocks.append((l,r,[0,.1,.2][idx],[12,15,15.8][idx],gap,fh,count,[beige,white,worn][idx]))
for idx,(l,r,front,back,gap,fh,count,m) in enumerate(blocks):
 top=pz(measure['blocks'][idx]['roof_y'])-.75;holes=[]
 step=(r-l)/4
 for j in range(4):holes.append((l+.22+j*step,l+(j+1)*step-.17,.16,2.9))
 for item in [w for w in measure['openings'] if w['block']==idx]:
  left,py0,right,py1=item['rect'];a,c=px(left),px(right);low,high=pz(py1),pz(py0);row,col=item['row'],item['col'];depth=front
  # Main white block: deeply recessed right-hand balcony stack, alternating glazing.
  if idx==1 and col==5 and row>0:
   bottom=low-.9;upper=high+.55;holes.append((px(802),px(960),bottom,upper));depth=front+1.05
   b.wall('X',depth+.20,px(802),px(960),bottom,upper,[(a,c,low,high)],m,.4)
   b.box('Dalle balcon en retrait',((px(802)+px(960))/2,front+.43,bottom),(px(960)-px(802),1.35,.18),concrete,'Balcons')
   b.box('Allege balcon mesuree',((px(802)+px(960))/2,front-.20,bottom+.42),(px(960)-px(802),.22,.80),m,'Balcons')
   for xx in (px(802),px(960)):b.box('Joue balcon mesuree',(xx,front+.35,(bottom+upper)/2),(.20,1.3,upper-bottom),m,'Retours_balcons')
  else:holes.append((a,c,low,high))
  window('Ouverture mesuree '+item['id'],'X',depth,a,c,low,high,0,item['shutter'])
  glass_obj=b.groups['Vitrages'][-1];glass_obj.data.materials.clear();source=tex('Source '+item['id'],item['id']+'.jpg',.65);glass_obj.data.materials.append(source)
  if idx==2 and row in (1,2,5) and col in (1,2):
   b.box('Dalle loggia mesuree',((a+c)/2,front-.20,low-.23),(c-a+.25,.65,.18),concrete,'Balcons');railing(a,c,front-.5,low-.12,.88)
  if idx==0 and col in (0,2):
   # The left block has small, shallow balconies rather than two uniform wide stacks.
   aa=a-.25;cc=c+.55;base=low-.30
   b.box('Dalle petit balcon',((aa+cc)/2,front-.36,base),(cc-aa,.80,.16),concrete,'Balcons')
   b.box('Allege petit balcon',((aa+cc)/2,front-.79,base+.36),(cc-aa,.16,.65),m,'Balcons');railing(aa,cc,front-.8,base+.68,.35)
   if col==2 and row in (1,2,4):
    for j in range(3):linen_piece(aa+.25+j*.38,front-.87,base+1.0,.34,.6+(j%2)*.25,row+j)
 for x0,x1,roofy in measure['roof_profiles'][idx]:
  b.wall('X',front+.20,px(x0),px(x1),.15,pz(roofy),holes,m,.4)
 # Trace-connected panel contours, not rectangular panels repeated by row.
 if idx==1:
  def inside_polygon(x,y,points):
   inside=False
   for j,P in enumerate(points):
    Q=points[(j+1)%len(points)]
    if (P[1]>y)!=(Q[1]>y) and x<(Q[0]-P[0])*(y-P[1])/(Q[1]-P[1])+P[0]:inside=not inside
   return inside
  for polygon in measure['panel_polygons']:
   windows=[w['rect'] for w in measure['openings'] if w['block']==1]
   xs=sorted(set([p[0] for p in polygon]+[x for rect in windows for x in (rect[0],rect[2]) if min(p[0] for p in polygon)<x<max(p[0] for p in polygon)]))
   ys=sorted(set([p[1] for p in polygon]+[y for rect in windows for y in (rect[1],rect[3]) if min(p[1] for p in polygon)<y<max(p[1] for p in polygon)]))
   for x0,x1 in zip(xs,xs[1:]):
    for y0,y1 in zip(ys,ys[1:]):
     cx,cy=(x0+x1)/2,(y0+y1)/2
     if not inside_polygon(cx,cy,polygon) or any(a<cx<c and d<cy<e for a,d,c,e in windows):continue
     b.box('Panneau trace plein',((px(x0)+px(x1))/2,front-.23,(pz(y0)+pz(y1))/2),(px(x1)-px(x0),.18,pz(y0)-pz(y1)),white,'Panneaux_gradins')
 # Ground shop openings receive independent leaves and security grilles.
 for j in range(4):
  a=l+.22+j*step;c=l+(j+1)*step-.17
  b.window('Commerce RDC','X',front,a,c,.16,2.9,steel,shop if idx==2 else door,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,.16,2.9)
  if (idx+j)%3==1:
   for k in range(29):b.box('Rideau metal commerce',((a+c)/2,front-.055,.22+k*.091),(c-a,.06,.073),shutter,'Rideaux_commerces')
  elif idx==1:
   for x in [a+k*.20 for k in range(int((c-a)/.20)+1)]:b.box('Grille commerce verticale',(x,front-.10,1.5),(.018,.03,2.65),dark,'Grilles_commerces')
   for zz in (.5,1,1.5,2,2.5):b.box('Grille commerce horizontale',((a+c)/2,front-.10,zz),(c-a,.03,.015),dark,'Grilles_commerces')
 # Side and rear surfaces have genuine, simpler windows at all inhabited floors.
 for fixed,out in [(l,-1),(r,1)]:
  sideholes=[]
  for floor in range(count):
   z=gap+floor*fh
   for yy in (4.2,8.3):
    if z+fh-.65<pz(measure['roof_profiles'][idx][0 if out<0 else -1][2])-.25:sideholes.append((yy,yy+1.5,z+.7,z+fh-.65))
  b.wall('Y',fixed-out*.18,front+.4,back-.4,.15,pz(measure['roof_profiles'][idx][0 if out<0 else -1][2]),sideholes,m,.36)
  for a,c,zz,high in sideholes:window('Fenetre laterale','Y',fixed,a,c,zz,high,1,.35,out)
 rear=[]
 for floor in range(count):
  z=gap+floor*fh
  for xx in (l+1.4,(l+r)/2,r-2.6):
   roof_y=next((yy for a,c,yy in measure['roof_profiles'][idx] if px(a)<=xx<px(c)),measure['roof_profiles'][idx][-1][2])
   if z+fh-.65<pz(roof_y)-.25:rear.append((xx,xx+1.3,z+.7,z+fh-.65))
 for x0,x1,roofy in measure['roof_profiles'][idx]:
  b.wall('X',back-.18,max(l+.4,px(x0)),min(r-.4,px(x1)),.15,pz(roofy),rear,m,.36)
 for a,c,zz,high in rear:window('Fenetre arriere','X',back,a,c,zz,high,1,.45,1)
 # Slabs and parapets follow the traced silhouette; no artificial staircase boxes above it.
 for x0,x1,roofy in measure['roof_profiles'][idx]:
  ll,rr=px(x0),px(x1);h=pz(roofy)
  for floor in range(count+1):
   zz=.15 if floor==0 else gap+(floor-1)*fh
   if zz>h-1:continue
   b.box('Plancher habitation',((ll+rr)/2,(front+back)/2,zz),(rr-ll,back-front-.4,.20),concrete,'Planchers')
  b.box('Toit immeuble',((ll+rr)/2,(front+back)/2,h-.60),(rr-ll,back-front-.25,.22),roof,'Toitures')
  for yy in (front+.09,back-.09):b.box('Acrotere mesure',((ll+rr)/2,yy,h-.26),(rr-ll,.30,.52),m,'Acroteres')
 # Drain pipes, wall air conditioners and balcony brackets.
 for x in (l+.25,r-.22):b.rod('Descente eau',(x,front-.25,.5),(x,front-.25,top+.5),.032,pipe,'Reseaux',7)
 for floor in range(count):
  if (idx==0 and floor not in (0,2,3,4)) or (idx==1 and floor not in (0,)) or (idx==2 and floor not in (1,2)):continue
  z=gap+floor*fh+1.0;x=l+((7.0 if floor%2 else 8.5) if idx==0 else (16 if idx==1 else (3.2 if floor==1 else 6.2)))
  # Place the remaining units on measured solid bands, never across a window.
  if idx==0:
   q={0:(310,908),2:(309,704),3:(312,602),4:(319,501)}[floor];x,z=px(q[0]),pz(q[1])
  elif idx==1:x,z=px(960),pz(855)
  else:
   q=(1225,692) if floor==1 else (1121,574);x,z=px(q[0]),pz(q[1])
  b.box('Climatiseur facade',(x,front-.39,z),(.76,.42,.55),frame,'Climatisations')
  for k in range(5):b.box('Grille climatiseur',(x,front-.61,z-.17+k*.075),(.65,.025,.022),dark,'Climatisations')
  for xx in (x-.25,x+.25):b.rod('Console clim',(xx,front-.05,z-.37),(xx,front-.60,z-.37),.018,rust,'Climatisations',5)
  for k in range(14):
   a=k*math.tau/14;c=(k+1)*math.tau/14;b.rod('Anneau ventilateur clim',(x+.18*math.cos(a),front-.632,z+.18*math.sin(a)),(x+.18*math.cos(c),front-.632,z+.18*math.sin(c)),.012,dark,'Climatisations',5)
# Rounded glazed corner of the white block, with separate frame ribs and bands.
for row in range(1,7):
 z=pz(measure['blocks'][1]['rows'][row][1])-.55;hh=(measure['blocks'][1]['rows'][row][1]-measure['blocks'][1]['rows'][row][0])*S;verts=[];faces=[];uv=[]
 for i in range(13):
  a=math.pi+i*math.pi/12;x=12.35+1.10*math.cos(a);y=.1+.72*math.sin(a)
  verts.extend([(x,y,z+.55),(x,y,z+.55+hh)]);uv.extend([(i/12,0),(i/12,1)])
  if i<12:faces.append((i*2,i*2+2,i*2+3,i*2+1))
 b.mesh('Baie arrondie',verts,faces,tex('Vitre courbe source '+str(row),'b1_r'+str(row)+'_c0.jpg',.65),'Vitrages_courbes',thick=.025,uv=uv)
 for i in (0,3,6,9,12):
  a=math.pi+i*math.pi/12;x=12.35+1.1*math.cos(a);y=.1+.72*math.sin(a);b.rod('Montant baie courbe',(x,y,z+.5),(x,y,z+.60+hh),.025,frame,'Cadres_courbes')
 for zz in (z+.35,z+.70+hh):
  vv=[];ff=[]
  for i in range(13):
   a=math.pi+i*math.pi/12;xx=12.35+1.16*math.cos(a);yy=.1+.8*math.sin(a);vv.extend([(xx,yy,zz-.15),(xx,yy,zz+.15)])
   if i<12:ff.append((2*i,2*i+2,2*i+3,2*i+1))
  b.mesh('Bandeau arrondi',vv,ff,white,'Bandeaux_courbes',thick=.16)
# Continuous narrow white piers belong to the traced facade; the backing remains grey.
for a,c,top,bottom in [(477,498,151,939),(737,758,178,939),(794,808,170,939)]:
 holes=[]
 if a==477:
  for yy in (389,599,810):holes.append((px(482),px(491),pz(yy+12),pz(yy)))
 b.wall('X',-.05,px(a),px(c),pz(bottom),pz(top),holes,white,.26,'Panneaux_gradins')
 for yy in ((389,599,810) if a==477 else []):b.box('Fond bouche aeration',((px(482)+px(491))/2,.095,(pz(yy+12)+pz(yy))/2),(px(491)-px(482),.035,pz(yy)-pz(yy+12)),dark,'Aerations')
# Recessed access door and the solid parapet of the white block's upper terrace.
b.box('Acrotere terrasse blanche',((px(803)+px(960))/2,-.20,(pz(241)+pz(282))/2),(px(960)-px(803),.30,pz(241)-pz(282)),white,'Terrasse_superieure')
b.box('Dalle terrasse blanche',((px(803)+px(960))/2,.60,pz(282)),(px(960)-px(803),1.7,.17),concrete,'Terrasse_superieure')
railing(px(805),px(958),-.23,pz(241),.23)
# Storefront signs and two physical awnings with end flaps and supports.
b.box('Bandeau bleu commerce',(13.05,-.19,2.97),(3.4,.26,.45),blue,'Enseignes')
b.box('Cadre enseigne emoi',(37.2,.03,3.08),(4.8,.25,1.0),frame,'Enseignes');sign=tex('Enseigne emoi source','enseigne_emoi.jpg')
b.mesh('Enseigne emoi',[(34.85,-.11,2.65),(39.55,-.11,2.65),(39.55,-.11,3.5),(34.85,-.11,3.5)],[(0,1,2,3)],sign,'Enseignes',uv=[(0,0),(1,0),(1,1),(0,1)])
for x in (34.6,39.7):b.box('Montant commerce vert',(x,-.06,1.5),(.24,.22,2.9),green,'Devantures')
for l,r in [(20.0,25.0),(25.0,30.4)]:
 b.mesh('Toile store inclinee',[(l,.15,3.50),(r,.15,3.5),(r,-2.5,2.82),(l,-2.5,2.82)],[(0,1,2,3)],awning,'Stores',thick=.035)
 b.box('Lambrequin store',((l+r)/2,-2.50,2.68),(r-l,.06,.30),awning,'Stores')
 for x in (l,r):b.rod('Bras store',(x,.15,2.7),(x,-2.5,2.82),.027,steel,'Stores',6)
 b.rod('Barre avant store',(l,-2.5,2.82),(r,-2.5,2.82),.035,steel,'Stores')
print('HABITATIONS COMPLETE',flush=True)
# Open construction shell: slabs, beams, columns and partial brick infill.
CL,CR,DEP=42.1,57.6,16.2;floors=[pz(y) for y in measure['construction_slabs_pixel_y']]
for floor,z in enumerate(floors):
 b.box('Dalle chantier',((CL+CR)/2,DEP/2,z),(CR-CL,DEP,.30),concrete,'Dalles_chantier')
 for y in (.2,DEP-.2):b.box('Poutre rive chantier',((CL+CR)/2,y,z-.28),(CR-CL,.44,.55),concrete,'Poutres_chantier')
 for x in (CL+.25,CL+5.2,CL+10.3,CR-.25):
  b.box('Poutre transversale',(x,DEP/2,z-.24),(.40,DEP,.50),concrete,'Poutres_chantier')
 if floor==8:continue
 story=floors[floor+1]-z
 for x in (CL+.25,CL+5.2,CL+10.3,CR-.25):
  for y in (.25,6,11,DEP-.25):b.box('Poteau beton',(x,y,z+story/2),(.45,.45,story),concrete,'Poteaux_chantier')
 # An irregular left partition and partial rear wall leave the facade genuinely open.
 b.box('Maconnerie laterale',(CL+.55,8,z+story/2),(.20,13,story-.35),brick,'Briques_chantier')
 b.wall('X',DEP-.6,CL+.6,CR-.6,z+.17,z+story-.15,[(CL+7,CL+8.4,z+story-.9,z+story-.3)],brick,.20,'Briques_chantier')
 if floor>=1:
  for x in (CL+5.2,CL+10.3):b.box('Trumeau brique expose',(x,.53,z+story/2),(.65,.22,story-.35),brick,'Briques_chantier')
 # Shoring props, fork heads and a few diagonal braces.
 for x,y in [(CL+2.2,2.4),(CL+8.0,3),(CR-2,8)]:
  b.rod('Etai telescope',(x,y,z+.2),(x,y,z+story-.17),.032,steel,'Etais',6);b.box('Platine etai',(x,y,z+.20),(.18,.18,.045),steel,'Etais');b.box('Fourche etai',(x,y,z+story-.18),(.20,.14,.045),steel,'Etais')
 if floor%2==0:b.rod('Contreventement chantier',(CL+1,1.3,z+.35),(CL+4.5,1.3,z+story-.35),.023,rust,'Etais',6)
b.box('Bandeau beton superieur',((CL+CR)/2,.22,floors[-1]+.48),(CR-CL,.5,.95),concrete,'Couronnement_chantier')
# Brick pallets and cement bags sit on the actual slabs.
for floor,x,y in [(1,CL+2,2),(2,CL+9,7),(3,CR-2,2),(5,CL+8.7,1.5),(6,CR-2.5,6)]:
 z=floors[floor]+.18
 b.box('Palette bois',(x,y,z+.07),(1.65,1.3,.14),timber,'Materiaux_chantier')
 for layer in range(5):
  for row in range(3):
   for col in range(4):
    b.box('Brique stockee',(x-.61+col*.40,y-.42+row*.40,z+.25+layer*.19),(.37,.37,.17),brickend,'Briques_stockees')
 for layer in range(6):b.box('Sac ciment',(x+1.4,y,z+.1+layer*.15),(.75,.45,.14),pave,'Sacs_ciment',bevel=.045)
# Main working platform, a thin deck with a structural steel truss underneath.
platformZ=pz(490);x0,x1=41.8,59.4;y0,y1=-1.7,.2
b.box('Plancher plateforme',((x0+x1)/2,(y0+y1)/2,platformZ),(x1-x0,y1-y0,.14),steel,'Plateforme_chantier')
for y in (y0,y1):
 b.rod('Membrure haute plateforme',(x0,y,platformZ-.1),(x1,y,platformZ-.1),.05,steel,'Treillis_plateforme',7);b.rod('Membrure basse plateforme',(x0,y,platformZ-.85),(x1,y,platformZ-.85),.05,steel,'Treillis_plateforme',7)
 steps=24
 for j in range(steps):
  a=x0+(x1-x0)*j/steps;c=x0+(x1-x0)*(j+1)/steps;b.rod('Diagonale treillis',(a,y,platformZ-.1 if j%2 else platformZ-.85),(c,y,platformZ-.85 if j%2 else platformZ-.1),.022,steel,'Treillis_plateforme',5)
 b.railing((x0,y),(x1,y),platformZ+.07,steel,'Securite_plateforme',height=1.1,horizontal=2)
for x in (x0,x1):b.railing((x,y0),(x,y1),platformZ+.07,steel,'Securite_plateforme',height=1.1,horizontal=2)
# Twin lattice hoist masts run vertically, with four chords and real diagonals.
def mast(x,y,z0,z1,w=.4):
 for dx,dy in [(-w/2,-w/2),(-w/2,w/2),(w/2,-w/2),(w/2,w/2)]:b.rod('Montant mat levage',(x+dx,y+dy,z0),(x+dx,y+dy,z1),.026,steel,'Mats_levage',6)
 count=math.ceil((z1-z0)/.62)
 for j in range(count):
  a=z0+j*(z1-z0)/count;c=z0+(j+1)*(z1-z0)/count
  for side in (-1,1):
   b.rod('Croisillon mat',(x-w/2,y+side*w/2,a),(x+w/2,y+side*w/2,c),.014,steel,'Mats_levage',5);b.rod('Traverse mat',(x-w/2,y+side*w/2,a),(x+w/2,y+side*w/2,a),.017,steel,'Mats_levage',5)
   b.rod('Croisillon retour mat',(x+side*w/2,y-w/2,a),(x+side*w/2,y+w/2,c),.014,steel,'Mats_levage',5)
mast(44.1,-1.0,.2,31.2,.43);mast(56.9,-.55,.2,26.5,.40)
for z in (8,platformZ):b.box('Mecanisme ascenseur',(44.1,-1.1,z),(.9,.85,1.3),rust,'Mecanismes')
b.box('Cabine monte charge',(44.1,-1.18,platformZ-.3),(1.5,1.1,1.8),steel,'Mecanismes');b.box('Panneau cabine',(44.1,-1.78,platformZ-.3),(1.3,.05,.75),white,'Mecanismes')
# Right scaffold tower has vertical tubes, platforms, ladders and diagonal stays.
for x in (56.6,58.2):
 for y in (.55,3.1):b.rod('Tube echafaudage',(x,y,.3),(x,y,28.7),.027,rust,'Echafaudage',6)
for level in range(9):
 z=.4+level*3.2
 b.box('Platelage echafaudage',(57.4,1.83,z),(1.8,2.65,.07),timber,'Echafaudage')
 for x in (56.6,58.2):
  b.rod('Lisse echafaudage',(x,.55,z+1),(x,3.1,z+1),.022,rust,'Echafaudage',5)
  if level<8:b.rod('Croix echafaudage',(x,.55,z+.1),(x,3.1,z+3.2),.019,rust,'Echafaudage',5)
 if level<8:
  for x in (57.15,57.65):b.rod('Montant echelle',(x,1.2,z),(x,2.4,z+3.2),.020,steel,'Echelles',5)
  for j in range(10):t=j/10;b.rod('Barreau echelle',(57.15,1.2+1.2*t,z+3.2*t),(57.65,1.2+1.2*t,z+3.2*t),.016,steel,'Echelles',5)
# Safety hoarding and separate project information panels, directly from the photograph.
palis=tex('Palissade graffiti source','palissade.jpg');board=tex('Panneau projet source','panneau_chantier.jpg');small=tex('Panneau chantier source','petit_panneau.jpg')
for j in range(5):
 x=44.9+j*2.8;b.box('Panneau palissade',(x,-2.15,1.7),(2.75,.16,3.2),concrete,'Palissade')
 b.mesh('Graffiti palissade',[(x-1.37,-2.245,.12),(x+1.37,-2.245,.12),(x+1.37,-2.245,3.28),(x-1.37,-2.245,3.28)],[(0,1,2,3)],palis,'Graffitis',uv=[(j/5,0),((j+1)/5,0),((j+1)/5,1),(j/5,1)])
 for xx in (x-1.4,x+1.4):b.box('Potelet palissade',(xx,-2.12,1.8),(.07,.25,3.6),rust,'Palissade')
b.box('Volume panneau projet',(42.5,-2.14,3.16),(3.1,.18,6.1),frame,'Panneaux')
b.mesh('Affiche projet',[(40.98,-2.24,.15),(44.02,-2.24,.15),(44.02,-2.24,6.17),(40.98,-2.24,6.17)],[(0,1,2,3)],board,'Panneaux',uv=[(0,0),(1,0),(1,1),(0,1)])
b.mesh('Affiche plateforme',[(47,-1.79,platformZ),(49.4,-1.79,platformZ),(49.4,-1.79,platformZ+1.1),(47,-1.79,platformZ+1.1)],[(0,1,2,3)],small,'Panneaux',thick=.02,uv=[(0,0),(1,0),(1,1),(0,1)])
# Concrete rubble and offcuts remain behind the site barrier.
for j in range(60):
 x=rng.uniform(43,57);y=rng.uniform(.6,3.8);z=.55+rng.uniform(0,.3);ob=b.box('Gravats',(x,y,z),(rng.uniform(.15,.45),rng.uniform(.15,.4),rng.uniform(.12,.3)),concrete,'Gravats');ob.rotation_euler=(rng.random()*.5,rng.random()*.5,rng.random()*6.28)
# Raised chips and irregular cracks on worn plaster, carefully limited to solid bands.
for x,z,l in [(29.0,5.8,1.3),(40.8,13.6,1.1),(28.55,22.0,1.5),(33.8,9.65,.9),(8.5,3.25,1.2),(11.6,19.1,1.2)]:
 vv=[(x,-.025,z),(x+.12,-.03,z+.23),(x+.04,-.03,z+.62*l),(x+.16,-.025,z+l),(x+.21,-.03,z+.65*l),(x+.14,-.03,z+.26)];b.mesh('Fissure enduit',vv,[tuple(range(6))],chip,'Fissures')
# Source-positioned washing, including two larger pieces across the lower loggia.
for x,y,w,h,k in [(px(841),930,.55,1.25,4),(px(878),930,.70,1.40,1),(px(620),783,.80,.85,2),(px(228),594,.65,.85,3),(px(250),699,.55,.8,0)]:
 linen_piece(x,-.53,pz(y),w,h,k)
# Local damp/rust drips under appuis, kept separate from glass and openings.
weather=tex('Coulures discretes','coulures.png',.95);weather.node_tree.links.new(weather.node_tree.nodes.get('Image Texture').outputs['Alpha'],weather.node_tree.nodes['Principled BSDF'].inputs['Alpha']);weather.surface_render_method='DITHERED'
for w in measure['openings']:
 if w['block']==1 and w['col'] in (1,2,3):continue
 if (w['row']+w['col'])%3:continue
 a,y,c,bottom=w['rect'];aa=px(a);cc=px(c);zz=pz(bottom)-.10;yy=[-.012,.088,.188][w['block']]
 b.mesh('Coulure sous appui',[(aa,yy,zz-.42),(cc,yy,zz-.42),(cc,yy,zz),(aa,yy,zz)],[(0,1,2,3)],weather,'Patine_locale',uv=[(0,0),(1,0),(1,1),(0,1)])
# Concrete formwork seams and projecting beam/column joints, with restrained contrast.
seam=mat('Joint coffrage beton',(132,131,121))
for floor,zz in enumerate(floors[1:]):
 for xx in (43.4,46.0,49.5,53.1,56):b.box('Trace coffrage poutre',(xx,-.032,zz-.22),(.012,.012,.31),seam,'Joints_coffrage')
for xx in (CL+.25,CL+5.2,CL+10.3,CR-.25):
 for zz in floors[1:-1]:b.box('Reprise poteau',(xx,.012,zz+.3),(.44,.018,.018),seam,'Joints_coffrage')
# Pallet wrapping and irregular stacks make the construction materials less uniform.
for floor,xx,yy in [(2,CL+9,7),(5,CL+8.7,1.5)]:
 for zz in (.45,.85):b.box('Sangle palette',(xx,yy-.63,floors[floor]+zz),(1.62,.02,.035),frame,'Sangles_palettes')

# Thin pavement base; no broad foreground plane or photo background.
b.box('Socle ensemble',(29,7.15,-.10),(60.8,20.5,.20),pave,'Socle')
for x in range(0,60,2):b.box('Joint trottoir',(x,-2.9,.006),(.012,.8,.008),chip,'Joints_sol')
# Source high-frequency weathering after windows and accessories were inpainted away.
skin=tex('Grain maconnerie propre','patine_maconnerie.jpg',.91);panel_skin=tex('Grain panneaux propre','patine_panneaux.jpg',.91)
bpy.context.view_layer.update()
for group in ('Murs','Panneaux_gradins','Balcons','Retours_balcons','Acroteres','Terrasse_superieure'):
 for ob in b.groups.get(group,[]):
  if ob.type!='MESH':continue
  ob.data.materials.append(skin if group=='Murs' else panel_skin);slot=len(ob.data.materials)-1
  uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name='UVMap')
  for face in ob.data.polygons:
   normal=ob.matrix_world.to_3x3()@face.normal
   if normal.y>-.9:continue
   coords=[ob.matrix_world@ob.data.vertices[ob.data.loops[li].vertex_index].co for li in face.loop_indices]
   if any(v.x<0 or v.x>px(1450) or v.y>1.8 for v in coords):continue
   face.material_index=slot
   for li,v in zip(face.loop_indices,coords):uv.data[li].uv=((v.x/S+50)/2048,1-(1100-v.z/S)/1143)

b.checks=[dict(name='fenetre_blanche_percee',origin=[px(535),-2,pz(866)],direction=[0,1,0],length=3,hit=False),dict(name='mur_blanc_solide',origin=[px(580),-2,pz(866)],direction=[0,1,0],length=3,hit=True)]
b.export([60.8,20.5,31.4],dict(direction=(.5,-1.8,.30),detail=(49,-1,18),detail_width=22),'Urban apartment frontage and open construction site, V2. Three individually articulated weathered residential blocks with actual window cavities, shutters, projecting balconies, rounded glazed corner, laundry, AC units and shops/awnings. Adjacent construction has complete concrete slabs/columns/beams, partial brick infill, props, brick pallets, cement sacks, lattice hoists, trussed working platform, scaffold/ladder, rubble and source-textured hoarding/project panels. Hidden elevations and dimensions estimated from one frontal reference; glazing opaque with local photo textures, no complete apartment interiors.')
