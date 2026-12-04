"""Terre-pleins du Bd Zerktouni, de la corniche au carrefour Roudani (338, 2095) : triangles de trottoir (nœud 'sidewalks' des
tuiles, brut + origine = monde) situés ENTRE les deux chaussées OSM (tools/osm/roads_parts : voies « Boulevard Mohamed
Zerktouni » de chaque sens) : un segment de voie à moins de 16 m de chaque côté du triangle. Écrit
tools/zerktouni_roudani/terre_pleins.json (polygones fusionnés, m du jeu X / Y=z, + hauteur du dessus) et une image.
    python tools/zerktouni_roudani/terre_plein.py"""
import json, sys, glob
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import LineString, mapping
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); sys.path.insert(0, str(J / 'tools'))
from glb_monde import triangles
from geo import to_game
SEG = []
for f in glob.glob(str(J / 'tools/osm/roads_parts/*.json')):
    for e in json.load(open(f, encoding='utf-8'))['elements']:
        if 'Zerktouni' not in e.get('tags', {}).get('name', '') or 'geometry' not in e: continue
        P = [to_game(g['lat'], g['lon']) for g in e['geometry']]
        for a, b in zip(P[:-1], P[1:]):
            if a[1] <= 2100 and b[1] <= 2100 and a[0] <= 345 and b[0] <= 345: SEG.append((a, b))
SEG = np.array(SEG, float)                           # (n, 2, 2)
AXE = shapely.union_all([LineString(s) for s in SEG]); COUL = AXE.buffer(20); shapely.prepare(COUL)
COUL = AXE.buffer(65); shapely.prepare(COUL)
R = None                                                 # chaussées du jeu (nœuds map_5osm_roads_primary / secondary des tuiles)
def entre(c):
    """c (m, 2) : True si une chaussée est à moins de 13 m dans deux directions opposées (îlot entre deux chaussées)"""
    out = np.zeros(len(c), bool); A = np.radians(np.arange(0, 180, 12)); D = np.stack([np.cos(A), np.sin(A)], 1)
    for i, p in enumerate(c):
        ok = False
        for d in D:
            if shapely.intersects(R, LineString([p, p + d * 13])) and shapely.intersects(R, LineString([p, p - d * 13])): ok = True; break
        out[i] = ok
    return out
man = json.load(open(J / 'export_unreal/manifeste.json'))
RO = []; TUI = []
for t in man['tuiles']:
    b = t['bornes']
    if not shapely.box(b[0], b[2], b[1], b[3]).intersects(COUL): continue
    for nom, T in triangles(J / 'export_unreal' / t['fichier'], par_noeud=True):
        W = T + np.array(t['origine'], float); c = W.mean(1)[:, [0, 2]]; k = shapely.contains_xy(COUL, c[:, 0], c[:, 1])
        if not k.any(): continue
        if nom.startswith('map_5osm_roads_primary') or nom.startswith('map_5osm_roads_secondary') or nom.startswith('map_5osm_roads_trunk'):
            P = shapely.polygons(W[k][:, :, [0, 2]]); RO += list(P[shapely.area(P) > 1e-4])
        elif nom == 'sidewalks': TUI.append(W[k])
R = shapely.union_all(shapely.buffer(RO, 0.05)); shapely.prepare(R); print('chaussées', len(RO))
TRI = []
for W in TUI:
    c = W.mean(1)[:, [0, 2]]; TRI.append(W[entre(c)])
for t in []:
    b = t['bornes']
    if not shapely.box(b[0], b[2], b[1], b[3]).intersects(COUL): continue
    for nom, T in triangles(J / 'export_unreal' / t['fichier'], par_noeud=True):
        if nom != 'sidewalks': continue
        W = T + np.array(t['origine'], float); c = W.mean(1)[:, [0, 2]]
        k = shapely.contains_xy(COUL, c[:, 0], c[:, 1]); W = W[k]; c = c[k]
        if len(W): TRI.append(W[entre(c)])
TRI = np.vstack(TRI); print('triangles', len(TRI))
P = shapely.polygons(TRI[:, :, [0, 2]]); P = P[shapely.area(P) > 1e-4]
U = shapely.union_all(shapely.buffer(P, 0.05)).buffer(-0.05)
G = []
for g in getattr(U, 'geoms', [U]):
    if g.area < 6: continue
    r = np.array(g.minimum_rotated_rectangle.exterior.coords); e1, e2 = r[1] - r[0], r[2] - r[1]
    ax = e1 if np.linalg.norm(e1) > np.linalg.norm(e2) else e2; L, l = max(np.linalg.norm(e1), np.linalg.norm(e2)), min(np.linalg.norm(e1), np.linalg.norm(e2))
    c = np.array(g.centroid.coords[0]); q = AXE.interpolate(AXE.project(shapely.Point(c))); q2 = AXE.interpolate(AXE.project(shapely.Point(c)) + 5)
    dz = np.array(q2.coords[0]) - np.array(q.coords[0])
    cos = abs(np.dot(ax, dz)) / (np.linalg.norm(ax) * np.linalg.norm(dz) + 1e-9)
    if L / max(l, 0.5) < 3.5 or cos < 0.9 or L < 12: continue
    G.append(g)
print('terre-pleins', len(G), 'surface %.0f m2' % sum(g.area for g in G))
haut = float(np.median(TRI[:, :, 1]))
json.dump(dict(haut=haut, polys=[mapping(g) for g in G]), open(J / 'tools/zerktouni_roudani/terre_pleins.json', 'w'))
np.save(J / 'tools/zerktouni_roudani/terre_pleins_tri.npy', TRI.astype(np.float32))
# image de contrôle (carte HD)
sys.argv = ['', '']; sys.path.insert(0, str(J / 'tools/zerktouni_roudani'))
from PIL import Image, ImageDraw
exec(open(J / 'tools/zerktouni_roudani/vues_carte.py', encoding='utf-8').read().split('F = ImageFont')[0].replace("OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)", ''))
for nom, (x0, y0, x1, y1) in dict(nord=(-660, 40, -420, 760), centre=(-560, 740, -220, 1540), sud=(-300, 1480, 360, 2120)).items():
    ppm = 2.5; im = mosaique(x0, y0, x1, y1, ppm); d = ImageDraw.Draw(im)
    for g in G:
        d.polygon([((x - x0) * ppm, (y - y0) * ppm) for x, y in g.exterior.coords], outline=(0, 255, 60), fill=None)
    im.save(J / ('comparaisons/zerktouni_roudani_20261204/terre_pleins_%s.jpg' % nom), quality=85)
print('haut', haut)
