"""Îlot de l'Hôtel Azur derrière et à gauche de Bab Atlas (2026-11-08, planche de l'utilisateur
~/Téléchargements/Planche architecturale de l'Hôtel Azur.png ; vues de gauche et de droite ignorées, à sa demande).
Repère de l'îlot : u le long de la corniche vers l'ouest depuis l'angle de la rue latérale, v vers l'intérieur (sud) ;
v = 0 sur le mur blanc de la corniche (tools/corniche_elargie/mur_plan_rouge.json). Écrit plan.json (repère, emprise de
Bab Atlas en u v, bâtiments des tuiles sous l'îlot) pour build.py.
    python3 tools/azur_quartier/plan.py"""
import json, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
sys.path.insert(0, 'tools'); import glb_reader
# mur de la corniche le long de l'îlot (la ligne de l'utilisateur) : sa direction donne u
A, B = np.array([-4004.9, 953.3]), np.array([-3987.7, 950.9])
d = (A - B) / np.linalg.norm(A - B)                      # (vers l'ouest)
n = np.array([-d[1], d[0]]);  n = n if n[1] > 0 else -n  # (vers le sud, l'intérieur)
C0 = np.array([-3977.2, 950.2]); C = C0 + n * float((B - C0) @ n)   # (v = 0 sur le mur)
uv = lambda P: np.c_[(np.asarray(P) - C) @ d, (np.asarray(P) - C) @ n]
E = json.load(open('assets/godot/edits.json')); M = json.load(open('assets/corniche_elargie/moves.json'))['moves']
ba = next(a for a in E['added'] if a['name'] == 'bab_atlas_3d_v3'); m = np.array(ba['matrix']).reshape(4, 4)
pts = np.concatenate([pos for parts in glb_reader.read_meshes(ba['url']).values() for _, pos, _ in parts])
xz = (np.c_[pts, np.ones(len(pts))] @ m)[:, [0, 2]] + next(x['by'] for x in M if 'bab_atlas' in x['url'])
BA = uv(xz)
import cv2
hull = cv2.convexHull(np.float32(BA)).reshape(-1, 2)
# côté rue latérale : le mur de l'utilisateur (u en fonction de v)
S1, S2 = uv([[-3976.8, 964.2], [-3977.8, 985.1]])
side = lambda v: float(S1[0] + (S2[0] - S1[0]) * (v - S1[1]) / (S2[1] - S1[1]))
plan = {'C': C.round(3).tolist(), 'd': d.round(5).tolist(), 'n': n.round(5).tolist(), 'bab_atlas_uv': hull.round(2).tolist(),
        'bab_atlas_u_min': round(float(BA[:, 0].min()), 2), 'bab_atlas_v_max': round(float(BA[:, 1].max()), 2),
        'side_u0': round(side(0), 3), 'side_slope': round(float((S2[0] - S1[0]) / (S2[1] - S1[1])), 4)}
json.dump(plan, open('tools/azur_quartier/plan.json', 'w'), indent=1)
print(json.dumps(plan))
