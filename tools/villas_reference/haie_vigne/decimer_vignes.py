"""Vignes retombantes de Codex allégées (2026-11-21) : ~18 000 -> ~3 000 triangles (petites vrilles retirées, décimation),
texture 4096 jpg -> 512 png. Sorties dans tools/villas_reference/haie_vigne/.
    blender -b --python tools/villas_reference/haie_vigne/decimer_vignes.py"""
import bpy, bmesh, os
from pathlib import Path
ICI = Path(r'C:\dev\game\tools\villas_reference\haie_vigne'); RC = Path(r'C:\dev\game\resultats_codex')
SRC = {'vigne_a': RC / 'realistic_vine_plants_3d_model_free.glb', 'vigne_b': RC / 'vine_branch_3d_model_free (1).glb'}
import sys
CIBLE = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else 3000
for nom, src in SRC.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src))
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # petites pièces (vrilles, bourgeons) retirées
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    seen = set(); petits = []
    for f in bm.faces:
        if f.index in seen: continue
        pile = [f]; comp = []; seen.add(f.index)
        while pile:
            g = pile.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); pile.append(h)
        if sum(x.calc_area() for x in comp) < 2.5e-4: petits += comp
    bmesh.ops.delete(bm, geom=petits, context='FACES'); bm.to_mesh(o.data); bm.free()
    n0 = sum(len(p.vertices) - 2 for p in o.data.polygons)
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, CIBLE / max(n0, 1)); m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier='d')
    n1 = sum(len(p.vertices) - 2 for p in o.data.polygons)
    img = [n.image for mat in o.data.materials if mat and mat.use_nodes for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image][0]
    img.scale(512, 512); img.filepath_raw = str(ICI / (nom + '.png')); img.file_format = 'PNG'; img.save()
    bpy.ops.export_scene.gltf(filepath=str(ICI / (nom + '_%d.glb' % CIBLE)), export_format='GLB', export_materials='NONE', use_selection=False)
    print('VIGNE', nom, n0, '->', n1)
