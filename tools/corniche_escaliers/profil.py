"""Hauteur du sable (dunes_k.glb) en travers de la corniche à quelques abscisses u : python via blender.
    blender -b --python tools/corniche_escaliers/profil.py -- u1 u2 ..."""
import bpy, json, sys, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
US = [float(x) for x in sys.argv[sys.argv.index('--') + 1:]]
R = 'C:/dev/game/'
pl = json.load(open(R + 'tools/corniche_mall_plan.json')); C = np.array(pl['curb']); NS = np.array(pl['sea'])
S = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(C, axis=0).T))])
bpy.ops.wm.read_factory_settings(use_empty=True)
for k in range(8):
    try: bpy.ops.import_scene.gltf(filepath=R + 'assets/corniche_mall/dunes_%d.glb' % k)
    except Exception: pass
for k in range(8):
    try: bpy.ops.import_scene.gltf(filepath=R + 'assets/corniche_mall/chunk_%d.glb' % k)
    except Exception: pass
dg = bpy.context.evaluated_depsgraph_get()
arbres = [(o.name, BVHTree.FromObject(o, dg)) for o in bpy.context.scene.objects if o.type == 'MESH']
for u in US:
    i = int(np.searchsorted(S, u)); c = C[i]; n = NS[i] / np.linalg.norm(NS[i])
    lig = []
    for v in np.arange(0, 40, 1.0):
        p = c + n * v; o = Vector((p[0], -p[1], 50)); best = None
        for nm, t in arbres:
            h = t.ray_cast(o, Vector((0, 0, -1)))
            if h[0] is not None and (best is None or h[0].z > best[0]): best = (h[0].z, nm.split('.')[0][:14])
        lig.append('%d:%s' % (v, '%.2f' % best[0] if best else '-'))
    print('PROFIL u=%.0f c=(%.1f,%.1f) n=(%.2f,%.2f)' % (u, c[0], c[1], n[0], n[1]), ' '.join(lig))
