"""KoSakura: V3 massing first, then measured V2.3 apertures and real lettering."""
from pathlib import Path
import sys,os,math,json
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3];KEY='kosakura';OUT=ROOT/'assets/models_touche_claude'/KEY
os.environ['BUILDING_V2_OUTPUT_ROOT']=str(OUT.parent);sys.path.insert(0,str(ROOT/'tools'))
from building_3d_common import Building
import silhouette_kit as sk
stage='volumes' if '--volumes' in sys.argv else 'final';full=stage=='final'
S=json.loads((OUT/'silhouette.json').read_text());D=S['dimensions'];F=json.loads((OUT/'facade_annotations.json').read_text())['openings']
# (2026-11-08, affinage Claude, l'utilisateur : « fait un refinement de kosakura ») : profils de la vue de face de la
# planche (parapet y 46, sol y 246 = 8,50 m) : les fenêtres hautes vont jusque sous la casquette (y 86..124 -> 5,19..6,80 m,
# le relevé les coupait à 6,36), les vitrines du rez de 1,36 à 3,32 m (y 168..214), la casquette dessous à 6,89 m
for v in F:
 if v['kind']=='upper':v['z0'],v['z1']=5.19,6.80
 if v['kind']=='display':v['z0'],v['z1']=1.36,3.32
CASQ=6.95
b=Building(KEY);b.key=KEY+('_volumes' if not full else '');b.out=OUT;T=OUT/'textures'
X0,X1,L,H=D['main_x0'],D['main_x1'],D['depth'],D['main_height'];ROOF=D['roof_level']
def lin(c):return tuple(v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4 for v in c)
def mat(name,c,rough=.8,metal=0,image=None):return b.mat(name,(1,1,1) if image and full else lin(c),rough,metal,image=T/image if image and full else None)
plaster=mat('Enduit ivoire propre',(229,224,213),.87,image='enduit.jpg');left=mat('Enduit gauche patine',(225,218,203),.92,image='enduit_gauche_patine.jpg')
gray=mat('Peinture grise laterale',(184,191,192),.9,image='peinture_grise.jpg');base=mat('Soubassement anthracite',(83,83,78),.88,image='soubassement.jpg')
roof=mat('Etancheite toiture',(185,181,168),.94,image='toiture.jpg');pave=mat('Pavage trottoir',(160,156,144),.88,image='pavage.jpg')
black=mat('Aluminium noir enseignes',(24,33,36),.52,.2);steel=mat('Acier gris',(117,125,122),.43,.6)
silver=mat('Lettres aluminium ivoire',(235,235,226),.4,.45);window_frame=mat('Huisseries noir vert',(28,42,40),.44,.3)
glass=mat('Verre sombre arriere',(44,64,64),.32,.06);dark=mat('Fond grilles sombre',(23,28,27),.95)
chip=mat('Sous couche ocre visible',(186,154,105),.95)
wood=[mat('Lames bois '+str(i),c,.8) for i,c in enumerate([(111,66,31),(128,80,39),(145,93,46),(105,61,29)])]
warm=mat('Lentilles spots',(245,216,158),.36)
if full:
 node=warm.node_tree.nodes['Principled BSDF'];node.inputs['Emission Color'].default_value=(*lin((255,219,164)),1);node.inputs['Emission Strength'].default_value=.35
def register(o,group):b.groups[group].append(o);return o
def window_uv(ob,axis,a,c,z0,z1):b.painted_uv(ob,axis,a,c,z0,z1)
def beam(name,a,c,r,material,group):return b.rod(name,a,c,r,material,group,8)

# Main walls stop at adjoining edges; no coplanar overlapping corner caps.
front=[v for v in F if v['fixed']==0];back=[v for v in F if v['fixed']==L]
for fixed,items in [(.15,front),(L-.15,back)]:
 b.wall('X',fixed,X0,X1,0,H,[(v['a'],v['b'],v['z0'],v['z1']) for v in items],plaster,.3)
b.wall('Y',X0+.15,.3,L-.3,0,.55,[],base,.3)
b.wall('Y',X0+.15,.3,L-.3,.55,3.15,[],gray,.3)
before=len(b.groups['Murs']);b.wall('Y',X0+.15,.3,L-.3,3.15,H,[],left,.3)
if full:
 for ob in b.groups['Murs'][before:]:
  uv=ob.data.uv_layers.active.data
  for loop in ob.data.loops:
   co=ob.data.vertices[loop.vertex_index].co+ob.location
   uv[loop.index].uv=(1-co.y/L,(co.z-3.15)/(H-3.15))
b.wall('Y',X1-.15,.3,D['wood_y0'],0,H,[],plaster,.3)
for fixed,items,sign in [(-.018,front,-1),(L+.018,back,1)]:
 b.wall('X',fixed,X0,X1,0,.55,[(v['a'],v['b'],v['z0'],v['z1']) for v in items],base,.035,group='Soubassements')

b.box('Plancher RDC',((X0+X1)/2,L/2,.58),(X1-X0-.6,L-.6,.12),roof,'Planchers')
b.box('Dalle etage',((X0+X1)/2,L/2,4.48),(X1-X0-.6,L-.6,.18),roof,'Planchers')
b.box('Toiture terrasse',((X0+X1)/2,L/2,ROOF-.1),(X1-X0-.5,L-.5,.2),roof,'Toitures')
loop=[(X0,0),(X1,0),(X1,L),(X0,L)]
register(sk.cornice('Couvertine parapet',loop,H-.025,plaster,overhang=.035,height=.055,nose=.01),'Couvertines')
register(sk.canopy('Casquette filante haute',X0-.18,X1+.18,0,CASQ+.26,depth=.8,thick=.26,mat=plaster),'Casquette')   # (affinage : dalle épaisse, comme la planche)
b.box('Appui filant fenetres',((X0+X1)/2,-.065,5.02),(X1-X0,.18,.095),plaster,'Appuis')

# Right wing: tall rectangular service mass, set back from the white frontage.
register(sk.prism('Noyau volume bois',[(X1,1.2),(12,1.2),(12,L),(X1,L)],.55,9.3,black),'Noyau_bois')
register(sk.prism('Socle volume bois',[(X1,1.2),(12,1.2),(12,L),(X1,L)],0,.68,plaster),'Noyau_bois')
if full:
 for axis,fixed,a,c in [('X',1.08,X1,12),('X',L+.12,X1,12),('Y',12.12,1.2,L)]:
  count=int((c-a)/.065)+1
  for i in range(count):
   u=a+(c-a)*i/max(1,count-1);m=wood[i%4]
   b.box('Lame verticale bois',(u,fixed,4.95) if axis=='X' else (fixed,u,4.95),(.045,.12,8.55) if axis=='X' else (.12,.045,8.55),m,'Bardage_lames')
 for i in range(int((L-1.2)/.065)+1):
  y=1.2+(L-1.2)*i/int((L-1.2)/.065)
  b.box('Lame retour haut visible',(X1-.12,y,8.9),(.12,.045,.8),wood[i%4],'Bardage_lames')
 for i in range(43):
  x=X1+(12-X1)*(i+.5)/43
  b.box('Lame retour toiture bois',(x,(1.2+L)/2,9.35),(.055,L-1.2,.08),wood[i%4],'Retour_bois')
else:
 b.box('Enveloppe bois droite',(12.06,(1.2+L)/2,4.95),(.12,L-1.2,8.55),wood[1],'Bardage_lames')

# (affinage) the wood mass also stands over the white roof, set back, from x 5.1 (front view: wood above the parapet)
WX0,WY0=5.1,3.0
register(sk.prism('Volume bois sur toit',[(WX0,WY0),(X1,WY0),(X1,L),(WX0,L)],ROOF,9.3,black),'Noyau_bois')
if full:
 n=int((X1-WX0)/.065)
 for i in range(n+1):
  u=WX0+(X1-WX0)*i/n;b.box('Lame bois sur toit',(u,WY0-.06,(ROOF+9.3)/2),(.045,.12,9.3-ROOF),wood[i%4],'Bardage_lames')
 for i in range(int((L-WY0)/.065)+1):
  y=WY0+.03+(L-WY0-.06)*i/int((L-WY0)/.065);b.box('Lame bois sur toit cote',(WX0-.06,y,(ROOF+9.3)/2),(.12,.045,9.3-ROOF),wood[i%4],'Bardage_lames')
 for i in range(int((X1-WX0)/.13)+1):
  x=WX0+(X1-WX0)*(i+.5)/(int((X1-WX0)/.13)+1);b.box('Lame bois sur toit dessus',(x,(WY0+L)/2,9.33),(.055,L-WY0,.06),wood[i%4],'Retour_bois')
# The major signage boxes are part of the gray silhouette, before typography.
SIGN_X=-.83;SIGN_W=12.42;SIGN_Z=3.94
b.box('Caisson enseigne principal',(SIGN_X,-.18,SIGN_Z),(SIGN_W,.24,1.38),black,'Caissons_enseignes')
b.box('Caisson enseigne verticale',(7.55,-.20,3.8),(2.55,.28,2.5),black,'Caissons_enseignes')

# Flat service roof and fans. Equipment sits towards the back so the street
# silhouette remains dominated by the front parapet and the wood screen.
for i,(x,y,w,d,h) in enumerate([(-6.8,8.6,1.7,1.4,1.10),(-3.7,9.8,1.0,1.,.85),(2.8,9.9,2.2,1.35,1.15)]):
 b.box('Support clim',(x,y,ROOF+.08),(w+.15,d+.15,.16),steel,'Supports_techniques')
 b.box('Unite climatisation',(x,y,ROOF+.16+h/2),(w,d,h),gray,'Climatisations')
 if full:
  for j in range(9):b.box('Persienne clim',(x-w*.43+j*w*.86/8,y-d/2-.026,ROOF+.2+h/2),(.025,.04,h*.82),steel,'Grilles_clim')
  z=ROOF+.18+h
  for cx in [x-w*.23,x+w*.23] if w>1.8 else [x]:
   # Concentric fan cage, with four geometric blades inside.
   for radius in (.19,.28):
    points=[(cx+radius*math.cos(k*math.tau/28),y+radius*math.sin(k*math.tau/28),z+.025) for k in range(29)]
    for a,c in zip(points,points[1:]):beam('Cage ventilateur',a,c,.01,steel,'Ventilateurs')
   for j in range(4):
    a=j*math.pi/2;b.box('Pale ventilateur',(cx+.10*math.cos(a),y+.10*math.sin(a),z),(.28,.07,.02),black,'Ventilateurs',angle=a+.4)
for x,y in [(-4.5,8.8),(3.9,8.9)]:
 beam('Event toiture',(x,y,ROOF),(x,y,ROOF+.46),.08,steel,'Events');b.box('Chapeau event',(x,y,ROOF+.49),(.3,.3,.07),steel,'Events')

# Unequal front openings are reconstructed individually, not as a uniform grid.
if full:
 for v in F:
  a,c,z0,z1=v['a'],v['b'],v['z0'],v['z1'];out=-1 if v['fixed']==0 else 1;fixed=v['fixed'];center=(a+c)/2;kind=v['kind']
  if kind=='vent':
   b.box('Fond bouche '+v['id'],(center,fixed-out*.20,(z0+z1)/2),(c-a,.025,z1-z0),dark,'Fonds_vents')
   for x in [a+.04+j*(c-a-.08)/max(1,round((c-a)/.08)) for j in range(round((c-a)/.08)+1)]:
    b.box('Barreau vent',(x,fixed+out*.01,(z0+z1)/2),(.018,.045,z1-z0),steel,'Grilles_basses')
   for z in (z0+.035,z1-.035):b.box('Cadre grille',(center,fixed,z),(c-a,.06,.04),steel,'Grilles_basses')
   continue
  m=mat('Verre photo '+v['id'],(255,255,255),.34,.035,image=v['texture']) if 'texture'in v else glass
  if kind=='service_door':m=black
  inset=.32 if 'door'in kind else .28
  ob=b.box('Vitrage en retrait '+v['id'],(center,fixed-out*inset,(z0+z1)/2),(c-a-.03,.025,z1-z0-.03),m,'Vitrages')
  window_uv(ob,'X',a,c,z0,z1)
  for x in (a+.03,c-.03):b.box('Dormant '+v['id'],(x,fixed-out*(inset-.05),(z0+z1)/2),(.06,.10,z1-z0),window_frame,'Huisseries')
  for z in (z0+.03,z1-.03):b.box('Traverse '+v['id'],(center,fixed-out*(inset-.05),z),(c-a,.10,.06),window_frame,'Huisseries')
  if kind in ['upper','main_door','display']:
   b.box('Meneau '+v['id'],(center,fixed-out*(inset-.07),(z0+z1)/2),(.045,.08,z1-z0-.06),window_frame,'Meneaux')
  if kind=='display':
   for x in [a+(c-a)*.25,a+(c-a)*.75]:b.box('Petit bois imposte',(x,fixed-out*(inset-.07),z1-.23),(.035,.08,.45),window_frame,'Impostes')
   b.box('Traverse imposte',(center,fixed-out*(inset-.07),z1-.46),(c-a,.08,.035),window_frame,'Impostes')
  if 'door'in kind:
   for x in [center-.13,center+.13] if kind=='main_door' else [c-.18]:beam('Poignee entree',(x,fixed+out*.04,z0+.75),(x,fixed+out*.04,z0+1.45),.022,steel,'Poignees')
  if kind=='barred':
   count=max(2,int((c-a)/.095))
   for j in range(count+1):
    x=a+.035+(c-a-.07)*j/count
    b.box('Barreau fenetre arriere',(x,fixed+out*.08,(z0+z1)/2),(.022,.065,z1-z0),steel,'Grilles_arriere')
   for z in (z0+.03,z1-.03):b.box('Cadre barreaux arriere',(center,fixed+out*.08,z),(c-a,.07,.055),steel,'Grilles_arriere')
  b.checks.append(dict(name=v['id']+'_percee',origin=[center,fixed+out*1.2,(z0+z1)/2],direction=[0,-out,0],length=1.8,hit=False))

# Sidewalk slab: a genuinely rounded front edge, with steps and metal bollards.
register(sk.prism('Trottoir angle arrondi',sk.rr_loop(-12.65,-2.05,12.75,L+.5,{'sw':.7,'se':.7},seg=10),-.14,0,pave),'Trottoir')
for v in [o for o in F if o['kind'] in ['main_door','side_door']]:
 rise=v['z0'];n=3
 for i in range(n):
  depth=.29;height=rise*(i+1)/n;yc=-.02-(n-i-.5)*depth
  b.box('Marche entree '+v['id'],((v['a']+v['b'])/2,yc,height/2),(v['b']-v['a']+.36,depth,height),base,'Escaliers')

if full:
 # Logo petals are separate curved metal outlines, never a flat logo decal.
 def flower(cx,y,cz,radius,name):
  for k in range(8):
   angle=k*math.tau/8;d=Vector((math.cos(angle),math.sin(angle)))
   perp=Vector((-d.y,d.x));pts=[]
   for j in range(33):
    t=j*math.tau/32
    v=d*(radius*(1-math.cos(t))/2)+perp*(radius*.23*math.sin(t)*math.sin(t/2))
    pts.append((cx+v.x,y,cz+v.y))
   cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=1;cu.bevel_depth=radius*.045;cu.bevel_resolution=2
   sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
   for p,co in zip(sp.points,pts):p.co=(*co,1)
   ob=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(ob);cu.materials.append(silver)
   me=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()));ob2=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob2);bpy.data.objects.remove(ob,do_unlink=True);b.groups['Logos_relief'].append(ob2)
 def lettering(name,text,x,y,z,size,width,font='/usr/share/fonts/truetype/lato/Lato-Bold.ttf',depth=.16):
  cu=bpy.data.curves.new(name,'FONT');cu.body=text;cu.size=size;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=depth/2;cu.resolution_u=8
  cu.font=bpy.data.fonts.load(font);cu.materials.append(silver)
  ob=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(ob);ob.location=(x,y,z);ob.rotation_euler=(math.pi/2,0,0)
  me=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()));ob2=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob2);ob2.matrix_world=ob.matrix_world;bpy.data.objects.remove(ob,do_unlink=True)
  span=max(v.co.x for v in me.vertices)-min(v.co.x for v in me.vertices)
  if width:
   for v in me.vertices:v.co.x*=width/span
  b.groups['Lettres_relief'].append(ob2)
 flower(SIGN_X-1.65,-.35,4.04,.51,'Fleur enseigne principale')
 lettering('Nom KōSakura','KōSakura',SIGN_X+1.25,-.38,4.08,.95,4.6)
 lettering('Restaurant japonais','R E S T A U R A N T  J A P O N A I S',SIGN_X+1.25,-.38,3.58,.15,4.45,'/usr/share/fonts/truetype/lato/Lato-Medium.ttf')
 flower(7.55,-.37,4.52,.34,'Fleur enseigne verticale')
 lettering('Nom vertical','KōSakura',7.55,-.42,3.78,.36,1.9)
 lettering('Japonais vertical','こさくら',7.55,-.42,3.14,.29,1.6,'/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf')
 # Front lighting and small facade fixtures.
 for v in [a for a in F if a['kind']=='upper']:
  cx=(v['a']+v['b'])/2
  beam('Spot sous casquette',(cx,-.40,CASQ-.03),(cx,-.40,CASQ),.055,warm,'Spots')
 for x in [-7.1,4.0]:
  b.box('Fixation projecteur',(x,-.035,8.04),(.15,.10,.10),steel,'Projecteurs')
  ob=b.box('Projecteur haut',(x,-.16,8.04),(.43,.26,.18),black,'Projecteurs');ob.rotation_euler.x=.35
  b.box('Vitre projecteur',(x,-.295,8.04),(.34,.015,.11),warm,'Projecteurs')
 for x in [-6.9,6.0]:
  b.box('Fixation applique',(x,-.02,7.29),(.12,.08,.1),steel,'Appliques')
  b.box('Applique facade',(x,-.16,7.29),(.33,.20,.18),steel,'Appliques')
 b.box('Camera murale',(-11.1,-.18,6.85),(.34,.36,.14),plaster,'Camera')
 beam('Objectif camera',(-11.1,-.36,6.85),(-11.1,-.43,6.85),.055,black,'Camera')
 b.box('Interphone entree',(-7.3,-.05,2.12),(.32,.10,.16),black,'Interphone')
 # Localized chips on the front left corner only; no random facade-wide grime.
 for cx,cz,r in [(-11.76,3.2,.18),(-11.86,6.7,.13),(-11.9,1.1,.08)]:
  verts=[(cx,-.012,cz)]
  for k in range(10):
   a=k*math.tau/9;rr=r*(1+.20*math.sin(k*5));verts.append((cx+rr*math.cos(a),-.012,cz+rr*math.sin(a)))
  b.mesh('Eclat enduit localise',verts,[(0,k+1,k+2) for k in range(9)],chip,'Patine_localisee')
 for i,x in enumerate([-11.9,-9,-6.1,-3.2,-.3,2.6,5.5,8.4,11.3]):
  beam('Borne trottoir',(x,-1.62,0),(x,-1.62,.84),.065,steel,'Bornes')
  for z in (.60,.73):beam('Bague borne',(x,-1.62,z),(x,-1.62,z+.035),.068,silver,'Bagues_bornes')
 # Rear downpipe and left wall cable: thin geometric accessories.
 beam('Descente arriere',(X0+.28,L+.07,.6),(X0+.28,L+.07,8.45),.035,steel,'Descente_eau')
 for y in [2.6,7.5]:beam('Cable et fixation mur gauche',(X0-.025,y,7.6),(X0-.025,y,8.15),.009,steel,'Cable_mural')

b.checks.extend([dict(name='mur_front_plein',origin=[-11,-1.2,4.0],direction=[0,1,0],length=1.8,hit=True),dict(name='mur_gauche_plein',origin=[-13.2,5,4],direction=[1,0,0],length=1.8,hit=True)])
lo,hi=sk.bounds()
b.export({'width':float(hi.x-lo.x),'depth':float(hi.y-lo.y),'height':float(hi.z-lo.z)},
 {'direction':(-1,-1.8,.7),'detail':(-1,0,3.9),'detail_width':16},
 'KoSakura V3 silhouette + facade V2.3 : double niveau de baies relevees, enseignes et logos en relief, bardage bois ajoure, mur gauche patine, toiture technique et acces.')
lo,hi=sk.bounds();old=OUT/(b.key+'_3d_v2.glb');file=KEY+('_volumes.glb' if not full else '_v3.glb');old.replace(OUT/file)
(OUT/(b.key+'_3d_v2.blend')).replace(OUT/(KEY+('_volumes.blend' if not full else '_v3.blend')))
info=json.loads((OUT/'model_info.json').read_text());info.update({'glb':file,'stage':stage,'pipeline':'V3 silhouette + V2.3 facade (Claude-derived method)','bounds_blender':{'min':list(lo),'max':list(hi)},'main_frontage':20.8,'complete_frontage_approx':24,'letter_depth':.16})
(OUT/('volumes_info.json' if not full else 'model_info.json')).write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
print('BUILT',stage,file,flush=True)
