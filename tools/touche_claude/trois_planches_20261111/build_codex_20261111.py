"""Three measured-reference architectural assets, with the 'touche Claude' approach.
blender -b -t 4 --python-exit-code 1 --python .../build.py -- [hotel|chantier|courbe|all]
"""
import sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import Model,rounded_rect,plant,hedge,ROOT
from mathutils import Vector

BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
SERIF='/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf'

def palette(m):
 p={
  'white':m.mat('Enduit blanc chaud',(234,232,225),.78,image='enduit.jpg'),
  'stone':m.mat('Pierre beige',(211,197,173),.65,image='pierre_beige.jpg'),
  'concrete':m.mat('Beton brut',(177,175,165),.88,image='beton.jpg'),
  'roof':m.mat('Etancheite toiture',(146,145,136),.94,image='toiture.jpg'),
  'dark':m.mat('Metal anthracite',(38,42,43),.43,.30),
  'black':m.mat('Joints et interstices',(31,34,34),.84),
  'alum':m.mat('Aluminium satine',(142,150,151),.30,.72),
  'gold':m.mat('Metal champagne',(146,128,91),.35,.63),
  'glass':m.mat('Verre bleu sombre',(28,55,72),.17,.28),
  'clear':m.mat('Verre entree transparent',(78,103,111),.14,.12,alpha=.37),
  'inside':m.mat('Ombre des locaux',(45,47,45),.95),
  'wood':m.mat('Bois naturel',(136,100,58),.72),
  'leaf':m.mat('Feuillage vert',(64,103,36),.86),
  'leafdark':m.mat('Feuillage ombre',(29,67,30),.92),
  'trunk':m.mat('Ecorce palmier',(126,98,64),.94),
  'soil':m.mat('Terre',(59,47,31),1),
  'light':m.mat('Spots chauds',(255,218,145),.35,emission=(255,210,119)),
 }
 m.mat('Fleurs ivoire',(243,237,212),.72);m.mat('Coeur des fleurs',(218,171,35),.75)
 return p

def leaves(p):return (p['leaf'],p['leafdark'],p['trunk'],p['soil'])

def rooftop_equipment(m,p,x,y,z,quantity=2):
 for i in range(quantity):
  xx=x+i*2.2;m.box('Equipements_toiture',p['alum'],(xx,y,z+.43),(1.3,.90,.80));m.box('Socles_techniques',p['concrete'],(xx,y,z+.08),(1.5,1.1,.16))
  for k in range(10):m.box('Grilles_ventilation',p['dark'],(xx-.57+k*.126,y-.461,z+.45),(.035,.035,.57))
  m.rod('Ventilateurs',p['dark'],(xx,y,z+.82),(xx,y,z+.87),.31,16)
  for k in range(6):
   a=k*math.tau/6;m.rod('Ventilateurs',p['alum'],(xx,y,z+.881),(xx+.26*math.cos(a),y+.26*math.sin(a),z+.881),.018,5)
  m.rod('Gaines_et_cables',p['alum'],(xx+.35,y+.48,z+.35),(xx+.35,y+1.2,z+.35),.065,8)

def rail(m,p,a,b,z,height=1.05,whitebase=False):
 a=Vector(a);b=Vector(b);length=(b-a).length
 if whitebase:
  delta=b-a;m.box('Allèges_balcons',p['white'],tuple((a+b)/2+Vector((0,0,z+.27))),(length,.18,.54),math.atan2(delta.y,delta.x))
 for i in range(math.ceil(length/1.45)+1):
  point=a.lerp(b,i/math.ceil(length/1.45));m.rod('Garde_corps_montants',p['dark'],tuple(point+Vector((0,0,z+.42 if whitebase else z))),tuple(point+Vector((0,0,z+height))),.023,8)
 for j,level in enumerate([.60,.82,1.04]):
  m.rod('Garde_corps_lisses',p['gold'] if j==1 else p['dark'],tuple(a+Vector((0,0,z+level))),tuple(b+Vector((0,0,z+level))),.020,8)

def stone_joints(m,p,axis,fixed,start,end,z0,z1,holes):
 def intervals(lo,hi,cuts):
  segments=[(lo,hi)]
  for a,b in cuts:
   segments=[piece for l,r in segments for piece in ([(l,min(a,r))] if l<a else [])+([(max(b,l),r)] if r>b else []) if piece[1]-piece[0]>.005]
  return segments
 for row in range(int(z0/.85),int(z1/.85)+1):
  z=row*.85
  if not z0<z<z1:continue
  for a,b in intervals(start,end,[(h[0]-.03,h[1]+.03) for h in holes if h[2]-.02<z<h[3]+.02]):
   m.box('Joints_pierre',p['concrete'],((a+b)/2,fixed,z) if axis=='X' else (fixed,(a+b)/2,z),(b-a,.006,.012) if axis=='X' else (.006,b-a,.012))
  for col in range(math.ceil((end-start)/1.7)):
   x=start+col*1.7+(row%2)*.85
   if not start+.02<x<end-.02:continue
   l=max(z0,z);h=min(z1,z+.85)
   if h<=l:continue
   for a,b in intervals(l,h,[(hole[2]-.02,hole[3]+.02) for hole in holes if hole[0]-.02<x<hole[1]+.02]):
    m.box('Joints_pierre',p['concrete'],(x,fixed,(a+b)/2) if axis=='X' else (fixed,x,(a+b)/2),(.012,.006,b-a) if axis=='X' else (.006,.012,b-a))

def pot(m,p,x,y,z,r=.42,h=.72):
 m.rod('Pots_ceramique',p['white'],(x,y,z),(x,y,z+h),r*.75,16,r)
 m.rod('Terre_jardinieres',p['soil'],(x,y,z+h-.035),(x,y,z+h+.005),r*.85,16)
 plant(m,x,y,z+h,h*1.6,leaves(p))

def hotel():
 m=Model('hotel_balcons_reference');p=palette(m);W=25;D=16;roof=24.0
 m.box('Fondations',p['stone'],(0,6.9,.15),(25.6,18.8,.3))
 for x in [-7.4,7.4]:m.box('Terrasse_entree',p['stone'],(x,-.5,.46),(10,4.8,.62))
 m.box('Palier_central',p['stone'],(0,.025,.46),(4.8,3.75,.62))
 # Continuous real stair flight and flanking planters.
 for k in range(5):m.box('Escalier_entree',p['stone'],(0,-3.35+k*.33,(k+1)*.07),(4.8,.36,(k+1)*.14))
 front_holes=[(a,b,.75,3.52) for a,b in [(-11.7,-7.8),(-6.9,-3.1),(-2.3,2.3),(3.1,6.9),(7.8,11.7)]]
 for k in range(6):
  base=4.2+k*3.3
  for center in [-9.05,-3.02,3.02,9.05]:front_holes.append((center-2.40,center+2.40,base+.22,base+2.92))
 m.wall('Murs_facade_perces',p['stone'],'X',0,-12.5,12.5,.77,roof,front_holes,.32)
 # Side and rear elevations use the real window pattern visible in the sheet.
 side_holes=[];back_holes=[]
 for k in range(7):
  base=.80 if k==0 else 4.2+(k-1)*3.3
  for y in [4.3,10.7]:side_holes.append((y-1.05,y+1.05,base+.65,base+2.25))
  for x in [-7.4,0,7.4]:back_holes.append((x-1.05,x+1.05,base+.65,base+2.25))
 for x,out in [(-12.5,-1),(12.5,1)]:
  m.wall('Murs_lateraux_perces',p['stone'],'Y',x,0,16,.77,roof,side_holes,.28)
  for a,b,z0,z1 in side_holes:m.window('Fenetres_laterales','Y',x,a,b,z0,z1,p['dark'],p['glass'],out,2)
  stone_joints(m,p,'Y',x+out*.146,0,16,.77,roof,side_holes)
 m.wall('Mur_arriere_perce',p['stone'],'X',16,-12.5,12.5,.77,roof,back_holes,.28)
 for a,b,z0,z1 in back_holes:m.window('Fenetres_arriere','X',16,a,b,z0,z1,p['dark'],p['glass'],1,2)
 stone_joints(m,p,'X',16.146,-12.5,12.5,.77,roof,back_holes)
 stone_joints(m,p,'X',-.166,-12.5,12.5,.77,roof,front_holes)
 for a,b,z0,z1 in front_holes:m.window('Fenetres_facade','X',0,a,b,z0,z1,p['dark'],p['clear'] if z0<1 else p['glass'],-1,3 if b-a>4 else 2)
 # Six actual balcony decks, recessed windows, deep soffits and square piers.
 for k in range(6):
  base=4.2+k*3.3
  m.prism('Dalles_balcons',p['white'],rounded_rect(-12.62,-1.80,12.62,16.04,.075),base-.19,base+.06)
  rail(m,p,(-12.30,-1.88,0),(12.30,-1.88,0),base+.06,whitebase=True)
  for x in [-12.10,-6.05,0,6.05,12.10]:m.box('Piliers_de_balcons',p['white'],(x,-1.42,base+1.63),(.62,.60,3.24))
  for x in [-12.32,12.32]:rail(m,p,(x,-1.82,0),(x,-.04,0),base+.06,whitebase=True)
  for x in [-9,-3,3,9]:
   m.box('Boitiers_spots_soffites',p['gold'],(x,-1.10,base+3.035),(.26,.22,.055));m.box('Spots_encastres',p['light'],(x,-1.10,base+3.00),(.14,.12,.018))
  # Sliding-door tracks and thresholds are actual profiles.
  for center in [-9.05,-3.02,3.02,9.05]:
   m.box('Seuils_et_rails_coulissants',p['alum'],(center,-.15,base+.13),(4.8,.20,.055))
 m.prism('Dalle_etancheite_toit',p['roof'],rounded_rect(-12.53,-.08,12.53,16.06,.06),roof-.13,roof+.08)
 rail(m,p,(-12.35,-1.84,0),(12.35,-1.84,0),roof+.06,whitebase=True)
 for x in [-12.08,-6.04,0,6.04,12.08]:m.box('Piliers_acrotere',p['white'],(x,-1.52,roof+.63),(.62,.58,1.18))
 for x in [-12.38,12.38]:m.box('Acroteres_lateraux',p['white'],(x,7.2,roof+.52),(.22,17.8,1.0))
 m.box('Acrotere_arriere',p['white'],(0,15.94,roof+.52),(24.9,.24,1.0))
 m.box('Local_ascenseur',p['white'],(7.8,11.3,roof+.82),(4.0,3.5,1.64));m.box('Couverture_local',p['stone'],(7.8,11.3,roof+1.71),(4.18,3.68,.16));m.window('Porte_toiture','X',9.52,7.2,8.25,roof+.12,roof+1.48,p['dark'],p['glass'],-1,1)
 rooftop_equipment(m,p,-8.2,11.8,roof+.09,3)
 # Recessed lobby, beams, marquise, glazing and furnishing.
 m.box('Sol_hall',p['stone'],(0,4,.80),(24.5,8,.12));m.box('Plafond_hall',p['inside'],(0,3.7,3.90),(24.5,7.4,.18));m.box('Fond_hall',p['inside'],(0,7.8,2.3),(24.5,.16,3.1))
 m.box('Comptoir_reception',p['wood'],(5,3.3,1.3),(3.6,1.2,1.1));m.box('Plateau_reception',p['stone'],(5,3.3,1.88),(3.8,1.35,.13))
 for x in [-1.48,0,1.48]:m.box('Menuiseries_dorees_entree',p['gold'],(x,-.045,2.12),(.065,.14,2.67))
 for z in [.82,3.46]:m.box('Menuiseries_dorees_entree',p['gold'],(0,-.045,z),(3.02,.14,.065))
 for x in [-.16,.16]:m.rod('Poignees_entree',p['gold'],(x,-.17,1.65),(x,-.17,2.32),.023,10)
 for x in [-5.8,-2.9]:m.box('Assises_hall',p['dark'],(x,2.8,1.1),(2.0,.8,.65));m.box('Dossiers_hall',p['wood'],(x,3.1,1.55),(2,.18,.8))
 m.prism('Marquise_pierre',p['stone'],rounded_rect(-12.6,-2.5,12.6,.35,.08),3.50,3.84)
 m.box('Sous_face_marquis',p['dark'],(0,-1.0,3.495),(24.8,2.9,.035))
 for x in [-10,-6,0,6,10]:m.box('Eclairage_marquis',p['light'],(x,-1.3,3.47),(.31,.19,.018))
 m.box('Caisson_enseigne_hotel',p['dark'],(0,-2.57,4.10),(12.6,.28,1.23))
 whiteletters=m.mat('Lettrage ivoire',(245,244,229),.44)
 m.text('HOTEL_en_relief',whiteletters,'HOTEL',(-3.85,-2.735,4.23),3.30,.65,.035,SERIF)
 m.text('Monogramme_H',whiteletters,'H',(0,-2.745,4.20),.57,.66,.035,SERIF)
 for side in [-1,1]:
  for k in range(9):
   a=math.radians(-68+k*17);x=side*.75*math.cos(a);zz=4.22+.46*math.sin(a)
   m.rod('Lauriers_embleme',whiteletters,(x,-2.76,zz),(x+side*.14,-2.76,zz+.08),.018,5)
 m.text('Etoiles_hotel',whiteletters,'★ ★ ★',(0,-2.75,3.78),1.20,.21,.02)
 # Arabic lettering comes directly from the supplied sign detail, on its own panel.
 sign=m.mat('Enseigne_arabe_reference',(255,255,255),.45,image='enseigne_reference.png')
 m.mesh('Plaque_enseigne_reference',sign,[(1.45,-2.762,3.58),(5.8,-2.762,3.58),(5.8,-2.762,4.65),(1.45,-2.762,4.65)],[(0,1,2,3)],uv=[(.64,0),(1,0),(1,1),(.64,1)])
 for i in range(6):m.rod('Mats_inclines_entree',p['dark'],(-4.4+i*1.65,-2.26,4.58),(-4.75+i*1.65,-3.15,7.2),.042,10)
 for x0,x1 in [(-12.0,-3.1),(3.1,12.0)]:
  m.box('Bacs_pierre_entree',p['stone'],((x0+x1)/2,-2.1,.90),(x1-x0,1.25,.8));m.box('Terre_jardinieres',p['soil'],((x0+x1)/2,-2.1,1.31),(x1-x0-.20,1.04,.035));hedge(m,(x0+.15,-2.1,0),(x1-.15,-2.1,0),1.33,.86,.47,leaves(p),True)
 for x in [-8.9,-4.5,4.5,8.9]:pot(m,p,x,-.60,.78,.42,.76)
 for x in [-11.6,11.6]:pot(m,p,x,-.1,.78,.52,.9);plant(m,x,-.1,1.68,3.3,leaves(p),True)
 m.checks=[{'name':'baie_hotel_etage','origin':[-9.05,-3.5,5.5],'direction':[0,1,0],'max_distance':4.2,'expect':'clear_structure'},
 {'name':'trumeau_hotel','origin':[0,-.5,6.6],'direction':[0,1,0],'max_distance':.8,'expect':'hit_structure'}]
 m.features={'storeys':7,'upper_balconies':6,'front_window_bays':24,'rear_windows':21,'side_windows':28,'marquise':True,'inclined_flag_masts':6,'real_openings':True}
 return m.export([25,16,25.8],'Hôtel de sept niveaux, six balcons profonds, pierre jointoyée, marquise, enseigne et hall en retrait, élévations complètes.')

def chantier():
 m=Model('go_deep_chantier');p=palette(m);W=54;D=17;roof=9.6
 turquoise=m.mat('Lettres GO DEEP turquoise',(76,181,205),.40,.12);panel=m.mat('Bardage graphite',(48,53,54),.54,.14);wrap=m.mat('Isolant imprime de reference',(240,240,235),.86,image='isolant_imprime.png');brick=m.mat('Parpaings gris',(139,142,137),.94);red=m.mat('Echelle et balisage rouges',(169,44,32),.52,.28)
 m.box('Fondations',p['concrete'],(0,8.5,.15),(54.7,17.6,.30));m.box('Dalle_RDC',p['concrete'],(0,8.5,.34),(54,17,.22))
 # Concrete floor plates and structural column grid are open volumes.
 for z in [4.55,9.55]:m.box('Dalles_et_poutres_beton',p['concrete'],(0,8.5,z),(54,17,.38))
 for x in [-26.65,-19.95,-13.3,-6.65,0,6.65,13.3,19.95,26.65]:
  for y in [.24,8.5,16.76]:
   m.box('Poteaux_beton',p['concrete'],(x,y,4.83),(.42,.42,9.35))
   m.box('Poutres_longitudinales',p['concrete'],(x,8.5,4.55),(.40,17,.55))
 for z in [4.35,9.50]:m.box('Poutres_frontales',p['dark'],(0,-.055,z),(54,.32,.48))
 # Shopfront glazing: front steel frames, sliding doors and genuine interior.
 for i in range(16):
  a=-26.55+i*3.32;b=a+3.22
  if i<15:m.window('Vitrines_chantier','X',-.08,a,b,.49,4.12,p['dark'],p['clear'],-1,2)
  else:
   for x in [a,b]:m.box('Portique_ouvert',p['dark'],(x,0,2.32),(.14,.18,3.85))
  m.box('Seuils_vitrines',p['alum'],((a+b)/2,-.15,.48),(b-a,.18,.07))
  if i in [2,8,12]:
   x=(a+b)/2
   for dx in [-.11,.11]:m.rod('Poignees_portes',p['alum'],(x+dx,-.27,1.9),(x+dx,-.27,2.55),.017,7)
 for x in range(-24,19,5):
  for y in [1.8,6.0]:m.box('Reglettes_interieures',p['light'],(x,y,4.27),(2.6,.10,.04))
 # Incomplete insulation fins on the upper left.
 for x in [-25.15,-22.85,-20.55,-18.25,-15.95,-13.65,-11.35]:
  m.box('Isolant_et_lames_verticales',wrap,(x,-.28,6.95),(.82,.72,4.24))
  m.box('Couvres_joints_isolant',p['alum'],(x-.40,-.66,6.95),(.035,.035,4.24))
  m.window('Baies_hautes_retrait','X',.25,x+.5,x+1.5,5.7,8.95,p['dark'],p['glass'],-1,1)
 # Raw concrete panel wall and rear blockwork, with real service openings.
 rearholes=[(-23.5,-20.7,.45,3.25),(-2.2,.8,.45,3.35),(21.0,24.3,.45,3.2),(6.1,9.7,6.0,7.5)]
 m.wall('Mur_arriere_chantier',p['concrete'],'X',16.9,-27,27,.45,9.65,rearholes,.28)
 m.wall('Mur_pignon_gauche',panel,'Y',-26.9,0,17,.45,9.7,[],.22)
 sideholes=[(2.0,5.4,.45,3.6),(7.3,10.7,.45,3.6),(12.6,15.9,.45,3.6)]
 m.wall('Parpaings_pignon_droit',brick,'Y',26.88,0,17,.45,4.35,sideholes,.24)
 for axis,fixed,start,end in [('X',17.045,-27,27),('Y',27.01,0,17)]:
  stone_joints(m,p,axis,fixed,start,end,.46,4.15,rearholes if axis=='X' else sideholes)
 # The large sign is a deep, jointed cassette; letters are solid extrusion.
 for i in range(8):
  x=-8.9+i*3.52;m.box('Caissons_bardage_enseigne',panel,(x,-.37,7.28),(3.49,.44,4.25))
  for z in [5.35,9.18]:
   for xx in [x-1.61,x+1.61]:m.rod('Fixations_bardage',p['alum'],(xx,-.603,z),(xx,-.63,z),.025,7)
 m.box('Larmier_enseigne',p['dark'],(3.4,-.64,9.44),(28.5,.12,.14));m.box('Profil_bas_enseigne',p['dark'],(3.4,-.64,5.11),(28.5,.12,.13))
 m.text('GO_DEEP_lettres_extrudees',turquoise,'GO DEEP.',(3.5,-.66,7.25),25.5,3.05,.14,BOLD)
 # Right unfinished upper floor: thin studs, headers and diagonal braces.
 for x in [19.4,22.9,26.6]:
  for y in [0,8.5,16.7]:m.box('Ossature_acier_principale',p['dark'],(x,y,7.20),(.18,.18,4.90))
 for i in range(13):m.box('Montants_secondaires_chantier',p['alum'],(18.6+i*.67,-.02,7.05),(.055,.09,4.46))
 for y in [2.2,4.4,6.6,8.8,11.0,13.2,15.4]:m.box('Montants_secondaires_chantier',p['alum'],(26.7,y,7.03),(.09,.055,4.42))
 for z in [4.9,9.4]:
  m.box('Traverses_chantier',p['alum'],(22.4,-.03,z),(8.5,.10,.08));m.box('Traverses_chantier',p['alum'],(26.7,8.5,z),(.10,17,.08))
 m.rod('Contreventements',p['dark'],(26.7,0,4.8),(26.7,16.7,9.6),.09,8);m.rod('Contreventements',p['dark'],(19.4,0,4.8),(26.7,0,9.5),.075,8)
 # Roof perimeter, drainage, bare concrete form-tie marks.
 for x in [-26.8,18.0]:m.box('Acroteres_chantier',p['concrete'],(x,8.5,9.91),(.23,17,.62))
 m.box('Acroteres_chantier',p['concrete'],(-4.4,16.85,9.91),(45,.23,.62))
 for x in [-25,-21,-17,-13,-9,-5,-1,3,7,11,15]:
  for z in [5.2,6.7,8.2,9.1]:
   m.rod('Trous_de_banches',p['black'],(x,17.047,z),(x,17.055,z),.025,6)
 for x in [-26.5,-7,17.8]:m.rod('Descentes_eau',p['alum'],(x,16.65,.55),(x,16.65,9.4),.055,8)
 for i in range(5):
  x=-19+i*5.0;y=11
  m.box('Lanternaux_et_ventilation',p['dark'],(x,y,9.94),(2.0,1.2,.4));m.box('Lanternaux_et_ventilation',p['alum'],(x,y,10.16),(2.05,1.25,.07))
 # Pallets, block stacks, individual cement bags, red ladder and tools.
 for x,y in [(-21,2.4),(-12,4.2),(-3,2.4),(10,4.4),(22,9.5)]:
  for j in range(7):m.box('Palettes_lattes',p['wood'],(x-.7+j*.23,y,.57),(.18,1.15,.085))
  for yy in [y-.40,y+.40]:m.box('Palettes_traverses',p['wood'],(x,yy,.48),(1.6,.14,.12))
  for layer in range(3):
   for j in range(4):m.prism('Sacs_ciment',p['white'],rounded_rect(x-.70+j*.37,y-.38,x-.37+j*.37,y+.38,.07,3),.63+layer*.21,.80+layer*.21)
 for x,y in [(-17,7),(6,10),(22,5)]:
  for row in range(5):
   for col in range(5):m.box('Parpaings_stockes',brick,(x+col*.46+(row%2)*.05,y,.7+row*.23),(.43,.31,.21))
 a=Vector((13.0,2.2,.55));b=Vector((12.7,3.35,3.70));side=Vector((.52,0,0))
 for d in [-.5,.5]:m.rod('Echelle_rouge',red,tuple(a+side*d),tuple(b+side*d),.035,8)
 for j in range(12):
  point=a.lerp(b,j/11);m.rod('Echelle_barreaux',p['alum'],tuple(point-side*.5),tuple(point+side*.5),.022,7)
 for x in [-5.5,-5.0]:
  m.box('Armoires_electriques',p['alum'],(x,17.14,2.2),(.37,.20,.74));m.rod('Conduites_electriques',p['dark'],(x,17.16,2.55),(x,17.16,5.8),.022,7)
 rooftop_equipment(m,p,-23.2,12.5,9.76,1)
 m.checks=[{'name':'baie_ossature_ouverte','origin':[24.28,-2,7.15],'direction':[0,1,0],'max_distance':3.0,'expect':'clear_structure'},
 {'name':'mur_arriere_beton','origin':[-15,18,7.0],'direction':[0,-1,0],'max_distance':2,'expect':'hit_structure'}]
 m.features={'storeys':2,'shopfront_bays':16,'insulation_fins':7,'sign':'GO DEEP.','raised_letters':True,'open_construction_bays':True,'slabs_columns_studs_braces':True,'pallets_bags_blocks_ladder':True}
 return m.export([54,17,10.4],'Bâtiment commercial en chantier : vraie ossature ouverte, isolation imprimée, vitrines, enseigne volumétrique GO DEEP, matériaux de chantier et toiture technique.')

def curved_path():
 path=[]
 for i in range(65):path.append((-14.5+25*i/64,-.65))
 for i in range(1,33):
  a=-math.pi/2+i*math.pi/2/32;path.append((10.5+4*math.cos(a),3.35+4*math.sin(a)))
 for i in range(1,19):path.append((14.5,3.35+5.0*i/18))
 return path

def path_distance(path):
 cum=[0]
 for a,b in zip(path,path[1:]):cum.append(cum[-1]+math.dist(a,b))
 def point(s):
  import bisect
  i=max(0,min(len(path)-2,bisect.bisect_right(cum,s)-1));t=(s-cum[i])/(cum[i+1]-cum[i]);a=Vector(path[i]);b=Vector(path[i+1]);d=(b-a).normalized();return a.lerp(b,t),d
 return cum[-1],point

def perfo(m,mat,path,z,height=1.03):
 length,point=path_distance(path);nx=math.ceil(length/.145);ny=7;cell=length/nx;dz=height/ny;checks=[]
 for i in range(nx):
  for j in range(ny):
   s=(i+.5)*cell;zz=z+(j+.5)*dz
   radius=min(cell,dz)*(.29+.045*m.rng.random());jitter=(m.rng.random()-.5)*cell*.11;outer=[];inner=[]
   for k in range(8):
    angle=math.pi/4*k;cx=math.cos(angle);cy=math.sin(angle);r=.5/max(abs(cx),abs(cy));ss=(i+.5)*cell+cx*r*cell;hh=z+(j+.5)*dz+cy*r*dz
    pos,d=point(ss);outer.append((pos.x,pos.y,hh));pos,d=point(s+radius*cx+jitter);inner.append((pos.x,pos.y,zz+radius*cy))
   m.mesh('Garde_corps_perfores',mat,outer+inner,[(k,(k+1)%8,(k+1)%8+8,k+8) for k in range(8)],smooth=False)
   if i==nx//2 and j==3:
    pos,d=point(s+jitter);checks.append({'name':'perforation_metal_reelle','origin':[pos.x+d.y*.18,pos.y-d.x*.18,zz],'direction':[-d.y,d.x,0],'max_distance':.30,'expect':'clear_perforated','only_group':'Garde_corps_perfores'})
 return nx*ny,checks

def courbe():
 m=Model('immeuble_courbe_contemporain');p=palette(m);path=curved_path();length,point=path_distance(path)
 perforated=m.mat('Aluminium perfore blanc',(225,227,222),.48,.24);curtain=m.mat('Rideaux ombre',(105,110,111),.90)
 outline=path+[(14.5,15),(-14.5,15)];roof=18.1
 m.prism('Socle_sculpte',p['concrete'],rounded_rect(-15,-2.3,15,15.4,.25),0,.20)
 # Five floor plates with the signature rounded corner and real overhangs.
 for z in [.38,4.1,7.6,11.1,14.6,18.1]:
  m.prism('Dalles_courbes',p['white'],outline,z-.18,z+.08,smooth=True)
 # Recess glazing behind each balcony, separated panes and visible mullions.
 glasspath=[]
 for i,(x,y) in enumerate(path):
  if i==len(path)-1:d=Vector(path[-1])-Vector(path[-2])
  else:d=Vector(path[i+1])-Vector(path[i])
  d.normalize();glasspath.append((x-d.y*.83,y+d.x*.83))
 glasslength,glasspoint=path_distance(glasspath)
 for floor,z0 in enumerate([.48,4.2,7.7,11.2,14.7]):
  z1=[3.90,7.40,10.90,14.40,17.90][floor]
  m.strip('Vitrages_courbes',p['clear'] if floor==0 else p['glass'],glasspath,z0+.08,z1-.07)
  for i in range(math.ceil(glasslength/1.45)+1):
   pos,d=glasspoint(glasslength*i/math.ceil(glasslength/1.45));m.rod('Meneaux_facade_courbe',p['dark'],(pos.x,pos.y,z0),(pos.x,pos.y,z1),.026,8)
  for level in [z0+.03,z1-.03]:
   for a,b in zip(glasspath,glasspath[1:]):m.rod('Traverses_courbes',p['dark'],(*a,level),(*b,level),.029,6)
 # Opaque side and rear walls, punched according to the reference elevations.
 sideholes=[];rearholes=[]
 for floor,z0 in enumerate([.48,4.2,7.7,11.2,14.7]):
  sideholes.append((10.3,12.6,z0+.65,z0+2.45))
  for x in [-7.2,0,7.2]:rearholes.append((x-1.65,x+1.65,z0+.65,z0+2.45))
 for x,out in [(-14.5,-1),(14.5,1)]:
  m.wall('Pignons_enduit_perces',p['white'],'Y',x,3.5 if x<0 else 8.35,15,.38,roof,sideholes,.30)
  for a,b,z0,z1 in sideholes:m.window('Fenetres_pignons','Y',x,a,b,z0,z1,p['dark'],p['glass'],out,2)
 m.wall('Facade_arriere_percee',p['white'],'X',15,-14.5,14.5,.38,roof,rearholes,.30)
 for a,b,z0,z1 in rearholes:m.window('Fenetres_arriere','X',15,a,b,z0,z1,p['dark'],p['glass'],1,2)
 # Solid floor-to-floor blade: a curved, leaning concrete ribbon, not a box.
 for i in range(90):
  z0=.32+i*18.6/90;z1=.32+(i+1)*18.6/90
  def x(z):return -10.9-3.1*(z/18.92)**.67
  verts=[(x(z0)-.66,-1.02,z0),(x(z0)+.66,-1.02,z0),(x(z1)+.66,-1.02,z1),(x(z1)-.66,-1.02,z1),
         (x(z0)-.66,.26,z0),(x(z0)+.66,.26,z0),(x(z1)+.66,.26,z1),(x(z1)-.66,.26,z1)]
  m.mesh('Lame_blanche_sculptee',p['white'],verts,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(3,2,6,7),(0,3,7,4),(1,5,6,2)],smooth=True)
 # The perforations are actual apertures. Their supporting profiles follow
 # the same measured curve; no alpha texture is used to fake the holes.
 holes=0
 for z in [4.18,7.68,11.18,14.68,18.18]:
  n,checks=perfo(m,perforated,path,z+.03,1.04);holes+=n
  if z==4.18:m.checks.extend(checks)
  for level in [z+.02,z+1.09]:
   for a,b in zip(path,path[1:]):m.rod('Lisses_de_garde_corps',p['alum'],(*a,level),(*b,level),.020,7)
  for i in range(math.ceil(length/2.2)+1):
   pos,d=point(length*i/math.ceil(length/2.2));m.rod('Montants_de_garde_corps',p['white'],(pos.x,pos.y,z),(pos.x,pos.y,z+1.10),.024,8)
 # Courved raised planter/wall at the foot of the leaning frame.
 planter=[]
 for i in range(33):
  t=i/32;planter.append((-11.3+5.7*t,-1.15-1.1*math.sin(t*math.pi/2)))
 for i in range(len(planter)-1):
  a=planter[i];b=planter[i+1];t=(i+.5)/(len(planter)-1);height=2.45*(1-t)**.62+.36
  v=[(*a,.3),(*b,.3),(*b,.3+height),(*a,.3+height),(a[0],a[1]+.28,.3),(b[0],b[1]+.28,.3),(b[0],b[1]+.28,.3+height),(a[0],a[1]+.28,.3+height)]
  m.mesh('Muret_courbe_entree',p['white'],v,[(0,1,2,3),(4,7,6,5),(3,2,6,7)],smooth=True)
 # Lobby floor, reception desk, ceiling strips and vegetation along glazing.
 m.box('Hall_interieur_sol',p['stone'],(0,5,.47),(26,10,.12));m.box('Hall_fond',p['inside'],(0,9.8,2.12),(25,.16,3.3));m.box('Comptoir_accueil',p['wood'],(4,3.3,1.04),(4.4,1.3,1.15))
 for x in [-9,-3,3,9]:m.box('Spots_sous_dalle',p['light'],(x,-.18,3.88),(.22,.14,.025))
 for x0,x1,y,z in [(-14,-8,-.6,3.40),(-14.15,-8.0,15.05,3.25)]:
  m.box('Bacs_plantations',p['white'],((x0+x1)/2,y,z),(x1-x0,.65,.60));hedge(m,(x0,y,0),(x1,y,0),z+.33,.65,.66,leaves(p))
  # Irregular hanging ivy strands with paired leaves, grounded at the planter.
  for j in range(int((x1-x0)*9)):
   x=x0+j*(x1-x0)/int((x1-x0)*9);h=.35+.55*m.rng.random()
   for k in range(9):
    zz=z+.40-h*k/8;xx=x+.07*math.sin(k*.8+j)
    m.mesh('Vegetation_retombante',p['leaf'] if j%3 else p['leafdark'],[(xx-.065,y-.38,zz),(xx,y-.42,zz-.085),(xx+.065,y-.38,zz),(xx,y-.35,zz+.065)],[(0,1,2),(0,2,3)],smooth=True)
 for x,h in [(-9.3,11.8),(10.1,10.6)]:plant(m,x,-2.45,.21,h,leaves(p),True)
 for x in [-12.7,-5.5,4.5,12.5]:pot(m,p,x,.5,.47,.35,.66)
 # Roof is a real deck with rear/sides parapets, service box and equipment.
 m.prism('Etancheite_toit',p['roof'],[(x*.98,y*.98+.12) for x,y in outline],roof+.09,roof+.13)
 for x in [-14.35,14.35]:m.box('Acroteres_arriere',p['white'],(x,11.65,roof+.51),(.22,6.7,.87))
 m.box('Acrotere_fond',p['white'],(0,14.92,roof+.51),(28.8,.22,.87));m.box('Edicule_technique',p['white'],(-7.8,11.4,roof+.65),(4,3,1.1));m.box('Couverture_edicule',p['roof'],(-7.8,11.4,roof+1.24),(4.15,3.15,.12))
 rooftop_equipment(m,p,1.8,11.8,roof+.14,3)
 m.checks.extend([{'name':'baie_vitree_courbe','origin':[0,-3.5,6.1],'direction':[0,1,0],'max_distance':3.8,'expect':'clear_structure'},
 {'name':'mur_arriere_courbe','origin':[-11,16.2,8.7],'direction':[0,-1,0],'max_distance':2,'expect':'hit_structure'}])
 m.features={'storeys':5,'curved_balconies_and_roof_bands':5,'genuine_perforations':holes,'leaning_sculpted_frame':True,'rear_windows':15,'side_windows':10,'palms':2,'hanging_planting':True,'real_openings':True}
 return m.export([30,15,19.4],'Immeuble contemporain de cinq niveaux : vitrages et dalles courbes, angle arrondi, grande lame sculptée, garde-corps réellement perforés et végétation en géométrie.')

if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['all'];target=args[0] if args else 'all'
 for key,build in [('hotel',hotel),('chantier',chantier),('courbe',courbe)]:
  if target in ('all',key):print('BUILDING',key,flush=True);build()
