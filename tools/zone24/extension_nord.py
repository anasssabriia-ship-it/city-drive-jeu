"""Zone #24 : extension aux îlots voisins du bord nord-ouest (2026-11-25, l'utilisateur : « y a toujours ces bâtiments,
supprime-les et remplace-les » = anciens bâtiments instanciés (sorte « batiment ») juste au-delà de la limite de la zone,
visibles depuis ses rues). Îlots entiers (entre chaussées + trottoirs des tuiles) qui portent au moins 2 de ces bâtiments,
à moins de 150 m de la zone ; on liste ce qu'il y a d'autre dedans (repères / monuments à garder) et on écrit
comparaisons/zone24_20261125/extension_nord.json (contour à ajouter à la zone et au vidage) + plan de contrôle.
    python tools/zone24/extension_nord.py"""
import sys, json
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, Point, shape, mapping
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/grand_chantier')); from glb_outils import GLB
sys.path.insert(0, str(J / 'tools/villas_reference')); from haies_taillees import lire
EX = J / 'export_unreal'; man = json.loads((EX / 'manifeste.json').read_text())
z = json.load(open(J / 'comparaisons/zone24_20261125/zone24.json')); Z = Polygon(z['pts'])
tete, groupes = lire(Path(r'C:\dev\Casa\Donnees\instances.bin').read_bytes())
B = [(float(x), float(y)) for (a, b), m in groupes if b == 'batiment' and len(m) for x, y in zip(m[:, 9] / 100, m[:, 10] / 100)
     if 0 < Z.distance(Point(x, y)) < 150]
Zb = Z.buffer(260); routes = []
for t in man['tuiles']:
    bb = t['bornes']
    if not shapely.box(bb[0], bb[2], bb[1], bb[3]).intersects(Zb): continue
    o = np.array(t['origine'], float)
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower()
        if not ('roads_' in n or n.startswith('sidewalk')): continue
        P = np.asarray(P, float) + o; I = np.asarray(ids).reshape(-1, 3); I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2])]
        if len(I): routes += [Polygon(P[x][:, [0, 2]]) for x in I]
RS = shapely.union_all([g for g in routes if g.is_valid and g.area > 1e-4]).buffer(0.25)
blocs = Zb.difference(RS); blocs = [g for g in getattr(blocs, 'geoms', [blocs]) if g.geom_type == 'Polygon' and g.area > 150]
garde = []
for g in blocs:
    n = sum(1 for p in B if g.contains(Point(p)))
    if n >= 2 and g.distance(Z) < 150 and g.difference(Z.buffer(2)).area > 0.5 * g.area: garde.append((g, n))
print(len(B), 'bâtiments instanciés à < 150 m ;', len(garde), 'îlots :', [(round(g.area), n) for g, n in garde])
EXT = shapely.union_all([g for g, n in garde])
# ce qu'il y a d'autre dans ces îlots : repères posés (monuments, immeubles faits à la main) -> à garder, îlot exclu
autres = {}
for r in man['reperes']:
    bb = r['bornes']; bx = shapely.box(bb[0][0], bb[0][2], bb[1][0], bb[1][2])
    if bx.intersects(EXT) and not r['url'].startswith('assets/zone24/'):
        autres.setdefault(r['url'], 0); autres[r['url']] += 1
print('repères dans l\'extension :', autres)
json.dump(dict(blocs=[mapping(g) for g, n in garde], union=mapping(EXT), autres=autres),
          open(J / 'comparaisons/zone24_20261125/extension_nord.json', 'w'))
from PIL import Image, ImageDraw
x0, y0, x1, y1 = Zb.bounds; S = 1.2; im = Image.new('RGB', (int((x1 - x0) * S), int((y1 - y0) * S)), (40, 40, 40)); dr = ImageDraw.Draw(im)
T = lambda p: ((p[0] - x0) * S, (p[1] - y0) * S)
for g in blocs: dr.polygon([T(p) for p in g.exterior.coords], fill=(95, 95, 90))
for g, n in garde: dr.polygon([T(p) for p in g.exterior.coords], fill=(90, 150, 90))
dr.line([T(p) for p in Z.exterior.coords], fill=(255, 0, 0), width=2)
for p in B: dr.ellipse([T(p)[0] - 3, T(p)[1] - 3, T(p)[0] + 3, T(p)[1] + 3], fill=(80, 220, 255))
im.save(J / 'comparaisons/zone24_20261125/extension_nord.png')
