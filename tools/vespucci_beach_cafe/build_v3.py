"""The café of the user's sheet (~/Téléchargements/Planche architecturale du Café Vespucci Beach.png), refined
(2026-11-08, from Codex's build.py): sign letters dark slate and raised (they were ivory on white, unreadable), the
awnings deeper and steeper (canvas 1.9 m out, white roller, valance), the posts leaning out under them, the sage band at
the right end, the menu burgundy, the base carried 1.2 m down (its back stands over the sand past the corniche's wall);
an original name instead of the sheet's game name. Blender 5, metres; -> assets/custom_buildings/cafe_corniche/.
    blender -b --python tools/vespucci_beach_cafe/build_v3.py"""
import os, sys, math, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.environ['BUILDING_V2_OUTPUT_ROOT'] = str(ROOT / 'assets/custom_buildings')
sys.path.insert(0, str(ROOT / 'tools'))
import bpy
from building_3d_common import Building
b = Building('cafe_corniche')
def mat(name, rgb, rough=.75, metal=0, alpha=1):
    c = tuple((v/255/12.92 if v/255 <= .04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
    return b.mat(name,c,rough,metal,alpha=alpha)
white=mat('wall_warm_white',(209,208,201)); trim=mat('aluminium_trim',(167,179,177),.4,.55)
steel=mat('brushed_steel',(147,152,150),.32,.75); dark=mat('interior_charcoal',(49,51,49))
blue=mat('awning_deep_blue',(12,42,116),.86); seam=mat('awning_stitch',(34,63,129))
roof=mat('roof_membrane',(135,135,130)); pavement=mat('paving_concrete',(160,155,144)); joint=mat('recessed_joints',(93,94,91))
glass=mat('counter_glass',(145,181,183),.12,.05,.25)
ivory=mat('roller_white',(239,237,224),.45); letters=mat('sign_letters_slate',(62,68,74),.4,.2); menu=mat('menu_burgundy',(105,22,28)); sage=mat('sage_band',(128,146,140),.6); cup=mat('ceramic_cups',(227,220,205),.3)
light=mat('warm_light',(255,235,187),.35)
p=light.node_tree.nodes['Principled BSDF'];p.inputs['Emission Color'].default_value=(1,.82,.53,1);p.inputs['Emission Strength'].default_value=2
# A packed normal map provides fine surface relief, also available in the GLB.
for m, strength in ((white,.23),(pavement,.42),(roof,.28)):
    n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(ROOT/'assets/textures/pbr/concrete034_n.jpg'),check_existing=True)
    n.image.colorspace_settings.name='Non-Color';n.image.pack()
    normal=m.node_tree.nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=strength
    m.node_tree.links.new(n.outputs['Color'],normal.inputs['Color']);m.node_tree.links.new(normal.outputs['Normal'],m.node_tree.nodes['Principled BSDF'].inputs['Normal'])
def box(n,loc,dims,m,g='Structure',bevel=0):return b.box(n,loc,dims,m,g,bevel)
def bar(n,a,c,width,depth,m,g):
    from mathutils import Vector
    a,c=Vector(a),Vector(c);ob=box(n,(a+c)/2,(width,depth,(c-a).length),m,g)
    ob.rotation_euler=(c-a).to_track_quat('Z','Y').to_euler();return ob
def text(n,s,loc,size,m=ivory,bold=False,extrude=.012):
    ob=b.text(n,s,loc,size,m)
    return ob
def sign(n,s,loc,size,m):
    bpy.ops.object.text_add(location=loc,rotation=(math.pi/2,0,0)); ob=bpy.context.object
    ob.data.body=s; ob.data.size=size; ob.data.align_x='CENTER'; ob.data.align_y='CENTER'
    ob.data.font=bpy.data.fonts.load('/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf')
    ob.data.extrude=.045; ob.data.bevel_depth=.006; ob.data.bevel_resolution=1; ob.data.shear=.12
    bpy.ops.object.convert(target='MESH'); return b.add(bpy.context.object,n,m,'Enseignes')
# Local origin at the middle of the footprint, front faces -Y. Grade is Z=0.
box('Raised pavement',(0,2.9,-.51),(39.5,10,1.38),pavement,'Base')   # (down to -1.2: over the sand at its back)
for x in range(-19,20):
    box('Pavement joint',(x,-1.25,.182),(.012,1.7,.006),joint,'Paving_joints')
for y in (-1.8,-.95):box('Pavement joint',(0,y,.182),(39,.012,.006),joint,'Paving_joints')
box('Floor',(0,3.6,.23),(38,7.2,.1),roof,'Floor')
box('Rear wall',(0,7.09,1.85),(38,.22,3.3),white,'Walls')
box('Left wall',(-18.89,3.6,1.85),(.22,7.2,3.3),white,'Walls')
# Actual side door opening.
b.wall('Y',18.89,0,7.2,.18,3.5,[(4.8,5.8,.18,2.5)],white,.22,'Walls')
box('Service door',(18.90,5.3,1.32),(.06,.94,2.23),trim,'Service_door')
for y in (4.78,5.82):box('Door frame',(19.025,y,1.35),(.08,.06,2.34),steel,'Service_door')
box('Door header',(19.025,5.3,2.53),(.08,1.1,.06),steel,'Service_door')
b.rod('Door handle',(19.09,4.98,1.14),(19.09,4.98,1.38),.025,steel,'Service_door')
box('Roof slab',(0,3.6,3.22),(38,7.2,.2),roof,'Roof')
for y in (.06,7.14):box('Roof parapet',(0,y,3.46),(38,.12,.28),white,'Roof')
for x in (-18.94,18.94):box('Roof parapet',(x,3.6,3.46),(.12,7.2,.28),white,'Roof')
for y in (0,7.2):box('Parapet cap',(0,y,3.61),(38.12,.22,.045),trim,'Roof')
for x in (-19,19):box('Parapet cap',(x,3.6,3.61),(.22,7.2,.045),trim,'Roof')
for x in range(-18,19,2):box('Roof seam',(x,3.6,3.327),(.018,6.9,.008),joint,'Roof_details')
# Wide front fascia; raised lettering sits above the awnings.
box('Front sign band',(0,-.05,3.27),(38,.3,.62),white,'Fascia')
box('Side trim right',(19.02,3.6,2.98),(.16,7.5,.4),trim,'Fascia')
box('Sage band right',(19.03,3.6,3.3),(.1,7.3,.62),sage,'Fascia')
box('Sage band front',(17.4,-.21,3.3),(3.3,.04,.62),sage,'Fascia')
box('Side trim left',(-19.02,3.6,2.98),(.16,7.5,.4),trim,'Fascia')
sign('Cafe sign','AÏN DIAB BEACH CAFÉ & SNACK',(-3,-.25,3.27),.78,letters)
for x in (-15,10):
    box('Fascia vent recess',(x,-.212,3.34),(3.0,.02,.36),dark,'Vents')
    for z in (3.2,3.27,3.34,3.41,3.48):box('Fascia louvre',(x,-.24,z),(3.0,.045,.027),trim,'Vents')
# Seven open serving bays, individually modelled fabric awnings.
edges=[-18.75+i*37.5/7 for i in range(8)]
for i,(a,c) in enumerate(zip(edges,edges[1:])):
    x=(a+c)/2; w=c-a-.12
    box('Counter front',(x,.1,.65),(w,.24,.94),white,'Counters')
    box('Counter recessed joint',(x,-.024,.68),(w,.008,.012),joint,'Counters')
    box('Serving sill',(x,-.05,1.16),(w+.08,.62,.09),steel,'Counters')
    # Glass display cases are transparent, with actual shelves and trays inside.
    box('Display case base',(x,.68,1.21),(w-.5,.84,.12),steel,'Display_cases')
    box('Glass front',(x,.245,1.48),(w-.56,.018,.46),glass,'Glass')
    box('Glass top',(x,.67,1.72),(w-.56,.85,.018),glass,'Glass')
    for xx in (a+.28,c-.28):
        box('Glass side',(xx,.67,1.48),(.018,.85,.46),glass,'Glass')
        box('Case end frame',(xx,.245,1.48),(.025,.045,.52),steel,'Display_cases')
    for z in (1.25,1.72):box('Case rail',(x,.225,z),(w-.5,.04,.035),steel,'Display_cases')
    for j in range(4):
        xx=a+.75+j*(w-1.1)/4
        box('Food tray',(xx,.65,1.3),(.67,.48,.035),steel,'Interior_props')
        for k in range(2):box('Pastry',(xx-.16+k*.28,.64,1.35),(.2,.25,.08),cup,'Interior_props',.025)
    b.mesh('Sloped blue canvas',[(a-.06,-.27,3.0),(c+.06,-.27,3.0),(c+.06,-2.05,2.45),(a-.06,-2.05,2.45)],[(0,1,2,3)],blue,'Awnings',.025)
    box('Blue valance',(x,-2.07,2.33),(c-a+.12,.035,.26),blue,'Awnings')
    for xx in (a+.05,c-.05):b.rod('Canvas seam',(xx,-.3,3.015),(xx,-2.06,2.465),.009,seam,'Awnings')
    b.rod('White awning roller',(a,-2.1,2.5),(c,-2.1,2.5),.07,ivory,'Awning_frame',12)
    b.rod('Top awning roller',(a,-.25,3.04),(c,-.25,3.04),.045,blue,'Awning_frame',12)
    # Lit strips in the service area and rear kitchen worktops.
    box('Light casing',(x,1.1,3.08),(2.1,.15,.07),dark,'Lights')
    box('Light diffuser',(x,1.1,3.035),(1.94,.12,.025),light,'Lights')
    box('Kitchen worktop',(x,3.1,1.1),(w-.18,.8,.08),steel,'Kitchen')
    for xx in (a+.4,c-.4):box('Worktop leg',(xx,3.1,.66),(.06,.7,.9),steel,'Kitchen')
    for z in (1.85,2.43):
        box('Kitchen shelf',(x,3.55,z),(w-.2,.48,.045),steel,'Kitchen')
        for j in range(6):
            xx=a+.55+j*(w-.8)/6
            b.rod('Cups and storage tins',(xx,3.5,z+.03),(xx,3.5,z+.18+(j%3)*.07),.065,cup if j%2 else steel,'Interior_props',12)
    box('Cabinet',(x,3.8,.68),(w-.4,.7,.82),trim,'Kitchen')
    for xx in (x-w*.23,x+w*.23):
        box('Cabinet door',(xx,3.43,.68),(w*.43,.035,.73),steel,'Kitchen')
        b.rod('Cabinet pull',(xx+.17,3.39,.85),(xx+.42,3.39,.85),.015,dark,'Kitchen')
    box('Back splash',(x,4.21,1.75),(w,.08,2.95),dark,'Kitchen')
    if i in (1,4,6):
        box('Coffee machine',(x,2.82,1.42),(.85,.55,.53),steel,'Appliances',.025)
        box('Coffee machine face',(x,2.528,1.42),(.72,.025,.27),dark,'Appliances')
        for dx in (-.22,.22):b.rod('Coffee nozzle',(x+dx,2.48,1.32),(x+dx,2.48,1.2),.018,steel,'Appliances')
for x in edges:
    bar('Slanted structural post',(x,-.3,.18),(x,-1.25,2.66),.15,.17,ivory,'Posts')
    bar('Awning diagonal bracket',(x,-.05,1.9),(x,-2.0,2.47),.055,.065,steel,'Awning_frame')
    bar('Post head arm',(x,-1.25,2.66),(x,-.2,2.98),.08,.09,ivory,'Posts')
    box('Post foot plate',(x,-.3,.2),(.29,.31,.045),steel,'Posts')
# Menu at the right; geometry lettering remains sharp at close range.
box('Menu frame',(16.6,-.155,.96),(1.45,.09,1.44),steel,'Menu')
box('Menu board',(16.6,-.21,.96),(1.35,.025,1.34),menu,'Menu')
for j,s in enumerate(['ESPRESSO       4.00','AMERICANO      4.00','CAPPUCCINO     5.00','LATTE          5.00','MOCHA          5.50','COLD BREW      5.00','ICED LATTE     5.50','LEMONADE       4.00','SMOOTHIE       6.00','PASTRIES       4.50']):
    text('Menu lettering',s,(16.6,-.23,1.5-j*.12),.092)
# Visible fridge at the end of the service counter.
box('Tall fridge',(16.7,2.8,1.48),(1.5,.95,2.55),steel,'Appliances',.025)
for x in (16.33,17.07):
    box('Fridge door',(x,2.307,1.48),(.71,.035,2.43),trim,'Appliances')
    b.rod('Fridge handle',(x+( .25 if x<16.7 else -.25),2.25,1.25),(x+(.25 if x<16.7 else -.25),2.25,1.7),.018,steel,'Appliances')
# Roof HVAC, top fans, louvres, cable ducts and low roof hatches.
for x,y in ((-3,4.7),(12,5.4)):
    box('HVAC plinth',(x,y,3.42),(1.9,1.6,.18),white,'Roof_equipment')
    box('Air conditioner',(x,y,3.87),(1.7,1.4,.76),trim,'Roof_equipment',.025)
    box('HVAC dark grille',(x,y-.715,3.88),(1.5,.02,.55),dark,'Roof_equipment')
    for dx in range(16):box('Condenser louvre',(x-.73+dx*.097,y-.74,3.88),(.022,.028,.55),steel,'Roof_equipment')
    b.rod('Fan recess',(x,y,4.25),(x,y,4.27),.51,dark,'Roof_equipment',32)
    for r in (.15,.3,.45):
        pts=[(x+r*math.cos(i*math.tau/32),y+r*math.sin(i*math.tau/32),4.28) for i in range(32)]
        for a,c in zip(pts,pts[1:]+pts[:1]):b.rod('Fan guard',a,c,.009,steel,'Roof_equipment',4)
    for j in range(4):
        a=j*math.pi/2;b.rod('Fan cross',(x,y,4.29),(x+.49*math.cos(a),y+.49*math.sin(a),4.29),.012,steel,'Roof_equipment',4)
box('Rooftop cable duct',(4.4,4.7,3.48),(12.8,.22,.2),trim,'Roof_equipment')
for x in (-13,5,16):
    box('Roof vent curb',(x,3.1,3.42),(.9,.75,.18),trim,'Roof_equipment')
    box('Vent cap',(x,3.1,3.54),(1.02,.85,.08),steel,'Roof_equipment')
# Rear maintenance details and side louvres.
for y in (1.7,6.4):
    box('Side ventilation recess',(19.02,y,2.35),(.03,1.25,.65),dark,'Vents')
    for j in range(7):box('Side louvre',(19.06,y,2.08+j*.085),(.075,1.25,.035),trim,'Vents')
for x in (-12,10):
    b.rod('Rear downpipe',(x,7.25,.25),(x,7.25,3.4),.045,trim,'Rear_details')
for y in (3.9,4.35):
    box('Electrical box',(19.08,y,1.25),(.18,.28,.42),trim,'Rear_details')
    b.rod('Conduit',(19.13,y,.2),(19.13,y,1.05),.018,steel,'Rear_details')
box('Door lamp casing',(19.05,5.3,2.82),(.12,.35,.14),dark,'Lights')
box('Door lamp',(19.12,5.3,2.82),(.035,.29,.09),light,'Lights')
b.export([38,7.2,3.6],['front','side/rear','aerial'], 'Café reconstruit en volume depuis la planche fournie. Stores bleus, sept baies ouvertes, vitrines transparentes, cuisine, enseigne et menu en relief. Détails et profondeur intérieure estimés. Hauteur parapet 3,6 m, équipements de toiture au-dessus.')
