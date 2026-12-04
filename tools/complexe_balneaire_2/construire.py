"""Complexe balnéaire (Codex v2) allégé et posé dans la zone rouge + jardin (2026-11-21).
  - bâtiment : resultats_codex/complexe_balneaire_v2/Complexe_Balneaire.glb ; palmiers retirés (posés en instances, positions
    dans palmiers_batiment.json) ; décimation des tressages de rotin, des feuilles de haies, du mobilier ; anses de tasses et
    coutures de parasols supprimées ; tout réuni en un objet ; tourné / posé d'après plan.json -> assets/complexe_balneaire/batiment.glb
  - jardin : pelouse, dalles, bordure, eau et margelle du bassin (plan.json) -> assets/complexe_balneaire/jardin.glb
GLB en coordonnées du jeu (x = carte X, y = hauteur, z = carte Y).
    blender -b --python tools/complexe_balneaire_2/construire.py"""
import bpy, bmesh, json, math, re
from mathutils import Matrix, Vector
from pathlib import Path
ICI = Path(r'C:\dev\game\tools\complexe_balneaire_2'); RC = Path(r'C:\dev\game\resultats_codex\complexe_balneaire_v2')
OUT = Path(r'C:\dev\game\assets\complexe_balneaire'); OUT.mkdir(parents=True, exist_ok=True)
plan = json.loads((ICI / 'plan.json').read_text())
def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(RC / 'Complexe_Balneaire.glb'))
obs = [o for o in bpy.data.objects if o.type == 'MESH']; avant = sum(tris(o) for o in obs)
# transformation monde : rotation autour de Z puis ancre locale (0,-10,3) sur la façade ; Blender (X, Y) = (carte X, -carte Y)
th = math.radians(plan['batiment']['rotation_z_blender']); al = Vector((*plan['batiment']['ancre_locale'], 0))
am = plan['batiment']['ancre_monde']; R = Matrix.Rotation(th, 4, 'Z')
T = Matrix.Translation(Vector((am[0], -am[1], plan['batiment']['z'])) - (R @ al))
M = T @ R
# palmiers -> instances
palms = []
for o in list(obs):
    if o.name.startswith('Palmier'):
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        base = Vector((sum(v.x for v in bb) / 8, sum(v.y for v in bb) / 8, min(v.z for v in bb)))
        w = M @ base; palms.append([w.x, -w.y, max(v.z for v in bb) - min(v.z for v in bb)])
        bpy.data.objects.remove(o, do_unlink=True); obs.remove(o)
(ICI / 'palmiers_batiment.json').write_text(json.dumps(palms))
# (2026-11-21) trottoir du modèle retiré (façade vers la grande route, posée sur le jardin) ; descente d'eau retirée
for o in list(obs):
    if any(o.name.startswith(k) for k in ('Trottoir corniche', 'Joints trottoir', 'Bordure rue', 'Descente eau')) and plan['batiment'].get('sans_trottoir'):
        bpy.data.objects.remove(o, do_unlink=True); obs.remove(o)
# (2026-11-21, « utiliser la dernière version » = mes corrections du 15/11) villa posée au sol derrière le café : les objets
# de la villa entiers, et dans les objets mêlés (garde-corps, jardinières, haies) les sommets au-dessus de 9 m côté villa
VS = plan['batiment'].get('villa_au_sol')
if VS:
    import bmesh as _bm
    d = Vector((0, VS['dy'], VS['dz']))
    for o in obs:
        entier = o.name.startswith(('Villa', 'Equipements toiture'))
        mixte = o.name.startswith(('Garde-corps', 'Bacs maconnerie', 'Terre jardiniere', 'Haies'))
        if not (entier or mixte): continue
        mw = o.matrix_world; inv = mw.inverted(); n = 0
        for v in o.data.vertices:
            w = mw @ v.co
            if entier or (w.z > 9.0 and w.y > 3.0): v.co = inv @ (w + d); n += 1
        o.data.update()
REGLES = [('anses tasses', 0), ('coutures', 0), ('tressage', .05), ('Suspensions', .08), ('Haies - feuilles', .09),
          ('Retombees vegetales', .3), ('Strelitzias', .35), ('Mobilier', .25), ('Parasols', .4)]
for o in list(obs):
    r = next((x for k, x in REGLES if k in o.name), None)
    n = tris(o)
    if r is None and n > 20000: r = 20000 / n                     # tout autre gros objet plafonné à ~20 000 tri
    if r is None or (n < 2000 and r > 0): continue
    if r == 0: bpy.data.objects.remove(o, do_unlink=True); obs.remove(o); continue
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = r; m.use_collapse_triangulate = True
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='d')
# un seul objet, posé (parents d'abord détachés en gardant la transformation)
bpy.ops.object.select_all(action='DESELECT')
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.select_all(action='DESELECT')
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join()
b = bpy.context.view_layer.objects.active; b.name = 'complexe_batiment'
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
b.data.transform(M); b.data.update()
for o in [o for o in bpy.data.objects if o != b]: bpy.data.objects.remove(o, do_unlink=True)
apres = tris(b)
bpy.ops.export_scene.gltf(filepath=str(OUT / 'batiment.glb'), export_format='GLB', use_selection=False, export_image_format='AUTO')
print('BATIMENT', avant, '->', apres, 'triangles ;', len(palms), 'palmiers en instances')

# ------------------------------------------------------------------ jardin
bpy.ops.wm.read_factory_settings(use_empty=True)
def materiau(nom, couleur=None, image=None, rugo=.85):
    m = bpy.data.materials.new(nom); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value = rugo
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(image)); m.node_tree.links.new(t.outputs[0], bs.inputs['Base Color'])
    else: bs.inputs['Base Color'].default_value = (*couleur, 1)
    return m
MATS = {'pelouse': (materiau('jardin_gazon', image=Path(r'C:\dev\game\assets\all_new_models\villa_tropicale\textures\gazon.jpg'), rugo=.95), 3.0),
        'dalle': (materiau('jardin_dallage', image=RC / 'textures' / 'limestone_basecolor.png', rugo=.7), 2.0),
        'bordure': (materiau('jardin_bordure', image=RC / 'textures' / 'limestone_basecolor.png', rugo=.7), 1.0),
        'margelle': (materiau('jardin_margelle', couleur=(.85, .82, .75), rugo=.6), 1.0),
        'eau': (materiau('jardin_eau', couleur=(.04, .32, .42), rugo=.04), 4.0)}
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UV'); me = bpy.data.meshes.new('jardin'); ob = bpy.data.objects.new('complexe_jardin', me)
bpy.context.collection.objects.link(ob)
for i, (cle, (mat, ech)) in enumerate(MATS.items()):
    ob.data.materials.append(mat)
    for t in plan[cle]:
        vs = [bm.verts.new((p[0], -p[1], p[2])) for p in t]
        try: f = bm.faces.new(vs)
        except ValueError: continue
        if f.normal.z < 0: f.normal_flip()
        f.material_index = i
        for l in f.loops: l[uvl].uv = (l.vert.co.x / ech, l.vert.co.y / ech)
# flancs verticaux : bordure / dalles / margelle descendent jusqu'au sol (pas de jour sous les bords)
sol = plan['sol'] - 0.05
for cle, h, idx, bas in (('bordure', plan['sol'] + .17, 2, sol), ('dalle', plan['sol'] + .23, 1, sol), ('bassin', plan['sol'] + .33, 3, sol),
                         ('eau', plan['sol'] + .33, 3, plan['sol'] + .15)):
    for anneau in plan['contours'][cle]:
        for a, c in zip(anneau[:-1], anneau[1:]):
            v1 = bm.verts.new((a[0], -a[1], bas)); v2 = bm.verts.new((c[0], -c[1], bas)); v3 = bm.verts.new((c[0], -c[1], h)); v4 = bm.verts.new((a[0], -a[1], h))
            f = bm.faces.new((v1, v2, v3, v4)); f.material_index = idx
            L = math.dist(a, c)
            for l, uv in zip(f.loops, ((0, 0), (L, 0), (L, h - bas), (0, h - bas))): l[uvl].uv = uv
bm.to_mesh(me); bm.free(); me.update()
bpy.ops.export_scene.gltf(filepath=str(OUT / 'jardin.glb'), export_format='GLB', use_selection=False, export_image_format='JPEG')
print('JARDIN', sum(len(p.vertices) - 2 for p in me.polygons), 'triangles')
