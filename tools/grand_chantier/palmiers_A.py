"""Lot A (2026-11-24) « il faut mettre des palmiers longs au 11 et 12 » : positions -> palmiers_A.json (lu par instances.py).
  #11 : 3 palmiers de la corniche (tree_18, 25 m) sur l'îlot du rond-point ;
  #12 : une rangée tous les 11 m sur le terre-plein central ajouté (réponse de l'utilisateur : « terre-plein + palmiers »).
    python tools/grand_chantier/palmiers_A.py"""
from pathlib import Path
import json, sys, math
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point
from scipy.spatial import cKDTree
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from sonde import A; from glb_outils import GLB
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text())
Z = Polygon(A['12']['pts']).buffer(0).buffer(12)
routes, trott, RP = [], [], []
for t in man['tuiles']:
    b = t['bornes']
    if not Z.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
    o = t['origine']
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower(); P = np.asarray(P, float) + o; I = np.asarray(ids).reshape(-1, 3)
        I = I[(I[:, 0] != I[:, 1])]                                        # (triangles dégénérés = retirés)
        if not len(I): continue
        tris = [Polygon(P[tr][:, [0, 2]]) for tr in I]
        if 'roads_' in n and not any(x in n for x in ('footway', 'path', 'steps', 'track', 'pedestrian')): routes += tris; RP.append(P)
        if 'sidewalk' in n: trott += [g for g, tr in zip(tris, I) if P[tr][:, 1].min() > P[tr][:, 1].max() - 0.02]   # dessus (plats)
R = shapely.union_all([g for g in routes if g.area > 1e-4]).buffer(0.05)
T = shapely.union_all([g for g in trott if g.area > 1e-4]).buffer(0.05); shapely.prepare(T); shapely.prepare(R)
RP = np.vstack(RP); kd = cKDTree(RP[:, [0, 2]])
def h(x, y):
    d, j = kd.query((x, y), 6); w = 1 / (d + 0.05); return float((RP[j, 1] * w).sum() / w.sum())
out = []
# #11 : îlot du rond-point (centre = point de l'utilisateur recalé sur le trou de la chaussée le plus proche)
c11 = np.array(A['11']['pts'][0])
for k in range(3):
    a = 2 * math.pi * k / 3 + 0.5; x, y = c11 + 1.8 * np.array([math.cos(a), math.sin(a)])
    out.append(dict(x=round(float(x), 2), y=round(float(y), 2), z=round(h(x, y) + 0.2, 2), grand=True, cap=round(math.degrees(a) * 7 % 360, 1), trace=11))
# #12 (2e version, terre-plein retiré) : rangée tous les 11 m sur le trottoir sud (1,6 m du bord de chaussée)
pts = np.array(A['12']['pts']); rr = Polygon(pts).minimum_rotated_rectangle; c = np.array(rr.exterior.coords)[:4]
e = max((c[1] - c[0], c[2] - c[1]), key=np.linalg.norm); L = np.linalg.norm(e); ax = e / L; nv = np.array([-ax[1], ax[0]])
if nv[1] < 0: nv = -nv
ctr = np.array(rr.centroid.coords[0])
for s_ in np.arange(-L / 2 + 8, L / 2 - 8, 11.0):
    p = ctr + ax * s_; q = None
    for d in np.arange(0, 45, 0.25):
        qq = p + nv * d
        if d > 2 and not R.contains(Point(*qq)): q = qq; break
    if q is None: continue
    q = q + nv * 1.6
    if T.contains(Point(*q)) and not R.contains(Point(*q)):
        out.append(dict(x=round(float(q[0]), 2), y=round(float(q[1]), 2), z=round(h(*q) + 0.2, 2), grand=True, cap=round(float(s_ * 37 % 360), 1), trace=12))
json.dump(out, open(ICI / 'palmiers_A.json', 'w'), indent=0)
print(len(out), 'palmiers', sum(o['trace'] == 12 for o in out), 'sur #12')
