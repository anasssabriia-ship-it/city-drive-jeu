"""Îlot « le Back » au repère #16 (2026-12-04) : îlots réels autour du tracé (méthode tools/zerktouni_ouest/ilots_zo.py) + plan.
    python tools/ilot_le_back/plan16.py"""
import json, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import box, mapping
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); from glb_monde import triangles
CMP = J / 'comparaisons/ilot_le_back_place_20261204'
T16 = [[-299.665, 1439.529], [-290.212, 1457.300], [-293.993, 1476.205], [-327.267, 1489.060]]
BOITE = box(-420, 1370, -200, 1570)
man = json.load(open(J / 'export_unreal/manifeste.json')); polys = []; SOL = []
for t in man['tuiles']:
    b = t['bornes']
    if not shapely.box(b[0], b[2], b[1], b[3]).intersects(BOITE): continue
    src = J / 'export_unreal' / (t['fichier'] + '.avant_zone24')
    for nom, T in triangles(src if src.exists() else J / 'export_unreal' / t['fichier'], par_noeud=True):
        if 'roads_' in nom.lower() or nom.lower().startswith('sidewalk'):
            W = T + np.array(t['origine'], float); c = W.mean(1)
            W = W[shapely.contains_xy(BOITE.buffer(10), c[:, 0], c[:, 2])]; SOL.append(W.reshape(-1, 3))
            P = shapely.polygons(W[:, :, [0, 2]]); P = P[shapely.area(P) > 1e-4]; polys += list(shapely.buffer(P, 0.05))
libre = BOITE.difference(shapely.union_all(polys))
ilots = [g.buffer(-0.05) for g in getattr(libre, 'geoms', [libre]) if g.area > 150]
ilots = [g if g.geom_type == 'Polygon' else max(g.geoms, key=lambda h: h.area) for g in ilots if not g.is_empty]
np.save(CMP / 'sol_points.npy', np.vstack(SOL).astype(np.float32)); json.dump([mapping(g) for g in ilots], open(CMP / 'ilots.json', 'w'))
sys.path.insert(0, str(J / 'tools/bourgogne4')); from annotations import fond
from PIL import ImageDraw, ImageFont
X0, Y0, X1, Y1, PPM = -420, 1370, -200, 1570, 5
im = fond(X0, Y0, X1, Y1, PPM); dr = ImageDraw.Draw(im); px = lambda p: ((p[0] - X0) * PPM, (p[1] - Y0) * PPM)
F = ImageFont.truetype('arialbd.ttf', 16)
for i, g in enumerate(ilots):
    dr.line([px(p) for p in g.exterior.coords], fill=(0, 90, 255), width=3)
    c = g.representative_point(); dr.text(px((c.x, c.y)), 'i%d' % i, fill=(0, 0, 200), font=F, stroke_width=2, stroke_fill=(255, 255, 255))
dr.line([px(p) for p in T16], fill=(255, 30, 30), width=4)
for i, p in enumerate(T16): dr.text(px(p), 'p%d' % i, fill=(255, 0, 0), font=F, stroke_width=2, stroke_fill=(255, 255, 255))
im.save(CMP / 'plan16.jpg', quality=88); print('îlots', len(ilots), [round(g.area) for g in ilots])
