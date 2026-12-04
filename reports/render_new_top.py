import bpy
from mathutils import Vector
p=r'C:\Users\anass\Pictures\agentic_0003_pack_glb_model (4).glb'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=p);sc=bpy.context.scene
obs=[o for o in sc.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(c) for o in obs for c in o.bound_box];lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);c=(lo+hi)/2
sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=1100;sc.render.resolution_y=800;sc.render.resolution_percentage=100;sc.view_settings.view_transform='Standard';sc.view_settings.look='Medium High Contrast'
ld=bpy.data.lights.new('top','AREA');ld.energy=5000;ld.size=50;li=bpy.data.objects.new('top',ld);sc.collection.objects.link(li);li.location=(c.x,c.y+70,c.z);li.rotation_euler=(Vector(c)-li.location).to_track_quat('-Z','Z').to_euler()
camd=bpy.data.cameras.new('top');cam=bpy.data.objects.new('top',camd);sc.collection.objects.link(cam);sc.camera=cam;cam.location=(c.x,c.y+100,c.z);cam.rotation_euler=(Vector(c)-cam.location).to_track_quat('-Z','Z').to_euler();camd.type='ORTHO';camd.ortho_scale=75
sc.render.filepath=r'C:\dev\game\reports\agentic_0003_top.png';bpy.ops.render.render(write_still=True)
