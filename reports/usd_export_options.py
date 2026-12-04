import bpy
p=bpy.ops.wm.usd_export.get_rna_type().properties
print([x.identifier for x in p])
for n in ['filepath','export_materials','export_textures','relative_paths','root_prim_path','convert_orientation','export_usdz']:
 try: print(n,p[n].description,p[n].default)
 except: pass
