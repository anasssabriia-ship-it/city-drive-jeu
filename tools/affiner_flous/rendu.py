"""Rendu de contrôle (Workbench, couleur de texture, lumière plate) : une vue 3/4 et deux vues proches de façade,
caméras calculées sur les bornes du modèle -> mêmes vues pour l'avant et l'après.
    blender -b --python tools/affiner_flous/rendu.py -- <modele.glb> <prefixe_sortie>"""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; SRC, PRE = a[:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); c = (lo + hi) / 2; d = hi - lo
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'TEXTURE'
sc.render.resolution_x, sc.render.resolution_y = 1200, 900
w = bpy.data.worlds.new('w'); sc.world = w; w.color = (.75, .78, .82)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
def vue(nom, eye, cible):
    cam.location = eye; cam.rotation_euler = (cible - eye).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{PRE}_{nom}.png'; bpy.ops.render.render(write_still=True)
R = max(d.x, d.y) * 1.6
vue('ensemble', c + Vector((R * .7, -R * .9, d.z * .6)), c)
# proches : façade -Y et façade +X, à hauteur du 1er étage, cadrage ~ 1/4 de la largeur
f = Vector((c.x - d.x * .15, lo.y, lo.z + d.z * .3)); vue('proche_a', f + Vector((0, -max(d.x, d.z) * .45, 0)), f)
g = Vector((hi.x, c.y + d.y * .1, lo.z + d.z * .45)); vue('proche_b', g + Vector((max(d.y, d.z) * .45, 0, 0)), g)
