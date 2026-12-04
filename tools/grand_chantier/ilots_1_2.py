"""#1 #2 (2026-11-24, « places ce fence en vert en 1 et 2 avec du gazon au milieu ») : les deux îlots triangulaires du
carrefour (dessus de trottoir des tuiles, ilots_1_2.json) reçoivent du gazon (îlot - 0,35 m, M_Casa_Gazon) et une clôture
basse de pelouse (assets/grand_chantier/source/russian_city_fence.glb de l'utilisateur, 2 m x 0,5 m, peinte en vert) à
0,45 m du bord, panneaux ajustés à chaque côté -> assets/grand_chantier/ilots_1_2.glb (coordonnées du jeu).
    blender -b --python tools/grand_chantier/ilots_1_2.py"""
import bpy, bmesh, json, math, sys
from mathutils import Vector, Matrix
# (géométrie préparée hors Blender, sans shapely : ilots_1_2_geo.json = triangles du gazon et contour de la clôture)
I = json.load(open(r'C:\dev\game\tools\grand_chantier\ilots_1_2_geo.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\grand_chantier\source\russian_city_fence.glb')
obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in bpy.data.objects: o.select_set(o.type == 'MESH')
bpy.context.view_layer.objects.active = obs[0]
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.join(); panneau = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in [o for o in bpy.data.objects if o != panneau]: bpy.data.objects.remove(o)
vs = [v.co for v in panneau.data.vertices]; x0, x1 = min(v.x for v in vs), max(v.x for v in vs); z0 = min(v.z for v in vs); yc = (min(v.y for v in vs) + max(v.y for v in vs)) / 2
K = 2.0 / (x1 - x0)
for v in panneau.data.vertices: v.co = Vector(((v.co.x - x0) * K, (v.co.y - yc) * K, (v.co.z - z0) * K))     # 0..2 m en x, base à z 0
vert = bpy.data.materials.new('cloture_verte'); vert.use_nodes = True; b = vert.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.03, 0.26, 0.08, 1); b.inputs['Metallic'].default_value = 0.35; b.inputs['Roughness'].default_value = 0.5
panneau.data.materials.clear(); panneau.data.materials.append(vert)
for p in panneau.data.polygons: p.material_index = 0
gaz = bpy.data.materials.new('M_Casa_Gazon')
morceaux = []
def G(x, y, z): return Vector((x, -y, z))                                   # jeu (x, y, haut) -> Blender (x, -y, z)
for k, il in I.items():
    h = il['h']
    # gazon
    bm = bmesh.new()
    for q in il['tris']:
        vv = [bm.verts.new(G(x, y, h + 0.03)) for x, y in q]
        f = bm.faces.new(vv); f.normal_update()
        if f.normal.z < 0: f.normal_flip()
    me = bpy.data.meshes.new('gazon_' + k); bm.to_mesh(me); bm.free(); me.materials.append(gaz)
    og = bpy.data.objects.new('gazon_' + k, me); bpy.context.scene.collection.objects.link(og); morceaux.append(og)
    # clôture
    ring = il['ring']
    for a, c in zip(ring[:-1], ring[1:]):
        L = math.dist(a, c)
        if L < 0.6: continue
        n = max(1, round(L / 2.0)); d = ((c[0] - a[0]) / L, (c[1] - a[1]) / L); ang = math.atan2(-d[1], d[0])
        for i in range(n):
            o = panneau.copy(); o.data = panneau.data; bpy.context.scene.collection.objects.link(o)
            p = (a[0] + d[0] * L * i / n, a[1] + d[1] * L * i / n)
            o.matrix_world = Matrix.Translation(G(p[0], p[1], h)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Diagonal((L / n / 2.0, 1, 1, 1))
            morceaux.append(o)
bpy.data.objects.remove(panneau)
for o in bpy.data.objects: o.select_set(True)
bpy.context.view_layer.objects.active = morceaux[0]
bpy.ops.object.make_single_user(object=True, obdata=True); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.ops.export_scene.gltf(filepath=r'C:\dev\game\assets\grand_chantier\ilots_1_2.glb', export_format='GLB', use_selection=False)
print('ILOTS', len(morceaux), 'morceaux')
