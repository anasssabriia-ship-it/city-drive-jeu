"""Actual added geometry on a neutral facade fixture, not a full-game capture."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/graphics_relief_20261109'
data=json.loads((OUT/'geometry-review.json').read_text())
def mat(name,c):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*c,1);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.78;return m
def rgb(s):
 return [((int(s[i:i+2],16)/255+.055)/1.055)**2.4 for i in (1,3,5)]
for mode,objects in data['modes'].items():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 white=mat('wall',rgb(data['colors']['wall']));trim=mat('trim',rgb(data['colors']['trim']));glass=mat('glass',rgb(data['colors']['glass']));floor=mat('ground',(.25,.25,.25))
 def box(loc,dims,m):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.dimensions=dims;o.data.materials.append(m)
 # Game Y-up converted to Blender Z-up, facade toward -Y.
 box((6,.1,8.1),(12,.2,16.2),white)
 # Flat atlas layout represented with rectangles; same in both comparisons.
 for x in (1.5,4.5,7.5,10.5):
  for j in range(3):
   y=4.2+j*3+(128-14-98/2)*12/512
   box((x,-.008,y),(1.5,.008,108*12/512),trim)
   box((x,-.014,y),(54*12/512,.008,98*12/512),glass)
 for item in objects:
  vv=[(v[0],-v[2],v[1]) for v in item['vertices']];idx=item['triangles'];me=bpy.data.meshes.new(item['name']);me.from_pydata(vv,[],[idx[i:i+3] for i in range(0,len(idx),3)]);me.update();o=bpy.data.objects.new(item['name'],me);bpy.context.collection.objects.link(o);o.data.materials.append(mat(item['name'],item['color']))
 box((6,0,-.10),(60,60,.2),floor)
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.view_settings.view_transform='AgX';s.world=bpy.data.worlds.new('Studio');s.world.color=(.65,.65,.65)
 bpy.ops.object.light_add(type='SUN',location=(-5,-8,20));sun=bpy.context.object;sun.rotation_euler=(.55,-.5,-.5);sun.data.energy=2
 bpy.ops.object.light_add(type='AREA',location=(2,-10,12));l=bpy.context.object;l.data.energy=1000;l.data.size=10;l.rotation_euler=(Vector((6,0,8))-l.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO'
 for name,eye,target,scale in [('facade',(20,-17,13),(6,0,9),18),('grille',(6.7,-3.5,1.0),(6,-1.8,.05),2.3)]:
  if name=='grille':continue
  cam.location=eye;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
  s.render.resolution_x=1200;s.render.resolution_y=1000;s.render.resolution_percentage=100;s.render.filepath=str(OUT/f'{mode}_{name}.png');bpy.ops.render.render(write_still=True)
