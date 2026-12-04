"""Ronds-points pour les bordures rouges et blanches (2026-11-27, l'utilisateur : bordures jaunes, « sur les ronds-points
en rouge et blanc »). roads.json n'a pas d'étiquette roundabout : on les trouve dans les bordures des tuiles (M_ihuu3v,
arêtes hautes de la face verticale) : boucles fermées presque rondes (4 pi A / P^2 >= 0,88, rayon 2,5..45 m) = îlots
centraux. Masque : disque îlot + 16 m (anneau + bordures d'en face), en coordonnées du jeu (x, z).
Sorties : ronds_points.json, T_Bordure_Masque.png (1 px = 2 m) + emprise du masque dans ronds_points.json.
    python tools/trottoir_jaune/ronds_points.py"""
import json, sys, math
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import LineString, Point
from PIL import Image, ImageDraw
sys.path.insert(0, r'C:\dev\game\tools\trottoirs'); import bordures_larges as bl
D = Path(r'C:\dev\game\tools\trottoir_jaune'); EX = Path('C:/dev/game/export_unreal')
man = json.loads((EX / 'manifeste.json').read_text())
segs = []
for t in man['tuiles']:
    o = t['origine']
    for P, I, UV in bl.lire_bordures(EX / t['fichier']):
        lignes, aretes, haut = bl.bande(P, I, UV)
        for (a, b) in aretes:
            segs.append(((round(a[0], 2), round(a[1], 2)), (round(b[0], 2), round(b[1], 2))))   # (positions brutes = monde)
print('arêtes', len(segs), flush=True)
L = shapely.line_merge(shapely.MultiLineString(segs))
polys = shapely.get_parts(shapely.polygonize(shapely.get_parts(L)))
ronds = []
for p in polys:
    A, Pm = p.area, p.exterior.length
    if A < 15 or A > 6500: continue
    c = 4 * math.pi * A / Pm ** 2
    if c < 0.88: continue
    r = math.sqrt(A / math.pi); ronds.append(dict(x=p.centroid.x, z=p.centroid.y, r=r, circ=round(c, 3)))
print('ronds-points', len(ronds))
xs = [t['origine'][0] for t in man['tuiles']]; zs = [t['origine'][2] for t in man['tuiles']]
x0, x1, z0, z1 = min(xs) - 1000, max(xs) + 1000, min(zs) - 1000, max(zs) + 1000
PX = 2.0; W = int((x1 - x0) / PX); H = int((z1 - z0) / PX)
im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
for r in ronds:
    R = r['r'] + 16; cx = (r['x'] - x0) / PX; cz = (r['z'] - z0) / PX
    dr.ellipse((cx - R / PX, cz - R / PX, cx + R / PX, cz + R / PX), fill=255)
im.save(D / 'T_Bordure_Masque.png')
json.dump(dict(emprise=[x0, z0, x1, z1], px=PX, taille=[W, H], ronds=ronds), open(D / 'ronds_points.json', 'w'), indent=0)
print('masque', W, H, 'emprise', x0, z0, x1, z1)
