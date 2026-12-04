"""Bords des deux chaussées du boulevard le long de la promenade Hassan II (2026-11-21) : coupes perpendiculaires au bord
de la promenade côté route (promenade.json paving_road_edge, lissé) tous les 1 m ; chaque coupe donne les morceaux de
chaussée (routes_boulevard.json). Une coupe « normale » = 2 morceaux de 7 à 13 m (deux sens) ; plus large = carrefour.
Sortie chaussees.json : profils [s, x, z, tx, tz, [[d0, d1], [d0, d1]]] (d = distance depuis le bord de la promenade)
et carrefours (milieux des suites de coupes larges).    python tools/promenade_hassan2/chaussees.py"""
from pathlib import Path
import json
import numpy as np, shapely
from shapely.geometry import shape, LineString
from scipy.ndimage import uniform_filter1d
ICI = Path(__file__).resolve().parent
R = shape(json.loads((ICI / 'routes_boulevard.json').read_text())); shapely.prepare(R)
E = np.array(json.loads(Path(r'C:\dev\game\tools\promenade.json').read_text())['paving_road_edge'])
E = np.c_[uniform_filter1d(E[:, 0], 9, mode='nearest'), uniform_filter1d(E[:, 1], 9, mode='nearest')]
L = LineString(E); n = int(L.length)
profils, larges = [], []
for i in range(n):
    p = np.array(L.interpolate(i).coords[0]); q = np.array(L.interpolate(min(i + 1, L.length)).coords[0])
    t = q - p; t /= np.linalg.norm(t) + 1e-9; nv = np.array([-t[1], t[0]])
    if nv[1] < 0: nv = -nv                                           # vers les terres (z du jeu plus grand)
    cut = R.intersection(LineString([p + nv * 1.0, p + nv * 70]))
    segs = sorted([(float(np.dot(np.array(g.coords[0]) - p, nv)), float(np.dot(np.array(g.coords[-1]) - p, nv)))
                   for g in getattr(cut, 'geoms', [cut]) if not g.is_empty and g.length > 2], key=lambda s: min(s))
    segs = [(min(a, b), max(a, b)) for a, b in segs]
    profils.append([i, float(p[0]), float(p[1]), float(t[0]), float(t[1]), segs])
    larges.append(bool(segs) and (segs[0][1] - segs[0][0]) > 15)
# carrefours : suites de coupes dont la première chaussée dépasse 15 m
car, k = [], 0
while k < n:
    if larges[k]:
        j = k
        while j + 1 < n and larges[j + 1]: j += 1
        if j - k >= 3: m = (k + j) // 2; car.append(dict(s=m, debut=k, fin=j, x=profils[m][1], z=profils[m][2]))
        k = j + 1
    else: k += 1
json.dump(dict(profils=profils, carrefours=car), open(ICI / 'chaussees.json', 'w'))
deux = sum(1 for p in profils if len(p[5]) == 2 and all(7 < b - a < 13.5 for a, b in p[5]))
print(n, 'coupes ;', deux, 'à deux chaussées normales ;', len(car), 'carrefours :', [(round(c['x']), round(c['z']), c['fin'] - c['debut']) for c in car])
