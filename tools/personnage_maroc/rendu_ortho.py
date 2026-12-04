"""Rendu orthographique de face de la tête (pose de repos) pour caler la référence (visage.py).
    blender -b --python tools/personnage_maroc/rendu_ortho.py -- modele.glb sortie.png cx cz echelle [azimut]"""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; src, out = a[0], a[1]; cx, cz, s = map(float, a[2:5]); az = float(a[5]) if len(a) > 5 else 0
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
for x in [x for x in bpy.data.objects if x.type == 'MESH' and len(x.data.vertices) < 1000]: bpy.data.objects.remove(x)
for x in [x for x in bpy.data.objects if x.type == 'ARMATURE']: x.data.pose_position = 'REST'
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x = sc.render.resolution_y = 1000
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.5, 0.52, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.6
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = s
d = Vector((math.sin(math.radians(az)), -math.cos(math.radians(az)), 0)); c = Vector((cx, 0, cz))
cam.location = c + d * 3; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
