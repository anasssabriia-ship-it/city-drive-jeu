import bpy
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.usd_import(filepath=r'C:\Users\anass\Pictures\agentic_0002_pack_usdz_model.usdz')
for m in bpy.data.materials:print(m.name,dict(m.items()),tuple(m.diffuse_color))
