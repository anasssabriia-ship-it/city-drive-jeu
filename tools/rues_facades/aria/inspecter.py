# Blender : parties détachées du café Aria (angle_cafe_light.glb) -> liste des « personnes » cuites dans le modèle
import bpy, bmesh, json, sys
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\godot\angle_cafe_light.glb')
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
res = []
for o in obs:
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    M = o.matrix_world
    # composantes connexes
    vu = set(); comps = []
    for v in bm.verts:
        if v.index in vu: continue
        pile = [v]; vu.add(v.index); c = []
        while pile:
            a = pile.pop(); c.append(a.index)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in vu: vu.add(b.index); pile.append(b)
        comps.append(c)
    print(o.name, len(bm.verts), 'composantes', len(comps))
    for c in comps:
        ps = [M @ bm.verts[i].co for i in c]
        mn = Vector((min(p.x for p in ps), min(p.y for p in ps), min(p.z for p in ps)))
        mx = Vector((max(p.x for p in ps), max(p.y for p in ps), max(p.z for p in ps)))
        res.append({'obj': o.name, 'n': len(c), 'min': list(mn), 'max': list(mx)})
json.dump(res, open(r'C:\dev\game\tools\rues_facades\aria\composantes.json', 'w'))
print('total', len(res))
