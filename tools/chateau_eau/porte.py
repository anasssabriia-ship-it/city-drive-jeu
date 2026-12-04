"""Château d'eau (2026-11-24, modèle Hi3D de l'utilisateur « château d'eau avec graffiti de gouttes ») : après allègement
(tools/rochers_plage/alleger.py -> assets/chateau_eau/chateau_eau_lite_brut.glb, 60 000 triangles, textures 2K), la baie
ouverte du socle (côté -Y) est fermée par une porte métallique à deux battants, du bleu des gouttes de la tour (couleur
médiane des pixels bleus saturés de la texture) : cadre, battants nervurés, joint central, poignées, grille d'aération.
Baie trouvée par lancers de rayons depuis l'avant. Mise à l'échelle : baie = 2,3 m de haut ; base au sol (z = 0), centrée.
    blender -b --python tools/chateau_eau/porte.py   -> assets/chateau_eau/chateau_eau.glb"""
import bpy, bmesh, colorsys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
R = 'C:/dev/game/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=R + 'assets/chateau_eau/chateau_eau_lite_brut.glb')
ms = [o for o in bpy.data.objects if o.type == 'MESH']
for o in ms:  # tout en coordonnées monde, sans parent
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
lo = Vector([min(p[k] for p in pts) for k in range(3)]); hi = Vector([max(p[k] for p in pts) for k in range(3)])
dg = bpy.context.evaluated_depsgraph_get(); bvh = [BVHTree.FromObject(o, dg) for o in ms]
def tir(x, z):
    best = None
    for b in bvh:
        h = b.ray_cast(Vector((x, lo.y - 1, z)), Vector((0, 1, 0)))
        if h[0] is not None and (best is None or h[0].y < best): best = h[0].y
    return best
# baie = ouverture traversante (rayon raté ou touché très loin derrière la façade) au centre du bas de la face -Y
# (carte de profondeur 2026-11-24 : baie x -0,15..0,07, haut z -0,50, façade y ~ -0,38 dans le repère du modèle)
X = np.linspace(lo.x + 0.02, hi.x - 0.02, 220); Z = np.linspace(lo.z + 0.01, (lo.z + hi.z) / 2, 160)
prof = lambda x, z: (lambda t: hi.y if t is None else t)(tir(x, z))
zb = lo.z + 0.25 * (hi.z - lo.z) * 0.5                                       # ligne d'essai au bas du socle
deep = np.array([prof(x, zb) > 0.0 for x in X])
runs, s0 = [], None
for k in range(len(X) + 1):
    on = k < len(X) and deep[k]
    if on and s0 is None: s0 = k
    if not on and s0 is not None: runs.append((s0, k - 1)); s0 = None
runs = [r for r in runs if r[1] - r[0] > 5 and X[r[0]] > lo.x + 0.15 and X[r[1]] < hi.x - 0.15]   # hors des bords (côtés obliques)
a_, b_ = min(runs, key=lambda r: abs((X[r[0]] + X[r[1]]) / 2))
x0, x1 = X[a_] - 0.012, X[b_] + 0.012; xc = (x0 + x1) / 2               # cadre engagé de ~7 cm dans le mur (pas de jour)
z0 = lo.z; z1 = max(z for z in Z if prof(xc, z) > 0.0 and prof(x0 + 0.02, z) > 0.0 and prof(x1 - 0.02, z) > 0.0)
yb = float(np.median([prof(x, z0 + 0.5 * (z1 - z0)) for x in (x0 - 0.03, x0 - 0.05, x1 + 0.03, x1 + 0.05)]))
print('BAIE x %.3f..%.3f z %.3f..%.3f facade y %.3f' % (x0, x1, z0, z1, yb))
# bleu des gouttes
img = [i for i in bpy.data.images if i.size[0] > 0][0]; p = np.array(img.pixels[:]).reshape(-1, 4)[::7, :3]
hsv = np.array([colorsys.rgb_to_hsv(*c) for c in p[::5]])
bleu = p[::5][(hsv[:, 0] > 0.53) & (hsv[:, 0] < 0.64) & (hsv[:, 1] > 0.45) & (hsv[:, 2] > 0.35)]
cb = np.median(bleu, 0) if len(bleu) > 50 else np.array([0.05, 0.35, 0.75])
cb = cb ** 2.2                                                               # pixels sRGB -> couleur linéaire du matériau
print('BLEU', cb.round(3), len(bleu))

def mat(nom, c, rough=0.45, metal=0.3):
    m = bpy.data.materials.new(nom); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*c, 1); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal; return m
M_P = mat('porte_bleue', tuple(cb)); M_C = mat('cadre_bleu', tuple(cb * 0.6)); M_M = mat('poignee_metal', (0.6, 0.6, 0.62), 0.3, 1.0)
def boite(nom, a0, a1, m):
    me = bpy.data.meshes.new(nom); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector([(a0[k] + a1[k]) / 2 + v.co[k] * (a1[k] - a0[k]) for k in range(3)])
    bm.to_mesh(me); bm.free(); me.materials.append(m); o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); return o
W, H = x1 - x0, z1 - z0; u = H / 2.3                                         # 1 m en unités du modèle
yp = yb + 0.06 * u                                                           # porte en léger retrait (6 cm)
e = 0.07 * u                                                                 # largeur du cadre
boite('porte_cadre_g', (x0, yb - 0.01 * u, z0), (x0 + e, yp + 0.05 * u, z1), M_C)
boite('porte_cadre_d', (x1 - e, yb - 0.01 * u, z0), (x1, yp + 0.05 * u, z1), M_C)
boite('porte_cadre_h', (x0, yb - 0.01 * u, z1 - e), (x1, yp + 0.05 * u, z1), M_C)
xm = (x0 + x1) / 2; g = 0.008 * u
for nom, xa, xb in (('porte_battant_g', x0 + e, xm - g), ('porte_battant_d', xm + g, x1 - e)):
    boite(nom, (xa, yp, z0 + 0.02 * u), (xb, yp + 0.04 * u, z1 - e), M_P)
    for k in range(6):                                                       # nervures horizontales
        zk = z0 + 0.35 * u + k * (H - e - 0.7 * u) / 5
        boite(nom + '_nervure_%d' % k, (xa + 0.06 * u, yp - 0.012 * u, zk - 0.015 * u), (xb - 0.06 * u, yp, zk + 0.015 * u), M_P)
    for k in range(5):                                                       # grille d'aération en bas
        zk = z0 + 0.12 * u + k * 0.035 * u
        boite(nom + '_grille_%d' % k, (xa + 0.12 * u, yp - 0.01 * u, zk), (xb - 0.12 * u, yp, zk + 0.012 * u), M_C)
boite('porte_joint', (xm - g, yp + 0.005 * u, z0 + 0.02 * u), (xm + g, yp + 0.04 * u, z1 - e), M_C)
for s in (-1, 1):
    boite('poignee_%d' % s, (xm + s * 0.06 * u - 0.012 * u, yp - 0.05 * u, z0 + 0.95 * u), (xm + s * 0.06 * u + 0.012 * u, yp, z0 + 1.15 * u), M_M)
boite('porte_seuil', (x0, yb - 0.08 * u, z0), (x1, yp + 0.04 * u, z0 + 0.03 * u), M_C)
# échelle réelle, base au sol, centré
k = 1 / u; T = Matrix.Translation(Vector((-(lo.x + hi.x) / 2 * k, -(lo.y + hi.y) / 2 * k, -lo.z * k))) @ Matrix.Scale(k, 4)
for o in [o for o in bpy.data.objects if o.type == 'MESH']: o.matrix_world = T @ o.matrix_world
print('TOUR %.1f x %.1f x %.1f m (echelle %.2f)' % ((hi.x - lo.x) * k, (hi.y - lo.y) * k, (hi.z - lo.z) * k, k))
bpy.ops.export_scene.gltf(filepath=R + 'assets/chateau_eau/chateau_eau.glb', export_format='GLB', use_selection=False)
print('PORTE OK')
