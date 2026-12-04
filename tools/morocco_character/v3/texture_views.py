"""Personnage v3 : forme Hunyuan3D-2mini (forme.glb, d'après la vue de face de la fiche, bras détachés du corps) texturée
par projection des 4 vues de la fiche (face, profils, dos ; agrandies x4 par tools/upscale_x4.py), fondu selon
l'orientation de chaque face, cuit dans une texture 2048.
    blender -b --python tools/morocco_character/v3/texture_views.py      -> v3/texture.glb (+ texture.png, rendus)
Repère du modèle : z haut, face vers -y, gauche du personnage vers +x (la montre est au poignet gauche)."""
import bpy, bmesh, math, json
from pathlib import Path
from mathutils import Vector
import numpy as np

D = Path(__file__).resolve().parent
H = 1.8
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(D / 'forme.glb'))
obj = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
for o in list(bpy.context.scene.objects):
    if o is not obj: bpy.data.objects.remove(o)
obj.parent = None
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
co = np.array([v.co[:] for v in obj.data.vertices]); lo, hi = co.min(0), co.max(0)
s = H / (hi[2] - lo[2]); off = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
for v, p in zip(obj.data.vertices, co): v.co = Vector((p - off) * s)
# allègement : ~40 000 triangles (assez pour la peau et le visage)
dec = obj.modifiers.new('d', 'DECIMATE'); dec.ratio = 40000 / len(obj.data.polygons); dec.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier='d')
for p in obj.data.polygons: p.use_smooth = True
co = np.array([v.co[:] for v in obj.data.vertices]); lo, hi = co.min(0), co.max(0)
# coordonnées de texture
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004)
bpy.ops.object.mode_set(mode='OBJECT')

# visibilité de chaque sommet depuis chaque vue (rayon vers la caméra) : une vue ne colore que ce qu'elle voit
# (l'intérieur d'une jambe est caché par l'autre dans les profils, il prenait le fond blanc de l'image)
from mathutils.bvhtree import BVHTree
bm_ = bmesh.new(); bm_.from_mesh(obj.data); bvh = BVHTree.FromBMesh(bm_); bm_.free()
DIRS = {'face': Vector((0, -1, 0)), 'dos': Vector((0, 1, 0)), 'profil_g': Vector((-1, 0, 0)), 'profil_d': Vector((1, 0, 0))}
vis = obj.data.color_attributes.new('vis', 'FLOAT_COLOR', 'POINT')
for v in obj.data.vertices:
    c_ = []
    for k in ('face', 'dos', 'profil_g', 'profil_d'):
        hit = bvh.ray_cast(v.co + v.normal * 0.004 + DIRS[k] * 0.002, DIRS[k], 5.0)
        c_.append(0.0 if hit[0] is not None else 1.0)
    vis.data[v.index].color = c_
# matériau de projection : 4 vues, poids = max(0, normale . vers la vue)^3 x visible
m = bpy.data.materials.new('projection'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
for n in list(N): N.remove(n)
outn = N.new('ShaderNodeOutputMaterial'); emit = N.new('ShaderNodeEmission')
Lk.new(emit.outputs[0], outn.inputs['Surface'])
tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(tc.outputs['Object'], sep.inputs[0])
geo = N.new('ShaderNodeNewGeometry'); nsep = N.new('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Normal'], nsep.inputs[0])
def math_(op, a, b=None, v=None):
    n = N.new('ShaderNodeMath'); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: Lk.new(x, n.inputs[i])
    return n.outputs[0]
X, Y, Z = sep.outputs[0], sep.outputs[1], sep.outputs[2]
ca = N.new('ShaderNodeVertexColor'); ca.layer_name = 'vis'
vsep = N.new('ShaderNodeSeparateColor'); Lk.new(ca.outputs['Color'], vsep.inputs[0])
VIS = {'face': vsep.outputs[0], 'dos': vsep.outputs[1], 'profil_g': vsep.outputs[2], 'profil_d': ca.outputs['Alpha']}
NX, NY = nsep.outputs[0], nsep.outputs[1]
v_ = math_('DIVIDE', math_('SUBTRACT', Z, float(lo[2])), float(hi[2] - lo[2]))
wx, wy = float(hi[0] - lo[0]), float(hi[1] - lo[1])
VIEWS = [   # image, u, normale vers la vue (signe, axe)
    ('vue_face_x4.png', math_('DIVIDE', math_('SUBTRACT', X, float(lo[0])), wx), (-1, NY)),
    ('vue_dos_x4.png', math_('DIVIDE', math_('SUBTRACT', float(hi[0]), X), wx), (1, NY)),
    ('vue_profil_g_x4.png', math_('DIVIDE', math_('SUBTRACT', float(hi[1]), Y), wy), (-1, NX)),   # (caméra côté -x : sa droite)
    ('vue_profil_d_x4.png', math_('DIVIDE', math_('SUBTRACT', Y, float(lo[1])), wy), (1, NX)),    # (caméra côté +x : sa gauche, montre)
]
REC = json.load(open(D / 'recalage.json'))        # (sil_render.py + superposition des silhouettes : échelle et décalage par vue)
acc_c = None; acc_w = None
for img, u_, (sg, axis) in VIEWS:
    sx, ox, sz, oz = REC[img[4:-7]]
    u_ = math_('ADD', math_('MULTIPLY', math_('SUBTRACT', u_, 0.5), sx), 0.5 + ox)
    vv_ = math_('ADD', math_('MULTIPLY', math_('SUBTRACT', v_, 0.5), sz), 0.5 + oz)
    tex = N.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(str(D / img)); tex.extension = 'EXTEND'
    cmb = N.new('ShaderNodeCombineXYZ'); Lk.new(u_, cmb.inputs[0]); Lk.new(vv_, cmb.inputs[1]); Lk.new(cmb.outputs[0], tex.inputs[0])
    w = math_('MULTIPLY', math_('POWER', math_('MAXIMUM', math_('MULTIPLY', axis, float(sg)), 0.0), 3.0), VIS[img[4:-7]])
    # pixel couleur du fond (entre les jambes, autour de la tête) : ne compte pas, sauf aux pieds (baskets blanches)
    dif = N.new('ShaderNodeVectorMath'); dif.operation = 'DISTANCE'; Lk.new(tex.outputs['Color'], dif.inputs[0])
    dif.inputs[1].default_value = (0.86, 0.85, 0.82)
    notbg = math_('MINIMUM', math_('MAXIMUM', math_('MULTIPLY', math_('SUBTRACT', dif.outputs['Value'], 0.15), 6.0), 0.0), 1.0)
    feet = math_('LESS_THAN', Z, float(lo[2] + 0.13))
    keep = feet
    if 'face' in img:   # (devant du maillot : numéro et logo blancs, pas du fond)
        shirt = math_('MULTIPLY', math_('MULTIPLY', math_('GREATER_THAN', Z, float(lo[2] + 1.0)), math_('LESS_THAN', Z, float(lo[2] + 1.45))),
                      math_('LESS_THAN', math_('ABSOLUTE', X), 0.17))
        keep = math_('MAXIMUM', feet, shirt)
    w = math_('MULTIPLY', w, math_('MAXIMUM', notbg, keep))
    wc = N.new('ShaderNodeVectorMath'); wc.operation = 'SCALE'; Lk.new(tex.outputs['Color'], wc.inputs[0]); Lk.new(w, wc.inputs['Scale'])
    if acc_c is None: acc_c, acc_w = wc.outputs[0], w
    else:
        a2 = N.new('ShaderNodeVectorMath'); a2.operation = 'ADD'; Lk.new(acc_c, a2.inputs[0]); Lk.new(wc.outputs[0], a2.inputs[1]); acc_c = a2.outputs[0]
        acc_w = math_('ADD', acc_w, w)
# couleur de secours (aucune vue ne voit l'endroit), selon la hauteur : baskets, jean, maillot, peau / cheveux
ramp = N.new('ShaderNodeValToRGB'); Lk.new(math_('DIVIDE', math_('SUBTRACT', Z, float(lo[2])), float(hi[2] - lo[2])), ramp.inputs[0])
el = ramp.color_ramp.elements; el[0].position = 0.0; el[0].color = (0.85, 0.85, 0.85, 1); el[1].position = 0.07; el[1].color = (0.20, 0.27, 0.36, 1)
for pos, c_ in ((0.52, (0.20, 0.27, 0.36, 1)), (0.55, (0.55, 0.06, 0.05, 1)), (0.80, (0.55, 0.06, 0.05, 1)), (0.84, (0.45, 0.28, 0.18, 1)), (0.93, (0.06, 0.05, 0.04, 1))):
    e = el.new(pos); e.color = c_
ramp.color_ramp.interpolation = 'CONSTANT'
fb = N.new('ShaderNodeVectorMath'); fb.operation = 'SCALE'; Lk.new(ramp.outputs['Color'], fb.inputs[0]); fb.inputs['Scale'].default_value = 1e-3
a3 = N.new('ShaderNodeVectorMath'); a3.operation = 'ADD'; Lk.new(acc_c, a3.inputs[0]); Lk.new(fb.outputs[0], a3.inputs[1]); acc_c = a3.outputs[0]
acc_w = math_('ADD', acc_w, 1e-3)
inv = math_('DIVIDE', 1.0, acc_w)
fin = N.new('ShaderNodeVectorMath'); fin.operation = 'SCALE'; Lk.new(acc_c, fin.inputs[0]); Lk.new(inv, fin.inputs['Scale'])
Lk.new(fin.outputs[0], emit.inputs['Color'])
bake_img = bpy.data.images.new('texture_personnage', 2048, 2048)
bt = N.new('ShaderNodeTexImage'); bt.image = bake_img; N.active = bt
obj.data.materials.clear(); obj.data.materials.append(m)

sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
bpy.ops.object.bake(type='EMIT', margin=8)
bake_img.filepath_raw = str(D / 'texture.png'); bake_img.file_format = 'PNG'; bake_img.save()

# matériau final : la texture cuite
for n in list(N): N.remove(n)
outn = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled'); t = N.new('ShaderNodeTexImage'); t.image = bake_img
Lk.new(t.outputs['Color'], b.inputs['Base Color']); Lk.new(b.outputs[0], outn.inputs['Surface']); b.inputs['Roughness'].default_value = 0.75
m.name = 'personnage'; bake_img.pack()
bpy.ops.export_scene.gltf(filepath=str(D / 'texture.glb'), export_format='GLB', use_selection=True, export_image_format='AUTO')
print('INFO', len(obj.data.polygons), 'triangles')

# rendus de contrôle
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y = 500, 900
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.4, .4, .42, 1)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3; sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.0
for name, eye in (('face', (0, -5, .95)), ('trois_quarts', (3, -4, 1.2)), ('profil', (5, 0, .95)), ('dos', (0, 5, .95)), ('trois_quarts_dos', (-3, 4, 1.2))):
    cam.location = eye; cam.rotation_euler = (Vector((0, 0, .92)) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(D / f'rendu_{name}.png'); bpy.ops.render.render(write_still=True)
