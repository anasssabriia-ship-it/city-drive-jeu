# Kit de rez-de-chaussée (étape « rues et façades », 2026-12-01), modélisé dans Blender :
#   blender -b -P tools/rues_facades/kit_blender.py
# Chaque pièce est exportée seule dans assets/rues_facades/kit/<nom>.glb.
# Repère des pièces (Blender) : X = hors du mur (vers la rue), Y = le long du mur, Z = haut ; origine = point de
# contact avec le mur (x = 0). Après l'import Unreal (glTF) : X Unreal = X Blender, Y Unreal = -Y, Z = Z.
# Aussi : les boîtes du pack d'intérieurs (assets/interiors/storefront_pack.glb, 99.Miles, CC BY 4.0) découpées une
# par une -> assets/rues_facades/interieurs/boutique_<k>.glb, ramenées à une boîte de 1 x 1 x 1 m : ouverture en
# x = 0 (face vers +X), fond en x = -1, y de -0,5 à 0,5, z de 0 à 1 (le jeu les met à l'échelle de l'ouverture).
import bpy, bmesh, os, math
from mathutils import Vector, Matrix
J = r'C:\dev\game'
OUT = J + r'\assets\rues_facades\kit'
OUTI = J + r'\assets\rues_facades\interieurs'
TEX = J + r'\assets\rues_facades\textures'
os.makedirs(OUT, exist_ok=True); os.makedirs(OUTI, exist_ok=True)

def vider():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def materiau(nom, couleur=(0.8, 0.8, 0.8), rug=0.6, metal=0.0, image=None, emission=None, force_em=0.0):
    m = bpy.data.materials.new(nom); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*couleur, 1); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, image))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if emission:
        b.inputs['Emission Color'].default_value = (*emission, 1); b.inputs['Emission Strength'].default_value = force_em
    return m

def boite(nom, sx, sy, sz, cx, cy, cz, mat, uv_face=False):
    """pavé de taille (sx, sy, sz) centré en (cx, cy, cz) ; uv_face : UV 0-1 sur la face +X (texture de face)"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * sx + cx, v.co.y * sy + cy, v.co.z * sz + cz))
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    uv = me.uv_layers.new(name='UV')
    for p in me.polygons:
        n = p.normal
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if abs(n.x) > 0.5: u, v = (co.y - (cy - sy / 2)) / sy, (co.z - (cz - sz / 2)) / sz
            elif abs(n.y) > 0.5: u, v = (co.x - (cx - sx / 2)) / max(sx, 1e-4), (co.z - (cz - sz / 2)) / sz
            else: u, v = (co.y - (cy - sy / 2)) / sy, (co.x - (cx - sx / 2)) / max(sx, 1e-4)
            # (face avant : u croît vers +Y = la droite de qui regarde le mur depuis la rue)
            uv.data[li].uv = (u, v)
    return o

def cylindre(nom, r, L, axe, centre, mat, seg=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=L, location=centre)
    o = bpy.context.active_object; o.name = nom
    if axe == 'x': o.rotation_euler = (0, math.pi / 2, 0)
    if axe == 'y': o.rotation_euler = (math.pi / 2, 0, 0)
    o.data.materials.append(mat)
    return o

def exporter(nom, objets):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objets: o.select_set(True)
    bpy.context.view_layer.objects.active = objets[0]
    if len(objets) > 1: bpy.ops.object.join()
    o = bpy.context.active_object; o.name = nom
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, nom + '.glb'), use_selection=True, export_format='GLB', export_apply=True)
    print('[kit]', nom, len(o.data.vertices), 'sommets')

# ---------------------------------------------------------------- pièces
def clim():
    vider()
    blanc = materiau('clim_corps', (0.78, 0.78, 0.75), 0.45)
    face = materiau('clim_face', rug=0.5, image='clim.png')
    cuivre = materiau('clim_tuyau', (0.55, 0.32, 0.18), 0.35, 0.8)
    gaine = materiau('clim_gaine', (0.8, 0.8, 0.78), 0.5)
    ob = [boite('corps', 0.30, 0.80, 0.55, 0.15 + 0.06, 0, 0, blanc)]
    ob.append(boite('face', 0.004, 0.78, 0.53, 0.362, 0, 0, face, True))
    for y in (-0.33, 0.33): ob.append(boite('pied_%g' % y, 0.06, 0.04, 0.04, 0.03, y, -0.25, gaine))   # équerres
    ob.append(boite('equerre_haut', 0.06, 0.70, 0.03, 0.03, 0, 0.26, gaine))
    ob.append(cylindre('tuyau1', 0.009, 0.7, 'z', (0.05, -0.36, -0.55), cuivre))
    ob.append(cylindre('tuyau2', 0.007, 0.7, 'z', (0.075, -0.36, -0.55), cuivre))
    ob.append(boite('goulotte', 0.05, 0.07, 1.0, 0.025, -0.36, -1.2, gaine))
    exporter('clim', ob)

def applique():
    vider()
    metal = materiau('applique_metal', (0.06, 0.06, 0.06), 0.4, 0.9)
    verre = materiau('applique_verre', (0.95, 0.85, 0.6), 0.3, emission=(1.0, 0.75, 0.42), force_em=4.0)
    ob = [boite('platine', 0.02, 0.12, 0.20, 0.01, 0, 0, metal), boite('bras', 0.16, 0.025, 0.025, 0.09, 0, 0.0, metal)]
    ob.append(boite('lanterne', 0.16, 0.16, 0.22, 0.2, 0, -0.04, verre))
    ob.append(boite('toit', 0.19, 0.19, 0.03, 0.2, 0, 0.085, metal)); ob.append(boite('bas', 0.17, 0.17, 0.02, 0.2, 0, -0.16, metal))
    for dy in (-0.08, 0.08):
        for dx in (-0.08, 0.08): ob.append(boite('montant', 0.012, 0.012, 0.22, 0.2 + dx, dy, -0.04, metal))
    exporter('applique', ob)

def compteur():
    vider()
    corps = materiau('compteur_corps', (0.74, 0.72, 0.65), 0.7)
    face = materiau('compteur_face', rug=0.6, image='compteur.png')
    gris = materiau('compteur_gaine', (0.35, 0.35, 0.35), 0.6)
    ob = [boite('corps', 0.16, 0.36, 0.52, 0.08, 0, 0, corps), boite('face', 0.004, 0.34, 0.50, 0.162, 0, 0, face, True)]
    ob.append(boite('toit', 0.19, 0.40, 0.025, 0.095, 0, 0.27, corps))
    ob.append(cylindre('gaine', 0.02, 1.2, 'z', (0.03, 0.1, -0.86), gris))
    exporter('compteur', ob)

def boitier():
    vider()
    corps = materiau('boitier_corps', (0.46, 0.47, 0.45), 0.55, 0.3)
    ob = [boite('corps', 0.10, 0.22, 0.30, 0.05, 0, 0, corps), boite('couvercle', 0.01, 0.20, 0.28, 0.105, 0, 0, corps)]
    exporter('boitier', ob)

def coffre():
    """coffre de rideau métallique, 1 m de long (mis à l'échelle de l'ouverture), plus les deux glissières"""
    vider()
    tole = materiau('coffre_tole', rug=0.5, metal=0.6, image='rideau.png')
    ob = [boite('coffre', 0.26, 1.0, 0.32, 0.13, 0, 0, tole)]
    exporter('coffre', ob)
    vider()
    tole = materiau('glissiere_tole', (0.5, 0.5, 0.5), 0.45, 0.8)
    ob = [boite('glissiere', 0.07, 0.05, 1.0, 0.035, 0, 0.5, tole)]
    exporter('glissiere', ob)

def rideau():
    """rideau métallique baissé : 1 x 1 m (y de -0,5 à 0,5, z de 0 à 1), lames ondulées, en x = 0..0,03"""
    vider()
    tole = materiau('rideau_tole', rug=0.45, metal=0.65, image='rideau.png')
    me = bpy.data.meshes.new('rideau'); bm = bmesh.new()
    lames = 12; pas = 1.0 / lames; nz = lames * 4
    rang = []
    for j in range(nz + 1):
        z = j / nz
        x = 0.015 + 0.012 * math.sin(2 * math.pi * z / pas)
        rang.append((bm.verts.new((x, -0.5, z)), bm.verts.new((x, 0.5, z))))
    for j in range(nz):
        bm.faces.new((rang[j][0], rang[j][1], rang[j + 1][1], rang[j + 1][0]))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('rideau', me); bpy.context.collection.objects.link(o); o.data.materials.append(tole)
    uv = me.uv_layers.new(name='UV')
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (0.5 - co.y, co.z)
    bas = boite('barre', 0.05, 1.0, 0.05, 0.025, 0, 0.02, materiau('rideau_barre', (0.25, 0.25, 0.25), 0.5, 0.8))
    exporter('rideau', [o, bas])

def affiches():
    for k in range(6):
        vider()
        m = materiau('affiche_%d' % k, rug=0.85, image='affiche_%d.png' % k)
        exporter('affiche_%d' % k, [boite('affiche', 0.002, 0.30, 0.42, 0.001, 0, 0, m, True)])
    for k in range(4):
        vider()
        m = materiau('plaque_%d' % k, rug=0.25, image='plaque_%d.png' % k)
        exporter('plaque_%d' % k, [boite('plaque', 0.008, 0.24, 0.18, 0.004, 0, 0, m, True)])

def cable():
    vider()
    noir = materiau('cable_noir', (0.02, 0.02, 0.02), 0.5)
    exporter('cable', [cylindre('cable', 0.008, 1.0, 'y', (0, 0, 0), noir, 8)])
    vider()
    gris = materiau('descente_gris', (0.55, 0.55, 0.52), 0.5)
    exporter('descente', [cylindre('descente', 0.05, 1.0, 'z', (0.07, 0, 0.5), gris, 12)])   # tuyau de descente, 1 m de haut


def accessoires():
    """accessoires des piétons (ACasaPietons) : sacs tenus à la main (origine = poignée, le sac pend dessous) et
    sac à dos (origine = contact avec le dos, le sac vers -X ; X = l'avant du piéton)"""
    def sac(nom, coul, rug, larg, prof, haut, anse):
        vider()
        m = materiau(nom + '_mat', coul, rug)
        ob = [boite('corps', prof, larg, haut, 0, 0, -0.06 - haut / 2, m)]
        # léger renflement (sac plein) : on gonfle le milieu
        me = ob[0].data
        for v in me.vertices:
            if abs(v.co.z + 0.06 + haut / 2) < haut * 0.45: pass
        for dy in (-larg * 0.3, larg * 0.3): ob.append(boite('anse', 0.012, 0.012, 0.07, 0, dy * 0.4, -0.03, materiau(nom + '_anse', anse, 0.6)))
        ob.append(boite('anse_h', 0.012, larg * 0.3, 0.012, 0, 0, 0.0, materiau(nom + '_anse2', anse, 0.6)))
        exporter(nom, ob)
    sac('sac_plastique', (0.85, 0.86, 0.88), 0.35, 0.28, 0.12, 0.30, (0.85, 0.86, 0.88))
    sac('sac_noir', (0.03, 0.03, 0.035), 0.3, 0.26, 0.12, 0.28, (0.03, 0.03, 0.035))
    sac('cabas', (0.55, 0.22, 0.12), 0.8, 0.38, 0.14, 0.32, (0.35, 0.2, 0.1))
    vider()
    m = materiau('sac_dos_mat', (0.08, 0.1, 0.16), 0.8)
    ob = [boite('corps', 0.15, 0.30, 0.42, -0.075, 0, 0, m), boite('poche', 0.05, 0.22, 0.16, -0.17, 0, -0.1, m)]
    for dy in (-0.09, 0.09): ob.append(boite('bretelle', 0.02, 0.04, 0.40, 0.02, dy, 0.0, materiau('bretelle', (0.03, 0.03, 0.03), 0.7)))
    exporter('sac_dos', ob)

import sys
if '--accessoires' in sys.argv: accessoires(); sys.exit(0)
if '--interieurs' not in sys.argv: accessoires(); clim(); applique(); compteur(); boitier(); coffre(); rideau(); affiches(); cable()

# ---------------------------------------------------------------- boîtes d'intérieurs (pack 99.Miles)
SHOPS = {'a': (-23.76, -16.96, 2.33, 22.39, 25.49), 'c': (23.43, 28.08, 1.56, 10.15, 13.64), 'd': (-4.21, 0.45, 1.56, 10.15, 13.64),
         'e': (-11.32, -4.93, 1.56, 10.15, 13.64), 'f': (-15.97, -11.97, 1.31, 10.15, 13.15), 'g': (-21.15, -17.16, 1.31, 10.15, 13.15),
         'j': (-25.81, -21.81, 1.31, 10.15, 13.15), 'l': (6.47, 13.13, 2.32, 17.02, 22.02)}
for k, (x0, x1, y1, za, zb) in SHOPS.items():   # (format de build_shop_interiors : x0, x1, fond y1, z0, z1 ; ouverture y = -0,21)
    y0 = -0.21
    vider()
    bpy.ops.import_scene.gltf(filepath=J + r'\assets\interiors\storefront_pack.glb')
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH' and 'HUMAN' in o.name: bpy.data.objects.remove(o)
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')   # (les parents vides du FBX portent l'échelle)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.active_object
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    # garder les faces dont le centre est dans la boîte (x0..x1, y0-0,3..y1+0,1)
    for f in list(bm.faces):
        c = f.calc_center_median()
        if not (x0 - 0.05 <= c.x <= x1 + 0.05 and y0 - 0.05 <= c.y <= y1 + 0.1 and za - 0.05 <= c.z <= zb + 0.05): bm.faces.remove(f)
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    zs = [v.co.z for v in bm.verts]; z0, z1 = min(zs), max(zs)
    # ouverture (y0) -> x = 0, fond (y1) -> x = -1 ; x0..x1 -> y = -0,5..0,5 ; z0..z1 -> 0..1
    for v in bm.verts:
        X, Y, Z = v.co
        v.co = Vector((-(Y - y0) / (y1 - y0), -((X - x0) / (x1 - x0) - 0.5), (Z - z0) / (z1 - z0)))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o.name = 'boutique_' + k
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUTI, 'boutique_%s.glb' % k), use_selection=True, export_format='GLB')
    print('[interieur]', k, 'faces', len(me.polygons), 'hauteur modele', round(z1 - z0, 2), 'largeur', round(x1 - x0, 2), 'profondeur', round(y1 - y0, 2))
