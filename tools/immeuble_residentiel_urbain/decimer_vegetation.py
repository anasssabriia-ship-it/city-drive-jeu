"""Décimation en deux parts pour un scan avec végétation (villa Art déco, 2026-12-03). Une fois soudé, le feuillage
(milliers de feuilles) bloque la décimation vers ~195 000 triangles ; sans soudure, le bâti se déchire aux coutures UV.
Donc : faces de végétation repérées à la couleur de la texture (vert, + 2 anneaux pour tiges et branches), décimées
sans soudure (une fente dans une feuille ne se voit pas) ; le bâti est soudé puis décimé. Mêmes UV, même texture.
    blender -b --python tools/immeuble_residentiel_urbain/decimer_vegetation.py -- source.glb sortie.glb tri_bati tri_vegetation"""
import bpy, bmesh, sys
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; SRC, DST, TB, TV = a[0], a[1], int(a[2]), int(a[3])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
o = [x for x in bpy.context.scene.objects if x.type == 'MESH'][0]; me = o.data
img = [n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image.colorspace_settings.name == 'sRGB'][0]
W, H = img.size; px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.active; bm.faces.ensure_lookup_table()
veg = set()
for f in bm.faces:
    u = sum(l[uv].uv.x for l in f.loops) / 3; v = sum(l[uv].uv.y for l in f.loops) / 3
    r, g, b, _ = px[min(H - 1, max(0, int(v * H))), min(W - 1, max(0, int(u * W)))]
    if g > r * 1.08 and g > b * 1.08 and g < 0.8: veg.add(f.index)
for _ in range(2):   # tiges, branches, revers : 2 anneaux autour du vert
    plus = set()
    for i in veg:
        for v in bm.faces[i].verts:
            plus.update(f.index for f in v.link_faces)
    veg |= plus
print('VEGETATION', len(veg), 'faces sur', len(bm.faces))
for f in bm.faces: f.select = f.index in veg
bm.to_mesh(me); bm.free()
bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
bati, vg = o, [x for x in bpy.context.scene.objects if x.type == 'MESH' and x != o][0]
def decimer(ob, cible, souder):
    if souder:
        b = bmesh.new(); b.from_mesh(ob.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); b.to_mesh(ob.data); b.free()
    n0 = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if cible < n0:
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = cible / n0; d.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier='d')
    print('DECIME', ob.name, n0, '->', sum(len(p.vertices) - 2 for p in ob.data.polygons))
decimer(bati, TB, True); decimer(vg, TV, False)
bpy.ops.object.select_all(action='DESELECT'); bati.select_set(True); vg.select_set(True); bpy.context.view_layer.objects.active = bati
bpy.ops.object.join()
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_image_format='AUTO')
