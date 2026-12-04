"""Décimation « libre » pour un scan au découpage UV trop morcelé (villa Art déco, 2026-12-03) : sommets soudés, anciennes
UV jetées (elles bloquent la décimation une fois soudé, et sans soudure la décimation déchire), collapse jusqu'à la cible,
nouvelles UV (projection intelligente), matière 'rebuilt' : la couleur est ensuite recuite depuis le scan par
tools/affiner_flous/recuire.py. Même espace que le scan importé.
    blender -b --python tools/immeuble_residentiel_urbain/decimer_libre.py -- source.glb sortie.glb triangles"""
import bpy, bmesh, sys, math
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o = [x for x in bpy.context.scene.objects if x.type == 'MESH'][0]; me = o.data
while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(me); bm.free()
n0 = sum(len(p.vertices) - 2 for p in me.polygons)
bpy.context.view_layer.objects.active = o; o.select_set(True)
d = o.modifiers.new('d', 'DECIMATE'); d.ratio = int(a[2]) / n0; d.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier='d')
print('DECIME', n0, '->', sum(len(p.vertices) - 2 for p in me.polygons))
me.uv_layers.new(name='UVMap')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.002)
bpy.ops.object.mode_set(mode='OBJECT')
m = bpy.data.materials.new('rebuilt'); m.use_nodes = True; me.materials.clear(); me.materials.append(m)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB')
