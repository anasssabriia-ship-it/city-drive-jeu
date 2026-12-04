"""Aperçu de l'enceinte #25..#28 assemblée comme en jeu (repères du manifeste) + modules voisins de la zone #24 -> comparaisons/zone24_20261125/enceinte_*.png"""
import bpy, json, math
from mathutils import Matrix, Vector
J = 'C:/dev/game/'
E = json.load(open(J + 'assets/enceinte_25_28/placements.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
AX = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))       # glTF (y haut) -> Blender (z haut)
for e in E:
    avant = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=J + e['url']); nv = [o for o in set(bpy.data.objects) - avant if o.parent is None]
    M = Matrix([e['matrice'][i * 4:i * 4 + 4] for i in range(4)]).transposed()   # ligne -> colonne
    for o in nv: o.matrix_world = AX @ M @ AX.inverted() @ o.matrix_world
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1200, 900; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('c'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.7, 0.75, 0.8, 1)
s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sc.collection.objects.link(s); s.data.energy = 3.5; s.rotation_euler = (math.radians(45), 0, math.radians(30))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
c = Vector((-590, -380, 0))
for n, p, f in (('haut', c + Vector((0, 0, 150)), 30), ('oblique', c + Vector((60, -60, 55)), 28)):
    cam.location = p; cam.data.lens = f; cam.rotation_euler = (c - p).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = J + 'comparaisons/zone24_20261125/enceinte_%s.png' % n; bpy.ops.render.render(write_still=True)
