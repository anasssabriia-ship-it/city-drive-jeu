"""Bourgogne 3 (2026-11-27) : image de contrôle vue de dessus des bâtiments posés par tools/bourgogne3/placer.py sur la
carte HD (tuiles resultats_codex/carte_interactive_casa/v_0c17e0000000ad/<i>_<j>.jpg : x = -9300 + 250 i, y = -2900 + 140,625 j,
1920 x 1080 px) : annotations de l'utilisateur (rouge fin, numéros), emprises posées (contours colorés + noms), façade
(trait épais du côté de la façade avant), ANGLE de chaque modèle d'angle (rond jaune cerclé de noir : doit tomber sur le coin
de rue), mur de l'école #5 et palissade #6 (blanc), flancs rouges d'abtal #2 #3 (rouge épais), route retirée #4 (hachures
noires), palmiers (verts). -> comparaisons/bourgogne3_20261127/placement.jpg
    python tools/bourgogne3/vue_placement.py [x0 y0 x1 y1 px_par_m sortie]"""
import json, sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
J = Path('C:/dev/game'); T = J / 'resultats_codex/carte_interactive_casa/v_0c17e0000000ad'; CMP = J / 'comparaisons/bourgogne3_20261127'
a_ = sys.argv[1:]
X0, Y0, X1, Y1, PPM = (float(v) for v in a_[:5]) if len(a_) >= 5 else (-790.0, 210.0, -420.0, 610.0, 4.0)
OUTF = Path(a_[5]) if len(a_) >= 6 else CMP / 'placement.jpg'
TW, TH = 250.0, 140.625
im = Image.new('RGB', (int((X1 - X0) * PPM), int((Y1 - Y0) * PPM)), (90, 90, 90))
for i in range(int(math.floor((X0 + 9300) / TW)), int(math.floor((X1 + 9300) / TW)) + 1):
    for j in range(int(math.floor((Y0 + 2900) / TH)), int(math.floor((Y1 + 2900) / TH)) + 1):
        f = T / ('%d_%d.jpg' % (i, j))
        if not f.exists(): continue
        t = Image.open(f).convert('RGB').resize((int(round(TW * PPM)), int(round(TH * PPM))), Image.LANCZOS)
        im.paste(t, (int(round((-9300 + TW * i - X0) * PPM)), int(round((-2900 + TH * j - Y0) * PPM))))
im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), 0.25)
dr = ImageDraw.Draw(im)
px = lambda p: ((p[0] - X0) * PPM, (p[1] - Y0) * PPM)
try: F = ImageFont.truetype('arialbd.ttf', 13); FG = ImageFont.truetype('arialbd.ttf', 22)
except OSError: F = FG = ImageFont.load_default()
A = json.load(open(J / 'comparaisons/annotations_carte_20261127.json'))
for a in A:
    if not 1 <= a['num'] <= 10: continue
    pts = [px(p) for p in a['points']]; dr.line(pts + [pts[0]], fill=(255, 40, 40), width=1)
E = json.load(open(CMP / 'emprises_posees.json'))
COUL = [(0, 90, 255), (0, 170, 60), (200, 0, 200), (230, 120, 0), (0, 160, 170), (120, 60, 0), (90, 0, 200), (200, 0, 60)]
for k, (nom, e) in enumerate(zip(E['noms'], E['corps'])):
    c = COUL[k % len(COUL)]; pts = [px(p) for p in e]; dr.line(pts, fill=c, width=3)
    if k < len(E['facades']): dr.line([px(p) for p in E['facades'][k]], fill=c, width=7)   # façade avant (z = 0 du modèle)
    cen = np.mean(np.array(e)[:-1], 0); t = nom.replace('.glb', '')
    w = dr.textlength(t, font=F); dr.rectangle([px(cen)[0] - w / 2 - 2, px(cen)[1] - 8, px(cen)[0] + w / 2 + 2, px(cen)[1] + 8], fill=(255, 255, 255))
    dr.text((px(cen)[0] - w / 2, px(cen)[1] - 8), t, fill=c, font=F)
for x, y, cle in E.get('angles', []):
    p = px((x, y)); dr.ellipse([p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7], fill=(255, 230, 0), outline=(0, 0, 0), width=2)
for m in E.get('murs', []): dr.line([px(p) for p in m], fill=(255, 255, 255), width=4); dr.line([px(p) for p in m], fill=(0, 0, 0), width=1)
for m in E.get('rouge', []): dr.line([px(p) for p in m], fill=(220, 30, 20), width=6)
if E.get('routes'):
    R_ = [px(p) for p in E['routes']]; dr.line(R_ + [R_[0]], fill=(0, 0, 0), width=2)
    from shapely.geometry import Polygon as _P
    g_ = _P(E['routes']); b_ = g_.bounds
    for k_ in np.arange(b_[0] - (b_[3] - b_[1]), b_[2], 2.0):
        l_ = g_.intersection(__import__('shapely').geometry.LineString([(k_, b_[1]), (k_ + (b_[3] - b_[1]), b_[3])]))
        for gg in getattr(l_, 'geoms', [l_]):
            if not gg.is_empty and gg.geom_type == 'LineString': dr.line([px(p) for p in gg.coords], fill=(0, 0, 0), width=1)
for p in E.get('palmiers', []): q_ = px(p); dr.ellipse([q_[0] - 6, q_[1] - 6, q_[0] + 6, q_[1] + 6], fill=(40, 150, 40), outline=(0, 60, 0))
if E.get('ilot'): dr.line([px(p) for p in E['ilot']], fill=(0, 120, 255), width=1)
for a in A:
    if not 1 <= a['num'] <= 10: continue
    c = np.mean(np.array(a['points']), 0); dr.text((px(c)[0] + 12, px(c)[1] - 30), str(a['num']), fill=(255, 0, 0), font=FG, stroke_width=2, stroke_fill=(255, 255, 255))
dr.text((8, 8), 'Bourgogne 3 : trait epais = facade, rond jaune = angle du modele, blanc = mur ecole / palissade, rouge epais = flancs abtal, hachures = route retiree, bleu fin = ilot',
        fill=(0, 0, 0), font=F, stroke_width=2, stroke_fill=(255, 255, 255))
im.save(OUTF, quality=88); print('IMAGE', OUTF, im.size)
