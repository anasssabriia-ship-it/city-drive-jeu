"""Rangée de façades marocaines (2026-11-24, « affine ce modèle, je veux le même rendu » que l'image de l'utilisateur) :
modèle de l'utilisateur (assets/facades_rue/source/agentic_0003.glb, 7 immeubles, 44,6 x 17 m, matériaux unis) + image de
référence (source/reference.png) projetée sur toutes les faces tournées vers la rue (-Y, normale à moins de 53°) dont le
centre tombe sur un immeuble de l'image (fond blanc exclu : antennes, ciel). Calage mesuré (silhouettes du rendu de face et
de l'image) : u = 7 + (x + 22,35) x 37,09 px, v = 828 - z x 37,87 px (image 1672 x 941). Texture : image agrandie à
4096 px (Lanczos + netteté, facades_photo.jpg). Côtés : bande d'enduit prise 35 cm à l'intérieur du bord de l'immeuble ;
arrière et toits gardent les couleurs du modèle.
    blender -b --python tools/facades_rue/build.py   -> assets/facades_rue/facades_rue.glb"""
import bpy, bmesh
from mathutils import Vector
W, H = 1672, 941; SX, SZ, U0, V0, X0 = 37.09, 37.87, 7.0, 828.0, -22.35
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\facades_rue\source\agentic_0003.glb')
ref = bpy.data.images.load(r'C:\dev\game\assets\facades_rue\source\reference.png'); px = list(ref.pixels); fond = px[(H - 6) * W * 4 + 5 * 4:(H - 6) * W * 4 + 5 * 4 + 3]
def premier_plan(u, v):
    i, j = int(min(W - 1, max(0, u))), int(min(H - 1, max(0, H - 1 - v)))
    k = (j * W + i) * 4; return sum(abs(px[k + c] - fond[c]) for c in range(3)) > 40 / 255
img = bpy.data.images.load(r'C:\dev\game\assets\facades_rue\facades_photo.jpg')
m = bpy.data.materials.new('facade_photo'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.8
n_tot = 0
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    me = o.data
    if o.data.users > 1: o.data = o.data.copy(); me = o.data
    if 'facade_photo' not in [x.name for x in me.materials if x]: me.materials.append(m)
    idx = [x.name if x else '' for x in me.materials].index('facade_photo')
    bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
    Mw = o.matrix_world; R = Mw.to_3x3()
    for f in bm.faces:
        nw = (R @ f.normal).normalized()
        if abs(nw.x) > 0.8 and f.calc_area() > 0.5:                      # côtés : bande d'enduit au bord de l'immeuble (2,5 px)
            cw = Mw @ f.calc_center_median(); ue = U0 + (cw.x - X0 - 0.35 * (1 if nw.x > 0 else -1)) * SX
            if premier_plan(ue, V0 - cw.z * SZ):
                f.material_index = idx; n_tot += 1
                for l in f.loops:
                    p = Mw @ l.vert.co; l[uv].uv = ((ue + p.y * 0.12) / W, 1 - (V0 - p.z * SZ) / H)
            continue
        if nw.y > -0.6: continue
        cw = Mw @ f.calc_center_median()
        if not premier_plan(U0 + (cw.x - X0) * SX, V0 - cw.z * SZ): continue
        f.material_index = idx; n_tot += 1
        for l in f.loops:
            p = Mw @ l.vert.co; l[uv].uv = ((U0 + (p.x - X0) * SX) / W, 1 - (V0 - p.z * SZ) / H)
    bm.to_mesh(me); bm.free()
# (2026-11-24, « place le hanout dans le modèle qu'on vient de faire ») : hanout de quartier (assets/hanout/hanout.glb, vitrine
# côté -Y comme la rangée) au rez-de-chaussée de l'immeuble 07 (x 13,1..22,1, grand rideau) : mis à la taille du renfoncement
# du rideau (x0,93, profondeur x0,9, hauteur x0,87), façade au nu de l'immeuble, auvent sur le trottoir ; faces côté rue de l'immeuble 07 derrière lui
# (sous 4,35 m) retirées.
K_H, X_H, Y_H = (0.78, 0.85, 0.87), 18.28, -0.12        # (renfoncement de l immeuble 07 seul : x 14,95..21,6, 4,65 m de haut)
avant = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=r'C:\dev\game\assets\hanout\hanout.glb')
hx = []
for o in set(bpy.data.objects) - avant:
    if o.parent is None: o.scale = K_H; o.location = (X_H + 0.35 * K_H[0], Y_H, 0.0)
bpy.context.view_layer.update()
for o in set(bpy.data.objects) - avant:
    if o.type == 'MESH': hx += [(o.matrix_world @ Vector(c)).x for c in o.bound_box]
HX0, HX1 = min(hx) + 0.05, max(hx) - 0.05; n_ret = 0
for o in [o for o in avant if o.type == 'MESH' and o.name.startswith('07')]:
    bm = bmesh.new(); bm.from_mesh(o.data); Mw = o.matrix_world; R = Mw.to_3x3(); kill = []
    for f in bm.faces:
        c = Mw @ f.calc_center_median()
        if (R @ f.normal).normalized().y < -0.6 and HX0 < c.x < HX1 and c.z < 4.6: kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES'); n_ret += len(kill); bm.to_mesh(o.data); bm.free()
print('HANOUT x %.2f..%.2f, %d faces de l immeuble 07 retirees' % (HX0, HX1, n_ret))
bpy.ops.export_scene.gltf(filepath=r'C:\dev\game\assets\facades_rue\facades_rue.glb', export_format='GLB', use_selection=False)
print('FACADES', n_tot, 'faces texturées')
