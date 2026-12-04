import bpy
p=bpy.ops.wm.usd_export.get_rna_type().properties['export_textures_mode']
print(p.description)
print([(i.identifier,i.name) for i in p.enum_items])
