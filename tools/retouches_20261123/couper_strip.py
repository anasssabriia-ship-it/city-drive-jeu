"""Tracé 21 de l'utilisateur (« il y a un mur végétal, il faut le supprimer ») : la bande végétale assets/cabestan_strip.glb
(tools/build_cabestan_strip.py) est retirée sur 4 m autour du tracé — par morceaux entiers (plantes, troncs, palmes :
sommets soudés au mm) dont le centre tombe dans l'emprise ; triangles rendus dégénérés (même taille de fichier),
collision comprise. Sauvegardes *.avant_20261123b. La façade du restaurant (assets/cabestan.glb) n'est pas touchée.
    python tools/retouches_20261123/couper_strip.py"""
from pathlib import Path
import json, struct, shutil, sys
import numpy as np, shapely
from shapely.geometry import LineString
sys.path.insert(0, str(Path(__file__).parent)); from annotations import A
from terre_pleins_lib import composantes
sys.path.insert(0, 'C:/dev/game/resultats_codex/remplacement_villas_cotieres/scripts'); from glb import GLB
Z = LineString(A[21][1]).buffer(4.0); shapely.prepare(Z)
for f in (Path('C:/dev/game/assets/cabestan_strip.glb'), Path('C:/dev/game/assets/cabestan_strip.collision.glb')):
    if not f.exists(): continue
    sv = f.with_name(f.name + '.avant_20261123b')
    if not sv.exists(): shutil.copy2(f, sv)
    d = bytearray(sv.read_bytes()); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
    tot = 0
    for node, prim, P, ids in GLB(sv).geometry((0, 0, 0)):
        P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        if not len(I): continue
        lab = composantes(np.round(P, 3), I); rm = np.zeros(len(I), bool)
        for g in np.unique(lab):
            m = lab == g; c = P[I[m]].reshape(-1, 3).mean(0)
            if Z.contains(shapely.Point(c[0], c[2])): rm |= m
        if not rm.any(): continue
        a = J['accessors'][prim['indices']]; v = J['bufferViews'][a['bufferView']]; off = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        dt = {5121: '<u1', 5123: '<u2', 5125: '<u4'}[a['componentType']]; sz = np.dtype(dt).itemsize
        Ix = np.frombuffer(bytes(d[off:off + a['count'] * sz]), dt).reshape(-1, 3).copy()
        k = np.nonzero(rm)[0]; Ix[k, 1] = Ix[k, 0]; Ix[k, 2] = Ix[k, 0]
        d[off:off + a['count'] * sz] = Ix.astype(dt).tobytes(); tot += len(k)
        print(f.name, node, len(k), '/', len(I))
    f.write_bytes(d); print(f.name, tot, 'triangles retirés')
