"""Façade Hi3D de Gemini (gemini_results/hi3d_immeuble_facade/hi3d_immeuble_facade_lite.glb, à l'échelle 1 m de large) ramenée
en mètres pour le placement (2026-12-04) : échelle 60 (rez-de-chaussée + 7 étages ~ 25 m), base au sol, façade des enseignes
(atlas signage) vers -Y Blender (= +z glTF, avant des modules), plan de façade (2e centile) en y = 0, centrée en x.
    blender -b --python tools/zerktouni_roudani/normaliser_facade.py -- entree.glb sortie.glb [echelle]"""
import bpy, sys
import numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; SRC, DST = a[0], a[1]; K = float(a[2]) if len(a) > 2 else 60.0
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in obs:
    o.select_set(True); bpy.context.view_layer.objects.active = o
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def sommets():
    return np.vstack([np.array([v.co[:] for v in o.data.vertices]) for o in obs])
# avant = côté des faces qui portent l'atlas des enseignes
ys = []
for o in obs:
    for p in o.data.polygons:
        m = o.data.materials[p.material_index] if o.data.materials else None
        nom = (m.name if m else '').lower()
        img = ''
        if m and m.use_nodes:
            img = ' '.join(n.image.name.lower() for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
        if 'sign' in nom or 'sign' in img or 'enseigne' in nom: ys.append(p.center.y)
V = sommets(); yc = (V[:, 1].min() + V[:, 1].max()) / 2
print('ENSEIGNES', len(ys), 'y moyen', np.mean(ys) if ys else None, 'centre', yc)
R = Matrix.Rotation(3.14159265, 4, 'Z') if ys and np.mean(ys) > yc else Matrix.Identity(4)
for o in obs: o.data.transform(R); o.data.transform(Matrix.Scale(K, 4))
V = sommets()
T = Vector((-(V[:, 0].min() + V[:, 0].max()) / 2, -float(np.percentile(V[:, 1], 2)), -V[:, 2].min()))
for o in obs: o.data.transform(Matrix.Translation(T))
V = sommets(); print('DIMS x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f' % (V[:, 0].min(), V[:, 0].max(), V[:, 1].min(), V[:, 1].max(), V[:, 2].min(), V[:, 2].max()))
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_yup=True, export_image_format='AUTO')
print('ECRIT', DST)
