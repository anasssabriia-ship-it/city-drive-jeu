# Allège les pièces d'un modèle .glb par décimation (« collapse » de Blender), pièce par pièce selon son nom.
#   blender -b --python tools/decimate_glb.py -- in.glb out.glb "motif=ratio" ["motif=ratio" ...]
#   ex. "sand=0.25" "edge=0.45" : les pièces dont le nom contient « sand » gardent 25 % de leurs triangles.
# Les pièces sans motif restent telles quelles. Couleurs aux sommets, UV, matériaux et positions gardés ; les bords
# ouverts sont protégés (pas de trous entre pièces voisines). (2026-11-07, dunes de la corniche : 309 000 triangles)
import bpy, sys, math
argv = sys.argv[sys.argv.index('--') + 1:]
weld = '--weld' in argv
angle = next((float(a.split('=')[1]) for a in argv if a.startswith('--angle=')), None)   # normales : arêtes vives au-delà de cet angle
argv = [a for a in argv if not a.startswith('--angle=')]          # scans : coutures (UV) soudées d'abord, sinon la décimation ouvre des fentes (méthode d'octobre)
argv = [a for a in argv if a != '--weld']
src, dst, rules = argv[0], argv[1], [(r.split('=')[0], float(r.split('=')[1])) for r in argv[2:]]
import bmesh
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
before = after = 0
# chaque forme (maillage) réduite une fois, même partagée par plusieurs objets (copies liées : pilastres, rochers…)
users = {}
for o in bpy.context.scene.objects:
    if o.type == 'MESH': users.setdefault(o.data, []).append(o)
dg = bpy.context.evaluated_depsgraph_get()
for data, objs in users.items():
    o = objs[0]
    n0 = sum(len(p.vertices) - 2 for p in data.polygons); before += n0 * len(objs)
    ratio = next((r for k, r in rules if k in o.name or k in data.name or any(k in (m.name if m else '') for m in data.materials)), None)
    if ratio is not None and ratio < 1:
        if weld:
            bm = bmesh.new(); bm.from_mesh(data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(data); bm.free()
        mod = o.modifiers.new('decimer', 'DECIMATE'); mod.decimate_type = 'COLLAPSE'; mod.ratio = ratio
        mod.use_collapse_triangulate = True
        try: mod.delimit = {'NORMAL', 'MATERIAL', 'SEAM', 'UV'}
        except Exception: pass
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        new = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        o.modifiers.remove(mod)
        new.name = data.name
        for u in objs: u.data = new
        data = new
        if angle is not None:
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
            except Exception: bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    n1 = sum(len(p.vertices) - 2 for p in data.polygons); after += n1 * len(objs)
    if ratio: print(f'{o.name[:30]:30s} x{len(objs):3d} {n0:7d} -> {n1:7d} triangles (ratio {ratio})')
bpy.ops.object.select_all(action='SELECT')
try:   # (couleurs aux sommets gardées même si aucun matériau Blender ne s'en sert : le jeu, lui, les utilise)
    bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='AUTO', export_vertex_color='ACTIVE')
except TypeError:
    bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='AUTO', export_colors=True)
print(f'total {before} -> {after} triangles : {dst}')
