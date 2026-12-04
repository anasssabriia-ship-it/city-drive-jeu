"""Toit et boutiques nets sur un scan Hi3D allégé (2026-12-03, l'utilisateur : « le toit a changé, et fais un refine des
boutiques en dessous ») : la décimation déforme la texture des grandes surfaces (toit en traînées, devantures floues).
Les vues orthographiques albedo du scan d'origine (orthos.py, nettes, prises sur le modèle à 2 M triangles) sont
reprojetées à plat sur la géométrie allégée :
  - faces tournées vers le haut au-dessus de 3 m -> vue de dessus (dallage, acrotères, équipements du toit) ;
  - faces verticales du rez-de-chaussée (z < z_rdc) -> vue de leur face (avant / arrière / gauche / droite) : vitrines,
    enseignes, rideaux, portes.
Les fenêtres 3D déjà posées (objet 'fenetres') ne sont pas touchées.
    blender -b --python tools/facade_kit/reprojeter.py -- <modèle.glb> <dossier kit> <z_rdc m> <sortie.glb>"""
import bpy, bmesh, sys, json, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; SRC, DK, ZR, OUT = a[0], a[1], float(a[2]), a[3]
I = json.load(open(DK + '/orthos/orthos.json')); L, P, H = I['L'], I['P'], I['H']
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
scan = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.startswith('fenetres')]
def mat_ortho(v):
    m = bpy.data.materials.new('ortho_' + v); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    f_ = DK + '/orthos/%s.png' % (('rdc_' + v) if (v != 'dessus' and os.path.exists(DK + '/orthos/rdc_%s.png' % v)) else v)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f_); t.extension = 'EXTEND'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.8; return m
HV = ZR if os.path.exists(DK + '/orthos/rdc_avant.png') else H      # (bandes HD du rez-de-chaussée : hauteur ZR)
UV = {'avant': lambda p: ((p.x + L / 2) / L, p.z / HV), 'arriere': lambda p: ((L / 2 - p.x) / L, p.z / HV),
      'gauche': lambda p: ((P - p.y) / P, p.z / HV), 'droite': lambda p: (p.y / P, p.z / HV), 'dessus': lambda p: ((p.x + L / 2) / L, p.y / P)}
DIR = {'avant': Vector((0, -1, 0)), 'arriere': Vector((0, 1, 0)), 'gauche': Vector((-1, 0, 0)), 'droite': Vector((1, 0, 0))}
compte = {}
dg = bpy.context.evaluated_depsgraph_get()
def visible(c, v):
    """La face (centre c) est-elle la première touchée par un rayon venant de la vue v ? (sinon la vue montre autre chose)"""
    if v == 'dessus': org, dr = Vector((c.x, c.y, H + 20)), Vector((0, 0, -1))
    else: dr = -DIR[v]; org = c - dr * 40
    ok, loc, nrm, i_, ob, m_ = bpy.context.scene.ray_cast(dg, org, dr, distance=200)
    return ok and (loc - c).length < 0.25
for o in scan:
    me = o.data; M = o.matrix_world; N = M.to_3x3().inverted().transposed()
    idx = {}
    for v in UV:
        mt = mat_ortho(v); me.materials.append(mt); idx[v] = len(me.materials) - 1
    bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.active
    for f in bm.faces:
        n = (N @ f.normal).normalized(); c = M @ f.calc_center_median(); v = None
        if n.z > 0.8 and c.z > 3.0: v = 'dessus'
        elif abs(n.z) < 0.5 and c.z < ZR:
            v = max(DIR, key=lambda k: n.dot(DIR[k]))
            if n.dot(DIR[v]) < 0.55: v = None                       # (face trop en biais : laissée au scan)
        if v is None or not visible(c + (n * 0.01), v): continue
        f.material_index = idx[v]; compte[v] = compte.get(v, 0) + 1
        for lp in f.loops: lp[uv].uv = UV[v](M @ lp.vert.co)
    bm.to_mesh(me); bm.free()
print('REPROJETE', compte)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88)
print('ECRIT', OUT, os.path.getsize(OUT) // 1024, 'Kio')
