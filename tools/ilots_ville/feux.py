"""Feux posés sur les îlots retirés (2026-11-24) : CasaCirculation s'en sert pour savoir quels carrefours ont des feux, on
ne les retire donc pas ; chaque feu (et ses pièces, même position) est déplacé au point le plus proche d'un trottoir restant
(à 0,6 m à l'intérieur du bord), dans les 40 m -> feux_deplaces.json {"x,y" (cm) : [x, y, z] (cm)} lu par instances_gc.py.
    python tools/ilots_ville/feux.py"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import shape, Polygon, Point
from shapely.ops import nearest_points
ICI = Path(__file__).parent; sys.path.insert(0, 'C:/dev/game/tools/grand_chantier'); from glb_outils import GLB
sys.path.insert(0, 'C:/dev/game/tools/villas_reference'); from haies_taillees import lire
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text())
R = json.loads((ICI / 'retires.json').read_text()); Zi = shape(R['emprise']).buffer(0.3); shapely.prepare(Zi)
tete, g = lire(Path(r'C:\dev\Casa\Donnees\instances.bin.bak-20261124-grand-chantier').read_bytes())
pos = {}
for (a, b), m in g:
    if b.startswith('trafficlight') and len(m):
        k = shapely.contains_xy(Zi, m[:, 9] / 100, m[:, 10] / 100)
        for p in m[k, 9:12]: pos[(round(float(p[0])), round(float(p[1])))] = p
print(len(pos), 'feux à déplacer')
tuiles = {Path(t['fichier']).stem: t for t in man['tuiles']}; out = {}
par_tuile = {}
for (x, y), p in pos.items():
    for k, t in tuiles.items():
        b = t['bornes']
        if b[0] - 40 <= x / 100 < b[1] + 40 and b[2] - 40 <= y / 100 < b[3] + 40: par_tuile.setdefault(k, []).append((x, y))
cache = {}
def trottoirs(k):
    if k not in cache:
        t = tuiles[k]; o = t['origine']; tr = []
        for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
            if node != 'sidewalks': continue
            P = np.asarray(P, float) + o; I = np.asarray(ids).reshape(-1, 3); I = I[I[:, 0] != I[:, 1]]
            tr += [Polygon(P[x][:, [0, 2]]) for x in I if np.ptp(P[x][:, 1]) < 0.03]
        S = shapely.union_all([q for q in tr if q.is_valid and q.area > 1e-3]) if tr else Polygon()
        cache[k] = (S.buffer(-0.6) if not S.is_empty else S, np.median([P[:, 1].max() for P in [np.zeros((1, 3))]]))
    return cache[k][0]
for k, lst in par_tuile.items():
    S = trottoirs(k)
    if S.is_empty: continue
    for x, y in lst:
        if f'{x},{y}' in out: continue
        q = Point(x / 100, y / 100); n = nearest_points(q, S)[1]
        if q.distance(n) > 40: continue
        out[f'{x},{y}'] = [round(n.x * 100, 1), round(n.y * 100, 1), float(pos[(x, y)][2]) + 15.0]
json.dump(out, open(ICI / 'feux_deplaces.json', 'w'))
print(len(out), 'feux déplacés sur un trottoir', len(pos) - len(out), 'laissés')
