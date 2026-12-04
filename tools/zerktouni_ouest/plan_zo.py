"""Plan de contrôle Zerktouni ouest : îlots (fond de carte), tracés, emprises réelles des repères (enveloppe des sommets bas
transformés), rangées (assets/zerktouni_ouest/emprises.json), arbres.  python tools/zerktouni_ouest/plan_zo.py"""
import json, sys
from pathlib import Path
import numpy as np
from shapely.geometry import MultiPoint, shape
from PIL import Image, ImageDraw, ImageFont
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); sys.path.insert(0, str(J / 'tools/bourgogne4'))
from glb_monde import triangles
from annotations import fond
OUT = J / 'assets/zerktouni_ouest'; CMP = J / 'comparaisons/zerktouni_ouest_20261204'
R = json.load(open(OUT / 'reperes.json'))['reperes']; PL = json.load(open(J / 'tools/zerktouni_ouest/plantes.json'))
E = [json.load(open(OUT / 'emprises.json'))]
for nom, (X0, Y0, X1, Y1) in (('sud', (-560, 15, 40, 335)), ('nord', (-620, 905, -255, 1215))):
    PPM = 2.0; im = fond(X0, Y0, X1, Y1, PPM).convert('RGB'); dr = ImageDraw.Draw(im, 'RGBA'); px = lambda p: ((p[0] - X0) * PPM, (p[1] - Y0) * PPM)
    for e in E:
        g = shape(e['geometry'] if 'geometry' in e else e)
        for gg in getattr(g, 'geoms', [g]): dr.polygon([px(p) for p in gg.exterior.coords], fill=(255, 170, 40, 120), outline=(160, 90, 0))
    for r in R:
        if not (J / r['url']).exists(): continue
        T = triangles(J / r['url']).reshape(-1, 3); T = T[T[:, 1] < np.percentile(T[:, 1], 50)][::7]
        M = np.array(r['matrice']).reshape(4, 4); W = T @ M[:3, :3] + M[3, :3]
        h = MultiPoint(W[:, [0, 2]]).convex_hull
        if h.geom_type == 'Polygon': dr.polygon([px(p) for p in h.exterior.coords], fill=(60, 120, 255, 70), outline=(0, 40, 200))
    for x, y, *_ in PL['arbre']: X, Y = px((x, y)); dr.ellipse([X - 4, Y - 4, X + 4, Y + 4], fill=(0, 110, 0))
    for a in json.load(open(J / 'tools/zerktouni_ouest/annotations.json', encoding='utf-8'))['annotations']:
        q = [px(p) for p in a['points']]
        if len(q) > 1: dr.line(q, fill=(255, 0, 0), width=2)
        c = np.mean(np.array(a['points']), 0); dr.text(px(c), str(a['num']), fill=(255, 0, 0), font=ImageFont.truetype('arialbd.ttf', 22), stroke_width=3, stroke_fill=(255, 255, 255))
    im.save(CMP / ('plan_%s.jpg' % nom), quality=88); print('plan', nom)
