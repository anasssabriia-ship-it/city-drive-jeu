"""Bourgogne 4 (2026-11-27) : contrôle du retrait (tools/zone24/retirer.py) vu de dessus sur la carte HD : triangles retirés
(rouge : dégénérés dans le fichier actuel, entiers dans l'original .avant_zone24), bâtiments gardés (gris foncé, seulement
les nœuds de bâtiments), emprises posées de bourgogne4 (bleu), tracés (rouge fin).
    python tools/bourgogne4/vue_retrait.py -> comparaisons/bourgogne4_20261127/retrait.jpg"""
import json, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import box, shape
from PIL import Image, ImageDraw, ImageFont
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); sys.path.insert(0, str(J / 'tools/bourgogne4'))
from glb_monde import triangles
from annotations import fond
CMP = J / 'comparaisons/bourgogne4_20261127'
X0, Y0, X1, Y1, PPM = -540.0, 50.0, 70.0, 640.0, 2.2
BO = box(X0, Y0, X1, Y1)
man = json.load(open(J / 'export_unreal/manifeste.json')); ori = {('tuiles/' + Path(t['fichier']).name if 'tuiles' in t['fichier'] else t['fichier']): t['origine'] for t in man['tuiles']}
FICH = ['tuiles/tile_-2_-1.glb', 'tuiles/tile_-1_-1.glb', 'tuiles/tile_0_-1.glb', 'assets/centre_buildings_parts/centre_buildings_3.glb',
        'assets/centre_buildings_parts/centre_buildings_0.glb', 'assets/zerktouni_buildings_parts/zerktouni_buildings_0.glb', 'assets/cafes_parts/cafes_0.glb',
        'assets/zerktouni_buildings_parts/zerktouni_buildings_1.glb', 'assets/centre_buildings_parts/centre_buildings_4.glb', 'assets/cafes_parts/cafes_1.glb']
im = fond(X0, Y0, X1, Y1, PPM); im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), 0.45); dr = ImageDraw.Draw(im, 'RGBA')
px = lambda P: list(map(tuple, (np.asarray(P) - [X0, Y0]) * PPM))
aire = lambda T: 0.5 * np.abs(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])).sum(-1) if T.shape[-1] == 3 else None
for f in FICH:
    F = J / ('export_unreal/' + f if f.startswith('tuiles') else f); S = F.with_name(F.name + '.avant_zone24')
    if not S.exists(): continue
    o = np.array([0, 0, 0], float)
    if f.startswith('tuiles'):
        k_ = [t for t in man['tuiles'] if t['fichier'].endswith(Path(f).name)]; o = np.array(k_[0]['origine'], float) if k_ else o
    A_ = triangles(S, par_noeud=True); B_ = triangles(F, par_noeud=True); nr = 0
    for (n1, T1), (n2, T2) in zip(A_, B_):
        if len(T1) != len(T2): continue
        bat = 'build' in n1.lower() or 'zb_' in n1.lower() or not f.startswith('tuiles')
        if not bat: continue
        W = T1 + o; c = W.mean(1); dans = shapely.contains_xy(BO, c[:, 0], c[:, 2])
        a1 = np.linalg.norm(np.cross(T1[:, 1] - T1[:, 0], T1[:, 2] - T1[:, 0]), axis=1); a2 = np.linalg.norm(np.cross(T2[:, 1] - T2[:, 0], T2[:, 2] - T2[:, 0]), axis=1)
        ret = dans & (a1 > 1e-6) & (a2 < 1e-9); gar = dans & (a2 > 1e-6) & (np.abs(W[:, :, 1].max(1) - W[:, :, 1].min(1)) < 0.2)   # (toits gardés)
        for t in W[gar][:, :, [0, 2]]: dr.polygon(px(t), fill=(70, 70, 70, 140))
        for t in W[ret][:, :, [0, 2]]: dr.polygon(px(t), fill=(230, 0, 0, 110))
        nr += int(ret.sum())
    print('%-60s retirés dans la vue : %d' % (f, nr))
E = shape(json.load(open(J / 'assets/bourgogne4/emprises.json')))
for g in getattr(E, 'geoms', [E]): dr.line(px(np.array(g.exterior.coords)), fill=(0, 80, 255), width=2)
for a in json.load(open(J / 'comparaisons/annotations_carte_20261127b.json')):
    dr.line(px(a['points']), fill=(255, 0, 0), width=1)
    c = np.mean(np.array(a['points']), 0); dr.text(px([c])[0], str(a['num']), fill=(255, 0, 0), font=ImageFont.truetype('arialbd.ttf', 24), stroke_width=3, stroke_fill=(255, 255, 255))
dr.text((8, 8), 'Bourgogne 4 : rouge = retiré (toutes zones), gris = toits gardés, bleu = emprises posées', fill=(0, 0, 0), font=ImageFont.truetype('arialbd.ttf', 14), stroke_width=2, stroke_fill=(255, 255, 255))
im.convert('RGB').save(CMP / 'retrait.jpg', quality=88); print('IMAGE', CMP / 'retrait.jpg')
