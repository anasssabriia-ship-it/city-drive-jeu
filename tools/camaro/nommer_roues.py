"""Camaro 1970 (Codex, resultats_codex/camaro_1970_3mo, déjà allégée : on n'y touche pas) : regroupe les pièces de chaque
roue (pneu, jante, disque, étrier) en WheelFL/FR/RL/RR pour tools/unreal/voiture_squelette.py. Avant = +Y du modèle
(calandre dense, porte-à-faux arrière plus long), gauche = -X.
    blender -b --python tools/camaro/nommer_roues.py  ->  assets/cars/camaro_1970_roues.glb"""
import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\cars\camaro_1970.glb')
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in ms:                                  # (hiérarchie Sketchfab : on fige les transformations)
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
def bb(o):
    P = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])
ESSIEUX = {'F': 1.43, 'R': -1.29}
coins = {}
for o in ms:
    a, b = bb(o); c = (a + b) / 2
    if b.z > .74 or (b - a).length < .05: continue
    if not (.5 <= abs(c.x) <= .95 and a.x * b.x >= 0): continue
    for e, y in ESSIEUX.items():
        if abs(c.y - y) < .3 and a.y > y - .42 and b.y < y + .42:
            coins.setdefault(e + ('L' if c.x < 0 else 'R'), []).append(o)
for k, objs in coins.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.data = o.data.copy(); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join(); bpy.context.object.name = 'Wheel' + k
    print('ROUE', k, len(objs), 'pièces', tuple(round(x, 2) for x in bb(bpy.context.object)[0]), tuple(round(x, 2) for x in bb(bpy.context.object)[1]))
for o in list(bpy.context.scene.objects):
    if o.type == 'EMPTY': bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=r'C:\dev\game\assets\cars\camaro_1970_roues.glb', export_format='GLB')
