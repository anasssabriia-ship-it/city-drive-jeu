"""Hotel Nassa V3 (2026-11-09, affinage Claude du build.py de Codex, l'utilisateur : « il est un peu nul, refais-le ou
refine-le au max ») d'après ~/Téléchargements/Planche architecturale de l'hôtel Nassa.png :
- la façade du grand bloc refaite comme la planche : bandeaux d'étage épais, fenêtres par paires enfoncées de 0,9 m
  derrière le nu des bandeaux, séparées par un aileron en coin (et sa gargouille), panneaux pleins au nu entre les paires,
  disposés en quinconce d'un étage à l'autre (Codex : fenêtres larges, joues peu profondes, façade plate) ;
- la végétation : les palmiers, araucarias et haies dessinés à la main (18 Mo, des « fougères ») remplacés par les
  modèles du jeu (pin de Norfolk, washingtonia, palmiers des Canaries, ixoras, haie basse) en copies liées dans un
  fichier à part : hotel_nassa_v3/jardin.glb (mêmes coordonnées) ;
- le reste (ailes à bandeaux bleus, arche, mur de pierre, ferronneries, balustres, toitures) : celui de Codex.
    blender -b --python tools/hotel_nassa/build_v3.py"""
import os, sys, math, random, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/custom_buildings')
sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from building_helper import Building
b=Building('hotel_nassa_v3'); random.seed(43)
# (2026-11-09, l'utilisateur : « collé d'un côté à la clôture de l'Hôtel Bellevue, de l'autre au commissariat, il faut
# l'élargir ») : EXT m de terrain de plus à droite (x), dont EXTB pour le grand bloc (plus de baies, même motif)
EXT=float(os.environ.get('NASSA_EXT','37.5')); EXTB=float(os.environ.get('NASSA_EXTB','30'))
def mat(n,c,r=.75,m=0):
    return b.mat(n,tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in c),r,m)
white=mat('Crepi blanc casse',(225,223,214)); cap=mat('Pierre claire',(211,210,199)); dark=mat('Joints et fonds',(42,49,49)); frame=mat('Aluminium gris',(130,150,153),.34,.65)
glass=mat('Vitrage bleu petrol',(46,83,96),.19,.38); curtain=mat('Rideaux bleu gris',(80,113,123)); blue=mat('Bandeaux bleu',(16,111,172)); roof=mat('Etancheite gravillon',(149,145,133)); paving=mat('Dalles trottoir',(167,156,141)); terra=mat('Allees terre cuite',(164,111,81)); soil=mat('Terre',(71,58,35)); gold=mat('Lettres dorees',(235,184,53),.38,.4); sand=mat('Pierre entree',(206,181,133)); iron=mat('Ferronnerie ivoire',(220,222,210),.46,.35); bark=mat('Ecorce',(110,84,54)); green=[mat('Feuillage '+str(i),c) for i,c in enumerate([(47,80,24),(68,101,30),(91,121,39),(112,133,46)])]; flower=[mat('Fleurs '+str(i),c) for i,c in enumerate([(183,40,72),(231,92,123),(235,204,89)])]
for m,strength in ((white,.18),(paving,.38),(roof,.25),(sand,.25)):
    tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(ROOT/'assets/textures/pbr/concrete034_n.jpg'),check_existing=True);tex.image.colorspace_settings.name='Non-Color';tex.image.pack()
    norm=m.node_tree.nodes.new('ShaderNodeNormalMap');norm.inputs['Strength'].default_value=strength;m.node_tree.links.new(tex.outputs['Color'],norm.inputs['Color']);m.node_tree.links.new(norm.outputs['Normal'],m.node_tree.nodes['Principled BSDF'].inputs['Normal'])
def box(n,l,d,m=white,g='Architecture',bevel=0):return b.box(n,l,d,m,g,bevel)
def rod(n,a,c,r,m=iron,g='Ferronnerie',s=8):return b.rod(n,a,c,r,m,g,s)
def line(n,pts,r,m,g='Ferronnerie',s=5):
    for a,c in zip(pts,pts[1:]):rod(n,a,c,r,m,g,s)
def sphere(n,loc,scale,m,g='Jardin',segments=10,rings=6):
    verts=[];faces=[]
    # no collapsed pole quads
    verts.append((loc[0],loc[1],loc[2]+scale[2]))
    for j in range(1,rings):
        t=math.pi*j/rings
        for i in range(segments):
            a=math.tau*i/segments;verts.append((loc[0]+scale[0]*math.sin(t)*math.cos(a),loc[1]+scale[1]*math.sin(t)*math.sin(a),loc[2]+scale[2]*math.cos(t)))
    bottom=len(verts);verts.append((loc[0],loc[1],loc[2]-scale[2]))
    for i in range(segments):faces.append((0,1+i,1+(i+1)%segments))
    for j in range(rings-2):
        for i in range(segments):
            k=1+j*segments;faces.append((k+i,k+segments+i,k+segments+(i+1)%segments,k+(i+1)%segments))
    for i in range(segments):faces.append((bottom,1+(rings-2)*segments+(i+1)%segments,1+(rings-2)*segments+i))
    ob=b.mesh(n,verts,faces,m,g)
    for p in ob.data.polygons:p.use_smooth=True
    return ob
# Ground and tiled pedestrian edge. Estimated dimensions, no survey supplied.
box('Socle',( -2+EXT/2,9,.08),(60+EXT,38,.16),paving,'Sol')
box('Cour terre cuite',(-2+EXT/2,9,.19),(57+EXT,35,.12),terra,'Sol')
for x in range(-32,29):box('Joint trottoir',(x,-9.2,.165),(.012,1.6,.008),dark,'Joints')
for y in (-9.9,-9.1,-8.3):box('Joint longitudinal',(-2,y,.165),(60,.012,.008),dark,'Joints')
box('Bordure',(-2,-10,.12),(60,.18,.24),cap,'Sol')
# Main block (V3): the sheet's facade — thick floor bands, paired windows recessed 0.9 m, wedge fins between the pair,
# flush blank panels between pairs, staggered floor to floor.
# (2026-11-09, l'utilisateur : « vu de côté il n'y a que 3 fenêtres, il doit en avoir 5 ») : grand bloc plus profond
# (NASSA_BACK, 15,5 -> 22 : 18 m de côté), 5 fenêtres par étage sur les côtés, cage d'escalier repoussée derrière
left,right=-12,27+EXTB; front,back=4,float(os.environ.get('NASSA_BACK','22')); MC,ML=7.5+EXTB/2,39+EXTB
MY,DY=(front+back)/2,back-front; NSIDE=int(os.environ.get('NASSA_NSIDE','5'))
box('Dalle rez de chaussee',(MC,MY,.3),(ML,DY,.2),cap)
centers=[-10.5+i*3 for i in range(13)]
FF,GG=3.45,4.35                       # (band / panel face, recessed glazing plane)
W_=right-left
box('Mur du fond des baies',(MC,GG+.18,9.25),(W_,.36,11.7),white,'Facade principale')
ZS=[4.0+k*2.8 for k in range(4)]
box('Bandeau socle',(MC,(FF+GG)/2,3.7),(W_+.2,GG-FF,.6),white,'Bandeaux')
for z in ZS:
    top=15.1 if z==ZS[-1] else z+2.8
    box('Bandeau etage',(MC,(FF+GG)/2,(z+1.75+top)/2),(W_+.2,GG-FF,top-z-1.75),white,'Bandeaux')
for xe in (left-.05,right+.05):box('Retour de facade',(xe,(FF+GG)/2,9.25),(.2,GG-FF,11.7),white,'Facade principale')
P_=W_/round(W_/4.875)
def baie(x0,x1,z):
    w=x1-x0;cx=(x0+x1)/2
    box('Cadre fenetre',(cx,GG-.04,z+.88),(w,.06,1.5),frame,'Huisseries')
    box('Vitrage',(cx,GG-.075,z+.88),(w-.12,.02,1.38),glass,'Vitrages')
    box('Meneau',(cx,GG-.09,z+.88),(.045,.03,1.38),frame,'Huisseries')
    for dx in (-w/2+.2,w/2-.2):box('Rideau',(cx+dx,GG-.088,z+.88),(.3,.012,1.3),curtain,'Rideaux')
    box('Appui',(cx,GG-.25,z+.11),(w,.42,.08),cap,'Joues de fenetres')
for k,z in enumerate(ZS):
    o=(k%2)*P_/2
    pieces=[]
    for n in range(-1,round(W_/P_)+1):
        b0=left+o+n*P_
        pieces+= [('panneau',b0,b0+2.0),('baie',b0+2.0,b0+3.2),('aileron',b0+3.2,b0+3.55),('baie',b0+3.55,b0+P_)]
    for kind,x0,x1 in pieces:
        x0c,x1c=max(x0,left),min(x1,right)
        if x1c-x0c<.05:continue
        if kind=='baie' and x1c-x0c<.6:kind='panneau'
        if kind=='panneau':                   # (en saillie de 0,16 m sur les bandeaux, joints d'ombre autour, comme la planche)
            box('Panneau plein',((x0c+x1c)/2,(FF-.16+GG)/2,z+.875),(x1c-x0c-.08,GG-FF+.16,1.67),white,'Trumeaux facade')
            box('Joint panneau',((x0c+x1c)/2,FF+.03,z+.875),(x1c-x0c,.04,1.75),dark,'Joues de fenetres')
        elif kind=='baie':
            baie(x0c+.04,x1c-.04,z)
            box('Linteau baie',((x0c+x1c)/2,(FF+GG)/2,z+1.68),(x1c-x0c,GG-FF,.14),white,'Joues de fenetres')
        else:
            cx=(x0c+x1c)/2
            b.mesh('Aileron en coin',[(cx-.07,FF+.12,z),(cx+.07,FF+.12,z),(cx+.18,GG,z),(cx-.18,GG,z),(cx-.07,FF+.12,z+1.75),(cx+.07,FF+.12,z+1.75),(cx+.18,GG,z+1.75),(cx-.18,GG,z+1.75)],
                   [(0,1,5,4),(1,2,6,5),(3,0,4,7),(4,5,6,7),(0,3,2,1)],white,'Joues de fenetres')
            box('Gargouille',(cx,FF-.08,z-.12),(.13,.22,.12),cap,'Joues de fenetres')
            box('Trou gargouille',(cx,FF-.19,z-.14),(.07,.01,.06),dark,'Joues de fenetres')
# Ground floor wall with actual openings.
groundholes=[(x-.95,x+.95,.85,2.55) for x in centers]
b.wall('X',4.25,left,right,.3,3.4,groundholes,white,.30,'Rez de chaussee')
for x in centers:b.window('RDC','X',4.25,x-.95,x+.95,.85,2.55,frame,glass)
# Rear and side window openings, interpreted from rear view.
for fixed,axis,a,c,n in [(back-.15,'X',left,right,round(ML/3)),(-11.85,'Y',4.6,back-.3,NSIDE),(26.85+EXTB,'Y',4.6,back-.3,NSIDE)]:
    hh=[]
    for f in range(5):
        z=.95+f*2.8
        for j in range(n):
            x=a+(j+.5)*(c-a)/n;hh.append((x-.65,x+.65,z,z+1.4))
    b.wall(axis,fixed,a,c,.3,15.1,hh,white,.3,'Facades secondaires')
    for aa,cc,z,zz in hh:b.window('Arriere','X' if axis=='X' else 'Y',fixed,aa,cc,z,zz,frame,glass,1 if fixed>0 else -1)
box('Toiture principale',(MC,MY,15.04),(ML,DY,.24),roof,'Toitures')
for y in (4.1,back-.1):box('Acrotere',(MC,y,15.32),(ML,.22,.55),white,'Toitures');box('Couvertine',(MC,y,15.61),(ML+.1,.30,.055),cap,'Toitures')
for x in (-11.9,26.9+EXTB):box('Acrotere',(x,MY,15.32),(.22,DY-.2,.55),white,'Toitures')
box('Edicule ascenseur',(-6,11.2,16.65),(4.7,4.1,3.1),white,'Toitures')
# Secondary wing with blue horizontal bands and linked lower annex.
def wing(cx,cy,w,d,h,floors):
    for yy,out in ((cy-d/2,-1),(cy+d/2,1)):
        hs=[]
        for f in range(floors):
            z=1.1+f*2.9
            for i in range(4):
                x=cx-w/2+(i+.5)*w/4;hs.append((x-w/8+.18,x+w/8-.18,z,z+1.25))
        b.wall('X',yy,cx-w/2,cx+w/2,.3,h,hs,white,.3,'Aile secondaire')
        for a,c,z,zz in hs:b.window('Aile','X',yy,a,c,z,zz,frame,glass,out)
        for f in range(1,floors):box('Bande bleue',(cx,yy+out*.16,f*2.9+.25),(w-.3,.035,.55),blue,'Bandeaux bleus')
    for xx in (cx-w/2,cx+w/2):
        hs=[(cy-1.8,cy+1.8,1.1+f*2.9,2.35+f*2.9) for f in range(floors)]
        b.wall('Y',xx,cy-d/2,cy+d/2,.3,h,hs,white,.3,'Aile secondaire')
        for a,c,z,zz in hs:b.window('Aile cote','Y',xx,a,c,z,zz,frame,glass,-1 if xx<cx else 1)
    box('Toit annexe',(cx,cy,h),(w,d,.2),roof,'Toitures')
    for y in (cy-d/2,cy+d/2):box('Acrotere annexe',(cx,y,h+.25),(w,.2,.5),white,'Toitures')
    for x in (cx-w/2,cx+w/2):box('Acrotere annexe',(x,cy,h+.25),(.2,d,.5),white,'Toitures')
wing(-23,13,10,18,10,3);wing(-17,22,12,7,7,2)
# Rear glazed stair tower.
SB=back-15.5                                     # (cage d'escalier repoussée avec le fond du bloc)
box('Cage escalier',(-10.4,17+SB,7.8),(3,3,15),white,'Escalier arriere')
box('Verriere cage',(-10.4,18.53+SB,7.9),(2.5,.04,13.8),glass,'Escalier arriere')
for z in range(1,15):box('Traverse verriere',(-10.4,18.57+SB,z),(2.55,.07,.045),frame,'Escalier arriere')
for x in (-11.65,-10.4,-9.15):box('Montant verriere',(x,18.57+SB,7.9),(.05,.07,13.8),frame,'Escalier arriere')
# Entrance arch: a true open semicircular passage, stepped approach.
cx=-20; y=-6; radius=1.6; spring=3.1; top=6.5
for x in (cx-2.05,cx+2.05):box('Pilier portail',(x,y,3.35),(.9,1.1,6.1),sand,'Entree',.035)
verts=[];faces=[]
for i in range(33):
    xx=-radius+2*radius*i/32; zz=spring+math.sqrt(max(0,radius*radius-xx*xx))
    verts.extend([(cx+xx,y-.55,zz),(cx+xx,y-.55,top),(cx+xx,y+.55,zz),(cx+xx,y+.55,top)])
for i in range(32):
    a=i*4;c=a+4;faces.extend([(a,c,c+1,a+1),(a+2,a+3,c+3,c+2),(a,a+2,c+2,c),(a+1,c+1,c+3,a+3)])
faces.extend([(0,1,3,2),(128,130,131,129)])
b.mesh('Voute ouverte',verts,faces,sand,'Entree')
# Dark inner lining emphasizes depth without blocking the opening.
arc=[(cx+radius*math.cos(math.pi*i/32),y-.57,spring+radius*math.sin(math.pi*i/32)) for i in range(33)]
line('Bord arche',arc,.055,dark,'Entree',6)
for i in range(6):box('Marche entree',(cx,-7.5+i*.38,.24+(i+1)*.07),(3.12,.40,(i+1)*.14),terra,'Entree')
box('Palier entree',(cx,-3.5,1.0),(3.2,4,.18),terra,'Entree')
box('Fond enseigne',(cx,y-.61,5.65),(3.9,.14,1.48),dark,'Enseigne',.025)
for z in (4.91,6.39):box('Cadre enseigne',(cx,y-.70,z),(3.94,.05,.045),gold,'Enseigne')
b.text('HOTEL','HOTEL',(cx,y-.71,6.08),.29,gold)
b.text('NASSA','NASSA',(cx,y-.71,5.58),.70,gold)
b.text('Signature','CASABLANCA',(cx,y-.71,5.13),.13,cap)
# Dressed sandstone adjacent to portal.
box('Mur pierre entree',(-24.1,-6,1.75),(3.9,.65,3.0),sand,'Entree')
for row in range(6):
    z=.35+row*.48
    box('Joint pierre horizontal',(-24.1,-6.33,z),(3.9,.015,.016),paving,'Entree')
    for i in range(5):box('Joint pierre vertical',(-25.9+i*.85+(row%2)*.36,-6.34,z+.23),(.014,.015,.46),paving,'Entree')
box('Porte service',(-24.3,-6.36,1.5),(1.0,.05,2.2),frame,'Entree')
rod('Poignee',(-24,-6.43,1.2),(-24,-6.43,1.5),.025)
# Fence panels with turned balusters and ornate steel scrollwork.
def baluster(x,y):                       # (V3 : posés sur le muret plein, jusqu'à la main courante à 1,86 m)
    profile=[(1.1,.08),(1.15,.10),(1.2,.06),(1.27,.055),(1.38,.12),(1.46,.13),(1.56,.08),(1.67,.055),(1.78,.065),(1.84,.1)]
    vv=[(x+r*math.cos(i*math.tau/8),y+r*math.sin(i*math.tau/8),z) for z,r in profile for i in range(8)]
    ff=[]
    for j in range(len(profile)-1):
        for i in range(8):a=j*8+i;c=j*8+(i+1)%8;ff.append((a,c,c+8,a+8))
    b.mesh('Balustre tourne',vv,ff,white,'Balustrades')
fence_posts=set()
def fence(a,c,y,ornate=False):
    mid=(a+c)/2;w=c-a
    if not ornate:box('Soubassement cloture',(mid,y,.55),(w,.3,1.1),white,'Cloture')   # (V3 : muret plein sous la balustrade)
    if ornate:                                   # (V3) the sheet's wrought-iron gates: tall white panels, art-nouveau
        Z0,Z1=.14,2.42                            # fans up and down, a rosette per module, rows of small C-scrolls
        for z in (Z0,Z1,Z1-.36,Z0+.3):rod('Cadre portail',(a+.14,y,z),(c-.14,y,z),.032)
        for x in (a+.14,c-.14):rod('Cadre portail',(x,y,Z0),(x,y,Z1),.032)
        n=max(2,round((w-.28)/.27))
        for i in range(1,n):
            x=a+.14+i*(w-.28)/n;rod('Barreau portail',(x,y,Z0+.3),(x,y,Z1-.36),.014)
        for zz in (Z1-.18,Z0+.15):                # (the bands of C-scrolls)
            for i in range(n):
                x=a+.14+(i+.5)*(w-.28)/n
                line('Volute portail',[(x+.075*math.cos(t),y,zz+.075*math.sin(t)) for t in [j*math.tau/12+.6 for j in range(11)]],.011,iron,s=4)
        m=max(1,round((w-.28)/1.45))
        for k in range(m):
            mx=a+.14+(k+.5)*(w-.28)/m;mw=(w-.28)/m
            for zc,sg in ((Z1-.55,-1),(Z0+.48,1)):  # (a fan: rays from its foot, opening away from the middle)
                for r_ in range(7):
                    t=math.radians(-55+r_*110/6)
                    rod('Eventail portail',(mx,y,zc),(mx+math.sin(t)*mw*.32,y,zc-sg*math.cos(t)*.55),.012)
                line('Arc eventail',[(mx+math.sin(math.radians(-55+j*110/12))*mw*.32,y,zc-sg*math.cos(math.radians(-55+j*110/12))*.55) for j in range(13)],.012,iron,s=4)
            zr=(Z0+Z1)/2
            line('Rosace portail',[(mx+.17*math.cos(t),y,zr+.17*math.sin(t)) for t in [j*math.tau/16 for j in range(17)]],.013,iron,s=4)
            for q in range(4):
                aq=q*math.pi/2+math.pi/4;cx_=mx+.24*math.cos(aq);cz_=zr+.24*math.sin(aq)
                line('Feuille rosace',[(cx_+.08*math.cos(t),y,cz_+.08*math.sin(t)) for t in [j*math.tau/10 for j in range(11)]],.01,iron,s=4)
    else:
        box('Main courante',(mid,y,1.92),(w,.40,.13),cap,'Balustrades',.025)
        for i in range(max(1,int(w/.34))):baluster(a+.18+i*.34,y)
    for x in (a,c):
        if (round(x,4),round(y,4)) in fence_posts:continue
        fence_posts.add((round(x,4),round(y,4)))
        box('Pilastre cloture',(x,y,1.33),(.46,.46,2.66),white,'Cloture')          # (V3 : les gros piliers de la planche)
        box('Chapeau pilastre',(x,y,2.72),(.58,.58,.12),cap,'Cloture',.025)
_fx=[-16.9]+[-12+6*i for i in range(int((39.5+EXT)//6)+1)]
if _fx[-1]<27.5+EXT-1:_fx.append(27.5+EXT)
else:_fx[-1]=27.5+EXT
for i,(a,c) in enumerate(zip(_fx,_fx[1:])):fence(a,c,-7.8,i%2==0)
fence(-30,-26.1,-7.8,True)
# Left perimeter reuses identical panel geometry rotated around the corner.
prior={o for o in bpy.context.scene.objects}
for i in range(6):fence(-7.8+i*5.5,-7.8+(i+1)*5.5,0,i%2==0)
bpy.context.view_layer.update()
for ob in set(bpy.context.scene.objects)-prior:
    from mathutils import Matrix
    # map (x,y,z) -> (-30-y,x,z)
    ob.matrix_world=Matrix.Translation(Vector((-30,0,0)))@Matrix.Rotation(math.pi/2,4,'Z')@ob.matrix_world
# (2026-11-09, l'utilisateur, trait jaune : « continuer sa clôture et la coller au commissariat ») : la clôture repart en
# retour au bout du terrain (x = 27,5 + EXT) jusqu'à la façade du commissariat, en retrait de 13 m (y 5,4 en repère
# de l'hôtel) ; même mapping que le côté gauche, (x, y) -> (X - y, x)
XR, YC = 27.5 + EXT, float(os.environ.get('NASSA_YCOMM', '5.4'))
prior = {o for o in bpy.context.scene.objects}
_ry = [-7.8 + k * (YC + 7.8) / 3 for k in range(4)]
for i, (a_, c_) in enumerate(zip(_ry, _ry[1:])): fence(a_, c_, .0013, i % 2 == 1)
bpy.context.view_layer.update()
from mathutils import Matrix
for ob in set(bpy.context.scene.objects) - prior:
    ob.matrix_world = Matrix.Translation(Vector((XR, 0, 0))) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ ob.matrix_world
# Lamps and flag poles.
for x,y in [(-17,-7.8),(-30,-2),(-30,8),(-30,19),(-4,-7.8),(12,-7.8),(27,-7.8),(-16,-4),(27+EXTB/2,-7.8),(27+EXT,-7.8)]:
    rod('Lampadaire',(x,y,.3),(x,y,3.2),.055,frame,'Lampadaires',10)
    sphere('Globe opalin',(x,y,3.38),(.26,.26,.26),white,'Lampadaires',12,8)
for x in (-28.5,-27,-25.5):rod('Mat drapeau',(x,-2,.3),(x,-2,11),.045,frame,'Mats',10)
# Plant geometry: individual feather leaflets, no flat opaque cards.
def palm(x,y,h,r):
    rod('Tronc palmier',(x,y,.3),(x+.10,y,h),.18 if h<5 else .25,bark,'Palmiers',10)
    for z in [ .4+j*.24 for j in range(int(h/.24))]:
        rod('Anneau ecorce',(x+.10*z/h,y,z),(x+.10*z/h,y,z+.07),.20 if h<5 else .28,bark,'Palmiers',8)
    for k in range(21):
        a=k*math.tau/21+random.random()*.2;d=Vector((math.cos(a),math.sin(a),0));side=Vector((-d.y,d.x,0));origin=Vector((x+.1,y,h))
        def pt(t):return origin+d*(r*t)+Vector((0,0,r*(1.1*t-1.25*t*t)+(.65 if k%3==0 else 0)*math.sin(math.pi*t)))
        line('Nervure palme',[pt(j/8) for j in range(9)],.014,green[2],'Palmiers',5)
        verts=[];faces=[]
        for j in range(1,27):
            t=j/28;p=pt(t);length=r*.33*math.sin(math.pi*t)**.65
            for s in (-1,1):
                tip=p+side*s*length+d*(r*.13)+Vector((0,0,-length*.35));base=len(verts)
                verts.extend([tuple(p-d*.075),tuple(p+Vector((0,0,.035))),tuple(tip),tuple(p+d*.075)])
                faces.extend([(base,base+1,base+2),(base+1,base+3,base+2)])
        b.mesh('Folioles palme',verts,faces,green[k%4],'Palmiers')
def pine(x,y,h):
    rod('Tronc araucaria',(x,y,.3),(x,y,h),.14,bark,'Araucarias',9)
    for level in range(8):
        z=2+level*(h-2)/8;r=(h-z)*.30+.35
        for k in range(7):
            a=k*math.tau/7+level*.5;end=(x+r*math.cos(a),y+r*math.sin(a),z+.35)
            rod('Branche araucaria',(x,y,z),end,.035,bark,'Araucarias',6)
            for j in range(1,7):
                t=j/6;xx=x+r*t*math.cos(a);yy=y+r*t*math.sin(a)
                # Layered tapered sprays rather than spherical foliage clumps.
                vv=[];ff=[]
                for q in range(7):
                    aa=a+(q-3)*.36; origin=Vector((xx,yy,z+.35*t)); direction=Vector((math.cos(aa),math.sin(aa),.3)); perpendicular=Vector((-math.sin(aa),math.cos(aa),0)); length=.46 if q%2 else .64
                    for needle in range(6):
                        base=origin+direction*(needle*length/6); width=.17*(1-needle/8)
                        for side in (-1,1):
                            tip=base+direction*.15+perpendicular*side*width+Vector((0,0,.13));idx=len(vv)
                            vv.extend([tuple(base-direction*.035),tuple(base+direction*.045),tuple(tip)]);ff.append((idx,idx+1,idx+2))
                b.mesh('Aiguilles araucaria',vv,ff,green[(j+k)%3],'Araucarias')
def bed(x,y,rx,ry):
    # elliptical curb made of low segmented rods and soil inset
    sphere('Massif terre',(x,y,.27),(rx,ry,.12),soil,'Massifs',24,4)
    pts=[(x+rx*math.cos(j*math.tau/32),y+ry*math.sin(j*math.tau/32),.37) for j in range(33)]
    line('Bordure massif',pts,.09,cap,'Massifs',6)
JARDIN=[]
for x in [-9,-2,5,12,20,26]+[26+7*k for k in range(1,int(EXTB//7)+1)]:
    bed(x,-2.1,1.6,1.35);JARDIN.append(('palmier_canaries_petit',x,-2.1,2.8+random.random()*.6))
for x,y,h in [(-15,-1,13),(-27,2,6.5),(-28,17,8),(-14,18,11),(27+EXTB+3,1,9),(27+EXTB+4.5,12,11),(27+EXTB+3,22,8)]:bed(x,y,1.25,1.25);JARDIN.append(('palm_la',x,y,h))
for x,y,h in [(-13,0,13.5),(-10,1,15),(-16,14,12.5)]:JARDIN.append(('pin_norfolk',x,y,h))
for x in range(-16,int(28+EXT),2):JARDIN.append(('haie_basse',x+.5,-6.2,1.2))
for x in range(-15,int(28+EXT),4):JARDIN.append(('ixora',x+.2,-5.6,1.3))
# Rooftop mechanical details, grilles and downpipes.
for x,y,z in [(5,11,15.2),(18,12,15.2),(-23,17,10.2)]:
    box('Groupe climatisation',(x,y,z+.45),(1.7,1.1,.8),cap,'Equipements')
    box('Grille clim',(x,y-.56,z+.45),(1.4,.025,.58),dark,'Equipements')
    for i in range(13):box('Lame clim',(x-.65+i*.11,y-.59,z+.45),(.025,.025,.56),frame,'Equipements')
    rod('Ventilateur',(x,y,z+.86),(x,y,z+.88),.38,dark,'Equipements',20)
for x in (-11.5,26.5+EXTB):rod('Descente pluviale',(x,back+.1,.4),(x,back+.1,15.3),.065,cap,'Equipements',10)
box('Grille edicule',(-6,9.12,17.5),(1,.03,.5),dark,'Equipements')
for j in range(6):box('Lame edicule',(-6,9.08,17.3+j*.075),(1,.04,.025),frame,'Equipements')
# Metadata before grouping/export.
( b.out/'reconstruction.json').write_text(json.dumps({'reference':'Planche architecturale de l’hôtel Nassa.png','dimensions_estimated':True,'main_block_m':[39,11.5,15.6],'site_m':[60,38],'main_front_bedroom_rows':4,'main_front_pattern':'paired recessed windows, wedge fins, staggered blank panels (V3)','not_surveyed':['absolute dimensions','rear layout','interior rooms','plant species and fine ornament'],'placement':'standalone asset; not placed in game'},indent=2,ensure_ascii=False))
# Evaluate bevels together, preserving geometry while avoiding repeated scene evaluation.
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
applied=[]
for ob in bpy.context.scene.objects:
    if ob.type=='MESH' and ob.modifiers:
        ev=ob.evaluated_get(deps)
        me=ev.to_mesh(preserve_all_data_layers=True,depsgraph=deps)
        applied.append((ob,me.copy()))
        ev.to_mesh_clear()
for ob,me in applied:
    ob.modifiers.clear();ob.data=me
bpy.context.view_layer.update()
b.export([60+EXT,38,18.2],['perspective','facade','aerial','rear','entrance'],'Hôtel Nassa V3 : façade du grand bloc comme la planche (bandeaux épais, fenêtres par paires enfoncées, ailerons en coin, panneaux en quinconce), ailes à bandeaux bleus, arche, ferronneries, balustres, toiture ; végétation du jeu dans jardin.glb.')

# --- the garden: the game's plant models as linked copies, in their own file (same coordinates) ---------------------
for o in list(bpy.data.objects):bpy.data.objects.remove(o)
SRC={}
for kind in {k for k,*_ in JARDIN}:
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/plants'/(kind+'.glb')))
    obs=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
    for o in bpy.data.objects:o.select_set(o in obs)
    bpy.context.view_layer.objects.active=obs[0]
    if len(obs)>1:bpy.ops.object.join()
    src=bpy.context.view_layer.objects.active;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    for o in [o for o in bpy.data.objects if o not in before and o is not src]:bpy.data.objects.remove(o)
    zs=[v.co.z for v in src.data.vertices];xs=[v.co.x for v in src.data.vertices];ys=[v.co.y for v in src.data.vertices]
    src.data.transform(__import__('mathutils').Matrix.Translation((-(min(xs)+max(xs))/2,-(min(ys)+max(ys))/2,-min(zs))))
    SRC[kind]=(src.data,max(zs)-min(zs));bpy.data.objects.remove(src)
for i,(kind,x,y,h) in enumerate(JARDIN):
    me,hh=SRC[kind];o=bpy.data.objects.new(kind+'_'+str(i),me);bpy.context.collection.objects.link(o)
    s_=h/hh;o.scale=(s_,s_,s_);o.location=(x,y,.3);o.rotation_euler=(0,0,random.random()*6.283)
for o in bpy.data.objects:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(b.out/'jardin.glb'),export_format='GLB',use_selection=True,export_image_format='JPEG')
print('JARDIN',len(JARDIN),os.path.getsize(b.out/'jardin.glb')//1024,'ko',flush=True)

