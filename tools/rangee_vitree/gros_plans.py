"""Rangée vitrée : gros plans de contrôle (fenêtres, balcons, enseignes, couronnement) -> rendus/rangee_vitree_gp_*.png
    blender -b --python tools/rangee_vitree/gros_plans.py"""
import bpy, math
from mathutils import Vector
R = 'C:/dev/game/assets/zerktouni/'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=R + 'rangee_vitree.glb')
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1200, 900
w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky'); sky.sun_elevation = 0.75; sky.sun_rotation = 2.4
nt.links.new(sky.outputs['Color'], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.1
sc.view_settings.view_transform = 'AgX'
bpy.ops.mesh.primitive_plane_add(size=400, location=(26, 0, -0.03)); mt = bpy.data.materials.new('sol'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.3, 0.3, 0.29, 1); bpy.context.object.data.materials.append(mt)
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 3.4; s.rotation_euler = (math.radians(52), 0, math.radians(28))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35
# glTF importé : x le long de la façade, avant vers -y (Blender), z haut
for nom, pos, cible in (('pierre', (28, -14, 9), (20, 0, 12)), ('balcons', (44, -12, 6), (37, 0, 10)),
                        ('angle', (58, -16, 4), (46, 0, 8)), ('haut', (50, -16, 36), (45, 2, 27)), ('verre', (10, -10, 18), (7, 0, 20)), ('ensemble', (60, -75, 25), (26, 4, 14))):
    cam.location = pos; cam.rotation_euler = (Vector(cible) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = R + 'rendus/rangee_vitree_gp_%s.png' % nom; bpy.ops.render.render(write_still=True)
