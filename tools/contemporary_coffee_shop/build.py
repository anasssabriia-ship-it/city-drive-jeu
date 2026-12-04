"""Contemporary coffee shop reconstructed from the supplied architectural sheet."""
import os, sys, math, random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
os.environ['BUILDING_V2_OUTPUT_ROOT']=str(ROOT/'assets/custom_buildings')
sys.path.insert(0,str(ROOT/'tools'))
import bpy
from mathutils import Vector
from building_3d_common import Building
b=Building('contemporary_coffee_shop');rng=random.Random(37)
def mat(name,rgb,rough=.75,metal=0,alpha=1):
    return b.mat(name,tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb),rough,metal,alpha=alpha)
wall=mat('white_stucco',(222,215,204));stone=mat('beige_limestone',(188,164,132));charcoal=mat('charcoal_stone',(48,51,49));black=mat('black_fabric',(28,29,28),.93)
metal=mat('dark_aluminium',(43,49,47),.35,.55);silver=mat('silver_metal',(145,151,146),.4,.65);olive=mat('olive_portal',(105,111,51));roof=mat('roof_membrane',(165,157,145));soil=mat('soil',(55,43,29));wood=mat('oak_tables',(134,99,58));teal=mat('teal_seating',(43,86,79));white=mat('sign_ivory',(239,234,219));green=mat('coffee_logo_green',(0,103,68));glass=mat('tinted_glass',(120,150,148),.13,.12,.22)
leaves=[mat('leaf_'+str(i),c) for i,c in enumerate([(54,77,17),(78,100,24),(101,120,28),(37,61,20),(124,130,39)])]
purple=mat('burgundy_leaves',(74,34,44));yellow=mat('flowers_yellow',(219,171,21))
light=mat('warm_bulb',(255,212,131));p=light.node_tree.nodes['Principled BSDF'];p.inputs['Emission Color'].default_value=(1,.64,.24,1);p.inputs['Emission Strength'].default_value=3
for m,strength in ((wall,.55),(stone,.3),(roof,.25)):
    n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(ROOT/'assets/textures/pbr/concrete034_n.jpg'),check_existing=True);n.image.colorspace_settings.name='Non-Color';n.image.pack()
    nm=m.node_tree.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=strength;m.node_tree.links.new(n.outputs['Color'],nm.inputs['Color']);m.node_tree.links.new(nm.outputs['Normal'],m.node_tree.nodes['Principled BSDF'].inputs['Normal'])
def box(n,p,d,m,g='Structure',bevel=0):return b.box(n,p,d,m,g,bevel)
def text(s,p,size,m=white):
    bpy.ops.object.text_add(location=p,rotation=(math.pi/2,0,0));o=bpy.context.object;o.data.body=s;o.data.size=size;o.data.align_x='CENTER';o.data.align_y='CENTER';o.data.resolution_u=2;o.data.extrude=.007;o.data.bevel_depth=0
    bpy.ops.object.convert(target='MESH');return b.add(bpy.context.object,'Lettering',m,'Signs')
def ring(x,y,z,r,m,g='Signs'):
    pts=[(x+r*math.cos(i*math.tau/48),y,z+r*math.sin(i*math.tau/48)) for i in range(48)]
    for a,c in zip(pts,pts[1:]+pts[:1]):b.rod('Ring',a,c,.012,m,g,4)
def logo(x,y,z,r,large=False):
    b.rod('Round coffee badge',(x,y+.01,z),(x,y,z),r,green if large else white,'Signs',48)
    b.rod('Badge inner field',(x,y-.004,z),(x,y-.009,z),r*.75,white if large else charcoal,'Signs',48)
    ink=green if large else white;ring(x,y-.022,z,r*.9,ink)
    # Stylised cup with handle, saucer, steam, made as raised geometry.
    b.mesh('Coffee cup',[(x-r*.3,y-.03,z+r*.17),(x+r*.3,y-.03,z+r*.17),(x+r*.21,y-.03,z-r*.26),(x-r*.21,y-.03,z-r*.26)],[(0,1,2,3)],ink,'Signs',.008)
    ring(x+r*.31,y-.035,z-r*.015,r*.13,ink)
    b.rod('Saucer',(x-r*.36,y-.04,z-r*.31),(x+r*.36,y-.04,z-r*.31),.02,ink,'Signs',6)
    for dx in (-.1,.1):b.rod('Steam',(x+dx*r,y-.03,z+r*.26),(x+(dx+.1)*r,y-.03,z+r*.45),.015,ink,'Signs',6)
    if large:text('C O F F E E',(x,y-.035,z-r*.85),r*.18,white)
# Main volume, floor at +0.98, terrace wing to the left.
box('Foundation',(0,3.8,.12),(28.6,12,.24),stone,'Base')
box('Main floor',(9,4.8,.65),(10,9.6,.66),stone,'Floor')
box('Rear wall',(9,9.48,3.32),(10,.24,4.96),wall,'Walls')
box('Right wall',(13.88,4.8,3.32),(.24,9.6,4.96),wall,'Walls')
box('Left main wall',(4.12,5.15,3.32),(.24,8.9,4.96),wall,'Walls')
holes=[]
for i in range(4):
    a=4.65+i*2.22;c=a+1.91;holes.append((a,c,1.0,4.34))
    b.window('Tall storefront','X',.1,a,c,1,4.34,metal,glass,-1)
    # Awning: sloping face plus actual closed triangular ends and underside.
    z=4.53;top=5.36;y=-1.0;w=c-a+.24
    b.mesh('Black hood awning',[(a-.12,.02,top),(c+.12,.02,top),(c+.12,y,z),(a-.12,y,z),(a-.12,.02,z),(c+.12,.02,z)],[(0,1,2,3),(0,3,4),(1,5,2),(3,2,5,4)],black,'Awnings',.025)
    box('Awning lower edge',((a+c)/2,y,z),(w,.055,.05),metal,'Awning_frames')
    # Medallion on glass, and understated badge on each canopy.
    if i>0:logo((a+c)/2,-.105,3.24,.39)
    if i==0:
        box('Branding panel',((a+c)/2,-.105,2.67),(1.78,.045,3.12),charcoal,'Signs')
        text('COFFEESHOP',((a+c)/2,-.14,3.96),.24)
        text('CAFE & ROASTERY',((a+c)/2,-.14,3.69),.115)
        logo((a+c)/2,-.155,2.99,.6,True)
        text('Specialty Coffee',((a+c)/2,-.15,2.14),.18)
        text('& Pastries',((a+c)/2,-.15,1.86),.18)
b.wall('X',.12,4,14,.98,5.8,holes,wall,.24,'Walls')
box('Main roof',(9,4.8,5.51),(10,9.6,.18),roof,'Roof')
for y in (.08,9.52):box('Parapet',(9,y,5.72),(10,.16,.16),wall,'Roof')
for x in (4.08,13.92):box('Parapet',(x,4.8,5.72),(.16,9.6,.16),wall,'Roof')
for y in (0,9.6):box('Parapet cap',(9,y,5.82),(10.12,.26,.04),silver,'Roof')
for x in (4,14):box('Parapet cap',(x,4.8,5.82),(.26,9.6,.04),silver,'Roof')
# Lower left shoulder and charcoal accent pier.
box('Low white shoulder',(3.56,1.4,4.5),(1.13,2.8,.38),wall,'Shoulder')
box('Dark stone pier',(3.53,.16,2.66),(.9,.33,3.35),charcoal,'Accent_stone')
for row in range(23):
    for j in range(3):
        x=3.12+j*.3+(row%2)*.08
        if x<3.9:box('Stone course',(x,-.023,1.06+row*.14),(.27,.035,.115),charcoal,'Accent_stone')
# Seven limestone treads, uninterrupted entry on the right.
for i in range(7):
    h=(i+1)*.14; y=-2.1+i*.3
    box('Entrance step',(10.55,y,h/2+.14),(6.9,.34,h),stone,'Stairs')
    box('Step nosing',(10.55,y-.17,h+.14),(6.94,.035,.025),wall,'Stairs')
# Long terrace, glazed conservatory and olive entrance portal.
box('Raised terrace',(-5,3.8,.52),(18,9.6,.92),stone,'Terrace')
box('Wing back wall',(-5,8.3,2.37),(18,.22,2.8),charcoal,'Wing')
box('Wing roof',(-5,5.1,3.9),(18,6.5,.18),metal,'Wing_roof')
for x in [-13.7+i*1.45 for i in range(13)]:
    box('Glazing upright',(x,1.9,2.45),(.08,.1,2.94),metal,'Wing_frames')
    if x<3.5:box('Wing pane',(x+.68,1.9,2.45),(1.29,.018,2.8),glass,'Wing_glass')
for z in (1.04,3.85):box('Glazing horizontal',(-5,1.9,z),(18,.12,.085),metal,'Wing_frames')
box('Glazed end',(-13.88,5.1,2.45),(.018,6.3,2.85),glass,'Wing_glass')
for y in (2,4,6,8.2):box('End glazing upright',(-13.9,y,2.45),(.1,.08,2.95),metal,'Wing_frames')
for x in (-13.7,-10.7,-7.7,-4.7,-1.7,1.3,3.7):
    box('Pergola upright',(x,.1,2.37),(.11,.11,2.8),metal,'Pergola')
    box('Pergola beam',(x,1,3.81),(.12,2.2,.14),metal,'Pergola')
for y in (0,2.05):box('Long pergola beam',(-5,y,3.81),(18,.14,.16),metal,'Pergola')
for x in [-13.8+i*.23 for i in range(78)]:box('Pergola louvre',(x,1,3.89),(.08,2.12,.07),silver,'Pergola')
for x in (-6.2,-3.7):box('Olive entrance side',(x,1.6,2.65),(.3,.72,3.34),olive,'Portal')
box('Olive entrance header',(-4.95,1.6,4.18),(2.8,.72,.36),olive,'Portal')
box('Wing cafe sign',(-8.2,1.72,3.83),(2.8,.13,.83),charcoal,'Signs')
text('COFFEE SHOP',(-8.2,1.635,3.98),.3);text('CAFE & ROASTERY',(-8.2,1.635,3.65),.12)
b.railing((-13.9,-.35),(-.8,-.35),.98,silver,'Terrace_railing',height=1.0,horizontal=4)
b.railing((-14,-.35),(-14,1.8),.98,silver,'Terrace_railing',height=1,horizontal=4)
# Furniture visible through real transparent openings.
def chair(x,y,z):
    box('Seat',(x,y,z+.45),(.56,.57,.14),teal,'Furniture',.04)
    box('Backrest',(x,y+.25,z+.76),(.56,.1,.6),teal,'Furniture',.03)
    for dx in (-.21,.21):
        for dy in (-.21,.21):b.rod('Chair leg',(x+dx,y+dy,z),(x+dx,y+dy,z+.43),.02,metal,'Furniture')
def table(x,y,z):
    box('Table top',(x,y,z+.76),(.9,.8,.06),wood,'Furniture',.025)
    b.rod('Table pedestal',(x,y,z+.06),(x,y,z+.74),.055,metal,'Furniture')
    box('Table foot',(x,y,z+.04),(.48,.45,.04),metal,'Furniture')
for x,y in [(7,1.3),(9.4,1.3),(11.7,1.3),(6.5,4),(10,4),(-12,3),(-9,3),(-6,3),(-2,3),(1.5,3)]:
    table(x,y,.99);chair(x-.7,y,.99);chair(x+.7,y,.99)
box('Back counter',(9,7.65,1.58),(7.5,.95,1.2),wood,'Interior')
box('Counter top',(9,7.65,2.21),(7.6,1.04,.08),charcoal,'Interior')
for x in (6.4,8.8,11.2):
    box('Coffee machine',(x,7.4,2.5),(.8,.6,.5),silver,'Interior')
    box('Machine face',(x,7.08,2.5),(.7,.035,.28),metal,'Interior')
for x in (7.8,10,12.2):
    b.rod('Pendant cable',(x,1.5,4.9),(x,1.5,3.8),.012,metal,'Lighting')
    bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=.21,radius2=.05,depth=.2,location=(x,1.5,3.72));b.add(bpy.context.object,'Pendant shade',silver,'Lighting')
    b.rod('Warm lamp',(x,1.5,3.61),(x,1.5,3.63),.16,light,'Lighting',16)
# Planting: volumetric shrubs built from leaves rather than solid green spheres.
def planter(x,y,w,d):
    box('Planter front',(x,y-d/2,.48),(w,.15,.64),stone,'Planters')
    box('Planter rear',(x,y+d/2,.48),(w,.15,.64),stone,'Planters')
    for xx in (x-w/2,x+w/2):box('Planter side',(xx,y,.48),(.15,d,.64),stone,'Planters')
    box('Planter soil',(x,y,.72),(w-.15,d-.12,.06),soil,'Planters')
def bush(x,y,z,r,h,count=420,burgundy=False):
    verts=[];faces=[]
    for i in range(count):
        theta=rng.random()*math.tau;u=rng.uniform(-1,1);rad=rng.random()**.16
        center=Vector((x+r*math.sqrt(1-u*u)*math.cos(theta)*rad,y+r*math.sqrt(1-u*u)*math.sin(theta)*rad,z+h*.5+h*.5*u*rad))
        axis=Vector((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-.4,.8))).normalized()*rng.uniform(.10,.19)
        cross=axis.cross(Vector((0,0,1))).normalized()*rng.uniform(.035,.065);base=len(verts)
        verts.extend([center-axis,center+cross,center+axis,center-cross,center+Vector((0,0,.025))]);faces.extend([(base,base+1,base+4),(base+1,base+2,base+4),(base+2,base+3,base+4),(base+3,base,base+4)])
    ob=b.mesh('Shrub leaves',verts,faces,purple if burgundy else leaves[0],'Foliage')
    if not burgundy:
        for m in leaves[1:]:ob.data.materials.append(m)
        for p in ob.data.polygons:p.material_index=rng.randrange(len(leaves))
    for dx,dy in ((0,0),(.2,.1),(-.2,.15)):b.rod('Shrub branch',(x,y,z),(x+dx,y+dy,z+h*.65),.025,wood,'Branches',6)
def spiky(x,y,z,r=.6):
    verts=[];faces=[]
    for i in range(25):
        a=i*2.4;length=rng.uniform(.6,1.3);dx,dy=math.cos(a),math.sin(a);idx=len(verts)
        verts.extend([(x,y,z),(x+dx*r*.4-dy*.045,y+dy*r*.4+dx*.045,z+length*.6),(x+dx*r,y+dy*r,z+length),(x+dx*r*.4+dy*.045,y+dy*r*.4-dx*.045,z+length*.6)])
        faces.append((idx,idx+1,idx+2,idx+3))
    b.mesh('Sword leaves',verts,faces,leaves[2],'Spiky_plants',.006)
planter(-1.25,-.75,4.1,1.65);bush(-1.25,-.75,.76,1.75,2.05,950)
planter(2.15,-.65,2.3,1.55);bush(2.05,-.65,.76,.92,1.5,420,True)
planter(5.2,-.68,3.4,1.65)
for x in (4.1,4.9,5.7,6.5):spiky(x,-.65,.76)
for x in (-12.6,-10.8,-9,-7.2,-5.4):
    planter(x,-.75,1.6,.75);bush(x,-.75,.76,.65,.85,180)
for x,y in ((2.8,-1.25),(3.1,-.2),(5.9,-1.1)):
    for j in range(15):
        xx=x+rng.uniform(-.35,.35);yy=y+rng.uniform(-.25,.25);zz=rng.uniform(1.1,1.9)
        b.rod('Flower stem',(xx,yy,.8),(xx,yy,zz),.008,leaves[0],'Flowers',4)
        for k in range(5):
            a=k*math.tau/5;b.rod('Flower petal',(xx,yy,zz),(xx+.065*math.cos(a),yy+.065*math.sin(a),zz+.025),.025,yellow,'Flowers',5)
# Roof equipment and small hemispherical skylight, shown on the sheet.
for x,y in ((7.1,6.9),(11.5,4.4)):
    box('HVAC',(x,y,5.95),(1.25,1.05,.7),silver,'Roof_equipment')
    box('AC grille',(x,y-.54,5.95),(1.08,.025,.5),charcoal,'Roof_equipment')
    for j in range(12):box('AC louvre',(x-.5+j*.09,y-.56,5.95),(.022,.03,.47),silver,'Roof_equipment')
    b.rod('Fan',(x,y,6.31),(x,y,6.33),.4,charcoal,'Roof_equipment',24)
box('Skylight curb',(5.8,2.3,5.68),(1.8,1.8,.18),silver,'Roof_equipment')
verts=[];faces=[]
for row in range(9):
    phi=row*math.pi/16
    for j in range(32):
        a=j*math.tau/32;verts.append((5.8+.82*math.cos(phi)*math.cos(a),2.3+.82*math.cos(phi)*math.sin(a),5.77+.65*math.sin(phi)))
for row in range(8):
    for j in range(32):faces.append((row*32+j,row*32+(j+1)%32,(row+1)*32+(j+1)%32,(row+1)*32+j))
b.mesh('Skylight dome',verts,faces,wall,'Roof_equipment')
for j in range(8):
    a=j*math.tau/8
    for row in range(8):
        t=row*math.pi/16;t2=(row+1)*math.pi/16
        b.rod('Dome rib',(5.8+.83*math.cos(t)*math.cos(a),2.3+.83*math.cos(t)*math.sin(a),5.78+.66*math.sin(t)),(5.8+.83*math.cos(t2)*math.cos(a),2.3+.83*math.cos(t2)*math.sin(a),5.78+.66*math.sin(t2)),.018,silver,'Roof_equipment',6)
# Rear service door, vent grilles and roof ladder.
box('Rear service door',(12.5,9.62,2.02),(1.05,.06,2.08),silver,'Rear_details')
for x in (11.94,13.06):box('Door jamb',(x,9.66,2.04),(.07,.09,2.18),charcoal,'Rear_details')
box('Door header',(12.5,9.66,3.12),(1.19,.09,.07),charcoal,'Rear_details')
for x,z,w,h in ((6,2,1.5,1),(9.4,4.5,.65,.8)):
    box('Rear vent',(x,9.62,z),(w,.04,h),charcoal,'Rear_details')
    for j in range(int(h/.08)):box('Vent blade',(x,9.67,z-h/2+j*.08),(w,.07,.025),silver,'Rear_details')
for x in (7.8,8.4):b.rod('Ladder upright',(x,9.85,.4),(x,9.85,6.35),.025,metal,'Ladder')
for i in range(20):b.rod('Ladder rung',(7.8,9.85,.55+i*.29),(8.4,9.85,.55+i*.29),.023,metal,'Ladder')
for x in (5,10.2,13.1):box('Rear wall light',(x,9.67,3.8),(.27,.16,.12),metal,'Lighting')
b.export([28,9.6,5.8],['front','side/rear','aerial'],'Reconstruction de la planche fournie : café blanc à quatre stores noirs, aile vitrée avec pergola, terrasse, escalier, mobilier intérieur, plantations en volume et équipements de toiture. Faces cachées et mobilier interprétés. Dimensions du corps architectural, hors escalier et jardinières. Aucun LOD automatique annoncé.')
