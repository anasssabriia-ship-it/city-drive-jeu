"""Twin Center affiné (2026-12-03) : les deux tours de assets/twin_center.glb (béton + cadres + vitres + couronne sombre)
sont remplacées par deux prismes habillés des façades de la photo (tour_g.jpg, tour_d.jpg avec le bandeau « ibwi »)
sur leurs quatre faces, toit en béton, deux mâts d'antennes sur la tour « ibwi » comme sur la photo. Socle, marches,
enseignes du socle gardés. Empreintes mesurées sur le modèle (rectangle minimal des sommets au-dessus de 30 m).
    blender -b --python tools/twin_center_affine/tours.py -- entree.glb sortie.glb"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
D = 'C:/dev/game/assets/twin_center_affine/'
TOURS = [  # nom, angle (deg), côtés (u, v), centre (x, y), hauteur, texture
    ('tour_g', 6.0, (27.04, 27.93), (-22.95, 14.13), 122.5, 'tour_g.jpg'),
    ('tour_d', 82.5, (31.38, 28.54), (23.3, 16.0), 119.5, 'tour_d.jpg')]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
def axes(ang):
    r = math.radians(ang); return Vector((math.cos(r), -math.sin(r), 0)), Vector((math.sin(r), math.cos(r), 0))
def dedans(p, t, marge=1.0):
    u, v = axes(t[1]); c = Vector((t[3][0], t[3][1], 0)); d = Vector((p.x, p.y, 0)) - c
    return abs(d.dot(u)) < t[2][0] / 2 + marge and abs(d.dot(v)) < t[2][1] / 2 + marge
retire = 0
for o in [x for x in bpy.context.scene.objects if x.type == 'MESH' and x.name.startswith('twin_')]:
    bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
    mort = [f for f in bm.faces if any(dedans(M @ f.calc_center_median(), t) for t in TOURS)]
    retire += len(mort); bmesh.ops.delete(bm, geom=mort, context='FACES'); bm.to_mesh(o.data); bm.free()
print('FACES retirees', retire)
beton = bpy.data.materials.get('twin_concrete')
def mat_img(nom, fichier):
    m = bpy.data.materials.new(nom); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(D + fichier); t.extension = 'EXTEND'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.55
    return m
for nom, ang, (lu, lv), (cx, cy), h, tex in TOURS:
    u, v = axes(ang); c = Vector((cx, cy, 0))
    coins = [c + u * (su * lu / 2) + v * (sv * lv / 2) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    me = bpy.data.meshes.new(nom); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    bas = [bm.verts.new(p) for p in coins]; haut = [bm.verts.new(p + Vector((0, 0, h))) for p in coins]
    for i in range(4):
        j = (i + 1) % 4; f = bm.faces.new((bas[i], bas[j], haut[j], haut[i])); f.material_index = 0
        for lp, uvv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uvl].uv = uvv
    f = bm.faces.new(haut); f.material_index = 1
    for lp in f.loops: lp[uvl].uv = ((lp.vert.co - c).dot(u) / 10, (lp.vert.co - c).dot(v) / 10)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.materials.append(mat_img('facade_' + nom, tex)); me.materials.append(beton)
    ob = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(ob)
    if nom == 'tour_d':   # deux mâts d'antennes (treillis gris) comme sur la photo
        mm = bpy.data.materials.new('antenne'); mm.use_nodes = True; mm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.25, 0.25, 0.27, 1)
        mm.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.7
        for k, (du, hm) in enumerate(((-0.18, 9.0), (0.2, 13.0))):
            p = c + u * (du * lu) + v * (0.15 * lv)
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.35, depth=hm, location=(p.x, p.y, h + hm / 2))
            m_ = bpy.context.active_object; m_.name = f'antenne_{k}'; m_.data.materials.append(mm)
            for z in (0.55, 0.8):
                for s in (-1, 1):
                    bpy.ops.mesh.primitive_cube_add(size=1, location=(p.x + s * 0.7 * u.x, p.y + s * 0.7 * u.y, h + hm * z))
                    pn = bpy.context.active_object; pn.scale = (0.35, 0.35, 1.8); pn.rotation_euler.z = math.radians(-ang); pn.data.materials.append(mm)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_image_format='JPEG', export_yup=True)
print('ECRIT', a[1])
