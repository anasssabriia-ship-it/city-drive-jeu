"""Rochers de la côte d'El Hank d'après les deux modèles fournis par l'utilisateur (2026-11-21), allégés :
  - RocherBloc   <- resultats_codex/altered_volcanic_rocks_spain.glb (2,8 M tri, 4 textures 8K) ;
  - RocherDalle  <- resultats_codex/riverside_rocks.glb (200 000 tri, textures 41 Mo).
Décimation à ~2 500 triangles, origine au centre de la base, textures (couleur, normale) ramenées à 1024 px en PNG.
Sorties : tools/el_hank/modeles/{RocherBloc,RocherDalle}.glb + *_<matériau>_{c,n}.png.
    blender -b --python tools/el_hank/rochers.py"""
import bpy, bmesh
from mathutils import Vector
from pathlib import Path
ICI = Path(r'C:\dev\game\tools\el_hank'); OUT = ICI / 'modeles'; OUT.mkdir(parents=True, exist_ok=True)
RC = Path(r'C:\dev\game\resultats_codex')
SRC = {'RocherBloc': RC / 'altered_volcanic_rocks_spain.glb', 'RocherDalle': RC / 'riverside_rocks.glb'}
CIBLE = 2500
for nom, src in SRC.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src))
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free()
    n0 = sum(len(p.vertices) - 2 for p in me.polygons)
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, CIBLE / n0); m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier='d')
    # origine : centre en plan, base au sol (z min) ; scans orientés z haut dans Blender
    bb = [Vector(c) for c in o.bound_box]; cx = sum(v.x for v in bb) / 8; cy = sum(v.y for v in bb) / 8; zmin = min(v.z for v in bb)
    me.transform(__import__('mathutils').Matrix.Translation((-cx, -cy, -zmin))); me.update()
    n1 = sum(len(p.vertices) - 2 for p in me.polygons)
    # textures : toutes réduites à 1024 ; couleur et normale de chaque matériau retrouvées en remontant depuis le BSDF
    for im in bpy.data.images:
        if im.size[0] > 1024: im.scale(1024, 1024)
    def amont(sock):
        vus, pile = [], [l.from_node for l in sock.links]
        while pile:
            nd = pile.pop()
            if nd.type == 'TEX_IMAGE' and nd.image: vus.append(nd.image); continue
            for s in nd.inputs: pile += [l.from_node for l in s.links]
        return vus
    ordre = []
    for mat in me.materials:                                         # (bloc : matériaux « unlit », une image couleur chacun)
        roles = {}
        for nd in (mat.node_tree.nodes if mat and mat.use_nodes else []):
            if nd.type != 'TEX_IMAGE' or not nd.image: continue
            vers = [l.to_node.type for l in nd.outputs['Color'].links]
            role = 'n' if 'NORMAL_MAP' in vers else ('c' if nd.image.colorspace_settings.name == 'sRGB' else None)
            if role and role not in roles:
                roles[role] = nd.image; nd.image.filepath_raw = str(OUT / ('%s_%s_%s.png' % (nom, mat.name, role))); nd.image.file_format = 'PNG'; nd.image.save()
        ordre.append([mat.name if mat else '', sorted(roles)])
    import json; (OUT / (nom + '.json')).write_text(json.dumps(dict(materiaux=ordre, triangles=n1, taille=[round(v, 2) for v in o.dimensions])))
    for mat in me.materials:                                         # (matériaux gardés pour les emplacements, sans images)
        if mat and mat.use_nodes:
            for nd in list(mat.node_tree.nodes):
                if nd.type == 'TEX_IMAGE': mat.node_tree.nodes.remove(nd)
    bpy.ops.export_scene.gltf(filepath=str(OUT / (nom + '.glb')), export_format='GLB')   # (textures à part, matériaux refaits dans Unreal)
    print('ROCHER', nom, n0, '->', n1, 'tri ; taille', [round(v, 2) for v in o.dimensions], 'matériaux', [m_.name for m_ in me.materials])
