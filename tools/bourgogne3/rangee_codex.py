"""Bourgogne 3 (2026-11-27, #7 #8) : la rangée de CODEX (assets/all_new_models/ilot_residentiel_chantier_v2_3/
ilot_residentiel_chantier_v2_3_3d_v2.glb : 3 immeubles + chantier, même photo que rangee_chantier) SANS le chantier
(l'utilisateur : « remplace ces bâtiments par les bâtiments de rangée chantier sans l'immeuble en construction, utilise celui
généré par Codex, tu dois gérer bien les angles »).
Groupes du chantier retirés (dalles, poteaux, briques, étais, monte-charge, plate-forme, échafaudage, échelles, palissade,
graffitis, panneaux du promoteur, gravats, sacs, palettes...), socle et joints du sol (dalle sous le modèle) retirés ; puis
coupe en x = xc : immeuble 1 = x 0..11,46 (R+5, 11,9 m de profondeur, côté gauche à balcons), immeuble 2 = 11,46..28,47
(angle vitré arrondi), immeuble 3 = 28,47..42,22 (enseigne « emai »). Pignon de la coupe : si le modèle n'a pas de mur
à cet endroit, copie du pignon droit de l'immeuble 3 (x = 42,22, enduit de Codex) ramenée en xc et recoupée à la hauteur et
à la profondeur du dernier immeuble gardé. Repère inchangé (façade en z = 0 vers +z, x = 0 au bout gauche, base y = 0).
    blender -b --python tools/bourgogne3/rangee_codex.py -- <xc> <sortie.glb>
    (42.22 -> assets/bourgogne3/codex_rangee.glb ; 28.47 -> codex_rangee_12.glb ; 11.46 -> codex_rangee_1.glb)"""
import bpy, bmesh, sys
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; XC = float(a[0]); DST = a[1]
SRC = 'C:/dev/game/assets/all_new_models/ilot_residentiel_chantier_v2_3/ilot_residentiel_chantier_v2_3_3d_v2.glb'
CHANTIER = ('Dalles_chantier', 'Poutres_chantier', 'Poteaux_chantier', 'Briques_chantier', 'Etais', 'Couronnement_chantier',
            'Materiaux_chantier', 'Briques_stockees', 'Sacs_ciment', 'Plateforme_chantier', 'Treillis_plateforme', 'Securite_plateforme',
            'Mats_levage', 'Mecanismes', 'Echafaudage', 'Echelles', 'Palissade', 'Graffitis', 'Panneaux', 'Gravats', 'Joints_coffrage',
            'Sangles_palettes', 'Socle', 'Joints_sol')
BLOCS = [(0.0, 11.46, 21.85, 11.95), (11.46, 28.47, 29.15, 14.95), (28.47, 42.22, 30.4, 15.75)]   # x0, x1, haut (acrotère), profondeur
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs:
    o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
for o in list(obs):
    if o.name.split('.')[0] in CHANTIER or o.data.name.split('.')[0] in CHANTIER: bpy.data.objects.remove(o)
obs = [o for o in bpy.data.objects if o.type == 'MESH']
print('objets gardés :', len(obs), sorted({o.name.split('.')[0] for o in obs})[:60])
# (Blender : x = x glTF, y = -z glTF (profondeur vers +y), z = haut)
dernier = max(b for b in BLOCS if b[0] < XC - 0.1); H, D = dernier[2], dernier[3]
pignon = []
for o in obs:                                                   # pignon droit de l'immeuble 3 (avant la coupe)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    fs = [f for f in bm.faces if abs(f.calc_center_median().x - 42.2) < 0.15 and f.normal.x > 0.9]
    if fs: pignon.append((o, sum(f.calc_area() for f in fs)))
    bm.free()
tot = 0; mur_xc = 0.0
for o in obs:
    bm = bmesh.new(); bm.from_mesh(o.data)
    if XC < 42.0:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((XC + 0.01, 0, 0)), plane_no=Vector((1, 0, 0)), clear_outer=True)
    bm.normal_update()
    mur_xc += sum(f.calc_area() for f in bm.faces if abs(f.calc_center_median().x - XC) < 0.12 and f.normal.x > 0.9)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data); bm.free(); tot += len(o.data.polygons)
    if not o.data.polygons: bpy.data.objects.remove(o)
obs = [o for o in bpy.data.objects if o.type == 'MESH']
print('coupe x = %.2f : %d faces ; mur existant en xc : %.0f m2 (pignon plein : %.0f m2)' % (XC, tot, mur_xc, H * D))
if XC < 42.0 and mur_xc < 0.7 * H * D:
    src = bpy.data.objects.get(max(pignon, key=lambda t: t[1])[0].name) if pignon else None
    me = bpy.data.meshes.new('pignon_coupe'); bm = bmesh.new()
    ref = bmesh.new(); ref.from_mesh(bpy.data.meshes[[m for m in bpy.data.meshes if m.users][0].name])
    ref.free()
    # (le maillage source a déjà été coupé : on relit le pignon dans le GLB d'origine)
    avant = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=SRC); new = [o for o in bpy.data.objects if o not in avant]
    for o in new:
        if o.type != 'MESH': continue
        o.data = o.data.copy(); o.data.transform(o.matrix_world)
    piece = []
    for o in [o for o in new if o.type == 'MESH']:
        b2 = bmesh.new(); b2.from_mesh(o.data); b2.normal_update()
        garde = [f for f in b2.faces if abs(f.calc_center_median().x - 42.2) < 0.15 and f.normal.x > 0.9]
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f not in garde], context='FACES')
        bmesh.ops.delete(b2, geom=[v for v in b2.verts if not v.link_faces], context='VERTS')
        if b2.faces:
            bmesh.ops.translate(b2, vec=Vector((XC - 42.22 + 0.0, 0, 0)), verts=b2.verts[:])
            g = b2.verts[:] + b2.edges[:] + b2.faces[:]
            bmesh.ops.bisect_plane(b2, geom=g, plane_co=Vector((0, 0, H)), plane_no=Vector((0, 0, 1)), clear_outer=True)
            bmesh.ops.bisect_plane(b2, geom=b2.verts[:] + b2.edges[:] + b2.faces[:], plane_co=Vector((0, D, 0)), plane_no=Vector((0, 1, 0)), clear_outer=True)
            m2 = bpy.data.meshes.new('pignon_' + o.name); b2.to_mesh(m2); m2.materials.clear()
            for m in o.data.materials: m2.materials.append(m)
            ob = bpy.data.objects.new('pignon_coupe_' + o.name, m2); bpy.context.collection.objects.link(ob); piece.append(ob)
        b2.free()
    for o in new: bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    print('pignon de coupe ajouté :', len(piece), 'objets, haut %.1f, profondeur %.1f' % (H, D))
obs = [o for o in bpy.data.objects if o.type == 'MESH']
xs = [v.co.x for o in obs for v in o.data.vertices]; zs = [v.co.z for o in obs for v in o.data.vertices]; ys = [v.co.y for o in obs for v in o.data.vertices]
print('BORNES x %.2f..%.2f  prof %.2f..%.2f  haut %.2f, %d faces' % (min(xs), max(xs), min(ys), max(ys), max(zs), sum(len(o.data.polygons) for o in obs)))
for o in obs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
print('CODEX', DST)
