"""Sols plats (2026-11-23, « points presque gratuits ») :
  assets/presque_gratuit/friches.glb : terrains vagues bruns du secteur B (rond-point ouest, vides 33, 34, 41, 42 de
    tools/anfa_villas/vides.json, comme les friches des images de référence), à 0,03 m, UV en m / 2,4 (matériau M_SolFriche) ;
  assets/presque_gratuit/allees_parc.glb : allées du parc en feuille d'El Hank (végétation de la tuile, ~9 700 m2) comme
    sur la référence : grande boucle à 7 m du bord, allée centrale dans la longueur, deux boucles intérieures et une
    placette ronde au milieu ; 2,4 m de large, à 0,05 m (matériau M_Allee).
    python tools/presque_gratuit/sols.py"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon, Point, LineString, shape
from shapely import affinity
ICI = Path(__file__).resolve().parent; OUT = Path(r'C:\dev\game\assets\presque_gratuit'); OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ICI)); import glbw
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts'); from glb import GLB
def maillage(g, h, uv_m):
    P = []; I = []
    for part in getattr(g, 'geoms', [g]):
        for t in shapely.constrained_delaunay_triangles(part).geoms:
            if not part.buffer(1e-6).contains(t.representative_point()): continue
            k = len(P); P += [(x, h, y) for x, y in list(t.exterior.coords)[:3]]; I.append((k, k + 1, k + 2))
    P = np.array(P); I = glbw.vers_le_haut(P, I); return P, I, P[:, [0, 2]] / uv_m
# --- friches
vides = {v['n']: shape(v['poly']) for v in json.loads(Path(r'C:\dev\game\tools\anfa_villas\vides.json').read_text())}
fr = shapely.union_all([vides[n].buffer(-1.0) for n in (33, 34, 41, 42) if n in vides])
P, I, UV = maillage(fr, 0.03, 2.4); glbw.ecrire(OUT / 'friches.glb', [('friche', P, I, UV, None)], 'friches')
print('friches %.0f m2, %d triangles' % (fr.area, len(I)))
# --- parc en feuille
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text()); q = Point(-2400, 78); parc = None
for t in man['tuiles']:
    b = t['bornes']
    if not (b[0] < q.x < b[1] and b[2] < q.y < b[3]): continue
    o = t['origine']
    for node, prim, Pp, Ii in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        if 'vegetation_green' not in node: continue
        g = shapely.union_all([x for x in (Polygon(np.c_[Pp[i][:, 0] + o[0], Pp[i][:, 2] + o[2]]) for i in Ii) if x.area > 1e-4]).buffer(0.05).buffer(-0.05)
        for part in getattr(g, 'geoms', [g]):
            if part.distance(q) < 30 and (parc is None or part.area > parc.area): parc = part
assert parc is not None and 8000 < parc.area < 12000, parc
rr = np.array(parc.minimum_rotated_rectangle.exterior.coords); e = [rr[1] - rr[0], rr[2] - rr[1]]
U = max(e, key=np.linalg.norm); Lg = np.linalg.norm(U); U = U / Lg; Wd = min(np.linalg.norm(x) for x in e); V = np.array([-U[1], U[0]])
C = np.array(parc.centroid.coords[0])
traits = [parc.buffer(-7).exterior]                                                   # grande boucle
traits.append(LineString([C - U * Lg, C + U * Lg]).intersection(parc.buffer(-3)))      # allée centrale
for f in (-0.27, 0.27):                                                               # deux boucles intérieures
    e_ = Point(C + U * f * Lg).buffer(1, 48); e_ = affinity.scale(e_, Lg * 0.16, Wd * 0.22)
    e_ = affinity.rotate(e_, np.degrees(np.arctan2(U[1], U[0])), origin=tuple(C + U * f * Lg))
    traits.append(e_.exterior.intersection(parc.buffer(-3)))
for f in (-0.42, 0.0, 0.42):                                                          # traverses vers la boucle
    traits.append(LineString([C + U * f * Lg - V * Wd, C + U * f * Lg + V * Wd]).intersection(parc.buffer(-6)))
al = shapely.union_all([t.buffer(1.2, cap_style='flat') for t in traits if not t.is_empty] + [Point(C).buffer(7, 32)]).intersection(parc.buffer(-1.0))
P, I, UV = maillage(al, 0.05, 2.0); glbw.ecrire(OUT / 'allees_parc.glb', [('allee', P, I, UV, None)], 'allees_parc')
print('parc %.0f m2 ; allées %.0f m2, %d triangles' % (parc.area, al.area, len(I)))
import cv2
im = np.zeros((420, 420, 3), np.uint8); x0, y0, x1, y1 = parc.bounds; s = 400 / max(x1 - x0, y1 - y0)
def pts(g): return np.array([((x - x0) * s + 10, (y - y0) * s + 10) for x, y in g.exterior.coords], np.int32)
cv2.fillPoly(im, [pts(parc)], (40, 120, 40))
for p_ in getattr(al, 'geoms', [al]):
    cv2.fillPoly(im, [pts(p_)], (150, 190, 220))
    for h_ in p_.interiors: cv2.fillPoly(im, [pts(Polygon(h_))], (40, 120, 40))
cv2.imwrite(r'C:\dev\game\comparaisons\trottoirs_20261123\allees_parc.png', im)
