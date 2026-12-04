"""Façade AEFE, décor extérieur indépendant en mètres. L'arrière est interprété."""
from pathlib import Path
import math
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/facade_kit'))
from kit import Kit
OUT=ROOT/'assets/facade_aefe'
k=Kit('Façade scolaire AEFE')
colors={
    'Béton blanc':(.87,.86,.81),'Bandeau blanc':(.96,.95,.89),'Sous-face':(.53,.50,.42),
    'Pierre claire':(.74,.50,.28),'Joint sable':(.45,.32,.20),'Bleu portail':(.013,.127,.48),
    'Aluminium':(.40,.44,.47),'Anthracite':(.055,.067,.071),'Grillage gris':(.55,.59,.56),
    'Toiture':(.49,.50,.46),'Dallage':(.50,.45,.39),'Joint dallage':(.35,.33,.31),
    'Bordure rouge':(.61,.055,.025),'Asphalte':(.093,.099,.108),
    'Toile écrue':(.90,.73,.47),'Feston':(.97,.84,.59),'Assise ocre':(.54,.18,.040),
    'Végétation basse':(.13,.21,.067),'Lumière':(.98,.94,.79),'Laque bleue':(.012,.065,.30),
    'Store perle':(.57,.65,.66),'Store bleu':(.17,.33,.46)
}
for n,c in colors.items():
    metal={'Aluminium':.78,'Grillage gris':.40,'Anthracite':.39,'Bleu portail':.38}.get(n,0)
    k.couleur(n,c,.34 if metal else .74,metal=metal)
for n,c in [('Verre ardoise',(.055,.114,.166)),('Verre ciel',(.095,.198,.267)),('Verre nuit',(.037,.081,.109)),('Verre hall',(.079,.141,.129))]:
    k.verre(n,c)
for n,file,scale in [('Calcaire doré','pierre.jpg',(9.2,2.4)),('Crépi','crepi.jpg',(2.5,1.15)),('Pierre de parement','pilier.jpg',(1.55,5.9)),
                     ('Écusson AEFE','plaque.png',None),('Maroc','maroc.png',None),('Europe','europe.png',None),('France','france.png',None)]:
    k.image(n,str(OUT/'textures'/file),.86)
    k.echelle[n]=scale
F=(1,0)
def box(x0,x1,y0,y1,z0,z1,mat):
    k.boite((0,0),F,x0,z0,x1,z1,-y1,-y0,mat)
def tube(p,q,r,mat,n=10,r2=None):
    a,b=Vector(p),Vector(q);v=(b-a).normalized()
    x=v.cross(Vector((1,0,0)) if abs(v.x)<.8 else Vector((0,1,0))).normalized()
    y=v.cross(x)
    ring=[math.cos(i*math.tau/n)*x+math.sin(i*math.tau/n)*y for i in range(n)]
    rr=r if r2 is None else r2
    for i,axis in enumerate(ring):
        nex=ring[(i+1)%n]
        face=[a+axis*r,a+nex*r,b+nex*rr]
        if rr:face.append(b+axis*rr)
        k.face(face,mat)
    if rr:k.face([b+axis*rr for axis in ring],mat)
    k.face([a+axis*r for axis in reversed(ring)],mat)
def prism(poly,z0,z1,mat):
    k.prisme(poly,z0,z1,mat,bas=True)
def finalize(name):
    bmesh.ops.remove_doubles(k.bm,verts=k.bm.verts,dist=.00008)
    k.bm.to_mesh(k.me);k.bm.free()
    obj=bpy.data.objects.new(name,k.me);bpy.context.scene.collection.objects.link(obj)
    return obj

# The school block is oblique to the street. Each strip of glazing sits behind the white reveals.
slope=-.23
along=Vector((1,slope)).normalized(); normal_out=Vector((along.y,-along.x))
def facade_point(u,w=0):
    return tuple(Vector((-16,14))+along*u+normal_out*w)
def school_box(u0,u1,w0,w1,z0,z1,mat):
    k.boite(facade_point(0),along,u0,z0,u1,z1,w0,w1,mat)
def band(start,end,bottom,top,level):
    # Deep perimeter, transoms, a mix of blinds and naturally reflective panels.
    school_box(start,end,-.64,-.42,bottom,top,'Anthracite')
    columns=round((end-start)/1.30)
    for i in range(columns):
        a=start+(end-start)*i/columns;b=start+(end-start)*(i+1)/columns
        tint=['Verre ciel','Verre ardoise','Verre ardoise','Verre nuit','Verre ciel','Verre nuit'][(i*5+level)%6]
        k.quad(facade_point(0),along,a+.026,bottom+.04,b-.026,top-.045,-.405,tint)
        if (i*3+level)%13 in (0,1,3):
            drop=(top-bottom)*(.68 if i%2 else .92)
            k.quad(facade_point(0),along,a+.06,top-drop,b-.06,top-.07,-.397,'Store perle' if i%3 else 'Store bleu')
            for j in range(1,8):
                x=a+(b-a)*j/8
                k.quad(facade_point(0),along,x,top-drop,x+.012,top-.07,-.39,tint)
        school_box(a-.024,a+.024,-.42,-.29,bottom,top,'Aluminium')
    for z in (bottom,top-.075):school_box(start,end,-.47,.10,z,z+.075,'Bandeau blanc')
def wing(a,b,base,top,top_floor=False):
    cuts=[(base+1.41,top-.48)] if top_floor else [(base+.72,top-1.10),(top-.83,top-.26)]
    solid=base
    for level,(low,high) in enumerate(cuts):
        school_box(a,b,-.67,0,solid,low,'Béton blanc')
        band(a,b,low,high,level+int(base))
        solid=high
    school_box(a,b,-.67,.035,solid,top,'Béton blanc')
    k.quad(facade_point(b,-6.8),-along,0,base,b-a,top,0,'Crépi')
    for end,sign in ((a,-1),(b,1)):
        pts=[(*facade_point(end,w),z) for w,z in [(0,base),(-6.8,base),(-6.8,top),(0,top)]]
        k.face(pts if sign>0 else pts[::-1],'Béton blanc')
    upper=[(*facade_point(u,w),top) for u,w in [(a,0),(b,0),(b,-6.8),(a,-6.8)]]
    k.face(upper,'Toiture')
wing(0,40,.22,4.35)
wing(0,40,4.35,8.35)
wing(.28,32,8.35,11.58,True)
school_box(-.07,34.10,-7.0,.38,11.58,12.15,'Bandeau blanc')
for u in (.30,7.85,15.45,22.72,30.50):
    school_box(u,u+.36,-.22,.30,4.34,11.66,'Bandeau blanc')
for u in (31.7,32.45,33.20,33.95):
    school_box(u,u+.11,-6.8,.24,10.96,11.58,'Bandeau blanc')

# Street stage and broad paving joints. The paving and curb run across the model.
box(-16.5,16.5,-10.5,-4.21,-.12,.025,'Asphalte')
box(-16.5,16.5,-4.25,.50,-.01,.18,'Dallage')
box(-16.5,23,.5,22.2,.02,.15,'Dallage')
for i in range(38):
    a=-16.5+i*33/38
    box(a+.005,a+33/38-.005,-4.36,-4.10,.022,.205,'Bordure rouge' if i%2 else 'Bandeau blanc')
for i in range(28):
    x=-16.5+i*1.22
    box(x,x+.012,-4.09,.47,.1805,.182,'Joint dallage')
for y in (-3.64,-3.00,-2.36,-1.72,-1.08,-.44,.20):
    box(-16.5,16.5,y,y+.011,.1805,.182,'Joint dallage')
for x in (-12,-3.3,5.4,14.1):
    box(x,x+1.9,-6.57,-6.49,.025,.031,'Bandeau blanc')

# Street walls, decorative railings and the characteristic blue metalwork.
def railing(a,b):
    box(a,b,-.026,.047,3.54,3.60,'Aluminium')
    for z in [3.76,4.16,4.49,4.70]:
        box(a,b,-.008,.022,z,z+.021,'Grillage gris')
    n=round((b-a)/.153)
    for i in range(n):
        x=a+(i+.5)*(b-a)/n
        box(x-.011,x+.011,0,.022,3.60,4.49,'Grillage gris')
        tube((x,.01,4.48),(x,.105,4.71),.012,'Grillage gris',4)
        tube((x,.105,4.71),(x,.105,4.87),.012,'Grillage gris',4)
    for i in range(round((b-a)/1.88)+1):
        x=min(b-.025,a+i*1.88)
        box(x,x+.037,-.035,.051,3.55,4.72,'Aluminium')
for a,b in [(-16.5,-8.60),(3.66,16.5)]:
    box(a,b,0,.34,.18,1.71,'Calcaire doré')
    box(a,b,0,.34,1.71,3.57,'Crépi')
    box(a,b,-.016,.356,3.55,3.59,'Béton blanc')
    railing(a,b)
piers=[(-8.14,-7.48),(-5.0,-4.12),(-1.45,-.54),(2.62,3.66)]
for a,b in piers:
    box(a,b,-.095,.44,.18,3.58,'Pierre de parement')
    for i in range(1,8):
        z=.18+i*.435
        k.quad((0,0),F,a,z,b,z+.019,.096,'Joint sable')
    box(a-.018,b+.018,-.11,.45,3.55,3.61,'Pierre claire')
def grille(a,b,low):
    for x in (a,b-.072):
        box(x,x+.072,-.016,.080,low,3.55,'Bleu portail')
    for z in (low,3.44):
        box(a,b,-.016,.080,z,z+.10,'Bleu portail')
    n=max(2,round((b-a)/.135))
    for i in range(1,n):
        x=a+i*(b-a)/n
        box(x-.024,x+.024,.00,.051,low+.09,3.45,'Bleu portail')
for a,b in [(-8.60,-8.14),(-7.48,-5.0),(-.54,2.62)]:
    box(a,b,0,.33,.18,.87,'Pierre claire')
    grille(a,b,.87)
grille(-2.70,-1.45,.21)
# AEFE diamond panel stands proud of its blue backplate.
box(-12.72,-9.91,-.085,-.010,4.03,4.90,'Laque bleue')
cx=-10.89;cz=4.47;rx=1.28;rz=1.13
shape=[(cx-rx,cz),(cx,cz-rz),(cx+rx,cz),(cx,cz+rz)]
for i,p in enumerate(shape):
    q=shape[(i+1)%4]
    k.face([(p[0],-.15,p[1]),(q[0],-.15,q[1]),(q[0],-.07,q[1]),(p[0],-.07,p[1])],'Pierre claire')
k.face([(x,-.155,z) for x,z in shape],'Écusson AEFE',[(0,.50),(.5,0),(1,.5),(.5,1)])

# Rounded entrance canopy, aluminium posts and a shallow vestibule behind them.
def canopy():
    a,b=-8.0,2.57;front=.46;back=6.30;low=5.30;high=5.70;r=.16
    section=[(front+r,low),(back,low),(back,high),(front+r,high)]
    for j in range(1,8):
        t=math.pi*j/8
        section.append((front+r-r*math.sin(t),(low+high)/2+(high-low)/2*math.cos(t)))
    for i,(y,z) in enumerate(section):
        yy,zz=section[(i+1)%len(section)]
        k.face([(a,yy,zz),(b,yy,zz),(b,y,z),(a,y,z)],'Sous-face' if i==0 else 'Bandeau blanc')
    for x in (a,b):
        pts=[(x,y,z) for y,z in section]
        k.face(pts if x==b else pts[::-1],'Bandeau blanc')
canopy()
for x in (-5.18,-.00):
    for y in (1.45,3.88):
        tube((x,y,.18),(x,y,5.30),.132,'Aluminium',20)
        tube((x,y,5.14),(x,y,5.30),.19,'Aluminium',20)
for x in (-6.5,-3.6,-.7,1.30):
    for y in (2,4.50):
        tube((x,y,5.28),(x,y,5.302),.115,'Lumière',12)
box(-6.0,1.35,5.72,8.32,.19,5.34,'Sous-face')
for i in range(5):
    x=-5.66+i*1.28
    k.quad((0,5.72),F,x,.46,x+1.22,5.04,.02,'Verre hall')
    box(x-.027,x+.027,5.61,5.70,.45,5.05,'Aluminium')
for z in (2.54,3.19):
    box(-5.75,.78,5.56,5.71,z,z+.15,'Aluminium')
for i in range(3):
    box(-5.32,-1.42,.45+i*.35,5.65,.17,.22+i*.064,'Pierre claire')

# Sculpted flags hang from their finials. UVs follow the fabric folds and keep the emblems readable.
def flag(x,name,phase):
    y=2.58
    tube((x,y,.18),(x,y,7.80),.042,'Aluminium',12,.030)
    tube((x,y,7.79),(x,y,7.90),.075,'Aluminium',10,.04)
    def pt(s,t):
        width=.055+.78*t**.74
        return (x+width*(s-.45)+.11*math.sin(t*2.7+phase)*t,
                y-.052-t*(.11+.105*math.sin(s*9+phase+t*2.1)),
                7.72-2.16*t-.20*t**4*(1-abs(s-.63))-.10*t*math.sin(s*4.4+phase))
    nx,ny=14,18
    for j in range(ny):
        for i in range(nx):
            coords=[(i/nx,(j+1)/ny),((i+1)/nx,(j+1)/ny),((i+1)/nx,j/ny),(i/nx,j/ny)]
            k.face([pt(s,t) for s,t in coords],name,[(s,1-t) for s,t in coords])
for x,n,phase in [(4.82,'Maroc',.1),(6.09,'Europe',.7),(7.36,'France',.34)]:flag(x,n,phase)

# Café furniture and the sandstone-coloured scalloped parasol.
cx,cy=-5.48,-.77
tube((cx,cy,.19),(cx,cy,.235),.27,'Bandeau blanc',24)
tube((cx,cy,.22),(cx,cy,2.69),.024,'Aluminium',12)
tube((cx,cy,.97),(cx,cy,1.01),.48,'Bandeau blanc',28)
for sx in (cx-.80,cx+.80):
    box(sx-.20,sx+.20,cy-.16,cy+.18,.64,.70,'Assise ocre')
    box(sx-.20,sx+.20,cy+.155,cy+.20,.69,1.03,'Assise ocre')
    for dx in (-.165,.165):
        for dy in (-.13,.14): tube((sx+dx*1.2,cy+dy*1.32,.19),(sx+dx,cy+dy,.65),.017,'Anthracite',8)
for i in range(10):
    def canopy_pt(n,r,z):
        a=math.tau*n/10+.12
        return (cx+r*math.cos(a),cy+r*math.sin(a),z)
    a=canopy_pt(i,1.22,2.35);b=canopy_pt(i+1,1.22,2.35)
    k.face([a,b,(cx,cy,2.83)],'Toile écrue')
    for j in range(6):
        def hem(t):
            p=Vector(a).lerp(Vector(b),t)
            return tuple(p),tuple(p-Vector((0,0,.06+.06*math.sin(math.pi*t))))
        p,q=hem(j/6);r,s=hem((j+1)/6)
        k.face([p,q,s,r],'Feston')
for x in (-12.0,-9.65,-7.35,-4.95,-2.38,.05,2.65,5.15,7.65,10.15,12.65,15):
    tube((x,-3.85,.18),(x,-3.85,.236),.155,'Anthracite',14)
    tube((x,-3.85,.235),(x,-3.85,1.22),.112,'Anthracite',14,.101)
    tube((x,-3.85,1.20),(x,-3.85,1.255),.102,'Aluminium',14,.076)
# Fan palms have a pleated hand-shaped blade; its separate fingers hang from the fold.
k.image('Stipe',str(OUT/'textures/ecorce.jpg'),.89)
k.echelle['Stipe']=(1.1,2.4)
for name,c in [('Palme soleil',(.27,.39,.066)),('Palme verte',(.114,.23,.041)),
               ('Palme ombre',(.078,.158,.031)),('Palme sèche',(.34,.255,.112)),('Pétiole',(.29,.30,.095))]:
    k.couleur(name,c,.67)
def fan_palm(x,y,h,seed):
    rng=random.Random(seed)
    crown=Vector((x+.10,y,h))
    tube((x,y,.15),crown,.22,'Stipe',18,.155)
    for i in range(1,33):
        z=.15+(h-.15)*i/34
        tube((x+.10*i/34,y,z),(x+.10*i/34,y,z+.035),.22-.065*i/34+.009,'Pétiole',16)
    for i in range(34):
        a=i*2.39996+rng.uniform(-.24,.24)
        radial=Vector((math.cos(a),math.sin(a),0));side=Vector((-math.sin(a),math.cos(a),0))
        up=Vector((0,0,1))
        tilt=math.radians(rng.uniform(27,65) if i<15 else rng.uniform(-12,33))
        spine=radial*math.cos(tilt)+up*math.sin(tilt)
        base=crown+spine*rng.uniform(.65,1.10)+up*rng.uniform(-.31,.45)
        tube(crown,base,.037,'Pétiole',6,.022)
        length=rng.uniform(1.09,1.54);spread=rng.uniform(1.07,1.32)
        material='Palme sèche' if i>29 else ('Palme verte' if i%3 else 'Palme soleil')
        def finger(v,frac):
            angle=v*spread
            ray=spine*math.cos(angle)+side*math.sin(angle)
            drop=(.15 if tilt>.55 else .28)*frac**2
            return base+ray*length*frac-up*drop
        blades=16
        for n in range(blades):
            left=2*n/blades-1;right=2*(n+1)/blades-1;mid=(left+right)/2
            a1=finger(left,.66);b1=finger(right,.66)
            ridge=finger(mid,.80)+up*.06
            tip=finger(mid,rng.uniform(1.0,1.19))-up*rng.uniform(.25,.68)
            k.face([base,a1,ridge],material)
            k.face([base,ridge,b1],'Palme ombre' if i%4==0 else material)
            k.face([a1,tip,ridge],material);k.face([ridge,tip,b1],material)
fan_palm(-3.39,9.42,12.41,23)
fan_palm(15.58,3.5,11.44,12)
finalize('Architecture, mobilier, drapeaux et palmiers')

# Import only the detailed display mesh from the plant library. Repeated trees share mesh data.
def plant_library(name,placements,lod='lod0'):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/plants'/(name+'.glb')))
    imported=set(bpy.data.objects)-before
    meshes=[o for o in imported if o.type=='MESH' and o.name.lower().startswith(lod)]
    if not meshes:raise ValueError(name)
    if name=='urban_tree':
        for ob in meshes:
            for slot in ob.material_slots:
                old=slot.material
                is_leaf='treetop' in old.name
                label='Feuillage de rue' if is_leaf else 'Écorce'
                mat=bpy.data.materials.get(label)
                if mat is None:
                    mat=bpy.data.materials.new(label);mat.use_nodes=True
                    nodes=mat.node_tree.nodes;links=mat.node_tree.links
                    color=nodes.new('ShaderNodeTexImage')
                    color.image=bpy.data.images.load(str(OUT/'textures'/('feuilles.png' if is_leaf else 'ecorce.jpg')),check_existing=True)
                    bsdf=nodes.get('Principled BSDF')
                    links.new(color.outputs['Color'],bsdf.inputs['Base Color'])
                    bsdf.inputs['Roughness'].default_value=.84
                    if is_leaf:
                        cut=nodes.new('ShaderNodeMath');cut.operation='GREATER_THAN'
                        cut.inputs[1].default_value=.43
                        links.new(color.outputs['Alpha'],cut.inputs[0]);links.new(cut.outputs[0],bsdf.inputs['Alpha'])
                slot.material=mat
    source=[(o.data,o.matrix_world.copy()) for o in meshes]
    points=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box]
    low=Vector([min(p[i] for p in points) for i in range(3)])
    high=Vector([max(p[i] for p in points) for i in range(3)])
    anchor=Vector(((low.x+high.x)/2,(low.y+high.y)/2,low.z))
    for x,y,height,spread,angle in placements:
        scale=height/(high.z-low.z)
        transform=Matrix.Translation((x,y,.15))@Matrix.Rotation(angle,4,'Z')@Matrix.Diagonal((scale*spread,scale*spread,scale,1))@Matrix.Translation(-anchor)
        for mesh,local in source:
            ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);ob.matrix_world=transform@local
    for o in imported:bpy.data.objects.remove(o,do_unlink=True)
plant_library('urban_tree',[(-11.5,2.9,15.0,1.30,.4),(12.2,5.6,8.97,.97,1.1)])
plant_library('urban_tree',[(-15.3,3.8,14.2,1.13,3.6),(-9.1,6.6,12.65,1.16,4.2),(-10.6,10.2,12.60,1.0,2.7),(-1.85,10.1,10.65,1.04,1.8),(17.5,8.6,7.1,1.04,.8)],lod='lod1')
bpy.ops.export_scene.gltf(filepath=str(OUT/'facade_aefe.glb'),export_format='GLB',export_image_format='AUTO',export_yup=True,export_tangents=False,export_animations=False)

