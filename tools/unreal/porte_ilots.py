# Analyse (2026-11-13) : la portière conducteur de la S600 est-elle faite d'îlots séparés de la caisse ?
# blender -b -P porte_ilots.py -- assets/cars/mercedes_s600_lite.glb  -> export_unreal/porte_ilots.json + image
import bpy, bmesh, sys, os, json
from mathutils import Vector
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.lower().startswith('wheel')]
roues = {o.name: o.matrix_world.translation.copy() for o in bpy.context.scene.objects if o.name.lower().startswith('wheel')}
res = []
tous = []
for o in objs:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bm.faces.ensure_lookup_table()
    vu = set();
    for f in bm.faces:
        if f.index in vu: continue
        pile = [f]; ilot = []; vu.add(f.index)
        while pile:
            g = pile.pop(); ilot.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in vu: vu.add(h.index); pile.append(h)
        pts = [v.co.copy() for g in ilot for v in g.verts]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        tous.append({'objet': o.name, 'faces': len(ilot), 'min': list(mn), 'max': list(mx)})
    bm.free()
json.dump({'roues': {k: list(v) for k, v in roues.items()}, 'ilots': tous}, open(r'C:\dev\game\export_unreal\porte_ilots.json', 'w'), indent=0)
print('îlots', len(tous))
