"""Detailed, image-guided reconstruction of the white Ain Diab police post.

The building is modeled from the user's reference image, with its visible
signboards projected onto separate facade panels. The hidden elevations use
plain construction materials.

Run from the repository root:
  python3 tools/prep_reference_textures.py
  blender-5.0.0-linux-x64/blender -b --python tools/build_poste_police_reference.py
"""
import os, math, random
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "image_models_20261025", "manual")
REF = "/home/videtics/Téléchargements/Gemini_Generated_Image_gshxyigshxyigshx.jpeg"
random.seed(17)
bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, color, metal=0.0, rough=0.72, normal=None, strength=.3):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1); m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal; p.inputs["Roughness"].default_value = rough
    if normal:
        path=os.path.join(ROOT,"assets","textures","pbr",normal)
        if os.path.isfile(path):
            img=bpy.data.images.load(path,check_existing=True);img.colorspace_settings.name="Non-Color"
            if not img.packed_file:img.pack()
            t=m.node_tree.nodes.new("ShaderNodeTexImage");t.image=img
            n=m.node_tree.nodes.new("ShaderNodeNormalMap");n.inputs["Strength"].default_value=strength
            m.node_tree.links.new(t.outputs["Color"],n.inputs["Color"]);m.node_tree.links.new(n.outputs["Normal"],p.inputs["Normal"])
    return m


WHITE = mat("white stucco", (0.82, 0.82, 0.79),normal="concrete034_n.jpg",strength=.28)
ROOF = mat("roof fascia white", (0.92, 0.92, 0.89),normal="concrete034_n.jpg",strength=.18)
STONE = [mat("limestone block %02d" % i, c,normal="concrete034_n.jpg",strength=.22) for i,c in enumerate([
    (0.61,.49,.35),(.68,.55,.40),(.73,.61,.46),(.57,.45,.33),(.65,.52,.38)])]
STONE_DIR=os.path.join(OUT,"textures")
for i,stone_mat in enumerate(STONE,1):
    image=bpy.data.images.load(os.path.join(STONE_DIR,"stone_%02d.jpg"%i),check_existing=True)
    if not image.packed_file:image.pack()
    tex=stone_mat.node_tree.nodes.new("ShaderNodeTexImage");tex.image=image;tex.label="cropped sandstone from reference"
    stone_mat.node_tree.links.new(tex.outputs["Color"],stone_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
GLASS = mat("smoked security glazing", (.025,.045,.058), .2, .28)
BLACK = mat("powder coated black steel", (.025,.03,.032), .62, .4)
GALV = mat("galvanized canopy steel", (.32,.35,.36), .68, .42)
PAVING = mat("concrete apron", (.25,.25,.24),normal="pavingstones130_n.jpg",strength=.38)
FLAG_RED = mat("Moroccan flag red", (.69,.018,.035))
FLAG_GREEN = mat("Moroccan flag green", (.02,.25,.075), .1)


def cube(name, loc, dims, material, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if material in globals().get("STONE",[]):
        if not o.data.uv_layers: o.data.uv_layers.new(name="Stone crop UV")
        uv=o.data.uv_layers.active.data
        quad=((0,0),(1,0),(1,1),(0,1))
        for poly in o.data.polygons:
            for j,loop_index in enumerate(poly.loop_indices):uv[loop_index].uv=quad[j%4]
    if bevel:
        b=o.modifiers.new("tiny edge radius", "BEVEL"); b.width=bevel; b.segments=2
        o.modifiers.new("corner normals", "WEIGHTED_NORMAL")
    return o


def rod(name, a, b, radius, material, vertices=8):
    a,b=Vector(a),Vector(b); d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=d.length, location=(a+b)/2)
    o=bpy.context.object; o.name=name; o.rotation_mode="QUATERNION"; o.rotation_quaternion=d.to_track_quat("Z","Y")
    o.data.materials.append(material); return o


def image_mat():
    im=bpy.data.images.load(REF,check_existing=True)
    if not im.packed_file: im.pack()
    m=bpy.data.materials.new("reference sign crops"); m.use_nodes=True
    nodes=m.node_tree.nodes; p=nodes.get("Principled BSDF"); t=nodes.new("ShaderNodeTexImage"); t.image=im
    t.extension="EXTEND"; m.node_tree.links.new(t.outputs["Color"],p.inputs["Base Color"])
    p.inputs["Roughness"].default_value=.9
    return m


SIGN= image_mat()


def photo_panel(name, x, y, z, width, height, crop):
    u0,v0,u1,v1=crop
    verts=[(x-width/2,y,z-height/2),(x+width/2,y,z-height/2),
           (x+width/2,y,z+height/2),(x-width/2,y,z+height/2)]
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],[(0,1,2,3)]); me.materials.append(SIGN)
    uv=me.uv_layers.new(name="image crop")
    coords=[(u0,1-v1),(u1,1-v1),(u1,1-v0),(u0,1-v0)]
    for i,l in enumerate(me.polygons[0].loop_indices): uv.data[l].uv=coords[i]
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); return o


def stone_course(name, xs, y, z, h, depth=.07):
    x=xs[0]
    while x < xs[1]-0.1:
        w=random.uniform(1.15,2.1)
        if x+w>xs[1]: w=xs[1]-x
        cube(name,(x+w/2,y,z),(w-.035,depth,h-.035),random.choice(STONE),.012)
        x+=w


def carve_box(target,name,loc,dims):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    cutter=bpy.context.object;cutter.name=name;cutter.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    mod=target.modifiers.new("true wall opening - "+name,"BOOLEAN");mod.operation="DIFFERENCE";mod.object=cutter
    target.modifiers.move(len(target.modifiers)-1,0)
    bpy.context.view_layer.objects.active=target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)


def security_window(name, x, y, z, w, h, vertical=True):
    # Glass set back in a deep white reveal, then individually spaced steel bars.
    cube(name+" dark glass",(x,y,z),(w,.11,h),GLASS)
    for zz in (z-h/2,z+h/2): cube(name+" frame rail",(x,y-.09,zz),(w+.16,.12,.09),BLACK)
    for xx in (x-w/2,x+w/2): cube(name+" frame jamb",(xx,y-.09,z),(.09,.12,h),BLACK)
    if vertical:
        count=max(2,int(w/.2))
        for i in range(1,count):
            xx=x-w/2+w*i/count
            cube(name+" vertical grille",(xx,y-.17,z),(.035,.1,h-.08),BLACK)
    else:
        count=max(2,int(h/.25))
        for i in range(1,count):
            zz=z-h/2+h*i/count
            cube(name+" horizontal grille",(x,y-.17,zz),(w-.08,.1,.035),BLACK)


def build():
    # Reference frame: x runs along the main facade; the front faces -Y.
    cube("raised concrete forecourt",(0,0,.12),(24,18,.24),PAVING)
    body=cube("station body",(0,0,3.05),(21.5,13.4,5.3),WHITE,.06) # z .40–5.70
    # Cut actual apertures through the front and side walls; frames and grilles
    # are then layered into the reveals rather than pasted onto a solid block.
    for x,w,h,z in ((-5.55,3.25,2.35,2.70),(-1.35,1.45,2.32,2.72),(7.10,2.35,2.25,2.78)):
        carve_box(body,"front window opening",(x,-6.70,z),(w+.12,1.25,h+.12))
    carve_box(body,"secure doorway opening",(2.35,-6.70,2.57),(2.5,1.25,3.65))
    carve_box(body,"long side service opening",(10.72,.55,2.42),(1.3,11.75,2.3))
    cube("roof slab",(0,0,5.86),(23.2,15.05,.46),ROOF,.035)
    cube("front fascia band",(0,-7.02,5.12),(23.1,.48,1.12),ROOF,.025)
    cube("right side fascia band",(11.32,0,5.12),(.48,14.4,1.12),ROOF,.025)

    # Broad two-course sandstone plinth visible on both street elevations.
    stone_course("front sandstone lower course",(-10.72,10.72),-6.78,.88,.46)
    stone_course("front sandstone upper course",(-10.72,10.72),-6.78,1.38,.46)
    for row,z in enumerate((.88,1.38)):
        y=6.68 if row==0 else 6.72
        x=11.29
        while x < 11.32+0.05: break
        yy=-6.45
        while yy<6.45:
            d=random.uniform(1.1,1.8)
            cube("side sandstone blocks",(11.28,yy+d/2,z),(.07,d-.04,.44),random.choice(STONE),.012)
            yy+=d

    # Facade openings: two barred windows, one secure entrance and a narrow side light.
    security_window("left barred window",-5.55,-6.86,2.70,3.25,2.35)
    security_window("small barred window",-1.35,-6.86,2.72,1.45,2.32)
    security_window("right barred window",7.10,-6.86,2.78,2.35,2.25)
    # Recessed entrance with a partly open grille door.
    cube("door recess",(2.35,-6.88,2.57),(2.48,.12,3.55),BLACK)
    cube("door glass",(2.15,-6.99,2.53),(1.62,.08,3.36),GLASS)
    cube("fixed door jamb",(3.43,-7.02,2.55),(.15,.16,3.65),BLACK)
    # open steel leaf, angled into the forecourt
    hinge=(3.47,-7.08,.78); end=(4.52,-6.13,.78)
    cube("open security door",(3.99,-6.61,2.53),(1.65,.1,3.43),BLACK)
    for i in range(1,7):
        xx=3.20+i*.225
        rod("door grille",(xx,-6.70,.88),(xx,-6.70,4.15),.021,GALV,6)
    rod("door diagonal brace",(3.22,-6.72,1.0),(4.73,-6.72,4.08),.032,GALV,6)
    cube("door handle",(4.45,-6.79,2.42),(.06,.07,.38),GALV)
    cube("stone entry jamb left",(.99,-7.02,2.51),(.25,.35,3.85),STONE[2])
    cube("stone entry jamb right",(3.72,-7.02,2.51),(.25,.35,3.85),STONE[2])
    cube("entry lintel",(2.35,-7.02,4.43),(3.0,.35,.24),WHITE)

    # Projecting canopy carried by two strongly splayed white columns.
    cube("entrance canopy",(-.2,-6.92,5.23),(21.7,.58,.32),ROOF,.025)
    for x in (-8.3,7.35):
        rod("splayed white canopy column",(x-.52,-7.55,.34),(x,-6.85,5.02),.32,WHITE,8)
    cube("front apron curb",(0,-8.4,.26),(22.9,.28,.30),PAVING)

    # Roof signs crop the exact bilingual sign and small police plaque from the source.
    cube("main sign surround",(-.45,-7.72,6.66),(4.85,.20,1.78),mat("blue sign border",(.035,.20,.38)),.04)
    photo_panel("bilingual national police sign",-.45,-7.845,6.66,4.58,1.56,
                (.325,.325,.50,.445))
    cube("small police sign surround",(-9.6,-7.72,6.65),(2.05,.22,1.72),BLACK,.025)
    photo_panel("small police plaque",-9.6,-7.855,6.65,1.85,1.52,
                (.10,.34,.165,.445))

    # Continuous barred service window on the right elevation, visible in the reference.
    cube("long side service window",(10.84,.55,2.42),(.13,11.7,2.25),GLASS)
    for z in (1.29,3.55): cube("side window horizontal rail",(10.96,.55,z),(.14,11.88,.10),BLACK)
    for y in (-5.35,6.45): cube("side window end frame",(10.96,y,2.42),(.14,.10,2.3),BLACK)
    for i in range(1,48):
        yy=-5.35+11.8*i/48
        cube("side security grille",(10.97,yy,2.42),(.08,.045,2.15),BLACK)
    # Cameras and compact wall lights under the projecting fascia.
    for x,y in ((-9.4,-6.96),(9.7,-6.96),(10.98,-4.8),(10.98,5.5)):
        rod("CCTV bracket",(x,y,4.72),(x,y-.24,4.72),.045,BLACK,8)
        cube("CCTV camera housing",(x,y-.31,4.70),(.32,.20,.16),BLACK,.035)
        rod("camera lens",(x,y-.42,4.70),(x,y-.47,4.70),.045,GLASS,10)
    for x in (-7.8,5.6):
        cube("wall light housing",(x,-7.02,4.73),(.42,.16,.18),BLACK,.025)

    # Half-vaulted metal canopy beside the right wall: curved sheet, ribs and longitudinal rails.
    y0,y1=-5.45,6.55
    cross=[]
    for j in range(13):
        t=j/12
        cross.append((11.43+3.35*t, 5.34+1.62*math.sin(math.pi*t)))
    verts=[]
    for yy in (y0,y1):
        for x,z in cross: verts.append((x,yy,z))
    faces=[]
    for j in range(12): faces.append((j,j+1,13+j+1,13+j))
    me=bpy.data.meshes.new("curved canopy sheet"); me.from_pydata(verts,[],faces); me.materials.append(GALV)
    ob=bpy.data.objects.new("curved canopy roof",me); bpy.context.collection.objects.link(ob)
    for yy in [y0+i*(y1-y0)/15 for i in range(16)]:
        for a,b in zip(cross,cross[1:]): rod("canopy curved rib",(a[0],yy,a[1]),(b[0],yy,b[1]),.045,BLACK,6)
    for j in range(1,12,2):
        x,z=cross[j]; rod("canopy longitudinal seam",(x,y0,z),(x,y1,z),.028,BLACK,6)
    for yy in (y0,y1):
        rod("canopy outer support",(14.75,yy,.25),(14.75,yy,5.34),.055,BLACK,8)
    # Side fence panels and posts at the back of the canopy.
    for yy in (6.75,7.45,8.15):
        rod("perimeter fence post",(14.85,yy,.25),(14.85,yy,2.3),.045,BLACK,8)
    for z in (.45,2.05): rod("perimeter fence rail",(14.85,6.7,z),(14.85,8.25,z),.04,BLACK,8)

    # Telecom mast: square legs, cross bracing, roof antenna and tie wires.
    mx,my=4.9,.55
    for x in (mx-.62,mx+.62): rod("mast leg",(x,my,6.05),(x,my,12.9),.065,BLACK,6)
    for z in (6.25,7.35,8.45,9.55,10.65,11.75,12.85):
        rod("mast crossbar",(mx-.65,my,z),(mx+.65,my,z),.035,BLACK,6)
        if z<12.7:
            rod("mast diagonal",(mx-.62,my,z),(mx+.62,my,z+1.1),.035,BLACK,6)
            rod("mast diagonal",(mx+.62,my,z),(mx-.62,my,z+1.1),.035,BLACK,6)
    rod("upper aerial",(mx,my,12.85),(mx,my,15.0),.035,GALV,8)
    for x in (-10.5,10.0): rod("roof tie cable",(mx,my,11.2),(x,-1.4,6.05),.018,BLACK,6)
    # Flagpole and gently rippled red flag with green five-point star.
    fx,fy=6.65,.25
    rod("flagpole",(fx,fy,5.95),(fx,fy,14.7),.055,GALV,8)
    nx,nz=14,6; fv=[]
    for j in range(nz+1):
        for i in range(nx+1):
            u=i/nx; v=j/nz
            fv.append((fx-.10-2.3*u, fy+.18*u*math.sin(5*u+v), 13.95-1.35*v-.25*u*u))
    ff=[]
    for j in range(nz):
        for i in range(nx):
            a=j*(nx+1)+i; ff.append((a,a+1,a+nx+2,a+nx+1))
    fm=bpy.data.meshes.new("flag cloth"); fm.from_pydata(fv,[],ff); fm.materials.append(FLAG_RED)
    fl=bpy.data.objects.new("red flag",fm); bpy.context.collection.objects.link(fl)
    # Five-point star applique in the center of the flag.
    cx,cz=fx-1.25,13.25
    star=[]
    for k in range(10):
        r=.25 if k%2==0 else .11; a=math.pi/2+k*math.pi/5
        star.append((cx+r*math.cos(a),fy-.025,cz+r*math.sin(a)))
    sm=bpy.data.meshes.new("flag star"); sm.from_pydata(star,[],[tuple(range(10))]); sm.materials.append(FLAG_GREEN)
    so=bpy.data.objects.new("green pentagram",sm); bpy.context.collection.objects.link(so)


def export_and_preview():
    build()
    os.makedirs(OUT,exist_ok=True)
    glb=os.path.join(OUT,"poste_police_reference.glb")
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active=bpy.context.selected_objects[0]
    bpy.ops.export_scene.gltf(filepath=glb,export_format="GLB",export_apply=True,export_image_format="AUTO")
    print("WROTE",glb)
    # Workbench preview from the same front-right angle as the user's image.
    scene=bpy.context.scene; scene.render.engine="BLENDER_WORKBENCH"
    scene.display.shading.light="STUDIO"; scene.display.shading.studio_light="paint.sl"
    scene.display.shading.color_type="TEXTURE"; scene.display.shading.show_shadows=True
    scene.display.shading.show_cavity=True; scene.display.shading.cavity_type="BOTH"
    scene.display.shading.background_type="WORLD"
    scene.world=bpy.data.worlds.new("preview world"); scene.world.color=(.72,.72,.72)
    bpy.ops.object.camera_add(location=(28,-38,11))
    cam=bpy.context.object; target=Vector((0,0,6.5))
    cam.rotation_euler=(target-Vector(cam.location)).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO"; cam.data.ortho_scale=35; scene.camera=cam
    scene.render.resolution_x=1000;scene.render.resolution_y=680;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    preview=os.path.join(OUT,"poste_police_reference_preview.png")
    scene.render.filepath=preview; bpy.ops.render.render(write_still=True)
    print("PREVIEW",preview)


if __name__=="__main__": export_and_preview()
