"""Bourgogne 4 (2026-11-27) : la petite maison blanche posée hier à Zerktouni / Bourgogne 2 (#22 :
assets/villa_corniche/maison_opera.glb, GLB en coordonnées du monde de la corniche) ramenée à la convention des modules
(façade + clôture à portillon en z = 0, maison vers -z, x = 0 au bout gauche u = -1,9 de tools/villa_corniche/plan.json
'opera', base inchangée) -> assets/bourgogne4/villa_opera.glb. Même maison, mêmes textures (l'original n'est pas modifié).
    blender -b --python tools/bourgogne4/villa_module.py"""
import bpy, json
from mathutils import Matrix
P = json.load(open('C:/dev/game/tools/villa_corniche/plan.json'))['opera']; K, d, n = P['K'], P['d'], P['n']; UMIN = -1.9
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='C:/dev/game/assets/villa_corniche/maison_opera.glb')
obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs:
    o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
# Blender (bx, by, bz) = glTF (bx, bz, -by) ; u = (P - K).d, v = (P - K).n (v : vers la maison) ; module : x = u - UMIN, z_gltf = -v
M = Matrix(((d[0], -d[1], 0, -(K[0] * d[0] + K[1] * d[1]) - UMIN),
            (n[0], -n[1], 0, -(K[0] * n[0] + K[1] * n[1])),
            (0, 0, 1, 0), (0, 0, 0, 1)))
for o in obs: o.data.transform(M); o.data.update()
for o in obs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath='C:/dev/game/assets/bourgogne4/villa_opera.glb', export_format='GLB', use_selection=True, export_image_format='AUTO')
print('VILLA ok')
