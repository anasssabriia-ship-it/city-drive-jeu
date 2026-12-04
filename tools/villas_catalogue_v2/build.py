"""50 architectural interpretations, sharing the previous villa's geometric planting."""
import os,sys,json,math,random,shutil,hashlib,struct,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/villas_catalogue_v2'
os.environ['BUILDING_V2_OUTPUT_ROOT']=str(OUT);sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector, Matrix
from building_3d_common import Building
BASE=ROOT/'assets/image_models_20261027/buildings_3d_v2/villa_tropicale'
a=argparse.ArgumentParser();a.add_argument('--start',type=int,default=1);a.add_argument('--end',type=int,default=50);args=a.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
def color(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
for c in json.loads((OUT/'configurations.json').read_text()):
 n=c['id']
 if not args.start<=n<=args.end:continue
 key=f'villa_{n:02d}';b=Building(key);rng=random.Random(c['seed']);T=BASE/'textures'
 def mat(name,rgb,rough=.8,metal=0):return b.mat(name,color(rgb),rough,metal)
 white=mat('Enduit ivoire',(226,222,209));stone=mat('Pierre facade',{'sand':(170,157,133),'dark':(83,88,84),'white':(222,217,204),'ochre':(166,121,77)}[c['style']]);pave=b.mat('Dallage',(1,1,1),.9,image=T/'dallage.jpg');roof=mat('Toit',(189,186,173));black=mat('Aluminium anthracite',(38,42,39),.4,.3);wood=mat('Bois chaud',(124,83,49));gate=wood if c['wood_gate'] else black;soil=mat('Terre',(57,49,33));hedge=b.mat('Haie',(1,1,1),.9,image=T/'haie.jpg');glass=b.mat('Vitrage photographique',(1,1,1),.5,.04,image=T/'vitrage_villa.jpg');blue=b.mat('Verre garde corps',(.15,.26,.26),.22,.1,alpha=.42)
 # Append the existing real mesh plants, never a picture of a villa.
 with bpy.data.libraries.load(str(BASE/'villa_tropicale_3d_v2.blend'),link=False) as (src,dst):
  dst.objects=[name for name in src.objects if name.startswith(('Troncs_','Rachis_','Feuillage_')) or name in {'Palmiers_eventail','Bananiers','Agaves','Haies','Couvre_sol','Arbustes','Sous_bois'}]
 for ob in dst.objects:
  bpy.context.collection.objects.link(ob);b.groups[ob.name].append(ob)
  # Trunk and matching leaf groups receive the same affine change.
  sx=.96+(n%3)*.025;sz=.76+(n%4)*.025;ob.location.x=ob.location.x*sx+(n%3-1)*.28;ob.location.z*=sz;ob.scale.x*=sx;ob.scale.z*=sz
 # Plot, planted beds and boundary. All 50 maintain the same metre scale.
 b.box('Socle',(17,7.6,-.16),(36.4,25.8,.32),pave,'Socle')
 for loc,dims in [((14,-.95,.1),(28,2.15,.2)),((17,2.6,.1),(33,4.6,.2)),((4.5,9,.1),(7,11,.2)),((32.5,10,.1),(2.6,13,.2))]:b.box('Massif',loc,dims,soil,'Jardin')
 wallmat=stone if c['stone_boundary'] else white;wh=1.9+(n%3)*.18
 b.box('Cloture avant',(14,.1,wh/2),(28,.32,wh),wallmat,'Cloture')
 for x in (.15,33.85):b.box('Cloture cote',(x,9.4,1.1),(.3,18.3,2.2),white,'Cloture')
 b.box('Cloture arriere',(17,18.75,1.1),(33.4,.3,2.2),white,'Cloture')
 for x in (28.55,33.1):b.box('Pilier',(x,-.02,1.5),(.55,.65,3),wallmat,'Portail')
 b.box('Portail',(30.82,-.08,1.35),(3.98,.16,2.7),gate,'Portail')
 for j in range(1,10):
  if c['wood_gate']:b.box('Joint vertical',(28.84+j*.39,-.17,1.35),(.018,.02,2.65),black,'Portail')
  else:b.box('Joint horizontal',(30.82,-.17,j*.27),(3.94,.02,.015),roof,'Portail')
 b.box('Poignee',(29.2,-.21,1.35),(.04,.04,.38),roof,'Portail')
 b.box('Passage portail',(30.82,2.35,.21),(3.8,5,.08),pave,'Passage')
 for x in (28.55,33.1):b.box('Applique',(x,-.38,2.2),(.14,.1,.22),black,'Luminaires')
 # Two genuinely hollow storeys, setbacks, continuous balconies and lateral windows.
 x0=8;x1=8+c['width'];y0=5;y1=16;zmid=3.5;h=c['height']
 levels=[(x0,x1,y0,y1,.25,zmid,white),(c['upper_left'],c['upper_right'],c['upper_front'],15.8,zmid,h,stone)]
 for level,(l,r,f,back,z0,z1,m) in enumerate(levels):
  holes=[(l+.65,r-.65,z0+.35,z1-.4)]
  b.wall('X',f+.18,l,r,z0,z1,holes,m,.36)
  b.window('Baie facade','X',f,l+.65,r-.65,z0+.35,z1-.4,black,glass,-1);b.painted_uv(b.groups['Vitrages'][-1],'X',l+.65,r-.65,z0+.35,z1-.4)
  for fixed,out in [(l,-1),(r,1)]:
   sideholes=[(f+1.2,f+3.6,z0+.7,z1-.5),(back-3.5,back-1,z0+.7,z1-.5)]
   b.wall('Y',fixed-out*.18,f+.36,back-.36,z0,z1,sideholes,m,.36)
   for aa,bb,cc,dd in sideholes:b.window('Fenetre cote','Y',fixed,aa,bb,cc,dd,black,glass,out)
  rearholes=[(l+1,l+3,z0+.7,z1-.5),(r-4,r-1,z0+.7,z1-.5)]
  b.wall('X',back-.18,l,r,z0,z1,rearholes,white,.36)
  for aa,bb,cc,dd in rearholes:b.window('Fenetre arriere','X',back,aa,bb,cc,dd,black,glass,1)
  b.box('Dalle',((l+r)/2,(f+back)/2,z0),(r-l,back-f,.22),pave,'Dalles')
  b.box('Couverture',((l+r)/2,(f+back)/2,z1),(r-l+.35,back-f+.35,.25),roof,'Toitures')
  b.box('Acrotere facade',((l+r)/2,f-.04,z1+.22),(r-l+.5,.3,.45),m,'Acroteres')
 # Upper floor balcony projects towards the garden, with real glass and rail.
 l=c['upper_left']-.1;r=c['upper_right']+.1;front=3.55+(n%3)*.18;back=c['upper_front'];z=3.5
 b.box('Balcon',((l+r)/2,(front+back)/2,z-.12),(r-l,back-front+.35,.24),stone,'Balcons')
 for i in range(7):
  aa=l+(r-l)*i/7;bb=l+(r-l)*(i+1)/7
  b.box('Panneau verre',((aa+bb)/2,front,z+.57),(bb-aa-.025,.035,1.05),blue,'Garde_corps')
  b.box('Montant',(aa,front,z+.56),(.035,.05,1.12),black,'Garde_corps')
 b.rod('Main courante',(l,front,z+1.12),(r,front,z+1.12),.025,black,'Garde_corps')
 for x in (l+.3,r-.3):b.box('Pilier terrasse',(x,front+.35,1.72),(.22,.25,3.4),wood if n%3==0 else black,'Piliers')
 if c['tower']:
  xx=c['upper_left']+.7 if n%2 else c['upper_right']-1.1
  b.box('Portique vertical',(xx,c['upper_front']-.3,5.7),(1.15,.6,4),stone,'Portiques')
  b.box('Retour portique',(xx+1.6,c['upper_front']-.3,7.6),(4.3,.6,.42),stone,'Portiques')
 if c['pergola']:
  for x in [c['upper_left']+i*.6 for i in range(12)]:b.box('Lame pergola',(x,7.4,h+.65),(.12,4.4,.16),wood,'Pergola')
  for y in (5.2,9.6):b.box('Poutre pergola',(c['upper_left']+3.3,y,h+.5),(7,.18,.22),wood,'Pergola')
 # Upper parapets, terrace furniture and balcony planters distinguish profiles.
 for x in (l+.8,r-.9):
  b.box('Jardiniere balcon',(x,front+.5,3.8),(1.2,.6,.6),white,'Jardinieres')
  b.box('Haie balcon',(x,front+.5,4.3),(1.15,.55,.65),hedge,'Jardinieres',bevel=.08)
 for x in (12+(n%3),23+(n%4)):
  b.box('Ventilation',(x,12,h+.35),(.65,.7,.55),white,'Ventilations');b.box('Chapeau',(x,12,h+.65),(.8,.85,.08),black,'Ventilations')
 # Individual shallow stone courses, accent bands and facade panel joints.
 for j in range(6):b.box('Joint parement',((l+r)/2,c['upper_front']-.012,h-.30+j*.075),(r-l,.018,.009),black,'Joints')
 b.box('Marche entree',((x0+x1)/2,4.7,.12),(c['width']-1,.65,.24),pave,'Escalier')
 b.checks=[dict(name='baie_rdc',origin=[(x0+x1)/2,4.5,1.8],direction=[0,1,0],length=1.5,hit=False)]
 b.export([36.4,25.8,14.5],dict(direction=(.65,-1.8,.35)),f'Villa catalogue {n:02d}, row {c["row"]}, column {c["column"]}; individual two-storey architectural interpretation. Real recessed windows, balcony, gate and tropical mesh garden. Hidden elevations and dimensions inferred; planting reused and adjusted from tropical villa V2.')
 p=b.out/(key+'_3d_v2.glb');raw=p.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+ln]);assert not g.get('extensionsRequired');assert all('bufferView' in im for im in g.get('images',[]))
 dest=ROOT/'assets/godot/villas_catalogue_v2';dest.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest/(key+'.glb'))
 (b.out/'validation.json').write_text(json.dumps(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),embedded_images=len(g.get('images',[])),standard_glb=True),indent=2))
 print('DONE',n,flush=True)
