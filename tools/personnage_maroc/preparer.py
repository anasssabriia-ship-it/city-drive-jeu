"""Nouveau joueur (2026-11-23, zip de l'utilisateur 32dc32cd-….zip -> resultats_codex/personnage_maroc_20261123/source) :
  1. épaules dégonflées (« ses épaules sont un peu gonflées ») : en pose de repos (T), les sommets du deltoïde (influence
     de LeftShoulder / LeftArm, à moins de 17 cm de la tête de l'os du bras) sont rapprochés de l'axe du bras (x0,84 au
     centre, retour progressif à 1 vers 17 cm) et le haut de l'épaule abaissé de 1,5 cm ; idem à droite ;
  2. allègement : 2 M de triangles -> ~60 000 (décimation, poids et UV gardés) ;
  3. export : dossier/joueur_brut.glb (texture d'origine) + dossier/tete.npz (sommets de la tête : position de repos,
     normale, UV, triangles) pour visage.py.
    blender -b --python tools/personnage_maroc/preparer.py -- source.glb dossier"""
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; src, out = a[0], Path(a[1]); out.mkdir(parents=True, exist_ok=True)
CIBLE = 60000
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
for x in [x for x in bpy.data.objects if x.type == 'MESH' and len(x.data.vertices) < 1000]: bpy.data.objects.remove(x)
o = max([x for x in bpy.data.objects if x.type == 'MESH'], key=lambda x: len(x.data.vertices)); arm = [x for x in bpy.data.objects if x.type == 'ARMATURE'][0]
arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
me = o.data; M = o.matrix_world; Mi = M.inverted()
g = {vg.name: vg.index for vg in o.vertex_groups}
def os_(n): b = arm.data.bones[n]; return arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local
# 1. épaules
n_ep = 0
for cote in ('Left', 'Right'):
    tete, _ = os_(cote + 'Arm'); coude, _ = os_(cote + 'ForeArm'); ax = (coude - tete).normalized()
    ids = {g[cote + 'Shoulder'], g[cote + 'Arm']}
    for v in me.vertices:
        w = sum(e.weight for e in v.groups if e.group in ids)
        if w < 0.15: continue
        p = M @ v.co; d = (p - tete).length
        if d > 0.17: continue
        f = 1 - (1 - min(1, d / 0.17)) ** 1.5                      # 0 au centre -> 1 à 17 cm
        k = (0.84 + 0.16 * f); t = (p - tete).dot(ax)
        if t < -0.06: continue                                   # (pas le torse)
        c = tete + ax * t; r = p - c
        q = c + r * (1 - (1 - k) * min(1, w * 1.3))
        if r.z > 0: q.z -= 0.015 * (1 - f) * min(1, w * 1.3)
        v.co = Mi @ q; n_ep += 1
print('EPAULES', n_ep)
# 2. décimation
n0 = len(me.polygons)
md = o.modifiers.new('d', 'DECIMATE'); md.ratio = CIBLE / max(n0, 1); md.use_collapse_triangulate = True
bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.modifier_apply(modifier='d')
me = o.data; print('TRIANGLES', n0, '->', len(me.polygons))
# 3. données de la tête (repos)
hid = g['Head']; uvl = me.uv_layers.active.data
idx = [v.index for v in me.vertices if any(e.group == hid and e.weight > 0.3 for e in v.groups)]
S = set(idx)
P = np.array([tuple(M @ me.vertices[i].co) for i in idx]); N = np.array([tuple((M.to_3x3() @ me.vertices[i].normal).normalized()) for i in idx])
rang = {i: k for k, i in enumerate(idx)}; T = []; TUV = []
for p in me.polygons:
    vs = list(p.vertices)
    if len(vs) == 3 and all(v in S for v in vs):
        T.append([rang[v] for v in vs]); TUV.append([tuple(uvl[li].uv) for li in p.loop_indices])
np.savez_compressed(out / 'tete.npz', P=P, N=N, T=np.array(T), TUV=np.array(TUV))
print('TETE', len(idx), len(T))
arm.data.pose_position = 'POSE'
bpy.ops.export_scene.gltf(filepath=str(out / 'joueur_brut.glb'), export_format='GLB', export_skins=True, export_animations=False, export_yup=True)
print('EXPORT', out / 'joueur_brut.glb')
