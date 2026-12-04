"""Repères posés par les autres zones (tools/zone24/zones.json : reperes.json / placements.json de chaque zone) qui tombent dans
la zone vidée de Zerktouni–Roudani (comparaisons/zerktouni_roudani_20261204/zerktouni_roudani.json) : retirés de leur zone
(plus de 25 % de leur emprise dedans), sauvegarde <fichier>.avant_zerktouni_roudani. Liste -> conflits.json (urls à réimporter).
    python tools/zerktouni_roudani/conflits.py [--appliquer]"""
import json, sys, shutil
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import shape, MultiPoint
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); from glb_monde import triangles
VID = shape(json.load(open(J / 'comparaisons/zerktouni_roudani_20261204/zerktouni_roudani.json'))['vider']); shapely.prepare(VID)
CACHE = {}
def bas(url):
    if url not in CACHE:
        P = triangles(J / url).reshape(-1, 3); CACHE[url] = P[P[:, 1] < 6.0][:, [0, 2]][::4]
    return CACHE[url]
def emprise(url, M):
    Mm = np.array(M, float).reshape(4, 4); B = bas(url); P = np.c_[B[:, 0], np.zeros(len(B)), B[:, 1]] @ Mm[:3, :3] + Mm[3, :3]
    return MultiPoint(P[:, [0, 2]]).convex_hull
retires = []; app = '--appliquer' in sys.argv
for z in json.load(open(J / 'tools/zone24/zones.json')):
    for fic, cle in (('reperes.json', 'reperes'), ('placements.json', 'poses')):
        f = J / z['assets'] / fic
        if not f.exists(): continue
        D = json.load(open(f)); garde = []
        for r in D[cle]:
            url = r.get('url') or 'assets/zone24/modules/%s.glb' % r['module']
            b = r.get('bornes')
            if b and not VID.intersects(shapely.box(b[0][0], b[0][2], b[1][0], b[1][2])): garde.append(r); continue
            try: g = emprise(url, r['matrice'])
            except Exception as e: garde.append(r); continue
            fr = g.intersection(VID).area / max(g.area, 1e-6)
            if fr > 0.25: retires.append(dict(zone=z['nom'], fichier=str(f.relative_to(J)), url=url, part=round(fr, 2), centre=[round(v, 1) for v in g.centroid.coords[0]]))
            else: garde.append(r)
        if app and len(garde) != len(D[cle]):
            sv = f.with_name(f.name + '.avant_zerktouni_roudani')
            if not sv.exists(): shutil.copy2(f, sv)
            D[cle] = garde; json.dump(D, open(f, 'w'), indent=1)
for r in retires: print(r)
json.dump(retires, open(J / 'tools/zerktouni_roudani/conflits.json', 'w'), indent=1)
print('%d repères %s' % (len(retires), 'retirés' if app else 'à retirer (--appliquer)'))
