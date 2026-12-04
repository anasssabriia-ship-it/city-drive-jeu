"""Villa Art déco (2026-12-03) : soudée, la décimation cale (~195 000) ; donc décimation SANS soudure (les îlots UV
bougent chacun de leur côté -> fentes), puis soudure à tolérance donnée pour refermer les fentes. La couleur est
ensuite recuite (nouvelles UV), la texture d'origine ne servant plus. Espace du scan importé (unité ~ largeur 1).
    blender -b --python tools/immeuble_residentiel_urbain/decimer_puis_souder.py -- source.glb sortie.glb triangles tolerance"""
import bpy, bmesh, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o = [x for x in bpy.context.scene.objects if x.type == 'MESH'][0]; me = o.data
bpy.context.view_layer.objects.active = o; o.select_set(True)
n0 = sum(len(p.vertices) - 2 for p in me.polygons)
d = o.modifiers.new('d', 'DECIMATE'); d.ratio = int(a[2]) / n0; d.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier='d')
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=float(a[3]))
bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges)
print('RESULTAT', n0, '->', sum(len(f.verts) - 2 for f in bm.faces), 'bords', sum(1 for e in bm.edges if e.is_boundary))
bm.to_mesh(me); bm.free()
if '--recuire' in a:   # prépare la recuisson : UV neuves (projection intelligente), matière 'rebuilt'
    import math
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30))   # sinon export en facettes : sommets x3, UV en miettes
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name='UVMap')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(float(next((x.split("=")[1] for x in a if x.startswith("--angle=")), 66))), island_margin=0.001); bpy.ops.object.mode_set(mode='OBJECT')
    for m in me.materials: m.name = 'rebuilt'
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_image_format='AUTO')
