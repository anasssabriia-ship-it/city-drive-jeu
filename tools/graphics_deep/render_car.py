"""Inspected BMW source with the same finish parameters as vehicleFinish.js.
Preview only: Blender lighting/material interpretation differs from Electron.
"""
import bpy,math,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2];O=R/'render-backups/graphics_deep_20261109'
for mode in ('before','after'):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(R/'assets/cars/bmw_m8.glb'));bpy.context.view_layer.update()
 objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@v.co for o in objects for v in o.data.vertices];lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
 colours={m.name:list(m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value) for m in bpy.data.materials if m.use_nodes and m.node_tree.nodes.get('Principled BSDF')}
 if mode=='after':
  for m in bpy.data.materials:
   if not m.use_nodes:continue
   p=m.node_tree.nodes.get('Principled BSDF')
   if not p:continue
   if m.name=='Material':p.inputs['Coat Weight'].default_value=.65;p.inputs['Coat Roughness'].default_value=.14
   if m.name=='Material.007':p.inputs['Metallic'].default_value=0;p.inputs['Roughness'].default_value=max(.065,p.inputs['Roughness'].default_value)
   if m.name=='MA_tire_003':p.inputs['Metallic'].default_value=0;p.inputs['Roughness'].default_value=max(.85,p.inputs['Roughness'].default_value)
  for ob in objects:
   if not any(mat.name=='Material' for mat in ob.data.materials):continue
   mesh=ob.data;mesh.calc_loop_triangles();neighbours={};face_data=[]
   def key(co):return tuple(round(v,5) for v in co)
   for tri in mesh.loop_triangles:
    a,b,c=[mesh.vertices[i].co for i in tri.vertices];area=(b-a).cross(c-a);normal=area.normalized();face_data.append((tri,normal,area))
    for i in tri.vertices:neighbours.setdefault(key(mesh.vertices[i].co),[]).append((normal,area))
   normals=[Vector((0,0,1)) for _ in mesh.loops]
   for tri,normal,area in face_data:
    for vi,li in zip(tri.vertices,tri.loops):
     v=sum((a for n,a in neighbours[key(mesh.vertices[vi].co)] if normal.dot(n)>=math.cos(math.pi/4)),Vector((0,0,0)))
     normals[li]=v.normalized() if v.length else normal
   for poly in mesh.polygons:poly.use_smooth=True
   mesh.normals_split_custom_set(normals)
  assert all(list(bpy.data.materials[n].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value)==c for n,c in colours.items())
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True;s.view_settings.view_transform='AgX';s.world=bpy.data.worlds.new('Studio');s.world.color=(.5,.5,.5)
 for offset,energy,size in [((1,-1,2),1400,1.4),((-1,1,1.2),900,1.0)]:
  bpy.ops.object.light_add(type='AREA',location=center+Vector(offset)*span);l=bpy.context.object;l.data.energy=energy*(span/5)**2;l.data.shape='DISK';l.data.size=size*span;l.rotation_euler=(center-l.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.mesh.primitive_plane_add(size=span*100,location=(center.x,center.y,lo.z-.015));floor=bpy.context.object;mat=bpy.data.materials.new('Neutral floor');mat.diffuse_color=(.16,.16,.16,1);floor.data.materials.append(mat)
 bpy.ops.object.camera_add(location=center+Vector((1.0,-1.4,.65))*span);cam=bpy.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=span*1.35;s.camera=cam
 s.render.resolution_x=1400;s.render.resolution_y=850;s.render.resolution_percentage=100;s.render.filepath=str(O/f'bmw_{mode}.png');bpy.ops.render.render(write_still=True)
