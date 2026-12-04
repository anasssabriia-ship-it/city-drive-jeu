"""#16 (2026-11-24, « sur cette zone les bords du trottoir ont disparu ») : entre la chaussée de la corniche (repères traités
073/074_route_*) et la promenade, côté mer, la chaussée passe à plat sur la promenade, sans bordure. Bordure ajoutée :
(suite : côté sud aussi, trottoir au ras de la chaussée) les deux bords de la chaussée sur le tronçon (#16, de x -3990 à -3500, à moins de 30 m du tracé), bande de 0,25 m prise
sur la promenade, dessus à +0,15 m, faces verticales -> assets/grand_chantier/bordure_16.glb (M_ihuu3v, la bordure des
trottoirs des tuiles).
    python tools/grand_chantier/bordure_16.py"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point
from scipy.spatial import cKDTree
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from glb_outils import GLB; from sonde import A
sys.path.insert(0, r'C:\dev\game\tools\presque_gratuit'); from glbw import ecrire
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text())
tris = []; RP = []
for r in man['reperesTraites']:
    if Path(r['fichier']).name[:3] not in ('073', '074'): continue
    o = r['origine']
    for node, prim, P, ids in GLB(EX / r['fichier']).geometry((0, 0, 0)):
        if not node.startswith('roads_'): continue
        P = np.asarray(P, float) + o; I = np.asarray(ids).reshape(-1, 3); RP.append(P)
        tris += [Polygon(P[t][:, [0, 2]]) for t in I]
R = shapely.union_all([t for t in tris if t.area > 1e-4]).buffer(0.02); RP = np.vstack(RP); kd = cKDTree(RP[:, [0, 2]])
# chaussées des tuiles (rues qui débouchent) : pas de bordure en travers
rt = []
for t in man['tuiles']:
    b = t['bornes']
    if not shapely.box(b[0], b[2], b[1], b[3]).intersects(shapely.box(-3990, 700, -3500, 1100)): continue
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower()
        if 'roads_' in n and not any(x in n for x in ('footway', 'path', 'steps', 'track', 'pedestrian')):
            P = np.asarray(P, float) + t['origine']; rt += [Polygon(P[tr][:, [0, 2]]) for tr in np.asarray(ids).reshape(-1, 3)]
RT = shapely.union_all([g for g in rt if g.area > 1e-4]).difference(R.buffer(1.0)); shapely.prepare(RT)
L = LineString(A['16']['pts']); couloir = L.buffer(30).intersection(shapely.box(-3990, 700, -3500, 1100))
bords = []
for ring in [R.exterior] if R.geom_type == 'Polygon' else [g.exterior for g in R.geoms]:
    seg = ring.intersection(couloir)
    for g in getattr(seg, 'geoms', [seg]):
        if g.geom_type != 'LineString' or g.length < 2: continue
        c = np.array(g.coords)
        # côté mer = Y plus petit : on garde les morceaux dont le côté extérieur est au nord
        garde = []
        for a, b in zip(c[:-1], c[1:]):
            m = (a + b) / 2; t = (b - a) / (np.linalg.norm(b - a) + 1e-9); n = np.array([-t[1], t[0]])
            ext = m + n * 0.6 if not R.contains(Point(*(m + n * 0.6))) else m - n * 0.6
            garde.append(not RT.contains(Point(*ext)) and not RT.contains(Point(*(ext + (ext - m) * 3))))   # (les deux côtés, sauf débouchés)
        cur = []
        for (a, b), k in zip(zip(c[:-1], c[1:]), garde):
            if k: cur += [a, b] if not cur else [b]
            elif len(cur) > 1: bords.append(np.array(cur)); cur = []
        if len(cur) > 1: bords.append(np.array(cur))
bords = [b for b in bords if LineString(b).length > 3]
def h(x, y):
    d, j = kd.query((x, y), 4); w = 1 / (d + 0.05); return float((RP[j, 1] * w).sum() / w.sum())
P = []; I = []
for b in bords:
    band = LineString(b).buffer(0.25, single_sided=True, cap_style='flat')
    if band.intersection(R).area > band.area * 0.5: band = LineString(b).buffer(-0.25, single_sided=True, cap_style='flat')
    band = band.difference(R.buffer(-0.01))
    for poly in getattr(band, 'geoms', [band]):
        if poly.area < 0.05: continue
        for tr in shapely.constrained_delaunay_triangles(poly).geoms:
            q = np.array(tr.exterior.coords)[:3]; n0 = len(P); P += [(x, h(x, y) + 0.15, y) for x, y in q]; I += [(n0, n0 + 1, n0 + 2), (n0, n0 + 2, n0 + 1)]
        ring = np.array(poly.exterior.coords)
        for a, c2 in zip(ring[:-1], ring[1:]):
            ha, hc = h(*a), h(*c2); n0 = len(P)
            P += [(a[0], ha - 0.03, a[1]), (c2[0], hc - 0.03, c2[1]), (c2[0], hc + 0.15, c2[1]), (a[0], ha + 0.15, a[1])]
            I += [(n0, n0 + 1, n0 + 2), (n0, n0 + 2, n0 + 3), (n0, n0 + 2, n0 + 1), (n0, n0 + 3, n0 + 2)]
P = np.array(P); I = np.array(I)
ecrire(Path('C:/dev/game/assets/grand_chantier/bordure_16.glb'), [('M_ihuu3v', P, I, np.c_[P[:, 0] + P[:, 2], P[:, 1]], None)], 'grand_chantier_bordure_16')
json.dump([b.round(3).tolist() for b in bords], open(ICI / 'bordure_16.json', 'w'))
print(len(bords), 'bords', '%.0f m' % sum(LineString(b).length for b in bords), len(I), 'triangles')
