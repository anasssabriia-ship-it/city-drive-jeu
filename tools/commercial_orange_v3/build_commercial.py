"""Single-view V3-style reconstruction of the orange commercial building."""
import json, math, os, sys
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/image_models_20261026/commercial_orange_v3'
os.environ.setdefault('BUILDING_V2_OUTPUT_ROOT',str(OUT))
sys.path.insert(0,str(ROOT/'tools/hotel_suisse_v3'))
from building_3d_common import Building
SOURCE=OUT/'reference/commercial_orange.png'


def build():
    os.environ['BUILDING_V2_OUTPUT_ROOT']=str(OUT)
    b=Building('commercial_orange')
    tex=OUT/'textures';tex.mkdir(parents=True,exist_ok=True)
    # A few small crops from the reference give the glazing its real reflections;
    # architecture itself stays geometric rather than a flat image plane.
    if not (tex/'glass_upper.jpg').exists() or not (tex/'glass_shop.jpg').exists():
        raise FileNotFoundError('Run tools/commercial_orange_v3/prepare_reference.py first')
    orange=(1.0,.205,.015); cream=(.80,.745,.625)
    orange_m=b.mat('Panneaux laque orange',orange,.48,.08)
    cream_m=b.mat('Enduit crème chaud',cream,.88)
    panel_m=b.mat('Panneaux crème clair',(.87,.81,.69),.84)
    trim_m=b.mat('Joints crème clair',(.88,.825,.70),.84)
    dark=b.mat('Cadres aluminium anthracite',(.055,.07,.085),.37,.42)
    sill=b.mat('Seuil et métal gris',(.28,.30,.31),.5,.35)
    roof_dark=b.mat('Intérieur des enseignes',(.045,.06,.075),.58,.12)
    glass1=b.mat('Vitrage supérieur photo',(.12,.16,.20),.32,.12,image=tex/'glass_upper.jpg')
    glass2=b.mat('Vitrine teintée',(.105,.145,.18),.34,.08)
    backglass=b.mat('Vitrage latéral',(.13,.18,.21),.38,.08)
    white=b.mat('Sous-face toiture',(.66,.64,.59),.88)
    # Rear and end elevations. The front elevation is built around open holes.
    b.box('Mur arrière',(0,4.43,5.05),(32,.28,10.1),cream_m,'Murs')
    b.box('Mur latéral gauche',(-15.86,0,5.05),(.28,8.9,10.1),cream_m,'Murs')
    b.box('Mur latéral droit',(15.86,0,5.05),(.28,8.9,10.1),cream_m,'Murs')
    # Front wall is divided around true openings for the doors and shop windows.
    front=-4.64
    ground_holes=[(-11.45,-9.45,.42,4.05),(-1.05,.45,.42,4.05),
                  (3.45,6.85,.40,3.72),(7.35,10.7,.40,3.72),
                  (11.15,14.25,.40,3.72)]
    upper_holes=[(-12.05,-10.15,6.15,8.35),(-7.2,-1.65,6.05,8.32),
                 (.45,2.35,6.1,8.32),(3.25,6.75,5.95,8.27),
                 (7.05,10.3,5.85,8.2),(10.65,13.95,5.65,8.1),
                 (14.25,15.0,5.5,7.6)]
    b.wall('X',front,-16,16,.35,4.62,ground_holes,cream_m,.34,'Murs')
    b.wall('X',front,-16,16,5.25,8.72,upper_holes,cream_m,.34,'Murs')
    # Glazing and doors on ground level.
    for i,(a,c,z0,z1) in enumerate(ground_holes):
        mat=glass1 if i<2 else glass2
        b.window('Vitrine/porte %02d'%i,'X',front,a,c,z0,z1,dark,mat,outward=-1)
    # Upper windows: alternating fixed panes and grouped curtain glazing.
    for i,(a,c,z0,z1) in enumerate(upper_holes):
        b.window('Fenetre haute %02d'%i,'X',front,a,c,z0,z1,dark,glass1,outward=-1)
    # Cream panel joints on the elevations, fine enough to avoid a blocky facade.
    for x in (-14.7,-12.9,-9.0,-7.2,-4.3,-1.65,.45,2.35,3.25,6.75,7.05,10.3,10.65,13.95,15.0):
        b.rod('Joint vertical panneaux',(x,front-.025,.58),(x,front-.025,4.46),.009,sill,'Joints',6)
    for z in (5.48,8.42):
        b.rod('Joint horizontal panneaux',(-15.6,front-.026,z),(15.6,front-.026,z),.008,sill,'Joints',6)
    # Continuous orange belt between floors and orange base trim.
    b.box('Bandeau orange de niveau',(0,-4.78,4.92),(32.7,.58,.92),orange_m,'Bandeaux',.025)
    b.box('Soubassement orange',(0,-4.76,.37),(32.3,.48,.74),orange_m,'Bandeaux',.018)
    # Upper orange roof fascia and projecting canopy, with shallow panel seams.
    b.box('Fascia orange principale',(0,-4.86,9.43),(33.0,.9,1.58),orange_m,'Toiture',.035)
    b.box('Lame de rive orange',(0,0,10.16),(33.4,10.1,.34),orange_m,'Toiture',.04)
    b.box('Sous-face auvent',(0,-5.05,8.63),(32.8,.92,.22),white,'Toiture')
    for x in (-13.5,-9,-4.5,0,4.5,9,13.5):
        b.rod('Joint du bandeau haut',(x,-5.33,8.68),(x,-5.33,10.15),.012,trim_m,'Joints',6)
    for x in (-12,-8,-4,0,4,8,12):
        b.rod('Joint du bandeau médian',(x,-5.09,4.49),(x,-5.09,5.36),.011,trim_m,'Joints',6)
    # The left end is visible in the reference; add side windows and wrapped trim.
    side_x=-15.92
    for z in (2.3,6.9):
        b.window('Fenetre facade gauche','Y',side_x,-2.8,-1.4,z,z+1.5,dark,backglass,outward=-1)
    b.box('Bandeau latéral haut',(-16.12,0,9.43),(.5,9.8,1.58),orange_m,'Bandeaux',.02)
    b.box('Bandeau latéral médian',(-16.1,0,4.92),(.46,9.75,.92),orange_m,'Bandeaux',.02)
    b.box('Soubassement latéral',(-16.08,0,.37),(.4,9.65,.74),orange_m,'Bandeaux')
    # Sculpted orange crest above the central sign.
    def face_poly(name,coords,y,mat,group,thick=.14):
        verts=[(x,y,z) for x,z in coords]
        return b.mesh(name,verts,[tuple(range(len(verts)))],mat,group,thick)
    def arch_points(cx,z0,rx,rz,n=20):
        pts=[(cx-rx,z0),(cx-rx,z0+rz*.32)]
        pts += [(cx+rx*math.cos(math.pi-i*math.pi/n),z0+rz*.32+rz*.68*math.sin(math.pi-i*math.pi/n)) for i in range(n+1)]
        pts += [(cx+rx,z0)]
        return pts
    face_poly('Arche orange au dessus enseigne',arch_points(-5.15,10.02,2.35,2.25),-5.34,orange_m,'Enseignes',.22)
    face_poly('Panneau noir arche centrale',arch_points(-5.15,10.18,1.78,1.72),-5.50,roof_dark,'Enseignes',.08)
    # Stylized truss emblem inside central arch, as in the reference illustration.
    for xa,za,xb,zb in [(-6.65,10.35,-5.15,11.62),(-5.15,11.62,-3.65,10.35),
                         (-6.45,10.55,-3.85,10.55),(-6.15,10.86,-4.15,10.86),
                         (-5.9,11.15,-4.4,11.15),(-6.4,10.55,-5.15,11.30),
                         (-3.9,10.55,-5.15,11.30),(-5.15,10.55,-5.15,11.70)]:
        b.rod('Treillis enseigne', (xa,-5.66,za),(xb,-5.66,zb),.055,sill,'Enseignes',8)
    # Right-hand orange emblem, sculpted as a raised silhouette with inset dark face.
    logo=[(11.7,9.9),(11.95,10.65),(12.15,11.5),(12.62,11.95),(13.15,11.8),
          (13.48,11.0),(13.72,10.7),(14.1,10.3),(14.35,9.7),(13.95,9.95),
          (13.55,9.78),(13.15,9.95),(12.75,9.77),(12.35,9.94)]
    face_poly('Logo orange en relief',logo,-5.32,orange_m,'Enseignes',.28)
    inner=[(12.15,10.14),(12.38,10.75),(12.52,11.35),(12.88,11.55),(13.15,11.35),
           (13.35,10.78),(13.78,10.28),(13.48,10.42),(13.15,10.32),(12.82,10.47),(12.48,10.32)]
    face_poly('Creux sombre du logo',inner,-5.52,roof_dark,'Enseignes',.06)
    # Roof supports and a clean service-side roof edge.
    b.box('Acrotère arrière',(0,4.42,9.0),(32,.22,.65),orange_m,'Toiture')
    b.box('Acrotère extrémité droite',(15.88,0,9.05),(.22,9,.6),orange_m,'Toiture')
    # Export standard GLB with embedded textures, documenting estimated hidden elevations.
    b.export((32.5,9.5,12.0),['front three-quarter','front facade'],
      'Two-storey orange and cream commercial building reconstructed from one reference image. Front openings, glazed storefronts, upper windows, continuous orange fascia, central arched rooftop emblem and raised right emblem are modeled as geometry. Hidden elevations are simplified estimates.')
    out=b.out
    (out/'model_info.json').write_text(json.dumps({
      'model':'commercial_orange','pipeline_version':'3.0-inspired procedural reconstruction',
      'source_image':str(SOURCE.relative_to(ROOT)),'glb':'commercial_orange_3d_v3.glb',
      'dimensions_metres':[32.5,9.5,12.0], 'textures_embedded':True,
      'front_facade':'Modeled openings and architectural bands based on the provided image.',
      'limitations':'Only one front view is available; rear and right elevations are estimated.'
    },indent=2,ensure_ascii=False)+'\n')
    render(out)

def render(out):
    obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    pts=[o.matrix_world@Vector(c) for o in obs for c in o.bound_box]
    lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)])
    center=(lo+hi)/2;span=max(hi-lo)
    scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=32
    scene.render.resolution_x=1600;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
    scene.world=bpy.data.worlds.new('V3 inspection white');scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.94,.95,.96,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.8
    bpy.ops.object.camera_add(location=center+Vector((-span*.28,-span*2.35,span*.28)))
    cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=span*1.55
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam
    for pos,power,size in [((1.3,-2,2),3,1.5),((-1,.7,1.4),2,1.3)]:
        bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*span)
        l=bpy.context.object;l.data.energy=span*span*power;l.data.shape='DISK';l.data.size=span*size
        l.rotation_euler=(center-l.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(out/'inspection.png');bpy.ops.render.render(write_still=True)
    # Save a native Blender file for later edits as part of the V3 workflow.
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'commercial_orange_3d_v3.blend'))

if __name__=='__main__':build()
