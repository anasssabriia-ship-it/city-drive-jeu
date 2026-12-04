# (2026-12-01, étape personnage P2) facettes du visage / des bras : le maillage de morocco (IA, décimé, ~2 000 sommets
# pour la tête) a des normales qui suivent les facettes. On lisse la géométrie de la peau et des cheveux (Taubin :
# lissage sans rétrécissement), puis normales recalculées lisses sur tout le corps. Le t-shirt (coque du tissu) et
# le squelette ne changent pas.
#   blender -b -P tools/personnage/lisser_peau.py -- assets/characters/morocco/morocco_tissu.glb assets/characters/morocco/morocco_peau.glb
import bpy, bmesh, sys, os
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__))
src, dst = sys.argv[sys.argv.index('--') + 1:][:2]
ITER = 6; LAMBDA, MU = 0.55, -0.58
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
corps = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.lower().startswith('model')]
corps = corps[0] if corps else max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
autres = [o for o in bpy.data.objects if o is not corps]
peau = np.load(os.path.join(ICI, 'm_peau.npy')); chev = np.load(os.path.join(ICI, 'm_cheveux.npy')); H, W = peau.shape
me = corps.data
bm = bmesh.new(); bm.from_mesh(me)
n0 = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
print('sommets', n0, '->', len(bm.verts))
uvl = bm.loops.layers.uv.active
M = corps.matrix_world
w = np.zeros(len(bm.verts)); z = np.array([(M @ v.co).z for v in bm.verts])
for v in bm.verts:
    s = 0.; c = 0.; k = 0
    for l in v.link_loops:
        u, vv = l[uvl].uv; x = min(W - 1, max(0, int(u * W))); y = min(H - 1, max(0, int((1 - vv) * H)))
        s += peau[y, x]; c += chev[y, x]; k += 1
    if k: w[v.index] = max(s / k, 0.7 * c / k)
# tête : lissage plein ; reste de la peau (bras, cou) : 60 %
w *= np.where(z > 1.55, 1.0, 0.6)
# on adoucit le poids sur les voisins (pas de marche à la limite peau / vêtement)
voisins = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
for _ in range(2):
    w = np.array([0.5 * w[i] + 0.5 * (np.mean(w[nb]) if nb else w[i]) for i, nb in enumerate(voisins)])
bord = np.array([v.is_boundary for v in bm.verts])
w[bord] = 0
P = np.array([v.co[:] for v in bm.verts])
for it in range(ITER):
    for f in (LAMBDA, MU):
        moy = np.array([P[nb].mean(0) if nb else P[i] for i, nb in enumerate(voisins)])
        P = P + (f * w)[:, None] * (moy - P)
d = np.linalg.norm(P - np.array([v.co[:] for v in bm.verts]), axis=1)
print('déplacement moyen (mm) peau', 1000 * d[w > 0.5].mean(), 'max', 1000 * d.max())
for v in bm.verts: v.co = P[v.index]
bm.to_mesh(me); bm.free()
# normales lisses recalculées (les normales personnalisées importées suivaient les facettes)
with bpy.context.temp_override(object=corps, active_object=corps, selected_objects=[corps], selected_editable_objects=[corps]):
    try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except Exception as e: print('clear normals', e)
for p in me.polygons: p.use_smooth = True
me.update()
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True, export_animations=False, export_skins=True)
print('->', dst)
