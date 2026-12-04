"""New building using the Claude-derived V3 silhouette / V2.3 facade pipeline."""
from pathlib import Path
import os,sys,math,json,shutil
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
KEY='halle_dents_de_scie'
OUT=ROOT/'assets/models_touche_claude'/KEY
os.environ['BUILDING_V2_OUTPUT_ROOT']=str(OUT.parent)
sys.path.insert(0,str(ROOT/'tools'))
from building_3d_common import Building
import silhouette_kit as sk

stage='volumes' if '--volumes' in sys.argv else 'final'
S=json.loads((OUT/'silhouette.json').read_text());D=S['dimensions_estimated_metres'];F=json.loads((OUT/'facade_annotations.json').read_text())
b=Building(KEY);b.key=KEY+('_volumes' if stage=='volumes' else '');b.out=OUT
T=OUT/'textures'
W=D['width'];X=W/2;FRONT=D['front_depth'];PITCH=D['bay_pitch'];N=D['bay_count'];L=D['length'];E=D['roof_valley'];PEAK=D['roof_peak'];H=D['wall_height']
def lin(c):return tuple(v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4 for v in c)
def material(name,rgb,rough=.8,metal=0,image=None):
 return b.mat(name,lin(rgb) if not image or stage=='volumes' else (1,1,1),rough,metal,image=(T/image) if image and stage=='final' else None)
white=material('Enduit blanc casse',(216,215,210),.87,image='enduit.jpg')
base=material('Soubassement gris',(117,116,112),.92,image='soubassement.jpg')
roof=material('Couverture metallique claire',(198,199,195),.61,.32,image='tole.jpg')
band=material('Bandeau et tympans gris',(107,111,109),.77,.15,image='bandeau.jpg')
trim=material('Rives couvertines claires',(224,224,217),.67,.12)
frame=material('Cadres aluminium',(153,155,148),.43,.6)
door=material('Porte metal gris clair',(174,175,168),.59,.3)
slit=material('Verre sombre fentes',(38,44,44),.3,.05)
cap=material('Petits capots gris',(97,106,108),.57,.45)

def register(ob,group):b.groups[group].append(ob);return ob
def block(name,x0,x1,y0,y1,z0,z1,mat,group):
 return register(sk.prism(name,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1,mat),group)
def beam3(name,a,c,width,thick,mat,group):
 a,c=Vector(a),Vector(c);d=c-a
 ob=b.box(name,(a+c)/2,(width,thick,d.length),mat,group)
 ob.rotation_euler=d.to_track_quat('Z','Y').to_euler();return ob
def extruded_yz(name,x0,x1,poly,mat,group):
 n=len(poly);verts=[(x,y,z) for x in (x0,x1) for y,z in poly]
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return b.mesh(name,verts,faces,mat,group)

# SILHOUETTE: the front block is a taper, not a second rectangular box of
# constant height. The roof's nine actual folds remain visible without texture.
b.box('Plancher',(0,L/2,.06),(W,L,.12),base,'Planchers')
b.wall('X',.15,-X,X,.12,5.0,[],white,.3)
for side in (-1,1):
 x=side*(X-.15)
 hf=D['front_roof_height']+(E-D['front_roof_height'])*.3/FRONT
 extruded_yz('Flanc avant corps',x-.15,x+.15,[(.3,.12),(FRONT,.12),(FRONT,E),(.3,hf)],white,'Murs')
 extruded_yz('Retour haut avant corps',x-.15,x+.15,[(0,5.0),(.3,5.0),(.3,hf),(0,D['front_roof_height'])],white,'Murs')
 holes=[]
 if side==1 and stage=='final':
  q=F['door'];holes=[(q['y0'],q['y1'],q['z0'],q['z1'])]
 b.wall('Y',side*(X-.15),FRONT,L-.3,.12,H,holes,white,.3)
 b.box('Bandeau gris filant',(side*X,(FRONT+L-.3)/2,(H+E)/2),(.16,L-FRONT-.3,E-H),band,'Bandeaux')
b.wall('X',L-.15,-X,X,.12,E,[],white,.3)
# A deep, connected four-sided front reveal around the measured window band.
outer=[(-X-.25,-.45,5.0),(X+.25,-.45,5.0),(X+.25,-.45,9.5),(-X-.25,-.45,9.5)]
inner=[(-6.9,.32,6.85),(6.9,.32,6.85),(6.9,.32,8.35),(-6.9,.32,8.35)]
for i in range(4):
 a=(i+1)%4
 ob=b.mesh('Encadrement continu avec retour',[outer[i],outer[a],inner[a],inner[i]],[(0,1,2,3)],white,'Encadrement_avant',thick=.10,uv=[(0,0),(4,0),(4,1),(0,1)])
b.box('Sous face encadrement',(0,-.13,4.945),(W+.5,.77,.11),white,'Encadrement_avant')
for side in (-1,1):b.box('Fermeture angle avant',(side*(X-.13),.15,2.55),(.30,.33,4.9),white,'Angles_avant')
# Front wall behind the reveal: individual measured panes and unequal piers.
holes=[(v['x0'],v['x1'],v['z0'],v['z1']) for v in F['windows']]
b.wall('X',.45,-6.95,6.95,6.8,8.4,holes,white,.18)

# Front roof tapers into the valley of the first repeated bay.
b.mesh('Toit avant corps',[(-X-.2,-.25,9.5),(X+.2,-.25,9.5),(X+.2,FRONT,E),(-X-.2,FRONT,E)],[(0,1,2,3)],roof,'Toiture_avant',thick=.12,uv=[(0,0),(W/2,0),(W/2,FRONT/2),(0,FRONT/2)])
block('Cheminee verticale',X-.12,X+.53,.75,1.5,0,D['chimney_height'],white,'Cheminee')
b.box('Chapeau cheminee',(X+.205,1.125,D['chimney_height']+.04),(.73,.83,.08),trim,'Cheminee')
for side in (-1,1):
 b.box('Socle longitudinal',(side*(X+.015),L/2,.32),(.08,L,.64),base,'Soubassements')
b.box('Socle avant',(0,-.04,.32),(W+.08,.08,.64),base,'Soubassements')
b.box('Socle arriere',(0,L+.025,.32),(W+.08,.08,.64),base,'Soubassements')

for i in range(N):
 y0=FRONT+i*PITCH;ym=y0+PITCH/2;y1=y0+PITCH
 for a,c,za,zc in [(y0,ym,E,PEAK),(ym,y1,PEAK,E)]:
  strips=1 if stage=='volumes' else 144
  vs=[];uv=[]
  for k in range(strips+1):
   x=-X-.3+(W+.6)*k/strips
   bump=0 if stage=='volumes' else .009*math.sin(x*math.tau/.24)
   vs.extend([(x,a,za+bump),(x,c,zc+bump)])
   uv.extend([(x/2,a/2),(x/2,c/2)])
  faces=[(k*2,k*2+2,k*2+3,k*2+1) for k in range(strips)]
  ob=b.mesh('Versant toiture pliee',vs,faces,roof,'Toiture_dents_de_scie',thick=.09,uv=uv)
  for side in (-1,1):beam3('Rive blanche de dent',(side*(X+.31),a,za+.025),(side*(X+.31),c,zc+.025),.17,.15,trim,'Rives_dents')
 for side in (-1,1):
  x=side*(X+.015)
  b.mesh('Tympan triangulaire',[(x,y0,E),(x,ym,PEAK-.12),(x,y1,E)],[(0,1,2) if side==1 else (2,1,0)],band,'Tympans_dents',thick=.12,uv=[(y0/2,E/2),(ym/2,PEAK/2),(y1/2,E/2)])
 if stage=='final':
  # Caps and gutters are separate pieces, so their relief survives any change
  # of textures or lighting.
  b.box('Couvre joint faitage',(0,ym,PEAK+.06),(W+.8,.17,.12),trim,'Faitages')
  b.box('Gouttiere entre dents',(0,y0,E+.025),(W+.7,.18,.08),cap,'Gouttieres')
  for side in (-1,1):
   y=y0+.18
   if side==1 and F['door']['y0']-.2<y<F['door']['y1']+.2:
    y=F['door']['y1']+.32
   b.box('Pilastre facade',(side*(X+.08),y,(.64+H)/2),(.25,.2,H-.64),white,'Pilastres')
   b.box('Nez bandeau',(side*(X+.12),(y0+y1)/2,H+.08),(.12,PITCH,.17),band,'Nez_bandeau')
   # Vertical ribs in the metal end triangles (geometry, not painted windows).
   for j in range(1,19):
    y=y0+PITCH*j/19;z=E+(PEAK-E)*(1-abs((y-ym)/(PITCH/2)))-.19
    if z>E+.12:b.box('Joint vertical tympan',(side*(X+.095),y,(E+z)/2),(.02,.025,z-E),cap,'Joints_tympans')

if stage=='final':
 for v in F['windows']:
  mat=material('Vitrage photo '+v['id'],(255,255,255),.46,.025,image=v['texture'])
  x0,x1,z0,z1=v['x0'],v['x1'],v['z0'],v['z1']
  ob=b.box('Vitre en retrait '+v['id'],((x0+x1)/2,.56,(z0+z1)/2),(x1-x0,.025,z1-z0),mat,'Vitrages_avant')
  b.painted_uv(ob,'X',x0,x1,z0,z1)
  for x in (x0,x1):b.box('Dormant aluminium',(x,.49,(z0+z1)/2),(.048,.075,z1-z0+.07),frame,'Huisseries')
  for z in (z0,z1):b.box('Traverse aluminium',((x0+x1)/2,.49,z),(x1-x0+.05,.075,.045),frame,'Huisseries')
  b.checks.append(dict(name=v['id']+'_percee',origin=[(x0+x1)/2,-1,(z0+z1)/2],direction=[0,1,0],length=1.6,hit=False))
 # Door leaves are real metal panels with holes for their vertical slit glazing.
 q=F['door'];ym=(q['y0']+q['y1'])/2
 for j,(lo,hi) in enumerate([(q['y0'],ym),(ym,q['y1'])]):
  yc=(lo+hi)/2
  b.wall('Y',X-.19,lo+.015,hi-.015,q['z0'],q['z1'],[(yc-.055,yc+.055,1.45,2.95)],door,.065,group='Portes')
  b.box('Verre fente porte',(X-.25,yc,2.2),(.02,.11,1.5),slit,'Vitrages_portes')
  for y in (lo,hi):b.box('Dormant porte',(X-.12,y,1.85),(.1,.055,3.7),frame,'Cadres_portes')
  b.rod('Poignee porte',(X-.045,hi-.15 if j==0 else lo+.15,1.15),(X-.045,hi-.15 if j==0 else lo+.15,1.8),.023,frame,'Poignees',10)
 b.box('Linteau porte',(X-.12,ym,q['z1']+.045),(.12,q['y1']-q['y0']+.14,.09),frame,'Cadres_portes')
 b.box('Seuil porte',(X+.025,ym,.045),(.45,q['y1']-q['y0']+.15,.09),base,'Seuils')
 b.checks.extend([dict(name='D01_ouverture',origin=[X+1,ym,2.2],direction=[-1,0,0],length=1.6,hit=False),
                  dict(name='mur_longitudinal_plein',origin=[X+1,FRONT+3,2.2],direction=[-1,0,0],length=1.6,hit=True),
                  dict(name='mur_avant_plein',origin=[0,-1,2.5],direction=[0,1,0],length=1.6,hit=True)])
 # Small gray caps visible on the reference's roof edges: kept generic.
 def little_cap(x,y,z):
  vs=[];faces=[];A=10;R=4
  for k in range(R+1):
   phi=(math.pi/2)*k/R
   for j in range(A):
    t=math.tau*j/A;vs.append((x+.115*math.cos(phi)*math.cos(t),y+.09*math.cos(phi)*math.sin(t),z+.10*math.sin(phi)))
  for k in range(R):
   for j in range(A):a=k*A+j;c=k*A+(j+1)%A;faces.append((a,c,c+A,a+A))
  b.mesh('Petit capot de rive',vs,faces,cap,'Capots')
 for x in [(-X+.25)+k*(W-.5)/20 for k in range(21)]:little_cap(x,-.05,9.51)
 for i in range(N):
  y=FRONT+(i+.5)*PITCH
  for x in [-X+.4+k*(W-.8)/16 for k in range(17)]:little_cap(x,y,PEAK+.12)

# V3 signature pieces use the shared kit's true vertex bounds.
lo,hi=sk.bounds()
b.export({'width':float(hi.x-lo.x),'length':float(hi.y-lo.y),'height':float(hi.z-lo.z)},
 {'direction':(.4,-1,.10),'detail':(0,0,7.1),'detail_width':21},
 'Nouvelle halle V3 silhouette dabord, facade V2.3 : neuf dents de toiture, avant-corps en retrait, bandeau de sept vitrages releves, cheminee, pilastres et porte laterale a fentes.')
lo,hi=sk.bounds()  # export applies shell thickness; measure the actual resulting vertices
old=OUT/(b.key+'_3d_v2.glb');new=OUT/(KEY+('_volumes.glb' if stage=='volumes' else '_v3.glb'));old.replace(new)
blend=OUT/(b.key+'_3d_v2.blend');blend.replace(OUT/(KEY+('_volumes.blend' if stage=='volumes' else '_v3.blend')))
info=json.loads((OUT/'model_info.json').read_text());info.update({'pipeline':'V3 silhouette + V2.3 facade (Claude-derived method)','stage':stage,'bounds_blender':{'min':list(lo),'max':list(hi)},'glb':new.name,'window_count':len(F['windows']),'roof_bays':N})
info['dimensions_metres']={'width':float(hi.x-lo.x),'length':float(hi.y-lo.y),'height':float(hi.z-lo.z)}
(OUT/('volumes_info.json' if stage=='volumes' else 'model_info.json')).write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
print('BUILT',stage,new,flush=True)
