import bpy
from mathutils import Vector
for path in [r'C:\Users\anass\Pictures\agentic_0003_pack_glb_model (4).glb',r'C:\dev\game\resultats_codex\agentic_0002_pack_usdz_model\agentic_0002_pack_usdz_model_textured.glb']:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=path)
 obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
 pts=[o.matrix_world@Vector(c) for o in obs for c in o.bound_box]
 lo=[min(v[i] for v in pts) for i in range(3)];hi=[max(v[i] for v in pts) for i in range(3)]
 print(path,'mesh',len(obs),'bounds',lo,hi,'size',[hi[i]-lo[i] for i in range(3)])
