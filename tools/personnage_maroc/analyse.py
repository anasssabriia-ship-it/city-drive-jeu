"""Analyse du personnage fourni (2026-11-23) : morceaux connexes, hauteur réelle, os les plus influents par morceau.
    blender -b --python tools/personnage_maroc/analyse.py -- modele.glb"""
import bpy, bmesh, sys
from mathutils import Vector
src = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
o = max([x for x in bpy.data.objects if x.type == 'MESH'], key=lambda x: len(x.data.vertices)); arm = [x for x in bpy.data.objects if x.type == 'ARMATURE'][0]
print('ARM', arm.name, arm.matrix_world.to_scale(), 'OBJ', o.name, o.matrix_world.to_scale(), 'parent', o.parent and o.parent.name)
V = [o.matrix_world @ v.co for v in o.data.vertices]
print('HAUT', min(v.z for v in V), max(v.z for v in V), 'LARG', min(v.x for v in V), max(v.x for v in V), 'n', len(V), len(o.data.polygons))
bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.verts.ensure_lookup_table()
vu = set(); comps = []
for v in bm.verts:
    if v.index in vu: continue
    pile = [v]; vu.add(v.index); c = []
    while pile:
        x = pile.pop(); c.append(x.index)
        for e in x.link_edges:
            y = e.other_vert(x)
            if y.index not in vu: vu.add(y.index); pile.append(y)
    comps.append(c)
comps.sort(key=len, reverse=True)
names = {g.index: g.name for g in o.vertex_groups}
for c in comps[:15]:
    P = [o.matrix_world @ bm.verts[i].co for i in c]
    bb = [min(p.x for p in P), max(p.x for p in P), min(p.y for p in P), max(p.y for p in P), min(p.z for p in P), max(p.z for p in P)]
    print('COMP', len(c), [round(b, 3) for b in bb])
print('NCOMP', len(comps))
