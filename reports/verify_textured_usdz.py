import bpy
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.usd_import(filepath=r'C:\Users\anass\Pictures\agentic_0002_pack_usdz_model_textured.usdz')
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
print('MESHES',len(objs),'MATERIALS',len(bpy.data.materials),'UV_MESHES',sum(bool(o.data.uv_layers) for o in objs))
for m in bpy.data.materials:
 ims=[n.image.name for n in m.node_tree.nodes if n.type=='TEX_IMAGE'] if m.use_nodes else []
 if ims: print('TEXTURED',m.name,ims)
