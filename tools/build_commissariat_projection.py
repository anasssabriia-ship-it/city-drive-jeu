"""Image-anchored, volumetric commissariat reconstruction from the supplied view.
Run tools/prep_commissariat_projection.py and tools/solve_commissariat_camera_v2.py first.
"""
import os,json,math
import bpy
import numpy as np
from mathutils import Vector,Matrix
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE=os.path.join(ROOT,'assets','image_models_20261025','rebuild_commissariat')
TEX=os.path.join(BASE,'textures')
SOURCE='/home/videtics/Téléchargements/Gemini_Generated_Image_gshxyigshxyigshx.jpeg'
OUT=os.path.join(BASE,'commissariat_image_aligned.glb')
RENDER=os.path.join(BASE,'commissariat_image_aligned.png')
CAMERA=json.load(open(os.path.join(BASE,'camera.json')))
bpy.ops.wm.read_factory_settings(use_empty=True)

# Use the source pixels as the visible facade finish; keep the shell and roof genuinely 3D.
def photo_material(name,path):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(.8,.8,.8,1)
 nt=m.node_tree;bsdf=nt.nodes.get('Principled BSDF');bsdf.inputs['Roughness'].default_value=.9
 im=bpy.data.images.load(path,check_existing=True)
 if not im.packed_file:im.pack()
 tex=nt.nodes.new('ShaderNodeTexImage');tex.image=im;tex.interpolation='Linear'
 nt.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
 # Mild emission preserves the source rendering's painted light/shadow under game lighting.
 if 'Emission Color' in bsdf.inputs:
  nt.links.new(tex.outputs['Color'],bsdf.inputs['Emission Color']);bsdf.inputs['Emission Strength'].default_value=.45
 return m

def simple_mat(name,color,rough=.82,normal=None):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 bsdf=m.node_tree.nodes.get('Principled BSDF');bsdf.inputs['Base Color'].default_value=(*color,1);bsdf.inputs['Roughness'].default_value=rough
 if normal:
  path=os.path.join(ROOT,'assets','textures','pbr',normal)
  if os.path.isfile(path):
   im=bpy.data.images.load(path,check_existing=True);im.colorspace_settings.name='Non-Color';im.pack()
   t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=im
   n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.25
   m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],bsdf.inputs['Normal'])
 return m

def textured_quad(name,vertices,material):
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],[(0,1,2,3)]);mesh.materials.append(material)
 uv=mesh.uv_layers.new(name='source aligned UV')
 for poly in mesh.polygons:
  for i,li in enumerate(poly.loop_indices):uv.data[li].uv=((0,0),(1,0),(1,1),(0,1))[i]
 ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob);return ob

white=simple_mat('unseen white plaster',(0.79,.79,.76),normal='concrete034_n.jpg')
# The roof is visible from the game's high camera. Give it a believable grey
# concrete finish instead of letting the white wall material turn it into a
# huge blank white plane.
roof=simple_mat('exposed roof concrete',(.26,.27,.26),normal='concrete034_n.jpg')
pave=photo_material('reference asphalt paving',os.path.join(TEX,'paving_tile.png'))
front=photo_material('front facade rectified from source image',os.path.join(TEX,'front.jpg'))
side=photo_material('right facade rectified from source image',os.path.join(TEX,'side.jpg'))
signmat=photo_material('Arabic and French police sign',os.path.join(TEX,'police_sign.jpg'))
flagmat=photo_material('Moroccan flag from source image',os.path.join(TEX,'flag.jpg'))
# 20 x 12 m closed shell; the parapet falls from 7.2 m at the front to 6.3 m at the rear.
verts=[(0,0,0),(20,0,0),(20,12,0),(0,12,0),(0,0,7.2),(20,0,7.2),(20,12,6.3),(0,12,6.3)]
faces=[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
mesh=bpy.data.meshes.new('sloped roof commissariat shell');mesh.from_pydata(verts,[],faces);mesh.materials.append(white);mesh.materials.append(roof)
mesh.polygons[-1].material_index=1
body=bpy.data.objects.new('commissariat 3D shell',mesh);bpy.context.collection.objects.link(body)
textured_quad('image matched front facade',[(0,-.018,0),(20,-.018,0),(20,-.018,7.2),(0,-.018,7.2)],front)
textured_quad('image matched right facade',[(20.018,0,0),(20.018,12,0),(20.018,12,6.3),(20.018,0,7.2)],side)
textured_quad('projecting police sign', [(-2.6,-.10,5.55),(0.15,-.10,5.55),(0.15,-.10,7.2),(-2.6,-.10,7.2)],signmat)
# The telecom mast is an open lattice, not a single oversized pole.
polemat=simple_mat('mast dark metal',(.20,.22,.22),.4)
def rod(name,a,b,radius,material):
 a,b=Vector(a),Vector(b);d=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=radius,depth=d.length,location=(a+b)*.5)
 ob=bpy.context.object;ob.name=name;ob.rotation_euler=d.to_track_quat('Z','Y').to_euler();ob.data.materials.append(material);return ob

# The source facade is retained as a texture for its exact lettering and
# construction finish, but its security grilles and CCTV cameras are real
# meshes layered just in front of that image. This gives them proper parallax
# and shadows in Godot instead of leaving them printed flat on the wall.
metal=simple_mat('charcoal powder coated steel',(.045,.052,.055),.55)
glass=simple_mat('smoky security glazing',(.055,.075,.085),.28)
lensmat=simple_mat('CCTV lens glass',(.012,.028,.038),.16)
camera_shell=simple_mat('CCTV light grey weatherproof casing',(.70,.73,.72),.38)
def box(name,loc,scale,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
 ob=bpy.context.object;ob.name=name;ob.dimensions=scale
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 ob.data.materials.append(material);return ob
def front_bar(name,x,z,width,height,depth=.035):
 return box(name,(x,-.066,z),(width,depth,height),metal)
def front_grille(x0,x1,z0,z1,count,name):
 # slim outer frame and evenly spaced steel vertical bars
 front_bar(name+' top rail',(x0+x1)/2,z1,x1-x0+.08,.055,.07)
 front_bar(name+' bottom rail',(x0+x1)/2,z0,x1-x0+.08,.055,.07)
 front_bar(name+' left stile',x0,z0+(z1-z0)/2,.055,z1-z0,.07)
 front_bar(name+' right stile',x1,z0+(z1-z0)/2,.055,z1-z0,.07)
 for i in range(1,count+1):
  x=x0+(x1-x0)*i/(count+1)
  front_bar(name+' vertical bar',x,(z0+z1)/2,.025,z1-z0-.04,.055)
# Main barred service window, narrow side window, and right-hand observation window.
front_grille(4.53,7.08,2.48,4.50,8,'front window grille')
front_grille(7.88,8.37,2.60,4.50,2,'narrow window grille')
front_grille(16.55,19.92,2.48,4.04,10,'right window grille')
# Recessed dark glazing panels give the windows depth behind the grilles.
box('main window dark glazing',(5.80,-.039,3.49),(2.44,.018,1.88),glass)
box('narrow window dark glazing',(8.12,-.039,3.55),(.39,.018,1.76),glass)
box('right window dark glazing',(18.23,-.039,3.24),(3.20,.018,1.43),glass)

def cctv(name,anchor,axis):
 # compact wall plate, angled housing and separate glass lens. `axis` points
 # outward from the facade: -Y on the front and +X on the right side.
 p=Vector(anchor);d=Vector(axis).normalized()
 plate=box(name+' wall plate',p,(.20,.055,.22),metal)
 if axis[0] > .5: plate.rotation_euler[1]=math.radians(90)
 body_center=p+d*.20+Vector((0,0,-.035))
 bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=.075,depth=.32,location=body_center)
 housing=bpy.context.object;housing.name=name+' cylindrical housing'
 housing.rotation_euler=Vector((0,0,1)).rotation_difference(d).to_euler();housing.data.materials.append(camera_shell)
 lens_center=body_center+d*.175
 bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.044,depth=.045,location=lens_center)
 lens=bpy.context.object;lens.name=name+' lens barrel'
 lens.rotation_euler=Vector((0,0,1)).rotation_difference(d).to_euler();lens.data.materials.append(metal)
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.036,location=lens_center+d*.027)
 eye=bpy.context.object;eye.name=name+' glass eye';eye.scale=(1,1,.45);eye.rotation_euler=lens.rotation_euler;eye.data.materials.append(lensmat)
# Match the four camera positions visible in the rectified front/right images.
cctv('front left CCTV',(.65,-.07,5.32),(0,-1,0))
cctv('front right CCTV',(18.80,-.07,5.28),(0,-1,0))
cctv('right front CCTV',(20.08,.55,5.38),(1,0,0))
cctv('right rear CCTV',(20.08,10.75,4.85),(1,0,0))

# Continue the right facade's long security grille in actual geometry too.
# Coordinates correspond to the lower grilled strip in side.jpg (1200x630).
for i in range(23):
 y=.22+i*.40
 z0=1.78;z1=3.48
 box('right facade grille vertical',(20.075,y,(z0+z1)/2),(.06,.035,z1-z0),metal)
box('right facade grille top rail',(20.075,4.68,z1),(.07,9.2,.055),metal)
box('right facade grille bottom rail',(20.075,4.68,z0),(.07,9.2,.055),metal)
tx0,tx1,ty0,ty1,tz0,tz1=17.05,18.35,.55,1.25,7.18,13.15
for x in (tx0,tx1):
 for y in (ty0,ty1):rod('tower upright',(x,y,tz0),(x,y,tz1),.035,polemat)
for z in (7.35,8.5,9.65,10.8,11.95,13.1):
 rod('tower crossbar',(tx0,ty0,z),(tx1,ty0,z),.025,polemat)
 rod('tower crossbar',(tx0,ty1,z),(tx1,ty1,z),.025,polemat)
for z0,z1 in ((7.35,8.5),(8.5,9.65),(9.65,10.8),(10.8,11.95),(11.95,13.1)):
 rod('tower diagonal',(tx0,ty0,z0),(tx1,ty0,z1),.022,polemat)
 rod('tower diagonal',(tx1,ty1,z0),(tx0,ty1,z1),.022,polemat)
rod('flag pole',(17.75,.35,7.2),(17.75,.35,13.25),.045,polemat)
# Triangulated flag silhouette uses the actual cloth, folds and green star from the image.
import json
outline=json.load(open(os.path.join(TEX,'flag_outline.json')))
ox,oy=outline['crop_origin'];poly=outline['polygon'];cx,cz=17.75,13.25
def flag_point(px,py):
 return ((px-1730)*20.0/1426.0+cx, .29, 7.2+(530-py)*7.2/630.0)
fverts=[flag_point(x,y) for x,y in poly]
fverts.append(tuple(sum(v[i] for v in fverts)/len(fverts) for i in range(3)))
center=len(fverts)-1;ffaces=[]
for i in range(len(poly)):
 j=(i+1)%len(poly);ffaces.append((center,i,j))
fmesh=bpy.data.meshes.new('source shaped flag mesh');fmesh.from_pydata(fverts,[],ffaces);fmesh.materials.append(flagmat)
uv=fmesh.uv_layers.new(name='source flag UV')
for face in fmesh.polygons:
 for li in face.loop_indices:
  vi=fmesh.loops[li].vertex_index
  if vi==center:
   px=sum(p[0] for p in poly)/len(poly);py=sum(p[1] for p in poly)/len(poly)
  else:px,py=poly[vi]
  uv.data[li].uv=((px-ox)/330.0,1.0-py/390.0)
flag=bpy.data.objects.new('Moroccan flag cloth',fmesh);bpy.context.collection.objects.link(flag)
# The source image uses a much steeper view than the fitted orthographic camera.
# Lower the near edge of this thin forecourt ramp so its asphalt is visible.
outline_xy=[(-6,0),(20,0),(20,12),(25,12),(27,1),(14,-28),(-8,-16)]
pad_z=[-.05,-.05,-.05,-.05,-.35,-2.3,-1.3]
n=len(outline_xy);top=[(x,y,pad_z[i]) for i,(x,y) in enumerate(outline_xy)];bottom=[(x,y,z-.06) for x,y,z in top]
gmesh=bpy.data.meshes.new('angled forecourt mesh');gmesh.from_pydata(top+bottom,[],[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]);gmesh.materials.append(pave)
guv=gmesh.uv_layers.new(name='asphalt tile UV')
for poly in gmesh.polygons:
 for li in poly.loop_indices:
  vi=gmesh.loops[li].vertex_index;x,y,_=(top+bottom)[vi];guv.data[li].uv=(x*.12,y*.12)
apron=bpy.data.objects.new('angled source textured forecourt',gmesh);bpy.context.collection.objects.link(apron)
# The source-aligned camera reproduces the original view; other elevations stay plain by design.
loc=Vector(CAMERA['loc']);rot=Matrix(CAMERA['rot']).to_4x4()
bpy.ops.object.camera_add(location=loc);cam=bpy.context.object;cam.name='calibrated source camera';cam.rotation_euler=rot.to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=CAMERA['ortho_width'];bpy.context.scene.camera=cam
scene=bpy.context.scene
world=bpy.data.worlds.new('white reference background');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Color'].default_value=(.92,.92,.92,1);world.node_tree.nodes['Background'].inputs['Strength'].default_value=.8
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=2752;scene.render.resolution_y=1536;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
# Two broad lights preserve the warm white surfaces while showing the shell depth.
for name,loc,power,size in [('key',(8,-18,20),5500,16),('fill',(30,-4,13),2600,12)]:
 bpy.ops.object.light_add(type='AREA',location=loc);light=bpy.context.object;light.name=name;light.data.energy=power;light.data.shape='DISK';light.data.size=size;light.rotation_euler=(Vector((10,4,3))-light.location).to_track_quat('-Z','Y').to_euler()
bpy.context.scene.render.filepath=RENDER
bpy.ops.object.select_all(action='DESELECT')
mesh_objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
for ob in mesh_objects:ob.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',use_selection=True,export_apply=True,export_image_format='AUTO')
bpy.ops.render.render(write_still=True)
print('WROTE',OUT);print('RENDERED',RENDER)
