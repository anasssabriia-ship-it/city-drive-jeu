"""Bourgogne 4 (2026-11-27) : image de contrôle vue de dessus des immeubles posés par tools/bourgogne4/placer.py sur la carte
HD : tracés de l'utilisateur (rouge fin, numéros), îlots réels (bleu fin), zone vidée (hachures grises), emprises posées
(couleur = tracé, nom court + variante de couleur), façade avant (trait épais), angle des modèles d'angle (rond jaune).
    python tools/bourgogne4/vue_placement.py [x0 y0 x1 y1 px_par_m sortie]"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
J = Path('C:/dev/game'); CMP = J / 'comparaisons/bourgogne4_20261127'; sys.path.insert(0, str(J / 'tools/bourgogne4'))
from annotations import fond
a_ = sys.argv[1:]
X0, Y0, X1, Y1, PPM = (float(v) for v in a_[:5]) if len(a_) >= 5 else (-540.0, 50.0, 70.0, 640.0, 2.2)
OUTF = Path(a_[5]) if len(a_) >= 6 else CMP / 'placement.jpg'
im = fond(X0, Y0, X1, Y1, PPM); im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), 0.3)
dr = ImageDraw.Draw(im, 'RGBA'); px = lambda p: ((p[0] - X0) * PPM, (p[1] - Y0) * PPM)
F = ImageFont.truetype('arialbd.ttf', max(9, int(4.2 * PPM))); FG = ImageFont.truetype('arialbd.ttf', 26)
E = json.load(open(CMP / 'emprises_posees.json'))
from shapely.geometry import shape, LineString
V = shape(E['vider']); b_ = V.bounds
for k_ in np.arange(b_[0] - (b_[3] - b_[1]), b_[2], 3.0):
    l_ = V.intersection(LineString([(k_, b_[1]), (k_ + (b_[3] - b_[1]), b_[3])]))
    for gg in getattr(l_, 'geoms', [l_]):
        if not gg.is_empty and gg.geom_type == 'LineString': dr.line([px(p) for p in gg.coords], fill=(60, 60, 60, 120), width=1)
for il in E['ilots']: dr.line([px(p) for p in il], fill=(0, 120, 255), width=1)
COUL = {1: (0, 90, 255), 2: (0, 170, 60), 3: (200, 0, 200), 4: (230, 120, 0), 5: (0, 150, 160), 6: (230, 120, 0), 7: (140, 60, 0), 9: (110, 0, 200), 10: (200, 0, 60)}
ABR = dict(creme_balcons='CB', quatre_couleurs='4C', beige_climatiseurs='BC', zzaim_chawarma='ZZ', pluriel='PL', saham='SA', creme_angle='CA',
           blanc_antenne='BA', rangee_sans_chantier='RG', villa_opera='VI', blanc_vitre='BV', blanc_vitre_miroir='BVm')
for k, (nom, e) in enumerate(zip(E['noms'], E['corps'])):
    c = COUL.get(E['traces'][k], (0, 0, 0)); pts = [px(p) for p in e]
    dr.polygon(pts, fill=c + (60,)); dr.line(pts, fill=c, width=2)
    dr.line([px(p) for p in E['facades'][k]], fill=c, width=5)
    u = E['urls'][k].split('/')[-1][:-4]; base = u.split('_c')[0] if '_c' in u[-3:] else u
    var = u[-2:] if u[-3:-1] == '_c' else 'c0'
    t = '%s%s' % (ABR.get(base, base[:3]), var[1:]); cen = np.mean(np.array(e)[:-1], 0)
    w = dr.textlength(t, font=F); p = px(cen)
    dr.rectangle([p[0] - w / 2 - 1, p[1] - 6, p[0] + w / 2 + 1, p[1] + 7], fill=(255, 255, 255, 220)); dr.text((p[0] - w / 2, p[1] - 6), t, fill=c, font=F)
for x, y, cle in E['angles']:
    p = px((x, y)); dr.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=(255, 230, 0), outline=(0, 0, 0), width=2)
for a in json.load(open(J / 'comparaisons/annotations_carte_20261127b.json')):
    pts = [px(p) for p in a['points']]; dr.line(pts, fill=(255, 30, 30), width=1)
    c = np.mean(np.array(a['points']), 0); dr.text((px(c)[0] + 8, px(c)[1] - 26), str(a['num']), fill=(255, 0, 0), font=FG, stroke_width=3, stroke_fill=(255, 255, 255))
L1 = 'Bourgogne 4 : couleur = tracé, trait épais = façade, rond jaune = angle du modèle, hachures = zone vidée, bleu fin = îlots'
L2 = 'CB creme_balcons, 4C quatre_couleurs, BC beige_climatiseurs, ZZ zzaim, PL pluriel, SA saham, CA creme_angle, BA blanc_antenne, RG rangée Z13, VI villa, BV blanc_vitre (m = miroir) ; chiffre = variante de couleur (0 = original)'
for k_, t_ in enumerate((L1, L2)): dr.text((8, 8 + 18 * k_), t_, fill=(0, 0, 0), font=ImageFont.truetype('arialbd.ttf', 13), stroke_width=2, stroke_fill=(255, 255, 255))
im.convert('RGB').save(OUTF, quality=88); print('IMAGE', OUTF, im.size)
