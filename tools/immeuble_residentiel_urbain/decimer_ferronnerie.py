"""Villa Art déco (2026-12-03) : la décimation sans soudure brouille le portail et les garde-corps (fer forgé ajouré).
Les faces sombres de la texture (ferronneries, lum < seuil, + 1 anneau) sont séparées et décimées avec leur propre budget,
le reste avec le sien ; puis jointure et soudure à tolérance (fentes refermées), UV neuves + matière 'rebuilt' pour la
recuisson (tools/affiner_flous/recuire.py).
    blender -b --python tools/immeuble_residentiel_urbain/decimer_ferronnerie.py -- source.glb sortie.glb tri_reste tri_fer tolerance [seuil=0.08]"""
import bpy, bmesh, sys, math
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; SRC, DST, TR, TF, TOL = a[0], a[1], int(a[2]), int(a[3]), float(a[4])
SEUIL = float(a[5]) if len(a) > 5 else 0.08
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
o = [x for x in bpy.context.scene.objects if x.type == 'MESH'][0]; me = o.data
img = [n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image.colorspace_settings.name == 'sRGB'][0]
W, H = img.size; px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2).mean(1)
lum = px[np.clip((uv[:, 1] * H).astype(int), 0, H - 1), np.clip((uv[:, 0] * W).astype(int), 0, W - 1), :3].mean(1)
sel = lum < SEUIL
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
for v in bm.verts: v.select = False
for e in bm.edges: e.select = False
for f, s_ in zip(bm.faces, sel): f.select = False
for f, s_ in zip(bm.faces, sel):
    if s_: f.select_set(True)
bm.select_flush_mode(); bm.to_mesh(me); bm.free()
print('SOMBRES', int(sel.sum()))
bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_more(); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
fer = [x for x in bpy.context.scene.objects if x.type == 'MESH' and x != o][0]
def decimer(ob, cible):
    n0 = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    if cible < n0:
        d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = cible / n0; d.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier='d')
    print('DECIME', ob.name, n0, '->', sum(len(p.vertices) - 2 for p in ob.data.polygons))
decimer(o, TR); decimer(fer, TF)
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); fer.select_set(True); bpy.context.view_layer.objects.active = o
bpy.ops.object.join(); me = o.data
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=TOL)
bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges)
print('RESULTAT', sum(len(f.verts) - 2 for f in bm.faces))
bm.to_mesh(me); bm.free()
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30))
while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
me.uv_layers.new(name='UVMap')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.001); bpy.ops.object.mode_set(mode='OBJECT')
for m in me.materials: m.name = 'rebuilt'
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_image_format='AUTO')
