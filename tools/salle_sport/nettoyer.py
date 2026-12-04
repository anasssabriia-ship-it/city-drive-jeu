"""Salle de sport : retire les faces de végétation (masque.npy de vegetation.py) du modèle source.
    blender -b --python tools/salle_sport/nettoyer.py   -> assets/salle_sport/salle_sport_sans_vegetation.glb"""
import bpy, bmesh, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='C:/dev/game/assets/salle_sport/source/salle_sport.glb')
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]; me = o.data; me.calc_loop_triangles()
m = np.load('C:/dev/game/tools/salle_sport/masque.npy')
tp = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get('polygon_index', tp)
kill = set(np.unique(tp[m]).tolist())
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context='FACES'); bm.to_mesh(me); bm.free()
print('RETIRE', len(kill), 'faces, reste', len(me.polygons))
bpy.ops.export_scene.gltf(filepath='C:/dev/game/assets/salle_sport/salle_sport_sans_vegetation.glb', export_format='GLB', use_selection=False)
