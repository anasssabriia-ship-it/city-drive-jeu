"""Bâtiment de bureaux minimaliste (Hi3D, allégé) remis aux conventions du kit Zerktouni (2026-11-26) : mètres
(hauteur 29 m : RDC commercial + 7 étages + acrotère), façade blanche à 9 travées (normale -X du scan ; la façade vitrée courbe est à l'arrière) en z = 0 tournée
vers +z, immeuble vers -z, x = 0..largeur, base y = 0.
    blender -b --python tools/bureaux_minimaliste/normaliser.py -- entree.glb sortie.glb [hauteur_m]"""
import sys, math, bpy
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; HAUT = float(a[2]) if len(a) > 2 else 29.0
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in ms:                                     # transformations des nœuds appliquées dans le maillage
    o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
P = [v.co for o in ms for v in o.data.vertices]
s = HAUT / (max(p.z for p in P) - min(p.z for p in P))          # Blender Z = haut (glTF Y)
# glTF -X (normale de la façade blanche) -> glTF +Z : en axes Blender, rotation de -90° autour de Z (haut)
R = Matrix.Rotation(math.radians(-90), 4, 'Z') @ Matrix.Scale(s, 4)
for o in ms: o.data.transform(R)
P = [v.co for o in ms for v in o.data.vertices]
# glTF : x = Blender X, z = -Blender Y -> façade (z max glTF) = Blender Y min -> à 0 ; x min -> 0 ; base -> 0
t = Vector((-min(p.x for p in P), -min(p.y for p in P), -min(p.z for p in P)))
for o in ms: o.data.transform(Matrix.Translation(t))
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_image_format='AUTO')
