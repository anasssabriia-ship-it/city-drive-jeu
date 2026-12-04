"""Michwate Fes — « touche Claude » : volumes d'étage arrondis et redécoupés selon la planche,
fascia bois en saillie formant auvent, pergola à bandeau, local vitré d'angle, belvédère en porte-à-faux.
Usage : blender -b -t 4 --python build.py -- <dossier_sortie>  (le dossier doit contenir michwate_fes/{textures,lettering.json,facade_annotations.json})"""
import os,sys,math,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];os.environ['BUILDING_V2_OUTPUT_ROOT']=sys.argv[sys.argv.index('--')+1];sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('michwate_fes');T=b.out/'textures';ann=json.loads((b.out/'facade_annotations.json').read_text());SX=ann['front_width_m']/ann['front_width_px']
def xf(p):return (p-ann['front_origin_x'])*SX
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
def mat(name,rgb,rough=.8,metal=0):return b.mat(name,lin(rgb),rough,metal)
cream=b.mat('Enduit creme',(1,1,1),.9,image=T/'enduit.jpg');wood=b.mat('Bois brun fonce',(1,1,1),.69,image=T/'bois.jpg');deck=b.mat('Toiture gravillonee',(1,1,1),.96,image=T/'toit.jpg');stone=b.mat('Socle pierre grise',(1,1,1),.89,image=T/'pierre.jpg');dark=mat('Menuiseries sombres',(35,34,28),.42,.35);alum=mat('Aluminium des fenetres',(133,139,132),.4,.5);white=mat('Encadrements creme',(212,204,184));shutter=mat('Volets roulants clairs',(207,204,191));steel=mat('Acier ventilation',(113,117,110),.53,.4);black=mat('Interieur conduits',(22,23,21));brick=mat('Cheminees brunes',(103,63,43));strap=mat('Cerclage cheminees',(153,133,95),.5,.35);letter=mat('Lettres enseignes creme',(237,221,181),.45);letter.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(*lin((235,207,145)),1);letter.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.18
warm=mat('Diffuseurs chauds',(247,196,106),.4);warm.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(*lin((255,184,65)),1);warm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.5
frontglass=b.mat('Vitrine interieure photographie',(1,1,1),.60,.03,image=T/'vitrine_principale.jpg');rightglass=b.mat('Vitrine droite photographie',(1,1,1),.60,.03,image=T/'vitrine_droite.jpg');sideglass=b.mat('Vitrine laterale photographie',(1,1,1),.61,.03,image=T/'vitrine_laterale.jpg');roofglass=b.mat('Fenetre local toiture',(1,1,1),.6,.03,image=T/'vitre_toit.jpg')
for m in (frontglass,rightglass,sideglass,roofglass):m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.1
W,D=15.2,13
# Ground-floor walls are physically pierced around the shopfront and service doors.
front=[(xf(a),xf(c),.28,3.32) for a,t,c,d in ann['ground']]
b.wall('X',.18,0,W,.15,3.5,front,wood,.36)
for i,(a,c,z0,z1) in enumerate(front):
 b.window('Vitrine facade','X',0,a,c,z0,z1,dark,b.mat('Vitrine source '+str(i),(1,1,1),.6,.03,image=T/('vitrine_mesuree_'+str(i)+'.jpg')),-1);b.painted_uv(b.groups['Vitrages'][-1],'X',a,c,z0,z1)
for x,outward in ((0,-1),(W,1)):
 holes=[]
 for y in (.45,3.45,6.45):
  holes.append((y,y+2.6,.28,3.32));b.window('Vitrine laterale','Y',x,y,y+2.6,.28,3.32,dark,sideglass,outward);b.painted_uv(b.groups['Vitrages'][-1],'Y',y,y+2.6,.28,3.32)
 b.wall('Y',x-outward*.2,.38,9.4,.15,3.5,holes,wood,.36)
 b.wall('Y',x-outward*.2,9.4,12.62,.15,3.5,[(10.1,11.3,.2,2.8)],cream,.36)
 b.window('Fenetre technique basse','Y',x,10.1,11.3,.2,2.8,alum,roofglass,outward)
rear=[(6.0,7.25,.15,2.6)];b.wall('X',12.82,.38,14.82,.15,3.5,rear,cream,.36)
b.box('Porte de service arriere',(6.625,12.99,1.38),(1.25,.055,2.45),shutter,'Portes_service');b.rod('Poignee service',(7,13.04,1.05),(7,13.04,1.45),.018,dark,'Poignees')
b.box('Plancher bas',(7.6,6.5,.14),(14.95,12.75,.28),stone,'Planchers');b.box('Plancher etage',(7.6,6.5,3.49),(14.95,12.75,.24),deck,'Planchers')

# ---- Façade RDC : piliers habillés en saillie, fascia profond formant auvent (planche : 1,4 m de haut, débord ~0,7 m).
FY=-.72;FZ0,FZ1=3.36,4.80
piers=[(.08,.46),((front[0][1]+front[1][0])/2,.5),((front[1][1]+front[2][0])/2,.72),(14.58,1.32)]
for x,w in piers:
 b.box('Pilier bois facade',(x,-.06,1.83),(w,.52,3.06),wood,'Piliers_bois',bevel=.02)
 b.box('Socle pilier pierre',(x,-.08,.2),(w+.06,.58,.4),stone,'Socle_pierre')
 b.box('Eclairage rasant pilier',(x,-.36,.44),(.14,.05,.05),warm,'Luminaires')
b.box('Soubassement pierre',(7.6,.0,.17),(15.4,.42,.34),stone,'Socle_pierre')
b.box('Fascia bois facade',(7.6,(FY+.23)/2,(FZ0+FZ1)/2),(15.9,.23-FY,FZ1-FZ0),wood,'Fascias')
b.box('Couvertine fascia',(7.6,(FY+.23)/2-.02,FZ1+.04),(16.0,.27-FY,.08),dark,'Fascias')
b.box('Sous-face fascia',(7.6,(FY+.23)/2,FZ0-.01),(15.9,.23-FY,.04),dark,'Fascias')
b.box('Fascia bois laterale gauche',(-.11,(FY+9.4)/2,(FZ0+FZ1)/2),(.68,9.4-FY,FZ1-FZ0),wood,'Fascias')
b.box('Fascia bois laterale droite',(15.31,(FY+9.4)/2,(FZ0+FZ1)/2),(.68,9.4-FY,FZ1-FZ0),wood,'Fascias')
for x in (-.11,15.31):b.box('Couvertine laterale',(x,(FY+9.4)/2,FZ1+.035),(.76,9.4-FY,.08),dark,'Fascias')
for x in [.6+i*1.2 for i in range(13)]:b.box('Spot encastre sous-face',(x,-.38,FZ0-.035),(.12,.12,.02),warm,'Luminaires')
# Rainures fines des lames du fascia.
for z in [FZ0+.06+i*.08 for i in range(17)]:
 b.box('Joint lame facade',(7.6,FY-.004,z),(15.85,.008,.011),dark,'Joints_bois')
 for x in (-.454,15.654):b.box('Joint lame lateral',(x,(FY+9.4)/2,z),(.008,9.35-FY,.011),dark,'Joints_bois')
# Garde-corps fin sur le fascia (terrasse de l'étage).
for a,c in (((-.3,FY+.15),(15.5,FY+.15)),((15.5,FY+.15),(15.5,5.4)),((-.3,FY+.15),(-.3,2.95))):b.railing(a,c,FZ1+.08,steel,'Garde_corps',.42,1)

# The original French and Arabic contours are extruded into separate signs.
loops=json.loads((b.out/'lettering.json').read_text())
def traced_sign(key,x,y,z,w,h):
 curve=bpy.data.curves.new(key,'CURVE');curve.dimensions='2D';curve.fill_mode='BOTH';curve.resolution_u=1;curve.extrude=.018;curve.bevel_depth=.004;curve.bevel_resolution=1
 for loop in loops[key]:
  if len(loop)<3:continue
  sp=curve.splines.new('POLY');sp.points.add(len(loop)-1)
  for p,(u,v) in zip(sp.points,loop):p.co=(u*w,v*h,0,1)
  sp.use_cyclic_u=True
 ob=bpy.data.objects.new(key,curve);bpy.context.collection.objects.link(ob);ob.location=(x,y,z);ob.rotation_euler=(math.pi/2,0,0);ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target='MESH');b.add(bpy.context.object,'Enseigne '+key,letter,'Enseignes_3D');ob.select_set(False)
traced_sign('francais',xf(303),FY-.025,3.64,(522-303)*SX,.79);traced_sign('arabe',xf(598),FY-.025,3.52,(806-598)*SX,.93)
# Entry leaf, metallic handles and shallow stone steps.
for x in (front[0][0]+.04,front[0][1]-.04):b.box('Dormant porte entree',(x,-.08,1.65),(.055,.12,2.7),dark,'Porte_entree')
b.box('Traverse porte entree',((front[0][0]+front[0][1])/2,-.08,3.0),(front[0][1]-front[0][0],.12,.06),dark,'Porte_entree')
b.rod('Poignee porte principale',(front[0][1]-.17,-.17,1.12),(front[0][1]-.17,-.17,1.85),.022,alum,'Poignees')
for i in range(2):b.box('Marche facade',(7.6,-.44-i*.22,.17-i*.07),(15.65,.24,.14),stone,'Escalier')

# ---- Étage : volumes pleins aux arêtes arrondies (bevel) et ouvertures creusées (booléens),
# proportions relevées sur l'élévation de la planche (x = (px-252)*0,0259 m).
def cutbox(x0,x1,y0,y1,z0,z1):
 o=b.box('_cut',((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),cream,'_cut');return o
def solid(name,x0,x1,y0,y1,z0,z1,m,group,bev=.12,cuts=(),seg=3):
 ob=b.box(name,((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),m,group)
 if bev:
  md=ob.modifiers.new('Arrondi','BEVEL');md.width=bev;md.segments=seg;md.limit_method='NONE'
 cs=[]
 for c in cuts:
  co=cutbox(*c);cs.append(co);md=ob.modifiers.new('Creux','BOOLEAN');md.object=co;md.operation='DIFFERENCE';md.solver='EXACT'
 dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(ob.evaluated_get(dg));ob.modifiers.clear();old=ob.data;ob.data=me;bpy.data.meshes.remove(old)
 for co in cs:bpy.data.objects.remove(co,do_unlink=True)
 b.groups.pop('_cut',None);return ob
def block(name,x0,x1,y0,y1,z0,top,cuts=(),coping=True):
 """Volume crème : arêtes arrondies, toit-terrasse creusé derrière un acrotère, couvertine en débord."""
 solid(name,x0,x1,y0,y1,z0,top,cream,'Volumes_etage',.14,list(cuts)+[(x0+.25,x1-.25,y0+.25,y1-.25,top-.45,top+1)])
 b.box('Toiture gravillonnee',((x0+x1)/2,(y0+y1)/2,top-.43),(x1-x0-.5,y1-y0-.5,.04),deck,'Toitures')
 if coping:solid('Couvertine acrotere',x0-.08,x1+.08,y0-.08,y1+.08,top,top+.12,white,'Acroteres',.04,[(x0+.17,x1-.17,y0+.17,y1-.17,top-1,top+1)],2)
def recess_win(axis,P,o,a,c,z0,z1,frame,glass,d=.22):
 """Fenêtre en tableau : creux de profondeur d dans la face P (normale o) + vitrage/menuiserie au fond."""
 b.window('Fenetre etage','X' if axis=='X' else 'Y',P-o*d+o*.21,a,c,z0,z1,frame,glass,o)
 return (a,c,P-o*d,P+o*.6,z0,z1) if axis=='X' else (P-o*d,P+o*.6,a,c,z0,z1)
def rcut(axis,P,o,a,c,z0,z1,d):
 lo,hi=sorted((P-o*d,P+o*.6));return (a,c,lo,hi,z0,z1) if axis=='X' else (lo,hi,a,c,z0,z1)
UP=3.5
# Bloc gauche (planche px 230-490, haut 7,7 m), bloc droit plus haut et plus avancé (px 490-722, haut 8,0 m).
MX0,MX1,MY0,MTOP=0.0,6.3,3.0,7.7
RX0,RX1,RY0,RTOP=6.2,12.2,1.7,8.0
YB=12.9
def volet(x0,x1,z0,z1,y,frame_w,frame_d,top_extra):
 """Volet roulant au fond d'un tableau + encadrement crème épais en saillie (débord frame_d)."""
 b.box('Tablier volet roulant',((x0+x1)/2,y+.2,(z0+z1)/2),(x1-x0,.04,z1-z0),shutter,'Volets_roulants')
 for z in [z0+.06+j*.06 for j in range(int((z1-z0-.1)/.06))]:b.box('Lame volet roulant',((x0+x1)/2,y+.175,z),(x1-x0-.04,.012,.014),shutter,'Volets_roulants')
 solid('Encadrement volet',x0-frame_w,x1+frame_w,y-frame_d,y+.05,z0-.12,z1+frame_w+top_extra,white,'Encadrements',.03,[(x0,x1,y-1,y+1,z0-1,z1)],2)
 b.box('Appui volet',((x0+x1)/2,y-frame_d-.04,z0-.1),(x1-x0+2*frame_w+.1,frame_d+.2,.08),white,'Encadrements')


cuts_M=[rcut('X',MY0,-1,.6,3.25,4.55,5.95,.2),rcut('Y',MX0,-1,4.5,5.8,5.0,6.2,.22),rcut('X',YB,1,.7,1.6,5.15,6.25,.22),rcut('X',YB,1,4.6,5.5,5.15,6.25,.22)]
block('Volume etage gauche',MX0,MX1,MY0,YB,UP,MTOP,cuts_M)
cuts_R=[rcut('X',RY0,-1,7.8,11.0,4.55,6.3,.2),rcut('Y',RX1,1,2.5,3.9,5.0,6.2,.22),rcut('X',YB,1,7.0,7.9,5.15,6.25,.22),rcut('X',YB,1,10.4,11.3,5.15,6.25,.22)]
block('Volume etage droit',RX0,RX1,RY0,YB,UP,RTOP,cuts_R)
volet(.6,3.25,4.55,5.95,MY0,.2,.16,.0)
volet(7.8,11.0,4.55,6.3,RY0,.3,.26,.04)
# Pilastre clair en saillie entre les deux volets (planche px 415-495).
solid('Pilastre clair',4.2,6.15,MY0-.14,MY0+.1,UP,6.65,white,'Encadrements',.05)
for axis,P,o,a,c,z0,z1 in (('Y',MX0,-1,4.5,5.8,5.0,6.2),('X',YB,1,.7,1.6,5.15,6.25),('X',YB,1,4.6,5.5,5.15,6.25),('Y',RX1,1,2.5,3.9,5.0,6.2),('X',YB,1,7.0,7.9,5.15,6.25),('X',YB,1,10.4,11.3,5.15,6.25)):
 b.window('Fenetre etage',axis,P-o*.22+o*.21,a,c,z0,z1,alum,roofglass,o)
# Annexe basse à gauche, en retrait derrière la pergola (planche px 105-230, haut 6,2 m).
AX0,AX1,AY0=-3.9,0.0,9.5
block('Annexe basse',AX0,AX1,AY0,YB,.1,6.2,[rcut('X',AY0,-1,-3.0,-1.6,4.2,5.4,.22),rcut('X',AY0,-1,-2.7,-1.6,.12,2.5,.12),rcut('Y',AX0,-1,10.4,11.8,4.2,5.4,.22)])
b.window('Fenetre annexe','X',AY0+.22-.21,-3.0,-1.6,4.2,5.4,alum,roofglass,-1)
b.window('Fenetre annexe','Y',AX0+.22-.21,10.4,11.8,4.2,5.4,alum,roofglass,-1)
b.box('Porte service annexe',(-2.15,AY0+.1,1.31),(1.1,.04,2.38),shutter,'Portes_service');b.rod('Poignee service',(-1.75,AY0+.06,1.05),(-1.75,AY0+.06,1.4),.018,dark,'Poignees')
# Local vitré d'angle (arrière droit) : cadre sombre, grand vitrage, toit en dalle débordante.
GX0,GX1,GY0,GY1=12.2,15.05,5.5,10.0
solid('Noyau local vitre',GX0,GX1-.2,GY0+.2,GY1,UP,7.15,cream,'Volumes_etage',.0)
b.box('Vitrage local angle avant',((GX0+GX1)/2,GY0+.08,5.45),(GX1-GX0,.03,3.1),sideglass,'Vitrages')
b.box('Vitrage local angle cote',(GX1-.07,(GY0+GY1)/2,6.0),(.03,GY1-GY0,2.1),sideglass,'Vitrages')
for x in [GX0+.05+i*(GX1-GX0-.1)/3 for i in range(4)]:b.box('Montant local vitre',(x,GY0+.04,5.4),(.08,.12,3.3),dark,'Local_vitre')
for y in [GY0+.05+i*(GY1-GY0-.1)/4 for i in range(5)]:b.box('Montant local vitre',(GX1-.03,y,6.0),(.12,.08,2.2),dark,'Local_vitre')
for z in (3.85,7.05):b.box('Traverse local vitre',((GX0+GX1)/2,GY0+.04,z),(GX1-GX0,.12,.1),dark,'Local_vitre')
for z in (4.95,7.05):b.box('Traverse local vitre',(GX1-.03,(GY0+GY1)/2,z),(.12,GY1-GY0,.1),dark,'Local_vitre')
solid('Dalle debordante local vitre',GX0-.05,GX1+.4,GY0-.45,GY1+.02,7.1,7.38,dark,'Local_vitre',.03)
# Volume crème arrière droit derrière le local vitré (planche : mur plein haut côté droit).
block('Volume arriere droit',GX0,15.2,GY1,YB,UP,7.75,[rcut('Y',15.2,1,10.6,11.9,5.0,6.2,.22)])
b.window('Fenetre etage','Y',15.2-.22+.21,10.6,11.9,5.0,6.2,alum,roofglass,1)
# Belvédère vitré sur le toit : socle étroit + boîte supérieure en porte-à-faux (bande de fenêtres).
LZ=MTOP-.45
solid('Socle belvedere',1.1,4.5,5.2,8.6,LZ,8.85,cream,'Local_toit',.08)
bx0,bx1,by0,by1,bz1=.85,4.75,4.85,8.85,10.05
lw=[rcut('X',by0,-1,1.25,2.55,9.0,9.8,.18),rcut('X',by0,-1,3.05,4.4,9.0,9.8,.18),rcut('Y',bx0,-1,5.4,8.3,9.0,9.8,.18),rcut('Y',bx1,1,5.4,8.3,9.0,9.8,.18)]
solid('Boite belvedere',bx0,bx1,by0,by1,8.85,bz1,cream,'Local_toit',.1,lw)
for a,c in ((1.25,2.55),(3.05,4.4)):b.window('Fenetre belvedere','X',by0+.18-.21+.0,a,c,9.0,9.8,alum,roofglass,-1)
for x,o in ((bx0,-1),(bx1,1)):b.window('Baie cote belvedere','Y',x-o*.18+o*.21,5.4,8.3,9.0,9.8,alum,roofglass,o)
solid('Couvertine belvedere',bx0-.1,bx1+.1,by0-.1,by1+.1,bz1,bz1+.12,white,'Local_toit',.04)
b.box('Sous-face porte-a-faux',((bx0+bx1)/2,(by0+by1)/2,8.84),(bx1-bx0-.02,by1-by0-.02,.03),white,'Local_toit')
# Grille technique grise à côté du belvédère (planche px 370-500).
b.box('Fond grille technique',(5.45,6.6,LZ+.8),(1.3,2.6,1.6),steel,'Technique_toit')
for x in [4.82+j*.08 for j in range(17)]:b.box('Grille fine toiture',(x,5.27,LZ+.8),(.022,.045,1.55),alum,'Technique_toit')
for z in [LZ+.06+j*.09 for j in range(17)]:b.box('Traverse grille technique',(5.45,5.25,z),(1.3,.035,.018),alum,'Technique_toit')
# Climatisations sur le toit droit et sur la façade arrière.
RF=RTOP-.45
for y in (3.2,5.0,6.8,8.6,10.4):
 b.box('Climatisation toit',(9.0,y,RF+.44),(1.1,1.1,.72),white,'Climatisation')
 for j in range(6):b.box('Grille climatiseur',(9.0-.44+j*.176,y-.57,RF+.44),(.035,.025,.52),steel,'Climatisation')
 b.box('Socle climatiseur',(9.0,y,RF+.06),(1.2,1.2,.12),steel,'Climatisation')
for x in (2.5,8.5,10.0):
 b.box('Climatisation arriere',(x,13.18,4.7),(1.1,.5,.8),white,'Climatisation')
 for i in range(6):b.box('Lame climatiseur arriere',(x-.45+i*.18,13.45,4.7),(.035,.025,.6),steel,'Climatisation')
# Deux cheminées briques à cerclages et doubles hottes coudées (sommet ~10,3 m comme la planche).
for x,y in ((11.25,3.0),(11.25,11.6)):
 h0=RF;h1=9.55
 b.box('Cheminee extraction',(x,y,(h0+h1)/2),(.72,.85,h1-h0),brick,'Cheminees',bevel=.02)
 b.box('Chapeau cheminee',(x,y,h1+.04),(.84,.97,.08),strap,'Cheminees')
 for z in [h0+.12+k*(h1-h0-.2)/5 for k in range(6)]:b.box('Cerclage cheminee',(x,y,z),(.76,.89,.045),strap,'Cheminees')
 for dx in (-.22,.22):
  xx=x+dx;z0=h1+.08;z1=z0+.4;b.rod('Tube vertical hotte',(xx,y,z0),(xx,y,z1),.15,steel,'Tubes_extraction',12)
  for i in range(8):
   a=i*math.pi/16;c=(i+1)*math.pi/16
   def p(t):return(xx,y-.3*(1-math.cos(t)),z1+.3*math.sin(t))
   b.rod('Coude extraction',p(a),p(c),.15,dark,'Tubes_extraction',12)
  yy=y-.3;zz=z1+.3
  b.rod('Bouche hotte',(xx,yy-.22,zz),(xx,yy,zz),.15,dark,'Tubes_extraction',12)
  for j in range(16):
   a=j*math.tau/16;c=(j+1)*math.tau/16;b.rod('Bord bouche hotte',(xx+.15*math.cos(a),yy-.23,zz+.15*math.sin(a)),(xx+.15*math.cos(c),yy-.23,zz+.15*math.sin(c)),.018,steel,'Tubes_extraction',6)
# ---- Pergola : bandeau bois continu (même langage que le fascia), poteaux intermédiaires, solives.
for x in (-4.1,-.12):
 for y in (.0,6.5):b.box('Poteau pergola',(x,y,2.1),(.16,.16,4.0),wood,'Pergola')
for x in (-3.1,-1.9):b.box('Poteau pergola',(x,.0,2.1),(.14,.14,4.0),wood,'Pergola')
b.box('Bandeau pergola avant',(-2.15,-.12,4.07),(4.4,.26,1.06),wood,'Pergola')
b.box('Bandeau pergola lateral',(-4.22,3.25,4.07),(.26,7.0,1.06),wood,'Pergola')
for z in [3.62+i*.08 for i in range(13)]:
 b.box('Joint lame pergola',(-2.15,-.252,z),(4.38,.008,.011),dark,'Joints_bois');b.box('Joint lame pergola',(-4.352,3.25,z),(.008,6.98,.011),dark,'Joints_bois')
for y in (6.55,):b.box('Poutre pergola',(-2.1,y,4.1),(4.3,.18,.25),wood,'Pergola')
b.box('Poutre laterale pergola',(-.12,3.25,4.1),(.18,6.85,.25),wood,'Pergola')
for i in range(26):b.box('Solive pergola',(-2.15,.0+i*6.5/25,4.42),(4.2,.08,.12),wood,'Pergola')
# ---- Cage technique en lames bois, déplacée à l'arrière droit comme sur la planche.
for z in [.3+i*.115 for i in range(34)]:
 b.box('Lame cage arriere',(16.0,11.2,z),(.075,3.6,.05),wood,'Cage_bois')
 for y in (9.4,13.0):b.box('Lame retour cage',(15.62,y,z),(.75,.075,.05),wood,'Cage_bois')
for y in (9.4,13.0):b.box('Montant cage',(16.0,y,2.15),(.1,.1,4),dark,'Cage_bois')

# Real external dining furniture under the pergola.
seat=mat('Assises restaurant',(108,83,47))
for y in (1.5,4.6):
 b.box('Table pergola',(-2.2,y,1.04),(1.1,.8,.09),wood,'Mobilier');b.rod('Pied table',(-2.2,y,.3),(-2.2,y,1.0),.035,dark,'Mobilier')
 for x in (-3.05,-1.3):
  b.box('Assise chaise',(x,y,.71),(.48,.48,.1),seat,'Mobilier');b.box('Dossier chaise',(x,y+.21,1.03),(.48,.07,.56),seat,'Mobilier')
  for dx in (-.18,.18):
   for dy in (-.18,.18):b.rod('Pied chaise',(x+dx,y+dy,.3),(x+dx,y+dy,.69),.016,dark,'Mobilier',6)
# Planters with small shrubs on the pergola front.
leaf=mat('Feuillage',(63,95,29));leaf2=mat('Feuillage clair',(98,122,46));pot=mat('Bacs brun',(73,61,41));rng=random.Random(13)
for x in (-3.7,-2.5,-1.3):
 b.box('Jardiniere pergola',(x,-.02,.53),(.85,.55,.5),pot,'Jardinieres')
 for i in range(22):
  a=i*2.399;r=.2+rng.random()*.15;tip=Vector((x+r*math.cos(a),-.02+r*math.sin(a),.9+rng.random()*.55));root=Vector((x,-.02,.8));mid=root.lerp(tip,.65);side=Vector((-math.sin(a),math.cos(a),0))*.07
  b.mesh('Feuille arbuste',[root,mid+side,tip,mid-side],[(0,1,2,3)],leaf if i%3 else leaf2,'Vegetation',.004)
# Appliques, descentes d'eau, coffret (spots désormais encastrés dans la sous-face du fascia).
for x in (.3,2.2,7.7):
 b.box('Applique facade',(x,-.36,3.0),(.10,.12,.13),dark,'Luminaires');b.box('Diffuseur applique',(x,-.40,2.91),(.065,.07,.04),warm,'Luminaires')
for x in (.5,7.3,14.5):
 b.box('Applique arriere',(x,13.02,3.2),(.08,.12,.14),dark,'Luminaires');b.box('Diffuseur arriere',(x,13.1,3.15),(.05,.03,.06),warm,'Luminaires')
for x in (1.2,8.4,14.4):
 b.rod('Descente eau pluviale',(x,13.08,.3),(x,13.08,7.1),.025,white,'Tuyaux')
 for z in (1,3,5,6.8):b.box('Collier descente',(x,13.06,z),(.08,.08,.035),steel,'Tuyaux')
b.box('Coffret service',(10.5,13.05,2.4),(.32,.15,.4),white,'Service')
b.box('Socle batiment',(5.55,6.6,.02),(21.2,15.2,.2),stone,'Socle')
b.box('Plancher pergola',(-2.15,3.25,.24),(4.7,7.1,.22),stone,'Socle')
# Batch identical Solidify surfaces before export.
for group,obs in list(b.groups.items()):
 if len(obs)<2 or not all(len(o.modifiers)==1 and o.modifiers[0].type=='SOLIDIFY' for o in obs):continue
 if len({(o.modifiers[0].thickness,o.modifiers[0].offset) for o in obs})!=1:continue
 bpy.ops.object.select_all(action='DESELECT')
 for o in obs:o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();b.groups[group]=[bpy.context.object]
b.checks=[dict(name='vitrine_percee',origin=[5,-1,2],direction=[0,1,0],length=2,hit=False),dict(name='pilier_solide',origin=[.1,-1,2],direction=[0,1,0],length=2,hit=True)]
b.export([21.2,15.2,11.0],dict(direction=(1,-1.8,.50),detail=(8,0,2.5),detail_width=15),'Michwate Fes touche Claude: rounded stepped upper volumes, deep projecting timber fascia, pergola band, glazed corner room, cantilevered rooftop lookout.')
