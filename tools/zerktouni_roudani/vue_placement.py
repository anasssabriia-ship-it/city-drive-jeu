"""Image de contrôle du placement : carte HD, îlots (bleu, côtés numérotés), tracés (rouge), emprises posées (couleur par modèle,
nom), façades (trait épais), zone vidée (hachures orange). -> comparaisons/zerktouni_roudani_20261204/placement_<nom>.jpg
    python tools/zerktouni_roudani/vue_placement.py"""
import json, sys
from pathlib import Path
import numpy as np
from shapely.geometry import shape
from PIL import ImageDraw, ImageFont
J = Path('C:/dev/game'); CMP = J / 'comparaisons/zerktouni_roudani_20261204'
sys.path.insert(0, str(J / 'tools/bourgogne4')); sys.path.insert(0, str(J / 'tools/zone24'))
from annotations import fond
import geom; geom.CMP = CMP
E = json.load(open(CMP / 'emprises_posees.json')); A = json.load(open(J / 'tools/zerktouni_roudani/annotations.json'))['annotations']
IL = geom.charger_ilots(); VID = shape(E['vider'])
COL = dict(urbain2=(255, 140, 0), commercial=(255, 0, 200), empire=(200, 0, 0), creme_balcons=(255, 220, 0), creme_angle=(255, 255, 120),
           blanc_cheminees=(0, 220, 255), rangee_chantier=(140, 80, 255), loggias_grilles=(0, 255, 120), facade_hi3d=(255, 90, 90),
           deux_tours=(90, 160, 255), bureaux_vitrines=(200, 255, 255), aizzaim_alwaha=(255, 160, 160))
F = ImageFont.truetype('arialbd.ttf', 11); F2 = ImageFont.truetype('arialbd.ttf', 20)
for nom, (X0, Y0, X1, Y1) in dict(nord=(-560, 370, -400, 740), centre=(-540, 930, -400, 1130), sud=(-520, 1120, -160, 1480)).items():
    PPM = 3.0; im = fond(X0, Y0, X1, Y1, PPM); dr = ImageDraw.Draw(im, 'RGBA'); px = lambda p: ((p[0] - X0) * PPM, (p[1] - Y0) * PPM)
    for g in getattr(VID, 'geoms', [VID]): dr.polygon([px(p) for p in g.exterior.coords], fill=(255, 140, 0, 50))
    for i, g in enumerate(IL):
        if g.bounds[2] < X0 or g.bounds[0] > X1 or g.bounds[3] < Y0 or g.bounds[1] > Y1: continue
        dr.line([px(p) for p in g.exterior.coords], fill=(0, 90, 255, 255), width=1)
        for j, s in enumerate(geom.cotes(g)):
            m = s['p'] + s['e'] * s['L'] / 2 - s['n'] * 3; dr.text(px(m), '%d.%d' % (i, j), fill=(0, 0, 160), font=F)
    for a in A:
        P = [px(p) for p in a['points']] + ([px(a['points'][0])] if a.get('ferme') else []); dr.line(P, fill=(255, 0, 0, 255), width=2)
        dr.text(P[0], str(a['num']), fill=(255, 0, 0), font=F2, stroke_width=2, stroke_fill=(255, 255, 255))
    for c, f, n_, m_ in zip(E['corps'], E['facades'], E['noms'], E['modeles']):
        col = COL.get(m_, (255, 255, 255)); dr.polygon([px(p) for p in c], fill=col + (110,), outline=col + (255,))
        dr.line([px(p) for p in f], fill=col + (255,), width=4)
        cc = np.mean(np.array(c), 0); dr.text(px(cc), n_, fill=(0, 0, 0), font=F, stroke_width=2, stroke_fill=(255, 255, 255))
    im.save(CMP / ('placement_%s.jpg' % nom), quality=88)
print('ok')
