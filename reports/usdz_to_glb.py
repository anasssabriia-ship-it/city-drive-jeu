import bpy,os
SRC=r'C:\Users\anass\Pictures\agentic_0002_pack_usdz_model_textured.usdz'
OUT=r'C:\Users\anass\Pictures\agentic_0002_pack_usdz_model_textured.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=SRC)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
print('SOURCE_MESHES',len(meshes),'UV_MESHES',sum(bool(o.data.uv_layers) for o in meshes))
print('TEXTURE_IMAGES',sum(1 for i in bpy.data.images if i.source=='FILE'))
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_texcoords=True,export_normals=True,export_materials='EXPORT',export_cameras=False,export_lights=False,export_image_format='AUTO',export_apply=False)
print('EXPORTED',OUT,os.path.getsize(OUT))
