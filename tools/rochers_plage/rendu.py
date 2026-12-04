"""Image de contrôle d'un rocher (2026-11-23) : même caméra, même lumière, même résolution pour la source et la
version allégée, afin de juger que le rendu visuel n'a pas changé.

La caméra est cadrée sur la boîte englobante du modèle (plein cadre, trois quarts plongeant), donc le cadrage ne
dépend pas du nombre de triangles : les deux images se superposent.

    blender -b --python tools/rochers_plage/rendu.py -- entree.glb sortie.png [multiplicateur_de_cadre] [camera.txt]
Sans quatrième argument, le script écrit `<sortie>.cam.txt` à côté de l'image et s'en sert lui-même ; pour comparer
une source et son allégé, on passe le fichier de la source à la seconde passe : le cadrage est alors rigoureusement le
même, et l'écart pixel ne mesure plus que la perte réelle.
"""
import sys, os, math, bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
posi = [a for a in argv[2:] if not a.startswith('--')]     # drapeaux (--rasant) hors du compte
# on reconnait les arguments à leur forme, pas à leur place : cadre = un nombre, caméra = un .cam.txt
Cadre = next((float(a) for a in posi if not a.lower().endswith('.cam.txt')), 1.35)
_ref_cam = next((a for a in posi if a.lower().endswith('.cam.txt')), None)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

mesh = [o for o in bpy.context.scene.objects if o.type == 'MESH']
assert mesh, 'aucun maillage dans ' + src
coins = []
for o in mesh:
    for c in o.bound_box:
        coins.append(o.matrix_world @ Vector(c))
centre = sum(coins, Vector()) / len(coins)
demi = Vector((max(abs(v[i] - centre[i]) for v in coins) for i in range(3)))
rayon = demi.length

# trois quarts plongeant, identique d'un fichier à l'autre ; --rasant baisse la caméra à 6° et la rapproche : c'est
# l'angle où les artefacts d'une carte de normales compressée se voient (une chaussée plate, un sol de scan).
RASANT = '--rasant' in argv
if RASANT:
    direction = Vector((math.cos(math.radians(15)), math.sin(math.radians(15)), math.tan(math.radians(6)))).normalized()
else:
    direction = Vector((math.cos(math.radians(28)), math.sin(math.radians(28)), 0.62)).normalized()
# La boîte englobante change un peu après décimation : sans caméra figée, les deux images sont décalées et l'écart
# pixel à pixel mesurerait une parallaxe, pas la perte de qualité (2026-11-23, scan de sol : 14 % d'écart fictif).
ref = _ref_cam or (os.path.splitext(dst)[0] + '.cam.txt')
if os.path.exists(ref):
    lignes = open(ref, encoding='utf8').read().split()
    centre = Vector([float(v) for v in lignes[0:3]])
    rayon = float(lignes[3])
    print('camera reprise de', ref)
else:
    with open(ref, 'w', encoding='utf8') as f:
        f.write('%f %f %f %f\n' % (centre.x, centre.y, centre.z, rayon))
cam = bpy.data.cameras.new('cam'); cam.lens = 50
# plans de coupe adaptés à la taille du modèle : un scan de sol parenté à l'échelle ×100 se photographie à 7,8 km,
# et la caméra par défaut (clip_end 100 m) ne montre alors… rien du tout (2026-11-23).
cam.clip_start = max(rayon / 1000.0, 0.001)
cam.clip_end = rayon * 100.0
obj = bpy.data.objects.new('Camera', cam)
bpy.context.scene.collection.objects.link(obj)
obj.location = centre + direction * (rayon * 2.6 * Cadre)
# regard fixe vers la boîte englobante
d = (centre - obj.location).normalized()
obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
bpy.context.scene.camera = obj

soleil = bpy.data.lights.new('soleil', 'SUN')
soleil.energy = 3.2; soleil.angle = math.radians(2.0)
so = bpy.data.objects.new('Soleil', soleil)
bpy.context.scene.collection.objects.link(so)
so.rotation_euler = Vector((-0.42, -0.21, 1.0)).to_track_quat('-Z', 'Y').to_euler()

monde = bpy.context.scene.world or bpy.data.worlds.new('monde')
bpy.context.scene.world = monde
monde.use_nodes = True
bg = monde.node_tree.nodes.get('Background')
bg.inputs[0].default_value = (0.55, 0.58, 0.62, 1.0)
bg.inputs[1].default_value = 1.0

scene = bpy.context.scene
for moteur in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'CYCLES'):
    try:
        scene.render.engine = moteur
        print('moteur', moteur)
        break
    except Exception:
        continue
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.render.film_transparent = False
try:
    scene.eevee.taa_render_samples = 32
except Exception:
    pass
scene.render.filepath = os.path.abspath(dst)
bpy.ops.render.render(write_still=True)
print('RENDU %s (%.1f m de rayon, camera a %.1f m)' % (dst, rayon, (obj.location - centre).length))
