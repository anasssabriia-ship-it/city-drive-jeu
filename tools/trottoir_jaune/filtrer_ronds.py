"""Garde les îlots ronds entourés de chaussée (16 points à r + 2,5 m : >= 75 % sur une route des tuiles) -> ronds_points.json
(clé ronds_ok) et masque refait.   python tools/trottoir_jaune/filtrer_ronds.py"""
import json, sys, math, collections
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon
from PIL import Image, ImageDraw
sys.path.insert(0, 'C:/dev/game/tools/grand_chantier'); from glb_outils import GLB
D = Path(r'C:\dev\game\tools\trottoir_jaune'); EX = Path('C:/dev/game/export_unreal')
man = json.loads((EX / 'manifeste.json').read_text()); R = json.load(open(D / 'ronds_points.json'))
par_tuile = collections.defaultdict(list)
def tuile(x, z): return 'tuiles/tile_%d_%d.glb' % (math.floor(x / 1000), math.floor(-z / 1000))
for r in R['ronds']: par_tuile[tuile(r['x'], r['z'])].append(r)
fich = {t['fichier']: t for t in man['tuiles']}; ok = []
for f, rs in par_tuile.items():
    if f not in fich: continue
    o = np.array(fich[f]['origine'], float); routes = []
    for node, prim, P, ids in GLB(EX / f).geometry((0, 0, 0)):
        n = node.lower()
        if 'roads_' not in n or any(x in n for x in ('footway', 'path', 'steps', 'pedestrian', 'cycleway')): continue
        P = np.asarray(P, float) + o; I = np.asarray(ids).reshape(-1, 3)
        routes += [Polygon(P[x][:, [0, 2]]) for x in I]
    if not routes: continue
    U = shapely.union_all([g for g in routes if g.is_valid and g.area > 1e-5]); shapely.prepare(U)
    for r in rs:
        a = np.linspace(0, 2 * math.pi, 16, endpoint=False); d = r['r'] + 2.5
        frac = shapely.contains_xy(U, r['x'] + d * np.cos(a), r['z'] + d * np.sin(a)).mean()
        if frac >= 0.75: r['route'] = float(frac); ok.append(r)
print('ronds-points gardés', len(ok), 'sur', len(R['ronds']))
print('rayons', sorted(round(r['r'], 1) for r in ok))
x0, z0, x1, z1 = R['emprise']; PX = R['px']; W, H = R['taille']
im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
for r in ok:
    Rr = r['r'] + 16; cx = (r['x'] - x0) / PX; cz = (r['z'] - z0) / PX
    dr.ellipse((cx - Rr / PX, cz - Rr / PX, cx + Rr / PX, cz + Rr / PX), fill=255)
im.save(D / 'T_Bordure_Masque.png'); R['ronds_ok'] = ok; json.dump(R, open(D / 'ronds_points.json', 'w'), indent=0)
