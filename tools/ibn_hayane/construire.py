"""Extérieur de la mosquée Ibn Hayane, construit en mètres avec le kit de façades."""
from pathlib import Path
import math
import sys
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/facade_kit'))
from kit import Kit

OUT = ROOT / 'assets/ibn_hayane'
k = Kit('Mosquée Ibn Hayane et pharmacie')
k.image('Enduit', str(OUT / 'textures/enduit.jpg'), .88)
k.echelle['Enduit'] = 1.8
material = k.mats['Enduit'][0]
normal_tex = material.node_tree.nodes.new('ShaderNodeTexImage')
normal_tex.image = bpy.data.images.load(str(ROOT / 'assets/facade_kit/textures/enduit_normal.jpg'))
normal_tex.image.colorspace_settings.name = 'Non-Color'
normal = material.node_tree.nodes.new('ShaderNodeNormalMap')
normal.inputs['Strength'].default_value = .18
material.node_tree.links.new(normal_tex.outputs['Color'], normal.inputs['Color'])
material.node_tree.links.new(normal.outputs['Normal'], material.node_tree.nodes['Principled BSDF'].inputs['Normal'])
palette = {
    'Pierre': ((.82,.64,.40),.78), 'Liseré ivoire': ((.94,.78,.54),.68),
    'Soubassement': ((.54,.41,.27),.86), 'Trottoir': ((.48,.45,.39),.90),
    'Toit terrasse': ((.58,.53,.42),.93), 'Ombre': ((.046,.029,.016),.9),
    'Bois': ((.115,.056,.025),.6), 'Bois mouluré': ((.19,.098,.044),.58),
    'Fer': ((.039,.044,.036),.45), 'Laiton': ((.32,.19,.075),.32),
    'Zellige': ((.022,.135,.077),.35), 'Joint vert': ((.037,.107,.068),.77),
    'Tuile pin': ((.025,.132,.068),.4), 'Tuile jade': ((.045,.19,.09),.42),
    'Tuile sombre': ((.018,.094,.049),.43), 'Toile verte': ((.019,.194,.113),.82),
    'Blanc': ((.93,.91,.76),.6), 'Boîtier': ((.57,.53,.43),.67),
}
for name,(color,rough) in palette.items():
    k.couleur(name,color,rough,metal=.55 if name in ('Fer','Laiton') else 0)
k.verre('Verre',(.053,.081,.075))
for mat,texture in [('Enseigne bilingue','enseigne'),('Présentoir','rayons'),('Inscription du store','lambrequin')]:
    k.image(mat,str(OUT / ('textures/'+texture+'.png')), .66)
F=(1,0)
E=(0,1)
street=(0,0)
UV=[(0,0),(1,0),(1,1),(0,1)]
def block(x0,x1,y0,y1,z0,z1,mat):
    k.boite(street,F,x0,z0,x1,z1,-y1,-y0,mat)
def rect(x0,x1,y0,y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
def fronts(x0,x1,y0,y1):
    return [((x0,y0),F,x1-x0),((x1,y0),E,y1-y0),((x1,y1),(-1,0),x1-x0),((x0,y1),(0,-1),y1-y0)]
def poly(o,d,path,w,mat):
    return k.face([k.P(o,d,u,z,w) for u,z in path],mat)
def rod(p,q,r,mat,sides=8,r2=None):
    a,b=Vector(p),Vector(q)
    axis=(b-a).normalized()
    basis=axis.cross(Vector((1,0,0)) if abs(axis.x)<.8 else Vector((0,1,0))).normalized()
    ortho=axis.cross(basis)
    ring=[math.cos(i*math.tau/sides)*basis+math.sin(i*math.tau/sides)*ortho for i in range(sides)]
    tip=r if r2 is None else r2
    for i,vec in enumerate(ring):
        nex=ring[(i+1)%sides]
        pts=[a+r*vec,a+r*nex,b+tip*nex]
        if tip: pts.append(b+tip*vec)
        k.face(pts,mat)
    if tip: k.face([b+tip*v for v in ring],mat)

def wall(o,d,length,base,top,bays):
    # Each opening is an extruded arch. Fill its rectangular bounding box above the curve.
    cuts=[(u-r,b,u+r,h) for u,b,h,r,kind in bays]
    k.mur_perce(o,d,length,base,top,cuts,'Enduit')
    for u,b,h,r,kind in bays:
        rise=r*(1.60 if kind=='porte' else 1.30)
        spring=h-rise
        arc=[]
        for i in range(17):
            t=math.pi*(1-i/16)
            lift=math.sin(t)
            if kind=='porte': lift=lift*(.67+.33*(1-abs(math.cos(t))))
            arc.append((u+r*math.cos(t),spring+rise*lift))
        outline=[(u-r,b),*arc,(u+r,b)]
        depth=.28 if kind in ('porte','tour') else .19
        recess=-depth
        for (x,z),(xx,zz) in zip(arc,arc[1:]):
            pts=[(x,z),(xx,zz)]
            if zz<h-1e-6:pts.append((xx,h))
            if z<h-1e-6:pts.append((x,h))
            poly(o,d,pts,0,'Enduit')
        for a,c in zip(outline,outline[1:]+outline[:1]):
            k.face([k.P(o,d,*a,0),k.P(o,d,*c,0),k.P(o,d,*c,recess),k.P(o,d,*a,recess)],'Pierre')
        panel='Bois' if kind=='porte' else 'Verre' if kind in ('vitrine','boutique','fenêtre') else 'Ombre'
        poly(o,d,outline[::-1],recess,panel)
        # Thin stone archivolt follows the curve and the jambs.
        border=.065 if kind!='porte' else .115
        outer=[(u-r-border,b)]+[(u+(a-u)*(r+border)/r,spring+(z-spring)*(rise+border)/rise) for a,z in arc]+[(u+r+border,b)]
        for a,c,aa,cc in zip(outline,outline[1:],outer,outer[1:]):
            poly(o,d,[a,c,cc,aa],.014,'Liseré ivoire')
        if kind in ('vitrine','boutique','fenêtre','tour'):
            if kind=='vitrine':
                k.quad(o,d,u-r+.075,b+.44,u+r-.075,min(spring-.09,b+2.03),recess+.012,'Présentoir',UV)
            for x in ([u] if kind in ('vitrine','boutique') else [u-r*.46,u+r*.46]):
                k.boite(o,d,x-.018,b,x+.018,spring-.03,recess+.02,recess+.045,'Fer')
            for z in ([b+.42,spring-.07] if kind!='tour' else [spring-.12]):
                k.boite(o,d,u-r,z,u+r,z+.033,recess+.02,recess+.046,'Fer')
        if kind=='boutique':
            for j in (-1,1):
                k.boite(o,d,u+j*r*.83-.025,b+.05,u+j*r*.83+.025,spring,recess+.02,recess+.07,'Bois mouluré')
            k.boite(o,d,u-r,b,u+r,b+.18,recess+.02,recess+.07,'Bois')
            k.boite(o,d,u+.11,b+.80,u+.14,b+1.14,recess+.07,recess+.13,'Laiton')
            k.quad(o,d,u-r+.06,b+1.01,u-.09,b+1.53,recess+.055,'Présentoir',UV)
        if kind=='fenêtre':
            for xx in np.arange(u-r+.05,u+r,.11):
                k.boite(o,d,xx-.009,b+.025,xx+.009,spring-.04,recess+.05,recess+.069,'Fer',('avant','dr','g'))
        if kind=='porte':
            for j in range(2):
                start=u-r+j*r
                for low,high in [(b+.18,b+.95),(b+1.12,spring-.10)]:
                    if high>low:k.boite(o,d,start+.08,low,start+r-.08,high,recess,recess+.033,'Bois mouluré')

def plaster_roof(x0,x1,y0,y1,z):
    k.face([(*p,z) for p in rect(x0,x1,y0,y1)],'Toit terrasse')
    # Build continuous perimeter rings, so the four corners share the same trim.
    def ring(inset,height):
        return [(*p,height) for p in rect(x0+inset,x1-inset,y0+inset,y1-inset)]
    rings=[ring(0,z),ring(0,z+.19),ring(-.021,z+.20),ring(-.021,z+.25),
           ring(.15,z+.25),ring(.15,z+.20),ring(.13,z+.19),ring(.13,z)]
    for level,(lower,upper) in enumerate(zip(rings,rings[1:])):
        for i in range(4):
            j=(i+1)%4
            k.face([lower[i],lower[j],upper[j],upper[i]],'Enduit' if level in (0,6) else 'Pierre')

# Hall and attached corner shop. The rear elevation and roof are inferred from the street view.
base=.21
hall=fronts(-35,0,0,14.4)
main_bays=[(-32.35,1.05,4.52,.40,'fenêtre'),(-30.95,1.05,4.52,.40,'fenêtre'),
           (-28.1,base,4.72,.80,'porte'),(-24.4,1.05,4.55,.42,'fenêtre'),
           (-22.95,1.05,4.55,.42,'fenêtre'),(-18.65,base,4.85,.85,'porte')]
main_bays += [(x,1.06,4.65,.42,'fenêtre') for x in (-13.65,-12.15,-10.65,-9.15)]
main_bays += [(-1.35,4.58,5.75,.34,'fenêtre')]
front_heights=[(-35,-27.5,7.17),(-27.5,-20.4,7.49),(-20.4,-7.60,7.67),(-7.60,-2.72,7.18),(-2.72,0,8.52)]
for x0,x1,z in front_heights:
    wall((x0,0),F,x1-x0,base,z,[(x-x0,b,h,r,t) for x,b,h,r,t in main_bays if x0<=x<x1])
    if x1==0:
        wall((x1,14.4),(-1,0),x1-x0,base,6.16,[])
        k.quad((-1.12,14.4),(-1,0),0,6.16,-1.12-x0,z,0,'Enduit')
        plaster_roof(x0,x1,0,10.55,z)
        plaster_roof(x0,-1.12,10.55,14.4,z)
    else:
        wall((x1,14.4),(-1,0),x1-x0,base,z,[(x1-(x0+(x1-x0)*a),1.35,4.30,.43,'fenêtre') for a in (.28,.72)])
        plaster_roof(x0,x1,0,14.4,z)
for left,right in zip(front_heights,front_heights[1:]):
    a,b=left[2],right[2]
    k.quad((left[1],0),E,0,min(a,b),14.4,max(a,b),0,'Enduit')
wall((-35,14.4),(0,-1),14.4,base,7.17,[(i,1.1,4.65,.44,'fenêtre') for i in (3.4,5.1,9.3,11)])
wall(street,E,10.55,base,8.52,[(i,base,2.95,r,t) for i,r,t in [(1.67,.81,'vitrine'),(4.40,.82,'boutique'),(7.08,.83,'vitrine'),(9.68,.56,'porte')]]+[(6.85,6.99,7.38,.10,'tour')])
# The final bay sits under a lower return roof.
wall((0,10.55),E,3.85,base,6.16,[(2.70,base,3.91,.54,'porte')])
# Set back the terrace above this last bay.
k.quad(street,E,10.55,6.16,14.4,8.52,-1.14,'Enduit')
k.quad((0,10.55),( -1,0),0,6.16,1.14,8.52,0,'Enduit')
plaster_roof(-1.12,0,10.55,14.4,6.16)
block(-36.0,1.02,-2.48,15.1,0,.20,'Trottoir')
block(-35.55,.40,-2.13,14.78,.20,.235,'Soubassement')

# Green barrel tile roofs. Each rib is rounded across the fall line, with overlapping courses.
def tiled_strip(a,b,c,d,mat='Joint vert'):
    A,B,C,D=map(Vector,(a,b,c,d))   # long eave, then upper edge in reverse
    k.face([A,B,C,D],mat)
    count=max(1,round((B-A).length/.19))
    rows=max(2,round(((D-A).length+(C-B).length)/.65))
    for j in range(rows):
        v0=j/rows; v1=(j+1)/rows
        h0=A.lerp(D,v0);h1=B.lerp(C,v0);t0=A.lerp(D,v1);t1=B.lerp(C,v1)
        for i in range(count):
            u=(i+.5)/count
            m=['Tuile pin','Tuile jade','Tuile pin','Tuile sombre'][(i*13+j*7+(i//3))%4]
            ribs=[]
            for n in range(5):
                angle=math.pi*n/4
                s=u+.45/count*math.cos(angle)
                rise=Vector((0,0,.064*math.sin(angle)))
                ribs.append((h0.lerp(h1,s)+rise+Vector((0,0,.010)),t0.lerp(t1,s)+rise))
            for (p,q),(pp,qq) in zip(ribs,ribs[1:]): k.face([pp,p,q,qq],m)
def canopy(o,d,start,end,z,depth,porch):
    outer=depth;inner=-.10
    setback=min(.78,(end-start)*.11) if porch else .25
    P=lambda u,h,w:k.P(o,d,u,h,w)
    a,b,c,e=P(start,z,outer),P(end,z,outer),P(end-setback,z+.57,inner),P(start+setback,z+.57,inner)
    tiled_strip(a,b,c,e)
    for pt,top,side in [(a,e,start),(b,c,end)]:
        foot=P(side,z,inner)
        k.face([pt,top,foot],'Tuile pin')
        for n in range(1,8):
            lower=Vector(pt).lerp(Vector(foot),n/8)
            rod(lower,top,.048,'Tuile jade',6,.016)
        rod(pt,top,.073,'Tuile pin',8,.07)
    k.boite(o,d,start,z-.14,end,z,inner,outer,'Pierre')
    k.boite(o,d,start-.025,z-.05,end+.025,z+.025,outer-.055,outer+.055,'Zellige')
    if porch:
        for u in (start+.27,end-.27):
            k.boite(o,d,u-.135,base,u+.135,z-.14,outer-.40,outer-.12,'Enduit')
            k.boite(o,d,u-.195,z-.35,u+.195,z-.16,outer-.46,outer-.06,'Liseré ivoire')
canopy(street,F,-34.86,-27.25,5.68,1.22,True)
canopy(street,F,-25.9,-17.10,5.90,1.42,True)
canopy(street,F,-16.15,-2.28,6.34,.88,False)
canopy(street,E,11.02,14.44,4.91,.87,True)

# Minaret shaft and upper lantern. Each elevation has individual recessed lancets.
tower=(-7.65,-2.70,-.06,4.89)
def crown(o,d,L,z,n,sz):
    for i in range(n):
        u=(i+.5)*L/n
        path=[(-.25,0),(.25,0),(.25,.13),(.16,.18),(.16,.28),(.09,.32),(.09,.41),(0,.50),(-.09,.41),(-.09,.32),(-.16,.28),(-.16,.18),(-.25,.13)]
        path=[(u+x*sz,z+y*sz) for x,y in path]
        poly(o,d,path,.0,'Pierre');poly(o,d,path[::-1],-.18,'Pierre')
        for p,q in zip(path,path[1:]+path[:1]): k.face([k.P(o,d,*p,0),k.P(o,d,*q,0),k.P(o,d,*q,-.18),k.P(o,d,*p,-.18)],'Pierre')
def tower_stage(bounds,bottom,top,upper=False):
    for o,d,L in fronts(*bounds):
        if upper: bays=[(L/2,top-1.42,top-.58,.19,'tour')]
        else:
            bays=[(L/2,z,z+1.34,.32,'tour') for z in (8.52,11.34,14.14,16.91,19.65,22.37,25.08)]
            bays +=[(L/2+offset,27.29,28.59,.285,'tour') for offset in (-.48,.48)]
        wall(o,d,L,bottom,top,bays)
        margin=.18 if upper else .32
        breadth=.115 if upper else .36
        low=bottom+.08;high=top-.35
        # The shallow ceramic surround has visible grout joints in grazing light.
        for u in (margin,L-margin-breadth):
            k.boite(o,d,u,low,u+breadth,high,.008,.047,'Zellige')
            for zz in np.arange(low+.43,high,.43):
                k.quad(o,d,u,zz,u+breadth,zz+.009,.05,'Joint vert')
        for z in (low,high-breadth):
            k.boite(o,d,margin+breadth,z,L-margin-breadth,z+breadth,.008,.047,'Zellige')
        for u in (margin+breadth+.11,L-margin-breadth-.16):
            k.boite(o,d,u,low+breadth+.10,u+.045,high-breadth-.11,.008,.04,'Liseré ivoire')
        k.boite(o,d,-.025,top-.105,L+.025,top,-.12,.03,'Liseré ivoire')
        crown(o,d,L,top,5 if upper else 8,.72 if upper else 1.00)
    k.face([(*p,top) for p in rect(*bounds)],'Toit terrasse')
tower_stage(tower,7.04,30.00)
cx=(tower[0]+tower[1])/2;cy=(tower[2]+tower[3])/2
lantern=(cx-1.10,cx+1.10,cy-1.10,cy+1.10)
tower_stage(lantern,30,33.72,True)

def turned(profile,segments,material,ribbed=False):
    rings=[]
    for rad,z in profile:
        ring=[]
        for i in range(segments):
            a=math.tau*i/segments
            r=rad*(1+.045*math.cos(12*a)) if ribbed else rad
            ring.append((cx+r*math.cos(a),cy+r*math.sin(a),z))
        rings.append(ring)
    for lower,upper in zip(rings,rings[1:]):
        for i in range(segments):
            j=(i+1)%segments
            k.face([lower[i],lower[j],upper[j],upper[i]],material)
turned([(.99,33.72),(.98,33.95),(.90,34.34),(.74,34.69),(.46,34.98),(.13,35.18),(.025,35.22)],48,'Zellige',True)
rod((cx,cy,35.14),(cx,cy,36.73),.035,'Laiton')
for z,r in [(35.50,.245),(35.97,.16),(36.27,.105)]:
    turned([(max(.009,r*math.sin(math.pi*i/10)),z-r*math.cos(math.pi*i/10)) for i in range(11)],20,'Laiton')
# Crescent with pointed tips in a vertical plane facing the street corner.
axis=Vector((.76,.65,0)); facing=Vector((.65,-.76,0))
for i in range(36):
    def crescent(j):
        a=math.radians(144+252*j/36);t=j/36
        return Vector((cx,cy,36.79))+axis*(.226*math.cos(a))+Vector((0,0,.245*math.sin(a))), .056*(math.sin(math.pi*t)**.72)
    p,r=crescent(i);q,s=crescent(i+1)
    rod(p,q,max(.001,r),'Laiton',8,max(.001,s))

# Bilingual fascia, sloping awning, projecting double-sided pharmacy cross and display bays.
k.boite(street,E,.60,3.57,7.84,5.15,.025,.17,'Boîtier')
k.quad(street,E,.66,3.64,7.78,5.08,.175,'Enseigne bilingue',UV)
a,b,c,d=[k.P(street,E,u,z,w) for u,z,w in [(.63,3.09,1.30),(7.98,3.09,1.30),(7.98,3.63,.18),(.63,3.63,.18)]]
k.face([a,b,c,d],'Toile verte')
k.boite(street,E,.63,2.84,7.98,3.09,1.265,1.30,'Toile verte')
k.quad(street,E,.64,2.85,7.97,3.085,1.305,'Inscription du store',UV)
for u in (.7,4.25,7.88):rod(k.P(street,E,u,2.82,.03),k.P(street,E,u,3.03,1.24),.025,'Fer')
# Projecting round pharmacy emblem in enamelled metal, fixed to two brackets.
for z in (5.66,5.95):
    rod(k.P(street,E,6.92,z,.03),k.P(street,E,6.92,z,.86),.032,'Zellige')
center=Vector(k.P(street,E,6.92,5.91,1.02))
for i in range(24):
    def hoop(j):
        a=math.tau*j/24
        return center+Vector((.29*math.cos(a),0,.29*math.sin(a)))
    rod(hoop(i),hoop(i+1),.033,'Zellige',6)
k.boite(street,F,-.48,5.85,.12,6.70,.03,.20,'Zellige')
for a,b,c,d in [(-.30,6.01,-.065,6.55),(-.40,6.16,.035,6.40)]:
    k.quad(street,F,a,b,c,d,.212 if a<-.35 else .213,'Blanc')
# Condenser, grille and surface-mounted conduit on front wall.
k.boite(street,F,-4.75,3.13,-3.02,4.05,.015,.42,'Boîtier')
for i in range(32):
    def fan(j):
        a=math.tau*j/32
        return k.P(street,F,-4.24+.32*math.cos(a),3.59+.32*math.sin(a),.45)
    rod(fan(i),fan(i+1),.023,'Fer',6)
for i in range(11):
    k.quad(street,F,-4.57,3.23+i*.060,-3.91,3.25+i*.060,.429,'Fer')
for i in range(7):
    k.quad(street,F,-4.57+i*.1,3.22,-4.55+i*.1,3.89,.431,'Boîtier')
for p,q in [((-3.05,-.05,3.46),(-.50,-.05,3.46)),((-.5,-.05,3.46),(-.5,-.05,4.43))]:
    rod(p,q,.022,'Fer')
for x in (-6.22,-3.36):
    k.boite(street,F,x-.08,5.22,x+.08,5.56,.19,.34,'Fer')
    k.quad(street,F,x-.055,5.27,x+.055,5.49,.348,'Blanc')
    k.boite(street,F,x-.12,5.54,x+.12,5.60,.01,.38,'Fer')

# Street fence with masonry plinth, spear finials and framed gate.
fy=-1.85
posts=[-35.2,-29.65,-23.9,-14.35,-5.75,-.10]
for x in posts:
    block(x-.19,x+.19,fy-.19,fy+.19,.21,2.34,'Pierre')
    block(x-.25,x+.25,fy-.25,fy+.25,2.31,2.43,'Soubassement')
    k.prisme(rect(x-.20,x+.20,fy-.20,fy+.20),2.43,2.48,'Pierre')
def grille(x0,x1,gate=False):
    if gate:
        block(x0,x1,fy-.035,fy+.035,.24,.99,'Fer')
        block((x0+x1)/2-.025,(x0+x1)/2+.025,fy-.05,fy+.05,.24,2.20,'Fer')
    else:block(x0,x1,fy-.105,fy+.105,.21,.75,'Pierre')
    for z in (.79,1.90,2.12):
        block(x0,x1,fy-.035,fy+.035,z,z+.034,'Fer')
    n=round((x1-x0)/.145)
    for i in range(n):
        x=x0+(i+.5)*(x1-x0)/n
        block(x-.012,x+.012,fy-.012,fy+.012,.75,2.17,'Fer')
        rod((x,fy,2.16),(x,fy,2.29),.032,'Fer',4,0)
for i,(a,b) in enumerate(zip(posts,posts[1:])):
    start=a+.19;end=b-.19
    if i==4:
        grille(start,start+2.05,True);grille(start+2.05,end)
    else:grille(start,end)
k.exporter(str(OUT / 'mosquee_ibn_hayane.glb'))

