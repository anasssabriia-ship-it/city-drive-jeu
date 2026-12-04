"""Bourgogne 2 (2026-11-26) : copie EN MIROIR d'un immeuble d'angle (angle à droite -> angle à gauche) pour les coins d'îlot
où le coin de rue tombe au bout gauche d'une rangée (consigne de l'utilisateur : « si on le place à droite sa courbe doit
être à droite »). x -> -x appliqué aux sommets, puis faces retournées (ordre des sommets et normales) : rien n'est retourné
vers l'intérieur ; puis décalage pour garder x >= 0 (façade en z = 0, base y = 0 inchangées). blanc_angle n'a ni enseigne
ni texte (fiche tools/zerktouni/fiches/blanc_angle.py) : rien à retoucher dans les textures.
    blender -b --python tools/bourgogne2/miroir.py -- assets/zerktouni/blanc_angle.glb assets/bourgogne2/blanc_angle_miroir.glb"""
import bpy, sys
from mathutils import Matrix
src, dst = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs:                                                     # transformations appliquées dans les maillages
    o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
xmax = max((o.data.vertices[i].co.x for o in obs for i in range(len(o.data.vertices))), default=0.0)
M = Matrix.Translation((xmax, 0, 0)) @ Matrix.Scale(-1, 4, (1, 0, 0))   # (Blender x = glTF x)
for o in obs:
    o.data.transform(M); o.data.flip_normals(); o.data.update()
for o in obs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=90)
print('MIROIR', dst, 'décalage x', round(xmax, 3))
