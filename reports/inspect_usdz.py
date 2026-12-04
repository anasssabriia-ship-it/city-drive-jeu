import bpy,math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=r'C:\Users\anass\Pictures\agentic_0002_pack_usdz_model.usdz')
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
print('MESHES',len(objs),'MATS',len(bpy.data.materials))
for o in objs:
 print('OBJ',o.name,len(o.data.polygons),[m.name if m else '-' for m in o.data.materials])
pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
lo=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)));hi=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)));center=(lo+hi)/2
print('BOUNDS',tuple(lo),tuple(hi),'SIZE',tuple(hi-lo))
sc=bpy.context.scene;sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=1400;sc.render.resolution_y=1200;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.filepath=r'C:\dev\game\reports\agentic_usdz_preview.png'
sc.world=bpy.data.worlds.new('World');sc.world.color=(0.8,0.8,0.8)
# floor
bpy.ops.mesh.primitive_plane_add(size=100,location=(center.x,lo.y-0.15,center.z),rotation=(math.radians(90),0,0));floor=bpy.context.object;floor.name='preview_floor';floor.data.materials.append(bpy.data.materials.new('Floor'))
floor.data.materials[0].diffuse_color=(0.82,0.82,0.82,1)
# lamps
for loc,power,size in [((15,25,40),5000,18),((-30,10,20),2800,14)]:
 data=bpy.data.lights.new('Area','AREA');data.energy=power;data.shape='DISK';data.size=size;ob=bpy.data.objects.new('Area',data);sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(center- ob.location).to_track_quat('-Z','Y').to_euler()
camd=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',camd);sc.collection.objects.link(cam);sc.camera=cam;cam.location=center+Vector((45,50,40));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();camd.type='ORTHO';camd.ortho_scale=max((hi-lo).x,(hi-lo).y)*1.35
bpy.ops.render.render(write_still=True)
