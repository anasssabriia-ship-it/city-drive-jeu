"""Salle de sport marocaine (2026-11-24, modèle Hi3D de l'utilisateur, « remplace les arbres et plantes avec ce qu'on a déjà ») :
modèle sans végétation allégé (salle_sport_lite_brut.glb) mis à l'échelle (x 40 : ~40 x 27 x 14 m, base au sol, centré) ;
palmiers d'origine -> date_palm du jeu (assets/plants/date_palm.glb) à la hauteur d'origine ; arbustes -> ixora
(assets/plants/ixora.glb), un par massif, ou une rangée espacée de ~1,3 m quand le massif est long. Copies liées
(maillage partagé). Positions : tools/salle_sport/plantes.json (vegetation.py).
    blender -b --python tools/salle_sport/planter.py   -> assets/salle_sport/salle_sport.glb"""
import bpy, json, math, random
from mathutils import Vector, Matrix
R = 'C:/dev/game/'; K = 40.0; rnd = random.Random(5)
P = json.load(open(R + 'tools/salle_sport/plantes.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=R + 'assets/salle_sport/salle_sport_lite_brut.glb')
bat = [o for o in bpy.data.objects if o.type == 'MESH']
for o in bat:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in bat for c in o.bound_box]
lo = Vector([min(p[k] for p in pts) for k in range(3)]); hi = Vector([max(p[k] for p in pts) for k in range(3)])
cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
T = Matrix.Translation(Vector((-cx * K, -cy * K, -lo.z * K))) @ Matrix.Scale(K, 4)
for o in bat: o.matrix_world = T @ o.matrix_world
monde = lambda x, y: ((x - cx) * K, (y - cy) * K, (P['z_sol'] - lo.z) * K)

def modele(nom):
    """Importe un modèle de plante, le fond en un seul objet (transformations appliquées), base à z = 0."""
    avant = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=R + 'assets/plants/%s.glb' % nom)
    nv = [o for o in set(bpy.data.objects) - avant]; ms = [o for o in nv if o.type == 'MESH']; vides = [o.name for o in nv if o.type != 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for nm in vides:
        if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
    z = min((o.matrix_world @ Vector(c)).z for c in o.bound_box); hz = max((o.matrix_world @ Vector(c)).z for c in o.bound_box) - z
    o.name = nom + '_ref'; return o, hz

palme, h_p = modele('date_palm'); ixo, h_i = modele('ixora')
def poser(ref, h_ref, nom, x, y, z, haut):
    c = ref.copy(); bpy.context.collection.objects.link(c); c.name = nom
    k = haut / h_ref; c.scale = (k, k, k); c.location = (x, y, z); c.rotation_euler = (0, 0, rnd.uniform(0, 2 * math.pi)); return c
n_p = n_i = 0
for k, p in enumerate(P['palmiers']):
    x, y, z = monde(p['x'], p['y']); poser(palme, h_p, 'palmier_%d' % k, x, y, z, p['haut'] * K); n_p += 1
for k, a in enumerate(P['arbustes']):
    x, y, z = monde(a['x'], a['y']); L = a['larg'] * K; h = min(max(a['haut'] * K * 0.8, 0.8), 1.6)
    nb = max(1, round(L / 1.3)) if L > 2.5 else 1
    for j in range(nb):
        yy = y + (j - (nb - 1) / 2) * (L / nb); poser(ixo, h_i, 'ixora_%d_%d' % (k, j), x + rnd.uniform(-0.2, 0.2), yy, z, h * rnd.uniform(0.85, 1.1)); n_i += 1
bpy.data.objects.remove(palme); bpy.data.objects.remove(ixo)
print('SALLE %.1f x %.1f x %.1f m, %d palmiers, %d ixoras' % ((hi.x - lo.x) * K, (hi.y - lo.y) * K, (hi.z - lo.z) * K, n_p, n_i))
bpy.ops.export_scene.gltf(filepath=R + 'assets/salle_sport/salle_sport.glb', export_format='GLB', use_selection=False)
print('PLANTER OK')
