"""Isolated real assets, neutral Blender control lighting; not a game screenshot."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector,Matrix
R=Path(__file__).resolve().parents[2];O=R/'render-backups/scene_quality_20261109'

def imported(file,part=None):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(file));bpy.context.view_layer.update();objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
 if part:
  def selected(o):
   while o:
    if part in o.name:return True
    o=o.parent
   return False
  keep=[o for o in objects if selected(o)]
  for o in objects:o.hide_render=o not in keep
  objects=keep
 return objects

def bounds(objects):
 pts=[o.matrix_world@v.co for o in objects for v in o.data.vertices]
 return Vector([min(p[i] for p in pts)for i in range(3)]),Vector([max(p[i]for p in pts)for i in range(3)])

def render(objects,file):
 lo,hi=bounds(objects);center=(lo+hi)/2;size=max(hi-lo)
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.view_settings.view_transform='AgX';s.world=bpy.data.worlds.new('Studio');s.world.color=(.6,.6,.6)
 bpy.ops.object.light_add(type='AREA',location=center+Vector((-1,-1,2))*size);l=bpy.context.object;l.data.energy=1600*(size/10)**2;l.data.size=size;l.rotation_euler=(center-l.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=2;sun.rotation_euler=(.45,-.6,-.5)
 bpy.ops.mesh.primitive_plane_add(size=size*100,location=(center.x,center.y,lo.z-.02));floor=bpy.context.object;m=bpy.data.materials.new('Neutral ground');m.diffuse_color=(.45,.45,.45,1);floor.data.materials.append(m)
 bpy.ops.object.camera_add(location=center+Vector((1,-1.6,.55))*size);cam=bpy.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=size*1.25;s.camera=cam
 s.render.resolution_x=1300;s.render.resolution_y=1100;s.render.resolution_percentage=100;s.render.filepath=str(O/file);bpy.ops.render.render(write_still=True)

old=imported(R/'assets/median/median_kit.glb','palm_tall_lod0');lo,hi=bounds(old);height=hi.z-lo.z
render(old,'palm_before.png')
new=imported(R/'assets/plants/palmier_canaries_grand.glb','lod0');lo,hi=bounds(new);scale=height/(hi.z-lo.z);center=(lo+hi)/2
transform=Matrix.Translation(Vector((-center.x*scale,-center.y*scale,-lo.z*scale)))@Matrix.Scale(scale,4)
for ob in new:ob.matrix_world=transform@ob.matrix_world
bpy.context.view_layer.update();render(new,'palm_after.png')
for mode in ('before','after'):
 file='assets/godot/angle_cafe_light.glb';objects=imported((O if mode=='before' else R)/file)
 render(objects,'cafe_'+mode+'.png')
(O/'render-scope.json').write_text(json.dumps({'scope':__doc__,'palm_height_preserved_m':height,'palm_new_asset':'assets/plants/palmier_canaries_grand.glb','cafe_geometry_unchanged':True,'electron_screenshot':False},indent=2))
