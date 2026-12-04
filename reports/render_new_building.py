import bpy
from mathutils import Vector
p=r'C:\Users\anass\Pictures\agentic_0003_pack_glb_model (4).glb'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=p)
sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=1400;sc.render.resolution_y=900;sc.view_settings.view_transform='Standard';sc.view_settings.look='Medium High Contrast';sc.world=bpy.data.worlds.new('w');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.85,.88,.92,1)
obs=[o for o in sc.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(c) for o in obs for c in o.bound_box];lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);c=(lo+hi)/2
bpy.ops.object.light_add(type='AREA',location=(20,50,-20));bpy.context.object.data.energy=6000;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=40
camd=bpy.data.cameras.new('c');cam=bpy.data.objects.new('c',camd);sc.collection.objects.link(cam);sc.camera=cam;cam.location=c+Vector((50,30,-70));cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler();camd.type='ORTHO';camd.ortho_scale=80
sc.render.filepath=r'C:\dev\game\reports\agentic_0003_preview.png';bpy.ops.render.render(write_still=True)
