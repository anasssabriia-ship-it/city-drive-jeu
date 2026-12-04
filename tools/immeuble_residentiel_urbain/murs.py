"""Immeuble résidentiel urbain (Hi3D de l'utilisateur, 2026-12-03) : face arrière (gribouillis noirs) et murs de côté
remplacés par un mur d'enduit simple, comme les immeubles du quartier populaire (texture atlas_d de zone24).
Mise à l'échelle en mètres, façade avant en y = 0 (glTF z = 0 vers +z), base au sol, centré en x.
    blender -b --python tools/immeuble_residentiel_urbain/murs.py -- entree.glb sortie.glb mur.jpg [hauteur_m]"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; SRC, DST, MUR = a[0], a[1], a[2]
H_REEL = float(a[3]) if len(a) > 3 else 27.0
RATIO_MURS = float(a[4]) if len(a) > 4 else 1.0   # 0.08 essayé : pointes et trous dans les murs (collapse sur scan bosselé), abandonné
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
o = [x for x in bpy.context.scene.objects if x.type == 'MESH'][0]
bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = o.data
bb = [Vector(c) for c in o.bound_box]
mn = Vector((min(p.x for p in bb), min(p.y for p in bb), min(p.z for p in bb))); mx = Vector((max(p.x for p in bb), max(p.y for p in bb), max(p.z for p in bb)))
s = H_REEL / (mx.z - mn.z)
me.transform(Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -mn.y, -mn.z))))
me.transform(Matrix.Scale(s, 4))
L, P, H = (mx.x - mn.x) * s, (mx.y - mn.y) * s, H_REEL
print('DIMS', round(L, 2), round(P, 2), round(H, 2))
# matériau mur
m = bpy.data.materials.new('mur_enduit'); m.use_nodes = True
nt = m.node_tree; bs = nt.nodes['Principled BSDF']; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(MUR)
nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.92
me.materials.append(m); IM = len(me.materials) - 1
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
uv = bm.loops.layers.uv.active
PER = H * 0.76                      # période horizontale : même rapport que l'image (792 x 1036)
Y_COTE, Y_ARR = 3.0, P * 0.55
n_arr = n_cote = 0
for f in bm.faces:
    n = f.normal; c = f.calc_center_median()
    arr = n.y > 0.55 and c.y > Y_ARR
    cote = abs(n.x) > 0.55 and c.y > Y_COTE
    if not (arr or cote): continue
    f.material_index = IM
    for lp in f.loops:
        v = lp.vert.co
        lp[uv].uv = ((v.x if arr else v.y) / PER, v.z / H)
    n_arr += arr; n_cote += cote and not arr
print('FACES arriere', n_arr, 'cote', n_cote, 'sur', len(bm.faces))
# murs devenus plats en texture : on fond leurs triangles (arêtes intérieures aux murs seulement), puis UV refaites
vm = list({v for f in bm.faces if f.material_index == IM for v in f.verts})
bmesh.ops.remove_doubles(bm, verts=vm, dist=0.01)
ed = [e for e in bm.edges if len(e.link_faces) == 2 and all(f.material_index == IM for f in e.link_faces)]
bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(6), verts=[], edges=ed, delimit={'MATERIAL', 'NORMAL'})
bm.to_mesh(me); bm.free()
# décimation des seuls murs (le ratio du modificateur porte sur tout le maillage : converti depuis le ratio voulu pour les murs)
# (groupe = sommets dont toutes les faces sont des murs : les bords avec la façade restent)
bm = bmesh.new(); bm.from_mesh(me)
N_TOT = sum(len(f.verts) - 2 for f in bm.faces); N_MURS = sum(len(f.verts) - 2 for f in bm.faces if f.material_index == IM)
seuls = [v.index for v in bm.verts if v.link_faces and all(f.material_index == IM for f in v.link_faces)]
bm.free()
g = o.vertex_groups.new(name='murs'); g.add(seuls, 1.0, 'REPLACE')
d = o.modifiers.new('dec', 'DECIMATE'); d.decimate_type = 'COLLAPSE'; d.ratio = 1 - (1 - RATIO_MURS) * N_MURS / N_TOT; d.vertex_group = 'murs'; d.vertex_group_factor = 1.0
d.delimit = {'MATERIAL'}
if RATIO_MURS < 1: bpy.ops.object.modifier_apply(modifier='dec')
else: o.modifiers.remove(d)
bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.active
for f in bm.faces:
    if f.material_index != IM: continue
    arr = f.normal.y > 0.55
    for lp in f.loops:
        v = lp.vert.co
        lp[uv].uv = ((v.x if arr else v.y) / PER, v.z / H)
print('TRIANGLES final', sum(len(f.verts) - 2 for f in bm.faces), 'dont murs', sum(len(f.verts) - 2 for f in bm.faces if f.material_index == IM))
bm.to_mesh(me); bm.free()
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_image_format='AUTO', export_yup=True)
print('ECRIT', DST)
