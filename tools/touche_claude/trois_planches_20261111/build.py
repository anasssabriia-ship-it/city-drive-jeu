"""Three measured-reference architectural assets, with the 'touche Claude' approach.
blender -b -t 4 --python-exit-code 1 --python .../build.py -- [hotel|chantier|courbe|all]
"""
import sys,math,json
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import Model,rounded_rect,plant,hedge,ROOT,OUT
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
 # v2 (Claude, 2026-11-11), proportions from the reference sheet (front view: 54 m wide for ~11.7 m high, ground floor
 # 4.3 m + black fascia, two upper storeys of 3 m, a raw concrete band on top). Codex's v1: build_codex_20261111.py.
 m=Model('go_deep_chantier');p=palette(m);W=54;D=17
 turquoise=m.mat('Lettres GO DEEP turquoise',(76,181,205),.40,.12);panel=m.mat('Bardage graphite',(36,39,41),.58,.10);wrap=m.mat('Isolant imprime de reference',(240,240,235),.86,image='isolant_imprime.png');brick=m.mat('Parpaings gris',(139,142,137),.94);red=m.mat('Echelle et balisage rouges',(169,44,32),.52,.28);steel=m.mat('Acier brut rouille',(92,62,48),.55,.45)
 G=4.3;F=5.2;S1=8.2;S2=11.2;TOP=12.3          # ground floor, fascia top, storey 1/2 tops, parapet top
 XL=-27;XT=-23.2;XH=-9.2;XS=15.0;XR=27      # left end, black corner tower, H-panel zone end, sign end, right end
 m.box('Fondations',p['concrete'],(0,8.5,.15),(54.7,17.6,.30));m.box('Dalle_RDC',p['concrete'],(0,8.5,.34),(54,17,.22))
 # floor slabs and column grid (open structure behind the facades)
 for z,x0,x1 in [(F-.2,XL,XR),(S1,XL,XR),(S2,XL,21.0)]:m.box('Dalles_et_poutres_beton',p['concrete'],((x0+x1)/2,8.5,z),(x1-x0,17,.36))
 for x in [-26.65,-20.0,-13.3,-6.65,0,6.65,13.3,20.0,26.65]:
  for y in [.6,8.5,16.6]:
   top=S2 if x<21 else S1
   m.box('Poteaux_beton',p['concrete'],(x,y,top/2),(.42,.42,top))
 # --- ground floor: thick black pilasters, shop glazing, black fascia band
 bays=[XT+i*3.45 for i in range(15)]
 for i,a in enumerate(bays[:-1]):
  b=bays[i+1]
  m.box('Pilastres_noirs',panel,(a,-.05,G/2+.2),(.46,.42,G))
  if b<=24.0:m.window('Vitrines_chantier','X',.10,a+.23,b-.23,.49,G-.05,p['dark'],p['clear'],-1,2)
  m.box('Seuils_vitrines',p['alum'],((a+b)/2,-.10,.48),(b-a,.18,.07))
  if i in [2,7,11]:
   x=(a+b)/2
   for dx in [-.11,.11]:m.rod('Poignees_portes',p['alum'],(x+dx,-.14,1.9),(x+dx,-.14,2.55),.017,7)
 m.box('Bandeau_noir_RDC',panel,((XT+XR)/2,-.12,(G+F)/2),(XR-XT,.55,F-G))
 for x in range(-21,23,5):
  for y in [2.0,6.0]:m.box('Reglettes_interieures',p['light'],(x,y,G-.06),(2.6,.10,.04))
 # --- black corner tower on the left, full height
 m.box('Tour_angle_noire',panel,((XL+XT)/2,1.6,TOP/2),(XT-XL,3.6,TOP))
 m.wall('Pignon_gauche_noir',panel,'Y',XL+.12,3.4,17,.45,S2,[(6.0,9.5,.45,3.6)],.24)
 for z in [3.2,6.4,9.6]:m.box('Joints_bardage',p['black'],((XL+XT)/2,-.21,z),(XT-XL,.03,.035))
 # --- H-panel zone: raw concrete wall with two rows of dark windows, insulation-wrapped H's on top
 holes=[];cols=[]
 xs=[XT+.6+i*(XH-XT-.6)/9 for i in range(10)]
 for i in range(9):
  a=xs[i]+.35;b=xs[i+1]-.35
  if i%3==1:continue                     # behind each H centre bar: no window
  for z0,z1 in [(F+.45,S1-.35),(S1+.45,S2-.35)]:holes.append((a,b,z0,z1));m.window('Fenetres_etages','X',.18,a,b,z0,z1,p['dark'],p['glass'],-1,1)
 m.wall('Mur_beton_etages',p['concrete'],'X',.30,XT,XH,F,TOP,holes,.30)
 for k in range(3):                      # three H's: two wrapped uprights + a wrapped cross bar at mid height
  x0=XT+.9+k*(XH-XT-.9)/3;x1=x0+(XH-XT-.9)/3-1.0
  for x in [x0,x1]:
   m.box('Isolant_H_montants',wrap,(x,-.05,(F+S2)/2+.1),(1.25,.42,S2-F+.2))
   m.box('Couvres_joints_isolant',p['alum'],(x-.64,-.27,(F+S2)/2),(.04,.04,S2-F))
  m.box('Isolant_H_traverse',wrap,((x0+x1)/2,-.03,S1),(x1-x0,.38,.9))
 # --- sign cassette with raised letters, concrete band above
 m.box('Caisson_enseigne',panel,((XH+XS)/2,-.30,(F+11.0)/2),(XS-XH,.62,11.0-F))
 for i in range(int((XS-XH)/3.0)):
  x=XH+1.5+i*3.0
  m.box('Joints_caisson',p['black'],(x+1.5,-.62,(F+11.0)/2),(.03,.02,11.0-F-.2))
 m.box('Larmier_enseigne',p['dark'],((XH+XS)/2,-.64,11.02),(XS-XH,.14,.14))
 m.text('GO_DEEP_lettres_extrudees',turquoise,'GO DEEP.',((XH+XS)/2+.4,-.64,(F+11.0)/2+.05),19.5,3.65,.18,BOLD)
 m.box('Bandeau_beton_haut',p['concrete'],((XH+XS)/2+1.5,.9,(11.0+TOP)/2),(XS-XH+3,.30,TOP-11.0))
 m.box('Bandeau_beton_haut',p['concrete'],((XT+XH)/2,.30,(S2+TOP)/2),(XH-XT,.30,TOP-S2))
 m.box('Caisson_toiture_noir',panel,(5.5,4.0,TOP+.35),(9,1.2,.7))
 # --- right part, unfinished: slab at S1 with railing, steel studs, big diagonal brace, open last bay
 for x in [16.5,20.0,23.5,26.65]:
  for y in [.4,8.5,16.6]:m.box('Ossature_acier_principale',steel,(x,y,(F+S1)/2+.4),(.2,.2,S1-F+.8))
 for i in range(18):m.box('Montants_secondaires_chantier',p['alum'],(15.4+i*.66,.25,(F+S1)/2),(.055,.09,S1-F-.3))
 for i in range(12):m.box('Montants_secondaires_chantier',p['alum'],(15.4+i*.5,.25,(S1+S2)/2),(.055,.09,S2-S1-.3))
 for z in [F+.2,S1-.1,S2-.1]:m.box('Traverses_chantier',p['alum'],(21.0,.25,z),(12,.10,.08))
 rail(m,p,(21.0,-.05,0),(XR,-.05,0),S1+.18)
 for y in [-.15,16.9]:
  m.rod('Poutre_diagonale',steel,(20.6,y,TOP-.2),(29.6,y,F-.1),.16,8)
  m.box('Porte_a_faux',steel,(28.3,y,F-.2),(2.7,.28,.45))
 m.box('Dalle_porte_a_faux',p['concrete'],(28.3,8.5,F-.15),(2.6,17,.3))
 # the open floors no longer show the dark depth of the whole building: a light concrete cross wall at x=21 and,
 # on the right gable, steel studs with top and bottom tracks (reference side view)
 m.wall('Refend_beton_clair',p['white'],'Y',21.2,0,17,F,S2,[],.22)
 for i in range(25):m.box('Montants_pignon_droit',p['alum'],(26.75,.4+i*.67,(F+S2)/2),(.09,.055,S2-F-.2))
 for z in [F+.05,S1+.2,S2-.05]:m.box('Lisses_pignon_droit',p['alum'],(26.75,8.5,z),(.10,17,.08))
 for y in [.4,8.5,16.6]:m.box('Poteaux_travee_ouverte',panel,(29.5,y,(F-.3)/2),(.36,.36,F-.3))
 m.box('Poutre_porte_a_faux',panel,(27.4,-.1,G+.35),(5.2,.4,.6))
 # --- rear: raw concrete wall with roll-up door, service door, vents and electric boxes; blockwork under the open part
 rearholes=[(-6.5,-2.5,.45,4.6),(2.0,3.1,.45,2.6),(8.0,9.2,2.2,3.0),(-15,-13.8,2.2,3.0)]
 m.wall('Mur_arriere_chantier',p['concrete'],'X',16.9,XT,15.0,.45,TOP,rearholes,.28)
 m.wall('Parpaings_arriere',brick,'X',16.9,15.0,XR,.45,F-.3,[(19,22.5,.45,3.4)],.26)
 m.box('Rideau_metallique',p['dark'],(-4.5,16.95,2.5),(4,.08,4.1))
 for z in [.9+i*.25 for i in range(15)]:m.box('Rideau_lames',p['alum'],(-4.5,17.0,z),(3.95,.03,.035))
 m.box('Porte_service',p['dark'],(2.55,16.95,1.5),(1.05,.08,2.1))
 for x in [8.6,-14.4]:m.box('Grilles_ventilation',p['alum'],(x,16.98,2.6),(1.15,.06,.75))
 for x in [-0.5,0.0]:
  m.box('Armoires_electriques',p['alum'],(x,17.1,2.2),(.37,.20,.74));m.rod('Conduites_electriques',p['dark'],(x,17.12,2.55),(x,17.12,6.8),.022,7)
 for axis,fixed,start,end in [('X',17.045,XT,15.0)]:
  stone_joints(m,p,axis,fixed,start,end,.46,TOP-.1,rearholes)
 for x in [-20,-12,-4,4,12]:
  for z in [2.5,5.5,8.5,11.5]:m.rod('Trous_de_banches',p['black'],(x,17.047,z),(x,17.055,z),.025,6)
 m.wall('Pignon_droit_parpaings',brick,'Y',XR-.12,0,17,.45,G,[(3.0,6.4,.45,3.6),(9.0,12.4,.45,3.6)],.24)
 # roof: parapet, skylights, equipment, drains
 for x0,x1 in [(XL,21)]:
  m.box('Acroteres',p['concrete'],((x0+x1)/2,16.85,S2+.45),(x1-x0,.23,.9))
 for i in range(5):
  x=-17+i*6.0
  m.box('Lanternaux_et_ventilation',p['dark'],(x,10,S2+.4),(2.0,1.2,.4));m.box('Lanternaux_et_ventilation',p['alum'],(x,10,S2+.62),(2.05,1.25,.07))
 rooftop_equipment(m,p,-21.2,12.5,S2+.15,2)
 for x in [-26.5,-7,14.5]:m.rod('Descentes_eau',p['alum'],(x,16.65,.55),(x,16.65,S2),.055,8)
 # site materials (Codex's): pallets, cement bags, block stacks, red ladder
 for x,y in [(-19,2.4),(-11,4.2),(-2,2.4),(9,4.4),(22,9.5)]:
  for j in range(7):m.box('Palettes_lattes',p['wood'],(x-.7+j*.23,y,.57),(.18,1.15,.085))
  for yy in [y-.40,y+.40]:m.box('Palettes_traverses',p['wood'],(x,yy,.48),(1.6,.14,.12))
  for layer in range(3):
   for j in range(4):m.prism('Sacs_ciment',p['white'],rounded_rect(x-.70+j*.37,y-.38,x-.37+j*.37,y+.38,.07,3),.63+layer*.21,.80+layer*.21)
 for x,y in [(-16,7),(6,10),(21,5)]:
  for row in range(5):
   for col in range(5):m.box('Parpaings_stockes',brick,(x+col*.46+(row%2)*.05,y,.7+row*.23),(.43,.31,.21))
 a=Vector((13.0,2.2,.55));b=Vector((12.7,3.35,3.70));side=Vector((.52,0,0))
 for d in [-.5,.5]:m.rod('Echelle_rouge',red,tuple(a+side*d),tuple(b+side*d),.035,8)
 for j in range(12):
  point=a.lerp(b,j/11);m.rod('Echelle_barreaux',p['alum'],tuple(point-side*.5),tuple(point+side*.5),.022,7)
 m.checks=[{'name':'travee_ouverte_droite','origin':[28.3,-2,2.0],'direction':[0,1,0],'max_distance':3.0,'expect':'clear_structure'},
 {'name':'mur_arriere_beton','origin':[-15,18,7.0],'direction':[0,-1,0],'max_distance':2,'expect':'hit_structure'}]
 m.features={'storeys':3,'shopfront_bays':13,'insulation_H':3,'sign':'GO DEEP.','raised_letters':True,'corner_tower':True,'open_construction_bays':True,'diagonal_brace':True,'pallets_bags_blocks_ladder':True}
 return m.export([57,17,TOP],'Bâtiment commercial en chantier (v2) : tour d angle noire, trois H d isolant, deux étages de fenêtres, grand caisson GO DEEP, partie droite en ossature avec poutre diagonale, arrière béton avec rideau métallique.')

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

def palm2(m,p,x,y,z,h):
 # fuller palm than common.plant: 18 fronds as leaf ribbons (spine + two rows of wide leaflets)
 trunk,leaf,dark=p['trunk'],p['leaf'],p['leafdark']
 m.rod('Palmiers_troncs',trunk,(x,y,z),(x+.15,y,z+h),.20,12,.14)
 for i in range(int(h/.22)):
  zz=z+i*.22;m.rod('Anneaux_des_stipes',dark,(x+.15*zz/h,y,zz),(x+.15*zz/h,y,zz+.04),.215-.06*zz/h,10)
 top=Vector((x+.15,y,z+h))
 for j in range(18):
  a=j*math.tau/18+(.3 if j%2 else 0);d=Vector((math.cos(a),math.sin(a),0));side=Vector((-d.y,d.x,0))
  L=h*.30*(1.0 if j%2 else .85);droop=.55 if j%3 else .35;last=top
  for k in range(1,11):
   t=k/10;q=top+d*L*t+Vector((0,0,L*(.35*t-droop*t*t)))
   m.rod('Palmes_rachis',trunk,tuple(last),tuple(q),.022*(1-t)+.006,5)
   w=L*.30*math.sin(math.pi*min(1,t*1.15))
   for sgn in [-1,1]:
    tip=q+side*w*sgn+Vector((0,0,-w*.35))
    m.mesh('Palmes_folioles',leaf if (j+k)%3 else dark,[tuple(last),tuple(q),tuple(tip+d*L*.05),tuple(last+side*w*sgn*.7+Vector((0,0,-w*.25)))],[(0,1,2),(0,2,3)],smooth=True)
   last=q

def courbe():
 # v2 (Claude, 2026-11-11) after the reference sheet: a solid white block on the left with a column of windows; five
 # glazed floors whose slabs come out as rounded white bands, turning round the right corner; a thick curved white
 # blade that rises from the ground near the middle to the top of the block; perforated balconies in staggered
 # spans and a roof parapet leaning outward. The perforations are a cut-out texture (MASK), not 8 785 modelled holes
 # (v1: 224 862 triangles, 12 MB). Codex's v1: build_codex_20261111.py.
 m=Model('immeuble_courbe_contemporain');p=palette(m)
 perf=m.mat('Aluminium perfore blanc',(226,228,223),.45,.30,image='perfore_alpha.png')
 b_=perf.node_tree.nodes['Principled BSDF'];tex=next(n for n in perf.node_tree.nodes if n.type=='TEX_IMAGE')
 perf.node_tree.links.new(tex.outputs['Alpha'],b_.inputs['Alpha']);perf.surface_render_method='DITHERED'
 L=[.40,4.10,7.60,11.10,14.60,18.10];TOP=18.10;XB=-8.6;XR=14.5;YF=-1.6;R=4.0;CY=YF+R;YS=8.0
 def edge(off=0.0,yback=YS):
  pts=[(x,YF+off) for x in np.linspace(XB,XR-R,40)]
  for i in range(1,25):
   a=-math.pi/2+i*math.pi/2/24;pts.append((XR-R+(R-off)*math.cos(a),CY+(R-off)*math.sin(a)))
  pts+=[(XR-off,y) for y in np.linspace(CY+.2,yback,8)]
  return pts
 # floor slabs: rounded bands (front edge + corner), the back half rectangular
 for z in L:
  out=edge(0.0)+[(XR,15.0),(XB,15.0)]
  m.prism('Dalles_courbes',p['white'],out,z-.45,z,smooth=True)
 # glazing 1.1 m behind the slab edge, mullions every ~1.5 m
 gp=edge(1.1);glen,gpoint=path_distance(gp)
 for f in range(5):
  z0,z1=L[f]+.02,L[f+1]-.47
  m.strip('Vitrages_courbes',p['clear'] if f==0 else p['glass'],gp,z0,z1)
  for i in range(math.ceil(glen/1.5)+1):
   q,d=gpoint(glen*i/math.ceil(glen/1.5));m.rod('Meneaux_facade_courbe',p['dark'],(q.x,q.y,z0),(q.x,q.y,z1),.03,6)
  for zz in [z0+.03,z1-.03]:
   for a,b in zip(gp,gp[1:]):m.rod('Traverses_courbes',p['dark'],(*a,zz),(*b,zz),.03,6)
  m.box('Plafonds_ombre',p['inside'],((XB+XR)/2,7.5,z1-.02),(XR-XB-.4,14,.04))
 # perforated balcony panels: staggered spans (s along the slab edge), 1.1 m high, 5 cm outside the edge
 ep=edge(-.05);elen,epoint=path_distance(ep)
 def span(s0,s1,z,h=1.1,lean=0.0):
  n=max(2,int((s1-s0)/.5));vs=[];fs=[]
  for i in range(n+1):
   q,d=epoint(s0+(s1-s0)*i/n);nrm=Vector((d.y,-d.x,0))
   vs+=[(q.x,q.y,z),(q.x+nrm.x*lean,q.y+nrm.y*lean,z+h)]
  fs=[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)]
  m.mesh('Garde_corps_perfores',perf,vs,fs,smooth=True)
  for zz in [z+.02,z+h-.02]:
   pts=[epoint(s0+(s1-s0)*i/n)[0] for i in range(n+1)]
   for a,b in zip(pts,pts[1:]):m.rod('Lisses_de_garde_corps',p['alum'],(a.x,a.y,zz),(b.x,b.y,zz),.022,6)
 for z,s0,s1 in [(L[1],8.0,elen),(L[2],2.5,17.0),(L[3],11.0,elen),(L[4],4.0,elen)]:span(s0,s1,z)
 span(0.6,elen,TOP,1.55,.45)                                   # roof parapet leaning outward
 # the blade: thick curved white wall, from the ground near the middle up to the top of the left block
 def bx(z):return XB+10.5*(1-z/19.3)**2.2
 # one continuous mesh (stacked slices showed a ladder of seams), plain white without the render texture
 bladewhite=m.mat('Lame blanche lisse',(238,236,231),.55)
 n=60;w=1.9;v=[];fs=[]
 for i in range(n+1):
  z=i*19.3/n;x=bx(z)
  v+=[(x-w*.5,YF-.35,z),(x+w*.5,YF-.35,z),(x+w*.5,.4,z),(x-w*.5,.4,z)]
 for i in range(n):
  a_=4*i;b2=4*(i+1)
  fs+=[(a_,a_+1,b2+1,b2),(a_+1,a_+2,b2+2,b2+1),(a_+2,a_+3,b2+3,b2+2),(a_+3,a_,b2,b2+3)]
 fs.append((4*n,4*n+1,4*n+2,4*n+3))
 m.mesh('Lame_blanche_sculptee',bladewhite,v,fs,smooth=True)
 sk=[]                                                         # its foot sweeps right along the ground
 for i in range(25):
  t=i/24;sk.append((bx(0)+.9+4.0*t,YF-.35+.15*t,2.6*(1-t)**1.6+.25))
 for a,b in zip(sk,sk[1:]):
  v=[(a[0],a[1],0),(b[0],b[1],0),(b[0],b[1],b[2]),(a[0],a[1],a[2]),(a[0],a[1]+.45,0),(b[0],b[1]+.45,0),(b[0],b[1]+.45,b[2]),(a[0],a[1]+.45,a[2])]
  m.mesh('Lame_blanche_pied',p['white'],v,[(0,1,2,3),(4,7,6,5),(3,2,6,7),(1,5,6,2)],smooth=True)
 # left block: white render, a column of windows on the front and on the left side
 BH=19.6;fh=[];sh=[]
 for f in range(1,5):
  z0=L[f]+.6;z1=L[f+1]-.75
  fh.append((-13.6,-11.0,z0,z1));sh.append((5.0,7.4,z0,z1))
 m.wall('Bloc_gauche_facade',p['white'],'X',-0.4,-15.0,XB,0,BH,fh,.4)
 m.wall('Bloc_gauche_pignon',p['white'],'Y',-15.0,-0.6,15.0,0,BH,sh,.4)
 m.box('Bloc_gauche_volume',p['white'],((-15+XB)/2,7.3,BH/2),(XB+15-.4,14.6,BH))
 for a,b,z0,z1 in fh:m.window('Fenetres_bloc','X',-0.4,a,b,z0,z1,p['dark'],p['glass'],-1,2)
 for a,b,z0,z1 in sh:m.window('Fenetres_bloc','Y',-15.0,a,b,z0,z1,p['dark'],p['glass'],-1,2)
 m.box('Couronnement_bloc',p['white'],((-15+XB)/2,7.2,BH+.15),(XB+15+.2,15.0,.3))
 # rear facade (3 x 4 windows) and right side wall behind the corner (a column of windows)
 rh=[];rs=[]
 for f in range(1,5):
  z0=L[f]+.6;z1=L[f+1]-.75
  for x in [-3.5,2.5,8.5]:rh.append((x-1.2,x+1.2,z0,z1))
  rs.append((10.6,12.6,z0,z1))
 m.wall('Facade_arriere_percee',p['white'],'X',15.0,XB,XR,0,TOP+.9,rh,.30)
 for a,b,z0,z1 in rh:m.window('Fenetres_arriere','X',15.0,a,b,z0,z1,p['dark'],p['glass'],1,2)
 m.wall('Pignon_droit',p['white'],'Y',XR,YS,15.0,0,TOP+.9,rs,.30)
 for a,b,z0,z1 in rs:m.window('Fenetres_pignon_droit','Y',XR,a,b,z0,z1,p['dark'],p['glass'],1,2)
 # ground: plinth, lobby, planter wall with hedge and hanging ivy in front of the block, palms, roof
 m.prism('Socle_sculpte',p['concrete'],rounded_rect(-15.5,-3.0,15.0,15.4,.25),0,.20)
 m.box('Hall_interieur_sol',p['stone'],(3,5,.47),(22,10,.12));m.box('Hall_fond',p['inside'],(3,9.8,2.12),(22,.16,3.3));m.box('Comptoir_accueil',p['wood'],(5,3.3,1.04),(4.4,1.3,1.15))
 for x in [-5,0,5,10]:m.box('Spots_sous_dalle',p['light'],(x,-.5,L[1]-.47),(.22,.14,.025))
 x0,x1,y,z=-15.3,-7.2,-1.9,2.0
 m.box('Bacs_plantations',p['white'],((x0+x1)/2,y,z/2),(x1-x0,.8,z));hedge(m,(x0,y,0),(x1,y,0),z+.05,.8,.75,leaves(p))
 for j in range(int((x1-x0)*8)):
  xx0=x0+j*(x1-x0)/int((x1-x0)*8);h=.5+1.0*m.rng.random()
  for k in range(10):
   zz=z+.2-h*k/9;xx=xx0+.07*math.sin(k*.8+j)
   m.mesh('Vegetation_retombante',p['leaf'] if j%3 else p['leafdark'],[(xx-.07,y-.43,zz),(xx,y-.47,zz-.09),(xx+.07,y-.43,zz),(xx,y-.40,zz+.07)],[(0,1,2),(0,2,3)],smooth=True)
 hedge(m,(2.5,YF-.5,0),(13.0,YF-.5,0),.2,.6,.5,leaves(p))
 palm2(m,p,-3.0,-3.2,.2,12.5);palm2(m,p,10.5,-3.2,.2,11.0)
 m.prism('Etancheite_toit',p['roof'],[(x,y) for x,y in edge(.3)]+[(XR-.3,14.7),(XB,14.7)],TOP+.01,TOP+.05)
 m.box('Edicule_technique',p['white'],(1.5,10.5,TOP+1.2),(6,4,2.2));m.box('Couverture_edicule',p['roof'],(1.5,10.5,TOP+2.35),(6.2,4.2,.12))
 rooftop_equipment(m,p,6.0,12.0,TOP+.05,2)
 m.checks.extend([{'name':'baie_vitree_courbe','origin':[3,-3.5,6.1],'direction':[0,1,0],'max_distance':3.0,'expect':'clear_structure'},
 {'name':'mur_arriere_courbe','origin':[-1,16.2,8.7],'direction':[0,-1,0],'max_distance':2,'expect':'hit_structure'}])
 m.features={'storeys':5,'left_block_with_windows':True,'curved_blade':True,'rounded_slab_bands':6,'staggered_perforated_spans':4,'leaning_roof_parapet':True,'perforations':'cut-out texture (MASK)','rear_windows':12,'palms':2}
 st=m.export([30.5,16.6,BH],'Immeuble contemporain (v2) : bloc blanc à gauche, lame courbe épaisse, cinq étages vitrés aux dalles arrondies, garde-corps perforés décalés (texture découpée), parapet incliné, palmiers.')
 alpha_mask(OUT/m.key/(m.key+'_claude.glb'),['Aluminium perfore blanc'])
 return st

def alpha_mask(path,names,cutoff=.5):
 # the exporter writes BLEND for a texture alpha; the perforations want a hard cut-out (no sorting, shadows with holes)
 import struct
 b=path.read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);rest=b[20+n:]
 for mt in j.get('materials',[]):
  if mt.get('name') in names:mt['alphaMode']='MASK';mt['alphaCutoff']=cutoff;mt['doubleSided']=True
 js=json.dumps(j,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
 path.write_bytes(struct.pack('<III',0x46546C67,2,12+8+len(js)+len(rest))+struct.pack('<II',len(js),0x4E4F534A)+js+rest)

if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['all'];target=args[0] if args else 'all'
 for key,build in [('hotel',hotel),('chantier',chantier),('courbe',courbe)]:
  if target in ('all',key):print('BUILDING',key,flush=True);build()
