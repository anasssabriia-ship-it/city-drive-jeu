"""Contrôle : faces du masque (masque.npy) en rouge sur le modèle source, 4 vues -> comparaisons/salle_sport_20261124/masque_*.png"""
import bpy, math, numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='C:/dev/game/assets/salle_sport/source/salle_sport.glb')
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]; me = o.data; me.calc_loop_triangles()
m = np.load('C:/dev/game/tools/salle_sport/masque.npy')
rouge = bpy.data.materials.new('rouge'); rouge.use_nodes = True; rouge.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (1, 0, 0, 1)
rouge.diffuse_color = (1, 0, 0, 1); me.materials[0].diffuse_color = (0.7, 0.7, 0.7, 1); me.materials.append(rouge)
tri_poly = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get('polygon_index', tri_poly)
mi = np.zeros(len(me.polygons), np.int32); mi[np.unique(tri_poly[m])] = 1; me.polygons.foreach_set('material_index', mi); me.update()
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'MATERIAL'; sc.render.resolution_x, sc.render.resolution_y = 900, 600
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
for k, p in enumerate([(1.4, -0.6, 0.5), (1.4, 0.6, 0.5), (-1.4, 0.6, 0.5), (0.3, 0, 1.6)]):
    cam.location = p; cam.rotation_euler = (Vector((0, 0, -0.05)) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = 'C:/dev/game/comparaisons/salle_sport_20261124/masque_%d.png' % k; bpy.ops.render.render(write_still=True)
