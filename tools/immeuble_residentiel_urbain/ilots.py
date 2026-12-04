"""Compte les îlots (parties détachées) d'un glb et leur taille en triangles (2026-12-03), pour comprendre une décimation qui cale.
    blender -b --python tools/immeuble_residentiel_urbain/ilots.py -- entree.glb"""
import bpy, bmesh, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o = [x for x in bpy.context.scene.objects if x.type == 'MESH'][0]
bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=float(a[1]) if len(a) > 1 else 1e-6)
vu = set(); tailles = []
for f in bm.faces:
    if f.index in vu: continue
    pile = [f]; vu.add(f.index); n = 0
    while pile:
        g = pile.pop(); n += 1
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in vu: vu.add(h.index); pile.append(h)
    tailles.append(n)
tailles.sort()
import statistics
print('ILOTS', len(tailles), 'faces', sum(tailles), 'ilots<=4 faces', sum(1 for t in tailles if t <= 4), 'faces dans ilots<=20', sum(t for t in tailles if t <= 20), 'plus gros', tailles[-5:])
