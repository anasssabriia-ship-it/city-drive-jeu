"""Actual placed building controls in Blender; no Electron city/postprocessing reproduction."""
import bpy,json,math,os
from pathlib import Path
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/corniche_buildings_20261109';MODE=os.environ.get('BUILDING_MODE','before');D=OUT/MODE;D.mkdir(exist_ok=True)
placements=json.loads((OUT/'placements.json').read_text());C=Matrix.Rotation(math.pi/2,4,'X');plan=json.loads((ROOT/'tools/corniche_elargie/route_plan.json').read_text())['p']
selected=['immeuble_angle_courbe','hotel_val_anfa_3d_v2','hotel_nassa','megarama','calypso_affine_3d_v3','halle','villa','kosakura_v3','hotel_suisse_v3','restaurant_le2']
if os.environ.get('BUILDING_SELECTED'):selected=os.environ['BUILDING_SELECTED'].split(',')
for name in selected:
 entry=next(e for e in placements if e['name']==name);bpy.ops.wm.read_factory_settings(use_empty=True);path=OUT/'before_assets'/entry['url']if MODE=='before'and(OUT/'before_assets'/entry['url']).exists()else ROOT/entry['url'];bpy.ops.import_scene.gltf(filepath=str(path));transform=C@Matrix([entry['matrix'][i::4]for i in range(4)])@C.inverted();objects=list(bpy.context.scene.objects)
 for o in objects:
  if not o.parent:o.matrix_world=transform@o.matrix_world
 bpy.context.view_layer.update();meshes=[o for o in objects if o.type=='MESH'];points=[o.matrix_world@Vector(c)for o in meshes for c in o.bound_box];lo=Vector([min(p[i]for p in points)for i in range(3)]);hi=Vector([max(p[i]for p in points)for i in range(3)]);center=(lo+hi)/2;size=max(hi-lo);game=C.inverted()@center;near=min(plan,key=lambda p:(p[0]-game.x)**2+(p[1]-game.z)**2);direction=C@Vector((near[0]-game.x,0,near[1]-game.z));direction.z=0
 if direction.length<1:direction=Vector((1,-1,0))
 direction.normalize();side=Vector((-direction.y,direction.x,0));offset=(direction+side*.38+Vector((0,0,.6))).normalized()
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=True;s.world=bpy.data.worlds.new('Control');s.world.color=(.6,.6,.6);s.view_settings.view_transform='AgX';s.render.resolution_x=1000;s.render.resolution_y=750;s.render.resolution_percentage=100
 bpy.ops.object.light_add(type='SUN');bpy.context.object.data.energy=2;bpy.context.object.rotation_euler=(.5,-.4,-.3)
 bpy.ops.mesh.primitive_plane_add(size=size*10,location=(center.x,center.y,min(0,lo.z)-.02));m=bpy.data.materials.new('Control ground');m.diffuse_color=(.3,.3,.3,1);bpy.context.object.data.materials.append(m)
 bpy.ops.object.camera_add(location=center+offset*size*1.7);cam=bpy.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=size*1.2;s.camera=cam;s.render.filepath=str(D/(name+'.png'));bpy.ops.render.render(write_still=True)
