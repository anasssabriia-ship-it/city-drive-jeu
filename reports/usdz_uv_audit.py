import bpy
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.usd_import(filepath=r'C:\Users\anass\Pictures\agentic_0002_pack_usdz_model.usdz')
for o in bpy.context.scene.objects:
 if o.type=='MESH' and o.data.uv_layers: print(o.name,'uv',len(o.data.uv_layers),'mats',','.join(m.name for m in o.data.materials if m))
