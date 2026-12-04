"""Detailed Blender reconstructions of the Calypso, EuroLUX and Suisse images.

Each GLB is independent, uses meter-like dimensions and has the source-view
facade features modeled explicitly. Re-run from the repository root with:
  blender-5.0.0-linux-x64/blender -b --python tools/build_three_reference_buildings.py
"""
import os, math
import bpy
from mathutils import Vector

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,"assets","image_models_20261025","manual")
DL="/home/videtics/Téléchargements"
REF={
 "calypso":os.path.join(DL,"Gemini_Generated_Image_edjziqedjziqedjz.jpeg"),
 "eurolex":os.path.join(DL,"Gemini_Generated_Image_or6iuaor6iuaor6i.jpeg"),
 "suisse":os.path.join(DL,"Gemini_Generated_Image_7xi2fp7xi2fp7xi2.jpeg"),
}
bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name,color,metal=0,rough=.7):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*color,1)
 p.inputs["Metallic"].default_value=metal;p.inputs["Roughness"].default_value=rough
 return m

WHITE=material("warm white concrete",(.82,.81,.78))
PALE=material("pale parapet",(.91,.90,.86))
BLACK=material("charcoal fascia",(.025,.032,.038),.1,.45)
GLASS=material("blue grey glass",(.035,.095,.13),.25,.22)
METAL=material("black metal",(.045,.052,.058),.7,.4)
SILVER=material("aluminium",(.48,.51,.52),.65,.42)
PAVING=material("concrete apron",(.34,.34,.32))
RED=material("red fabric",(.72,.025,.04))
STONE=material("light limestone",(.61,.56,.47))
SIGNWHITE=material("white sign lettering",(.93,.92,.86),0,.55)

def add_normal(material_obj,filename,strength=.3):
 path=os.path.join(ROOT,"assets","textures","pbr",filename)
 if not os.path.isfile(path):return
 img=bpy.data.images.load(path,check_existing=True);img.colorspace_settings.name="Non-Color"
 if not img.packed_file:img.pack()
 nodes=material_obj.node_tree.nodes;links=material_obj.node_tree.links
 tex=nodes.new("ShaderNodeTexImage");tex.image=img;tex.label="subtle surface relief"
 normal=nodes.new("ShaderNodeNormalMap");normal.inputs["Strength"].default_value=strength
 links.new(tex.outputs["Color"],normal.inputs["Color"])
 links.new(normal.outputs["Normal"],nodes.get("Principled BSDF").inputs["Normal"])

for m in (WHITE,PALE):add_normal(m,"concrete034_n.jpg",.28)
add_normal(PAVING,"pavingstones130_n.jpg",.38)

def box(name,loc,dims,mat,bevel=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dims
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
 if bevel:
  b=o.modifiers.new("soft architectural edge","BEVEL");b.width=bevel;b.segments=2;o.modifiers.new("weighted normals","WEIGHTED_NORMAL")
 return o

def rod(name,a,b,r,mat,verts=8):
 a,b=Vector(a),Vector(b);d=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d.length,location=(a+b)/2)
 o=bpy.context.object;o.name=name;o.rotation_mode="QUATERNION";o.rotation_quaternion=d.to_track_quat("Z","Y");o.data.materials.append(mat);return o

def text(name,body,loc,size,mat,side=False):
 if side: rot=(math.pi/2,0,math.pi/2)
 else: rot=(math.pi/2,0,0)
 bpy.ops.object.text_add(location=loc,rotation=rot);o=bpy.context.object;o.name=name;o.data.body=body;o.data.align_x="CENTER";o.data.align_y="CENTER";o.data.size=size;o.data.extrude=.012;o.data.materials.append(mat);return o

def image_material(key):
 im=bpy.data.images.load(REF[key],check_existing=True)
 if not im.packed_file: im.pack()
 m=bpy.data.materials.new(key+" source facade crop");m.use_nodes=True
 p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Roughness"].default_value=.86
 t=m.node_tree.nodes.new("ShaderNodeTexImage");t.image=im;t.extension="EXTEND";m.node_tree.links.new(t.outputs["Color"],p.inputs["Base Color"])
 return m

def panel(name,loc,dims,key,crop):
 x,y,z=loc;w,_,h=dims;u0,v0,u1,v1=crop
 vs=[(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)]
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],[(0,1,2,3)]);me.materials.append(image_material(key))
 uv=me.uv_layers.new(name="perspective crop")
 for i,l in enumerate(me.polygons[0].loop_indices):uv.data[l].uv=[(u0,1-v1),(u1,1-v1),(u1,1-v0),(u0,1-v0)][i]
 o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);return o

def arch(name,x,y,z,rise,width,mat,r=.07):
 pts=[]
 for i in range(13):
  t=i/12;pts.append((x-width/2+width*t,y,z+rise*math.sin(math.pi*t)))
 for a,b in zip(pts,pts[1:]):rod(name,a,b,r,mat,8)

def arched_spandrel(name,x,y,z,width,rise,depth,mat):
 """Shallow solid arch crown, so hotel openings read as recesses, not line art."""
 n=16; verts=[]
 for yy in (y-depth/2,y+depth/2):
  for i in range(n+1):
   t=i/n; verts.append((x-width/2+width*t,yy,z+rise*math.sin(math.pi*t)))
 faces=[]
 for i in range(n): faces.append((i,i+1,n+1+i+1,n+1+i))
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.materials.append(mat)
 ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob);return ob

def arched_glazing(name,x,y,z,width,spring,material,radius=None,segments=20):
 """An arched glass infill set behind a genuinely open facade bay."""
 r=width/2 if radius is None else radius
 pts=[(x-width/2,y,z),(x+width/2,y,z),(x+r,y,z+spring)]
 for i in range(1,segments+1):
  a=math.pi*i/segments;pts.append((x+r*math.cos(a),y,z+spring+r*math.sin(a)))
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(pts,[],[tuple(range(len(pts)))]);mesh.materials.append(material)
 ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob);return ob

def arched_moulding(name,x,y,z,width,spring,inner_radius,thickness,depth,material,segments=20):
 """Extruded annular arch trim with a real intrados, matching the mosque workflow."""
 outer=inner_radius+thickness;verts=[];faces=[]
 for yy in (y,y+depth):
  for radius in (inner_radius,outer):
   for i in range(segments+1):
    a=math.pi*i/segments;verts.append((x+radius*math.cos(a),yy,z+spring+radius*math.sin(a)))
 ring=segments+1;layer=ring*2
 for i in range(segments):
  il,ir=i,i+1;ol=ring+i;orr=ring+i+1
  faces.append((il,ol,orr,ir))
  faces.append((layer+ir,layer+orr,layer+ol,layer+il))
  faces.append((il,ir,layer+ir,layer+il))
  faces.append((ol,layer+ol,layer+orr,orr))
 faces.extend(((0,layer,layer+ring,ring),(segments,ring+segments,layer+ring+segments,layer+segments)))
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.materials.append(material)
 ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob);return ob

def cut_hotel_arches(target,openings,y_front,y_back):
 """Cut a set of arched windows as one boolean, leaving real returns in the wall."""
 verts=[];faces=[];n=20
 for x,z,w,spring,radius in openings:
  profile=[(x-w/2,z),(x+w/2,z),(x+w/2,z+spring)]
  for i in range(1,n+1):
   a=math.pi*i/n;profile.append((x+radius*math.cos(a),z+spring+radius*math.sin(a)))
  base=len(verts);m=len(profile)
  verts.extend([(px,y_front,pz) for px,pz in profile]);verts.extend([(px,y_back,pz) for px,pz in profile])
  faces.append(tuple(base+i for i in reversed(range(m))))
  faces.append(tuple(base+m+i for i in range(m)))
  for i in range(m):
   j=(i+1)%m;faces.append((base+i,base+j,base+m+j,base+m+i))
 me=bpy.data.meshes.new("arched window cutter mesh");me.from_pydata(verts,[],faces);me.update()
 cutter=bpy.data.objects.new("temporary combined arched window cutters",me);bpy.context.collection.objects.link(cutter)
 mod=target.modifiers.new("true recessed arched window openings","BOOLEAN");mod.operation="DIFFERENCE";mod.solver="EXACT";mod.object=cutter
 target.modifiers.move(len(target.modifiers)-1,0)
 bpy.context.view_layer.objects.active=target
 bpy.ops.object.select_all(action="DESELECT");target.select_set(True)
 bpy.ops.object.modifier_apply(modifier=mod.name)
 bpy.data.objects.remove(cutter,do_unlink=True)

def clear():
 bpy.ops.object.select_all(action="SELECT")
 bpy.ops.object.delete(use_global=False)

def carve_box(target,name,loc,dims):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);c=bpy.context.object;c.name=name;c.dimensions=dims
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 mod=target.modifiers.new("true wall opening - "+name,"BOOLEAN");mod.operation="DIFFERENCE";mod.solver="EXACT";mod.object=c
 target.modifiers.move(len(target.modifiers)-1,0)
 bpy.context.view_layer.objects.active=target;bpy.ops.object.select_all(action="DESELECT");target.select_set(True)
 bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(c,do_unlink=True)

def save_model(name,cam_loc,target,scale):
 os.makedirs(OUT,exist_ok=True)
 path=os.path.join(OUT,name+"_reference.glb")
 bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=bpy.context.selected_objects[0]
 bpy.ops.export_scene.gltf(filepath=path,export_format="GLB",export_apply=True,export_image_format="AUTO")
 scene=bpy.context.scene;scene.render.engine="BLENDER_WORKBENCH";scene.display.shading.light="STUDIO";scene.display.shading.studio_light="paint.sl"
 scene.display.shading.color_type="TEXTURE";scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.cavity_type="BOTH"
 scene.display.shading.background_type="WORLD";scene.world=bpy.data.worlds.new("preview world");scene.world.color=(.72,.72,.72)
 bpy.ops.object.camera_add(location=cam_loc);cam=bpy.context.object;cam.rotation_euler=(Vector(target)-Vector(cam.location)).to_track_quat("-Z","Y").to_euler()
 cam.data.type="ORTHO";cam.data.ortho_scale=scale;scene.camera=cam
 scene.render.resolution_x=1000;scene.render.resolution_y=680;scene.render.resolution_percentage=100;scene.render.image_settings.file_format="PNG"
 preview=os.path.join(OUT,name+"_reference_preview.png");scene.render.filepath=preview;bpy.ops.render.render(write_still=True)
 print("WROTE",path);print("PREVIEW",preview)


def build_calypso():
 clear()
 # The venue is a low, nearly black corner anchor with a tall retail strip behind it.
 box("street apron",(0,0,.14),(46,26,.28),PAVING)
 hall=box("Calypso main hall",(-2,1,4.2),(38,16,7.8),BLACK,.06)
 for x in range(-19,18,3):carve_box(hall,"club storefront opening",(x,-7,1.35),(2.65,1.15,2.2))
 box("rear retail building",(11,5.2,8.7),(20,9.2,8.8),PALE,.05)
 box("upper shop blue bay",(18.5,.5,7.0),(4.5,.14,4.8),GLASS)
 box("club roof parapet",(-2,1,8.2),(39,.5,.45),BLACK)
 # A shallow articulated rainscreen breaks up the otherwise blank club volume.
 for z in (7.45,7.72,7.99,8.26):
  box("club horizontal facade seam",(-2,-7.19,z),(38,.10,.055),METAL)
 for x in (-20,16):
  box("club corner pilaster",(x,-7.22,5.4),(.22,.22,5.4),METAL,.025)
 # Facade artwork is cropped to the black elevation, preserving the rose mural and wordmark.
 panel("Calypso facade mural",(-2,-7.10,5.25),(35.5,.025,5.55),"calypso",(.015,.29,.56,.56))
 # Corner pylon, matching the projecting black vertical sign at the change in facade direction.
 box("corner sign pylon",(8.4,-7.35,5.0),(1.35,.42,6.8),METAL,.035)
 text("vertical Calypso sign","C A L Y P S O",(8.4,-7.59,5.0),.52,SIGNWHITE)
 # Deep entrance glazing and mullions below the mural.
 for x in range(-19,18,3):
  box("club glass entry bay",(x,-7.12,1.35),(2.7,.10,2.15),GLASS)
  box("club entrance mullion",(x+1.32,-7.22,1.35),(.07,.08,2.18),METAL)
 # Broad sloping metal awning roofs at the front and around the corner.
 def roof_panel(name,verts,mat):
  me=bpy.data.meshes.new(name);me.from_pydata(verts,[],[(0,1,2,3)]);me.materials.append(mat)
  ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
 roof_panel("front sloped awning",[(-21,-7.15,3.1),(8,-7.15,3.1),(8,-12.1,1.65),(-21,-12.1,1.65)],SILVER)
 # Blue folded fascia and underside ribs make the canopy read as a built roof.
 roof_panel("blue canopy fascia",[(-21,-12.12,1.60),(8,-12.12,1.60),(8,-12.12,1.88),(-21,-12.12,3.25)],GLASS)
 for x in range(-20,9,1):rod("awning standing seam",(x,-7.18,3.18),(x,-12.0,1.72),.025,METAL,6)
 for x in (-19,-13,-7,-1,5):rod("awning support",(x,-12.0,.25),(x,-12.0,1.7),.085,METAL)
 # Rooftop terrace, railings and red parasols on the adjoining retail block.
 box("upper terrace floor",(11,5.0,13.2),(18,8,.22),PAVING)
 for y in (1.0,8.5):rod("terrace top rail",(2,y,14.1),(20,y,14.1),.045,METAL)
 for x in range(2,21,3):
  for y in (1.0,8.5):rod("terrace baluster",(x,y,13.2),(x,y,14.1),.035,METAL)
 for x in (5,11,17):
  box("red canopy top",(x,4.8,15.25),(4.4,5.6,.13),RED)
  for dx in (-1.9,1.9):
   for dy in (-2.4,2.4):rod("canopy leg",(x+dx,4.8+dy,14.1),(x+dx,4.8+dy,15.2),.035,METAL,6)
 # Shopfront modules continue along the right-facing elevation.
 for y in range(-3,9,2):
  box("retail blue storefront",(21.12,y,1.75),(.12,1.75,3.3),GLASS)
  box("retail sign band",(21.14,y,3.65),(.14,1.8,.45),WHITE)
  box("retail upper shop window",(21.12,y,5.75),(.12,1.45,1.45),GLASS)
  box("retail upper window header",(21.14,y,6.58),(.14,1.65,.16),WHITE)
  box("retail upper window sill",(21.14,y,4.92),(.18,1.65,.16),WHITE)
 save_model("complexe_calypso",(31,-39,19),(0,0,7),52)


def build_eurolex():
 clear()
 box("office forecourt",(0,0,.15),(36,25,.3),PAVING)
 office=box("EuroLUX office mass",(0,1,9.3),(32,18,17.4),WHITE,.12)
 carve_box(office,"front full-height shopfront opening",(0,-8,2.35),(29.75,1.3,3.8))
 carve_box(office,"right full-height shopfront opening",(16,1,2.35),(1.3,16.75,3.8))
 # The upper two-thirds are a dark horizontal louvre curtain wall wrapping the corner.
 box("front dark curtain wall",(0,-8.12,10.0),(31.8,.15,11.8),BLACK)
 box("right dark curtain wall",(16.08,1,10.0),(.15,17.8,11.8),BLACK)
 # Recessed glazing and visible slab edges behind the louvres add real facade depth.
 box("front recessed office glazing",(0,-8.24,10.0),(30.8,.12,11.2),GLASS)
 box("right recessed office glazing",(16.20,1,10.0),(.12,17.2,11.2),GLASS)
 for z in (5.15,8.0,10.85,13.7,16.55):
  box("front floor shadow joint",(0,-8.31,z),(30.9,.10,.10),SILVER)
  box("right floor shadow joint",(16.28,1,z),(.10,17.2,.10),SILVER)
 for x in range(-14,15,4):
  box("front curtain wall mullion",(x,-8.33,10.0),(.09,.10,11.3),SILVER)
 for y in range(-7,9,4):
  box("side curtain wall mullion",(16.30,y,10.0),(.10,.09,11.3),SILVER)
 box("front ground glass",(0,-8.22,2.35),(29.7,.16,3.7),GLASS)
 box("right ground glass",(16.18,1,2.35),(.16,16.7,3.7),GLASS)
 for x in range(-14,15,2):box("front storefront mullion",(x,-8.34,2.35),(.10,.12,3.8),SILVER)
 for y in range(-7,9,2):box("right storefront mullion",(16.30,y,2.35),(.12,.10,3.8),SILVER)
 for i in range(36):
  z=4.35+i*.31
  box("front sunshade blade",(0,-8.40,z),(32.3,.42,.105),SILVER)
  box("right sunshade blade",(16.32,1,z),(.42,18.15,.105),SILVER)
 # Stepped roof edge, recessed rooftop plant room and glass guards.
 box("main roof crown",(0,1,18.15),(33.1,19,.45),PALE)
 box("setback rooftop room",(-2.5,3.3,19.55),(22,8,2.5),PALE,.05)
 box("front roof glass guard",(0,-7.85,18.85),(28.8,.08,1.0),GLASS)
 for x in range(-14,15,3):rod("front glass guard post",(x,-7.9,18.35),(x,-7.9,19.35),.035,SILVER,6)
 box("side roof glass guard",(15.7,1,18.85),(.08,15.8,1.0),GLASS)
 for y in range(-6,9,3):rod("side glass guard post",(15.65,y,18.35),(15.65,y,19.35),.035,SILVER,6)
 # Entrance frame and wordmark.
 box("office entry left pier",(-4.6,-8.55,2.7),(.35,.5,5.2),PALE)
 box("office entry right pier",(4.6,-8.55,2.7),(.35,.5,5.2),PALE)
 box("office entry lintel",(0,-8.55,5.25),(9.5,.5,.35),PALE)
 box("EuroLUX sign panel",(9.5,-8.55,6.1),(11.8,.2,1.65),BLACK)
 # Text objects keep the sign legible and remain editable geometry in the GLB.
 text("EuroLUX logo","◉ EUROLUX",(9.5,-8.68,6.1),1.0,SIGNWHITE)
 save_model("immeuble_eurolex",(30,-38,21),(0,0,9),50)


def build_suisse():
 clear()
 box("hotel forecourt",(0,0,.14),(41,22,.28),PAVING)
 tower=box("Suisse hotel tower",(-2,2,11.15),(35,16,21.3),WHITE,.08)
 hotel_openings=[]
 for floor in range(5):
  z=5.0+floor*3.15
  for bay in range(8):
   x=-16.8+bay*4.2
   hotel_openings.append((x,z+.18,2.7,1.02,1.35))
 cut_hotel_arches(tower,hotel_openings,-6.42,-5.34)
 box("hotel lobby glazing",(-2,-6.12,2.05),(34,.16,3.4),GLASS)
 for x in range(-18,15,2):box("lobby mullion",(x,-6.24,2.05),(.09,.13,3.5),METAL)
 # Five repeated balcony levels with inset windows, frame piers and shallow arches.
 for floor in range(5):
  z=5.0+floor*3.15
  # Continuous recessed shadow line at each slab, with a moulded projecting sill.
  box("hotel floor shadow band",(-2,-6.12,z-.08),(34.8,.20,.16),STONE,.025)
  for bay in range(8):
   x=-16.8+bay*4.2
   base=z+.18; spring=1.02; radius=1.35
   # Glazing sits inside the cut opening; jambs, arch and sill are separate pieces.
   arched_glazing("arched recessed hotel glazing",x,-6.04,base,2.7,spring,GLASS,radius)
   for dx in (-1.43,1.43):
    box("hotel window jamb",(x+dx,-6.13,base+(spring+radius)/2),(.16,.24,spring+radius),PALE,.025)
   arched_moulding("projecting hotel architrave",x,-6.17,base,2.7,spring,radius,.18,.22,PALE)
   box("hotel projecting window sill",(x,-6.48,z+.17),(3.15,.42,.16),PALE,.035)
   box("hotel window central mullion",(x,-6.09,base+.72),(.055,.05,1.44),SILVER)
   box("hotel window transom",(x,-6.09,base+1.20),(2.62,.05,.055),SILVER)
   box("balcony slab",(x,-6.95,z),(3.85,1.50,.22),PALE,.045)
   box("balcony handrail",(x,-7.38,z+.98),(3.75,.075,.07),METAL)
   for i in range(1,7):rod("balcony baluster",(x-1.85+i*.53,-7.39,z+.12),(x-1.85+i*.53,-7.39,z+.96),.022,SILVER,6)
   box("balcony side pier",(x-1.91,-6.98,z+1.2),(.20,.72,2.4),WHITE,.025)
   box("balcony side pier",(x+1.91,-6.98,z+1.2),(.20,.72,2.4),WHITE,.025)
 # Vertical pilasters continue across floors and articulate the full elevation.
 for x in (-19.2, -10.5, -2.0, 6.5, 15.2):
  box("hotel facade pilaster",(x,-6.23,12.5),(.20,.24,19.4),PALE,.025)
 # Distinctive red vertical column at the front of the tower.
 box("hotel red vertical accent",(2.3,-6.23,14.3),(1.0,.28,11.5),RED)
 # Lower entrance and reception wing in front of the main block.
 box("hotel entrance wing",(10,-5.0,4.15),(14,6.0,7.5),WHITE,.06)
 box("hotel entrance glazing",(10,-8.08,2.0),(13.0,.14,3.4),GLASS)
 for x in range(4,17,2):box("entrance mullion",(x,-8.2,2.0),(.1,.12,3.45),METAL)
 box("Hotel Suisse sign board",(10,-8.24,6.25),(12.6,.22,1.65),BLACK)
 text("HOTEL SUISSE sign","HOTEL  ★★★★  SUISSE",(10,-8.38,6.25),.83,SIGNWHITE)
 # Terrace rail and a row of canopy poles along the rooftop wing.
 for y in (-2.2,-7.65):rod("roof terrace rail",(2,y,8.25),(18,y,8.25),.045,METAL)
 for x in range(2,19,3):
  for y in (-2.2,-7.65):rod("terrace baluster",(x,y,7.2),(x,y,8.25),.03,SILVER,6)
 for x in (4,10,16):
  box("terrace sunshade",(x,-4.8,9.2),(3.5,4.5,.12),RED)
  for dx in (-1.5,1.5):
   for dy in (-1.9,1.9):rod("sunshade leg",(x+dx,-4.8+dy,8.25),(x+dx,-4.8+dy,9.15),.03,METAL,6)
 # Roof parapet and service enclosure.
 box("hotel roof parapet",(-2,-5.7,22.05),(35.2,.35,.8),PALE)
 box("hotel rooftop service room",(-5,4.3,22.4),(15,6.8,1.3),PALE)
 # The visible return wall gets a believable stack of side windows and sills.
 for floor in range(5):
  z=5.05+floor*3.15
  for y in (-3.0,1.2,5.4,8.8):
   box("hotel side glass",(15.57,y,z+1.12),(.08,1.98,1.78),GLASS)
   for yy in (y-1.1,y+1.1):
    box("hotel side window jamb",(15.64,yy,z+1.12),(.18,.14,2.24),PALE,.025)
   for zz in (z+.04,z+2.20):
    box("hotel side window head sill",(15.64,y,zz),(.18,2.32,.14),PALE,.025)
   box("hotel side projecting sill",(15.70,y,z+.16),(.36,2.48,.14),PALE,.03)
 save_model("hotel_suisse",(29,-39,22),(0,0,10),52)


if __name__=="__main__":
 for key,path in REF.items():
  if not os.path.isfile(path):raise FileNotFoundError(path)
 build_calypso();build_eurolex();build_suisse()
