"""Batched real geometry, using the repository's architectural construction conventions."""
from pathlib import Path
from collections import defaultdict
import math,json,random
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'assets/models_touche_claude'

def linear(rgb):
 return tuple(v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4 for v in rgb)

class Model:
 def __init__(self,key):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  self.key=key;self.out=OUT/key;self.tex=self.out/'textures';self.parts={};self.materials={};self.checks=[];self.features={};self.rng=random.Random(511)
 def mat(self,name,rgb,rough=.65,metal=0,image=None,emission=None,alpha=1):
  m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*linear(rgb),alpha)
  p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*linear(rgb),1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;p.inputs['Alpha'].default_value=alpha
  m.use_backface_culling=False
  if alpha<1:m.surface_render_method='DITHERED'
  if image:
   texture=bpy.data.images.load(str(self.tex/image),check_existing=True);texture.pack();node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=texture
   m.node_tree.links.new(node.outputs['Color'],p.inputs['Base Color'])
  if emission:
   p.inputs['Emission Color'].default_value=(*linear(emission),1);p.inputs['Emission Strength'].default_value=2.8
  self.materials[name]=m;return m
 def mesh(self,group,material,vertices,faces,uv=None,smooth=False):
  key=(group,material.name)
  if key not in self.parts:self.parts[key]={'v':[],'f':[],'uv':[],'smooth':[],'material':material}
  part=self.parts[key];offset=len(part['v']);part['v'].extend(tuple(v) for v in vertices)
  part['f'].extend(tuple(i+offset for i in f) for f in faces);part['smooth'].extend([smooth]*len(faces))
  if uv is None:
   # Face-local planar UVs, one entry per loop, in metres / 2. Supports
   # wall patches, slabs and cylindrical parts without stretching elevations.
   for face in faces:
    a,b,c=[Vector(vertices[i]) for i in face[:3]];n=(b-a).cross(c-a);axis=max(range(3),key=lambda i:abs(n[i]));axes=[i for i in range(3) if i!=axis]
    part['uv'].extend((vertices[i][axes[0]]/2,vertices[i][axes[1]]/2) for i in face)
  else:part['uv'].extend(tuple(uv[i]) for face in faces for i in face)
 def box(self,group,mat,loc,dims,angle=0):
  x,y,z=[v/2 for v in dims];c=math.cos(angle);s=math.sin(angle)
  points=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
  points=[(loc[0]+a*c-b*s,loc[1]+a*s+b*c,loc[2]+d) for a,b,d in points]
  self.mesh(group,mat,points,[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)])
 def rod(self,group,mat,a,b,r,sides=8,r2=None):
  a=Vector(a);b=Vector(b);d=b-a
  if d.length<1e-6:return
  forward=d.normalized();ref=Vector((0,0,1)) if abs(forward.z)<.9 else Vector((1,0,0));u=forward.cross(ref).normalized();v=forward.cross(u).normalized()
  vertices=[tuple(p+(u*math.cos(i*math.tau/sides)+v*math.sin(i*math.tau/sides))*radius) for p,radius in [(a,r),(b,r if r2 is None else r2)] for i in range(sides)]
  self.mesh(group,mat,vertices,[(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)],smooth=True)
  self.mesh(group,mat,vertices,[tuple(range(sides-1,-1,-1)),tuple(range(sides,sides*2))])
 def prism(self,group,mat,outline,z0,z1,smooth=False):
  n=len(outline);points=[(x,y,z) for z in [z0,z1] for x,y in outline]
  self.mesh(group,mat,points,[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))])
  self.mesh(group,mat,points,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],smooth=smooth)
 def wall(self,group,mat,axis,fixed,start,end,z0,z1,holes,thick=.26):
  xs=sorted(set([start,end]+[x for h in holes for x in h[:2] if start<x<end]));zs=sorted(set([z0,z1]+[z for h in holes for z in h[2:] if z0<z<z1]))
  for a,b in zip(xs,xs[1:]):
   for c,d in zip(zs,zs[1:]):
    x=(a+b)/2;z=(c+d)/2
    if any(h[0]<x<h[1] and h[2]<z<h[3] for h in holes):continue
    self.box(group,mat,(x,fixed,z) if axis=='X' else (fixed,x,z),(b-a,thick,d-c) if axis=='X' else (thick,b-a,d-c))
 def window(self,group,axis,fixed,a,b,z0,z1,frame,glass,out=-1,mullions=2):
  def part(label,x,z,w,h,depth,p,mat):self.box(group+'_'+label,mat,(x,p,z) if axis=='X' else (p,x,z),(w,depth,h) if axis=='X' else (depth,w,h))
  inner=fixed-out*.14
  part('Vitrages',(a+b)/2,(z0+z1)/2,b-a-.08,z1-z0-.08,.025,inner,glass)
  for x in [a+.035,b-.035]:part('Cadres',x,(z0+z1)/2,.07,z1-z0,.11,inner+out*.04,frame)
  for z in [z0+.035,z1-.035]:part('Cadres',(a+b)/2,z,b-a,.07,.11,inner+out*.04,frame)
  for i in range(1,mullions):part('Cadres',a+(b-a)*i/mullions,(z0+z1)/2,.045,z1-z0,.09,inner+out*.05,frame)
 def text(self,group,material,text,location,width,height,depth=.065,font=None,bevel=.008,resolution=None):
  cu=bpy.data.curves.new(group,'FONT');cu.body=text;cu.align_x='CENTER';cu.align_y='CENTER';cu.size=1;cu.extrude=depth;cu.bevel_depth=bevel;cu.bevel_resolution=2 if bevel else 0
  if resolution:cu.resolution_u=resolution
  if font and Path(font).exists():cu.font=bpy.data.fonts.load(font)
  ob=bpy.data.objects.new(group,cu);bpy.context.collection.objects.link(ob);ob.rotation_euler=(math.pi/2,0,0);ob.location=location
  bpy.context.view_layer.update()
  # Font bounds are local: local Y becomes vertical after the X rotation.
  # Object.dimensions.z measures the extrusion, not the letter height.
  bounds=ob.bound_box;dx=max(v[0] for v in bounds)-min(v[0] for v in bounds);dy=max(v[1] for v in bounds)-min(v[1] for v in bounds)
  ob.scale.x=width/max(.001,dx);ob.scale.y=height/max(.001,dy)
  bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.convert(target='MESH');ob=bpy.context.object;ob.data.materials.append(material);ob.select_set(False)
  # (Claude, 2026-11-11) measured again on the real mesh: the curve bounds were wrong for some fonts (the hotel's
  # HOTEL came out ~2.5 m tall instead of 0.65 m); world X <-> local x, world Z <-> local y after the X rotation
  bpy.context.view_layer.update()
  pts=[ob.matrix_world@Vector(v.co) for v in ob.data.vertices]
  if pts:
   dx=max(p.x for p in pts)-min(p.x for p in pts);dz=max(p.z for p in pts)-min(p.z for p in pts)
   ob.scale.x*=width/max(.001,dx);ob.scale.y*=height/max(.001,dz);bpy.context.view_layer.update()
   pts=[ob.matrix_world@Vector(v.co) for v in ob.data.vertices]
   c=Vector(((max(p.x for p in pts)+min(p.x for p in pts))/2,0,(max(p.z for p in pts)+min(p.z for p in pts))/2))
   ob.location.x+=location[0]-c.x;ob.location.z+=location[2]-c.z
  return ob
 def strip(self,group,material,path,z0,z1):
  vertices=[(x,y,z) for x,y in path for z in [z0,z1]]
  self.mesh(group,material,vertices,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(len(path)-1)],smooth=True)
 def export(self,dimensions,description):
  for (group,name),part in self.parts.items():
   me=bpy.data.meshes.new(group);me.from_pydata(part['v'],[],part['f']);me.update()
   uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',[value for pair in part['uv'] for value in pair])
   for polygon,smooth in zip(me.polygons,part['smooth']):polygon.use_smooth=smooth
   ob=bpy.data.objects.new(group+'__'+name,me);bpy.context.collection.objects.link(ob);me.materials.append(part['material']);ob['architectural_group']=group
  bpy.context.view_layer.update();meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
  # (Claude, 2026-11-11) every face turned outward: hand-built pieces (arch rings, rod caps) came out inverted and
  # rendered black
  for ob in meshes:
   bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
   bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
  for ob in meshes:
   if ob.name.startswith(('Dalles_balcons','Piliers_de_balcons','Allèges_balcons','Marquise_pierre')):
    bpy.context.view_layer.objects.active=ob
    bevel=ob.modifiers.new('Finition_des_aretes','BEVEL');bevel.width=.028;bevel.segments=2
    bpy.ops.object.modifier_apply(modifier=bevel.name)
  path=self.out/(self.key+'_claude.glb')
  bpy.ops.wm.save_as_mainfile(filepath=str(self.out/(self.key+'_claude.blend')))
  bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_apply=True,export_materials='EXPORT',export_cameras=False,export_lights=False)
  points=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box]
  stats={'key':self.key,'description':description,'dimensions_metres':dimensions,'bounds_blender':[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]],
   'triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes),'vertices':sum(len(o.data.vertices) for o in meshes),'mesh_objects':len(meshes),'materials':len(self.materials),'bytes':path.stat().st_size,'features':self.features,'ray_checks':self.checks,
   'limits':'Dimensions approximate from reference; hidden connections and construction details interpreted. No full habitable interiors. Not automatically placed in the city.'}
  (self.out/'model_info.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False));print('EXPORTED',self.key,stats['triangles'],stats['bytes'],flush=True)
  return stats

def rounded_rect(x0,y0,x1,y1,r=.1,n=5):
 points=[]
 for x,y,start in [(x1-r,y0+r,-90),(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180)]:
  for i in range(n+1):
   a=math.radians(start+i*90/n);points.append((x+r*math.cos(a),y+r*math.sin(a)))
 return points

def plant(model,x,y,z,height,mats,palm=False):
 leaf,dark,trunk,soil=mats
 if palm:
  h=height;radius=.16 if h>6 else .10
  model.rod('Palmiers_troncs',trunk,(x,y,z),(x+.10,y,z+h),radius,12,radius*.68)
  for i in range(max(12,int(h/.14))):
   zz=z+h*i/max(12,int(h/.14));model.rod('Anneaux_des_stipes',dark,(x+.10*i/max(12,int(h/.14)),y,zz),(x+.10*i/max(12,int(h/.14)),y,zz+.035),radius*1.045,10)
  for j in range(15):
   angle=j*math.tau/15;length=h*(.37 if h>6 else .48);d=Vector((math.cos(angle),math.sin(angle),0));side=Vector((-d.y,d.x,0));base=Vector((x+.1,y,z+h));last=base
   for k in range(1,9):
    t=k/8;p=base+d*length*t+Vector((0,0,length*(.5*t-.78*t*t)))
    model.rod('Palmes_rachis',trunk,last,p,.016,5)
    for sign in [-1,1]:
     spread=.47*length*math.sin(math.pi*t)*sign;tip=p+side*spread+d*length*.12+Vector((0,0,-abs(spread)*.22));mid=p.lerp(tip,.50)+Vector((0,0,.04))
     width=.035 if h>6 else .022
     model.mesh('Palmes_folioles',leaf if (j+k)%3 else dark,[tuple(p),tuple(mid-d*width),tuple(tip),tuple(mid+d*width)],[(0,1,2),(0,2,3)],smooth=True)
    last=p
 else:
  for j in range(24):
   angle=j*2.39996;length=height*(.65+.35*model.rng.random());base=Vector((x,y,z));tip=base+Vector((math.cos(angle)*length*.55,math.sin(angle)*length*.55,length*(.45+.4*model.rng.random())));mid=base.lerp(tip,.55)+Vector((0,0,length*.18));side=Vector((-math.sin(angle),math.cos(angle),0))*length*.09
   model.mesh('Plantes_feuilles',leaf if j%3 else dark,[tuple(base),tuple(mid-side),tuple(tip),tuple(mid+side)],[(0,1,2),(0,2,3)],smooth=True)

def hedge(model,a,b,z,width,height,mats,flowers=False):
 leaf,dark,trunk,soil=mats;a=Vector(a);b=Vector(b);length=(b-a).length;direction=(b-a).normalized();side=Vector((-direction.y,direction.x,0));rng=model.rng
 for i in range(max(12,int(length*95))):
  p=a.lerp(b,rng.random())+side*(rng.uniform(-.5,.5)*width);p.z=z+rng.uniform(.1,height)
  for k in range(2):
   angle=rng.random()*math.tau;r=rng.uniform(.065,.125);u=Vector((math.cos(angle),math.sin(angle),.15))*r;v=Vector((-math.sin(angle),math.cos(angle),.8))*r*.45
   model.mesh('Feuillage_haies',leaf if i%3 else dark,[tuple(p-u),tuple(p-v),tuple(p+u),tuple(p+v)],[(0,1,2),(0,2,3)],smooth=True)
 if flowers:
  petal=model.materials['Fleurs ivoire'];center=model.materials['Coeur des fleurs']
  for i in range(max(5,int(length*7))):
   p=a.lerp(b,rng.random())+side*rng.uniform(-width*.5,width*.5);p.z=z+height+rng.uniform(-.08,.15)
   for k in range(6):
    angle=k*math.tau/6;u=Vector((math.cos(angle),math.sin(angle),0))*.07;v=Vector((-u.y,u.x,.02))*.45
    model.mesh('Massifs_fleuris',petal,[tuple(p),tuple(p+u+v),tuple(p+u*1.55),tuple(p+u-v)],[(0,1,2),(0,2,3)])
   model.rod('Massifs_fleuris',center,tuple(p),tuple(p+Vector((0,0,.025))),.023,7)
