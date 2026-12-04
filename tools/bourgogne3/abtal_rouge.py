"""Bourgogne 3 (2026-11-27, #2 #3) : flancs de l'immeuble « abtal » (posé hier en #5 Bourgogne) dégarnis et peints en rouge
(l'utilisateur : « les murs de abtal, tracés 2 et 3, supprime tout ce qu'il y a sur ces murs (gauche et droite) et mets-les en
rouge comme ici, un peu usé » + photo peinture_speciale_-_coloflex.jpg : grand pignon aveugle rouge).
Fiche tools/zerktouni/fiches/abtal.py : flanc gauche (plan cote_g, x = 0) et flanc droit (plan cote, x = W = 12,89), de la
façade (z = 0) à l'arrière (z = -D = -10,6), hauteurs HG = 13,22 (gauche) et HD = 14,12 (droite). Tout ce qui est sur ces deux
flancs derrière la façade est retiré (menuiseries, baies creusées, garde-corps du flanc droit, climatiseurs, rebords) ; les
balcons arrondis de l'avant (qui tournent sur l'angle gauche) et la façade sont gardés. Nouveaux murs pleins + chaperon en
enduit rouge usé (assets/bourgogne3/tex/enduit_rouge_use.jpg, tools/bourgogne3/textures.py ; 4 m en largeur, toute la hauteur).
Original intact ; sortie assets/bourgogne3/abtal_rouge.glb (même repère que abtal.glb).
    blender -b --python tools/bourgogne3/abtal_rouge.py"""
import bpy, bmesh, sys
from mathutils import Matrix, Vector
sys.path.insert(0, 'C:/dev/game/tools/zerktouni/fiches'); import abtal as f
R = 'C:/dev/game/'
W, D, HG, HD = f.W, f.D, f.HG, f.HD
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=R + 'assets/bourgonne/abtal.glb')
obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs:
    o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
# (Blender : x = x glTF, y = -z glTF = profondeur vers l'arrière, z = haut)
tot = 0
for o in obs:
    bm = bmesh.new(); bm.from_mesh(o.data)
    mort = []
    for fc in bm.faces:
        c = fc.calc_center_median()
        if c.y > 0.2 and (c.x > W - 0.4 or c.x < 0.4): mort.append(fc)            # (sur les flancs, derrière la façade)
    bmesh.ops.delete(bm, geom=mort, context='FACES'); tot += len(mort)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    if not o.data.polygons: bpy.data.objects.remove(o)
print('faces retirées des flancs :', tot)
m = bpy.data.materials.new('abtal_enduit_rouge'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(R + 'assets/bourgogne3/tex/enduit_rouge_use.jpg')
m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.92
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
def quad(pts, uvs):
    fc = bm.faces.new([bm.verts.new(p) for p in pts])
    for l, w in zip(fc.loops, uvs): l[uv].uv = w
for x, H, sg in ((W, HD, 1), (0.0, HG, -1)):
    # mur plein du flanc (normale vers +x à droite, -x à gauche), de y = 0.2 (derrière la façade) à D
    a, b_ = Vector((x, 0.2, 0)), Vector((x, D, 0))
    P = [a, b_, b_ + Vector((0, 0, H)), a + Vector((0, 0, H))]
    U = [(0.2 / 4, 0), (D / 4, 0), (D / 4, 1), (0.2 / 4, 1)]
    if sg < 0: P, U = P[::-1], U[::-1]
    quad(P, U)
    # chaperon (dessus de l'acrotère, 0,3 m) et retour de 0,3 m vers l'intérieur en haut
    e = Vector((-0.3 * sg, 0, 0)); top = [a + Vector((0, 0, H)), b_ + Vector((0, 0, H)), b_ + Vector((0, 0, H)) + e, a + Vector((0, 0, H)) + e]
    quad(top if sg > 0 else top[::-1], [(0, 0), (D / 4, 0), (D / 4, 0.02), (0, 0.02)])
    inner = [a + Vector((0, 0, H)) + e, b_ + Vector((0, 0, H)) + e, b_ + Vector((0, 0, H - 0.7)) + e, a + Vector((0, 0, H - 0.7)) + e]
    quad(inner if sg > 0 else inner[::-1], [(0, 1), (D / 4, 1), (D / 4, 0.95), (0, 0.95)])
bm.normal_update()
me = bpy.data.meshes.new('abtal_flancs_rouges'); bm.to_mesh(me); bm.free(); me.materials.append(m)
ob = bpy.data.objects.new('abtal_flancs_rouges', me); bpy.context.collection.objects.link(ob)
for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
bpy.ops.export_scene.gltf(filepath=R + 'assets/bourgogne3/abtal_rouge.glb', export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=90)
print('ABTAL_ROUGE écrit')
