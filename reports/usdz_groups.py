import bpy
from mathutils import Vector
p=r'C:\Users\anass\Pictures\agentic_0002_pack_usdz_model.usdz'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.usd_import(filepath=p)
groups={'front':('Central_bow_frontage','West_loggia_elevation','East_ribbon_elevation'),'rear':('Rear_elevation',),'east':('East_return',),'west':('West_return',)}
for g,terms in groups.items():
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH' and any(x in o.name for x in terms)]
 pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
 lo=[min(p[i] for p in pts) for i in range(3)];hi=[max(p[i] for p in pts) for i in range(3)]
 print(g,len(objs),'bounds',lo,hi,'size',[hi[i]-lo[i] for i in range(3)])
