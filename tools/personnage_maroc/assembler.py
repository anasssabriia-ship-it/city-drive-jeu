"""Assemble le joueur : travail/joueur_brut.glb + texture couleur retouchée (texture_visage.png) ; toutes les images à
2048 px au plus -> travail/joueur.glb.
    blender -b --python tools/personnage_maroc/assembler.py"""
import bpy
from pathlib import Path
W = Path(r'C:\dev\game\resultats_codex\personnage_maroc_20261123\travail')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(W / 'joueur_brut.glb'))
for x in [x for x in bpy.data.objects if x.type == 'MESH' and len(x.data.vertices) < 1000]: bpy.data.objects.remove(x)
o = max([x for x in bpy.data.objects if x.type == 'MESH'], key=lambda x: len(x.data.vertices))
neuf = bpy.data.images.load(str(W / 'texture_visage.png'))
for m in o.data.materials:
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links):
            print('COULEUR', n.image.name, '->', neuf.name); n.image = neuf
for im in bpy.data.images:
    if im.size[0] > 2048: im.scale(2048, 2048 * im.size[1] // im.size[0])
bpy.ops.export_scene.gltf(filepath=str(W / 'joueur.glb'), export_format='GLB', export_skins=True, export_animations=False, export_image_format='JPEG', export_jpeg_quality=92)
print('EXPORT', W / 'joueur.glb')
