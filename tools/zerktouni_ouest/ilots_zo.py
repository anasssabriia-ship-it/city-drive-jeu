"""Zerktouni ouest (2026-12-04 soir, copie de ilots_zr.py ; deux secteurs : sud #4..#11, nord #12..#15) ; Zerktouni–Roudani (2026-12-04, copie de tools/bourgogne4/ilots.py) : îlots réels = zones libres entre chaussées / trottoirs des tuiles (export_unreal/tuiles, originaux
.avant_zone24 ; sommets BRUTS = déjà monde, triangles(par_noeud) de glb_monde = brut du fichier -> + origine de la tuile comme
tools/bourgogne3/placer.py qui lit les mêmes fichiers). Écrit comparaisons/zerktouni_roudani_20261204/ilots.json (polygones) et ilots.jpg.
    python tools/bourgogne4/ilots.py"""
import json, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, Point, box, mapping
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); from glb_monde import triangles
CMP = J / 'comparaisons/zerktouni_ouest_20261204'
BOITE = box(-560, 15, 40, 335).union(box(-620, 905, -255, 1215))
man = json.load(open(J / 'export_unreal/manifeste.json')); polys = []; SOL = []
for t in man['tuiles']:
    b = t['bornes']
    if not shapely.box(b[0], b[2], b[1], b[3]).intersects(BOITE): continue
    src = J / 'export_unreal' / (t['fichier'] + '.avant_zone24')
    for nom, T in triangles(src if src.exists() else J / 'export_unreal' / t['fichier'], par_noeud=True):
        if 'roads_' in nom.lower() or nom.lower().startswith('sidewalk'):
            W = T + np.array(t['origine'], float); c = W.mean(1)
            k = shapely.contains_xy(BOITE.buffer(10), c[:, 0], c[:, 2]); W = W[k]
            SOL.append(W.reshape(-1, 3))
            P = shapely.polygons(W[:, :, [0, 2]]); P = P[shapely.area(P) > 1e-4]
            polys += list(shapely.buffer(P, 0.05))
print('triangles sol', len(polys))
U = shapely.union_all(polys)
libre = BOITE.difference(U)
ilots = [g.buffer(-0.05) for g in getattr(libre, 'geoms', [libre]) if g.area > 150 and not g.buffer(-0.05).is_empty]
ilots = [g if g.geom_type == 'Polygon' else max(g.geoms, key=lambda h: h.area) for g in ilots]
print('îlots', len(ilots))
np.save(CMP / 'sol_points.npy', np.vstack(SOL).astype(np.float32))
json.dump([mapping(g) for g in ilots], open(CMP / 'ilots.json', 'w'))
sys.path.insert(0, str(J / 'tools/bourgogne4')); from annotations import fond
from PIL import ImageDraw, ImageFont
X0, Y0, X1, Y1, PPM = -620, 15, 40, 1215, 1.5
im = fond(X0, Y0, X1, Y1, PPM); dr = ImageDraw.Draw(im); px = lambda p: ((p[0] - X0) * PPM, (p[1] - Y0) * PPM)
F = ImageFont.truetype('arialbd.ttf', 12)
for i, g in enumerate(ilots):
    dr.line([px(p) for p in g.exterior.coords], fill=(0, 90, 255), width=2)
    c = g.representative_point(); dr.text(px((c.x, c.y)), 'i%d' % i, fill=(0, 0, 200), font=F, stroke_width=2, stroke_fill=(255, 255, 255))
for a in json.load(open(J / 'tools/zerktouni_ouest/annotations.json', encoding='utf-8'))['annotations']:
    pts = [px(p) for p in a['points']]; dr.line(pts, fill=(255, 30, 30), width=2)
    c = np.mean(np.array(a['points']), 0); dr.text(px(c), str(a['num']), fill=(255, 0, 0), font=ImageFont.truetype('arialbd.ttf', 22), stroke_width=3, stroke_fill=(255, 255, 255))
im.save(CMP / 'ilots.jpg', quality=88); print('IMAGE ilots.jpg')
