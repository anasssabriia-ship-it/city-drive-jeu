"""Rochers de plage pour Unreal (2026-11-23) : rocher_concarneau_lite.glb et RocherPlage13.glb (beach_rocks13 à 3 000 tri)
-> transformations appliquées, un seul objet, origine au centre de la base (z = 0 au point le plus bas), textures écrites
en PNG/JPG à côté (couleur, rugosité/métal), GLB sans hiérarchie : tools/retouches_20261123/modeles/{Concarneau,Plage13}.glb
+ .json (dimensions, matériaux).
    (RocherPlage13.glb : blender -b --python tools/rochers_plage/alleger.py -- assets/rochers_plage/source/beach-rocks13.glb tools/retouches_20261123/modeles/RocherPlage13.glb 3000 2048)
    blender -b --python tools/retouches_20261123/preparer_rochers.py   (puis textures : *_c.png sont des JPEG -> *_c.jpg)"""
import bpy, json, os
from mathutils import Vector
from pathlib import Path
OUT = Path(r'C:\dev\game\tools\retouches_20261123\modeles')
SRC = {'Concarneau': Path(r'C:\dev\game\assets\rochers_plage\rocher_concarneau_lite.glb'), 'Plage13': OUT / 'RocherPlage13.glb',
       # (2026-11-23, « mets celui-là » : Nordic Beach Rock Formation, Megascans, allégé à 5 000 tri par tools/rochers_plage/alleger.py)
       'Nordic': Path(r'C:\dev\game\assets\rochers_plage\nordic_beach_rock_lite.glb')}
if os.environ.get('CASA_ROCHERS'): SRC = {k: v for k, v in SRC.items() if k in os.environ['CASA_ROCHERS'].split(',')}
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
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    cx = (min(v.x for v in bb) + max(v.x for v in bb)) / 2; cy = (min(v.y for v in bb) + max(v.y for v in bb)) / 2; z0 = min(v.z for v in bb)
    for v in o.data.vertices: v.co -= Vector((cx, cy, z0))
    for x in [x for x in bpy.data.objects if x != o]: bpy.data.objects.remove(x)
    dims = [max(v.co[k] for v in o.data.vertices) - min(v.co[k] for v in o.data.vertices) for k in range(3)]
    mats = []
    for m in o.data.materials:
        roles = {}
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                lien = [l.to_socket.name for l in n.outputs[0].links] + [l2.to_socket.name for l in n.outputs[0].links for l2 in getattr(l.to_node, 'outputs', [])[0].links] if n.outputs[0].links else []
                role = 'c' if any('Base Color' in s for s in lien) else 'n' if any(s == 'Normal' for s in lien) else 'orm'
                f = OUT / ('%s_%s.png' % (nom, role)); n.image.filepath_raw = str(f); n.image.file_format = 'PNG'; n.image.save(); roles[role] = f.name
        mats.append([m.name, roles])
    bpy.ops.export_scene.gltf(filepath=str(OUT / (nom + '.glb')), export_format='GLB', use_selection=False, export_materials='EXPORT')
    (OUT / (nom + '.json')).write_text(json.dumps(dict(dimensions_m=dims, materiaux=mats, triangles=sum(len(p.vertices) - 2 for p in o.data.polygons))))
    print('ROCHER', nom, [round(d, 2) for d in dims], mats)
