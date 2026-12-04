"""Zone du complexe balnéaire tracée en rouge sur la carte interactive (resultats_codex/carte-casa-annotee.png, 2026-11-21).
Le capture a été recalé sur les tuiles de la carte (SIFT) : pixel -> carte (mètres) = X -9300 + (0,25 px + 4174,1)/0,64,
Y -2900 + (0,25 py + 1986,5)/0,64 (2,56 px/m). Carte X,Y = jeu x,z = Unreal X,Y / 100.
Le trait est ouvert : il est fermé par un segment, puis on retire les parcelles de villas (+1 m).
Sortie : zone.json (polygone, aire, cadre).    python tools/complexe_balneaire_2/zone.py"""
from pathlib import Path
import json, pickle, ast
import numpy as np
from PIL import Image
from scipy import ndimage
import shapely
from shapely.geometry import Polygon, shape
ICI = Path(__file__).resolve().parent; RC = Path(r'C:\dev\game\resultats_codex')
a = np.asarray(Image.open(RC / 'carte-casa-annotee.png').convert('RGB')).astype(int)
m = (abs(a[..., 0] - 255) < 20) & (abs(a[..., 1] - 72) < 25) & (abs(a[..., 2] - 72) < 25)
lab, n = ndimage.label(m, np.ones((3, 3))); big = np.argmax(np.bincount(lab.ravel())[1:]) + 1
ys, xs = np.nonzero(lab == big)
P = np.c_[xs, ys].astype(float)
# le trait est convexe (côté gauche en biais, dessus arrondi, côté droit le long de l'avenue) : son enveloppe convexe
# le ferme par le segment entre ses deux extrémités
c = P
monde = np.c_[-9300 + (0.25 * c[:, 0] + 4174.1) / 0.64, -2900 + (0.25 * c[:, 1] + 1986.5) / 0.64]
# fermeture : du bout bas du trait au coin bas-gauche de la zone vide, au pied des villas (pixel 584,460), puis au
# bout haut ; les parcelles réelles (retirées plus bas) donnent ensuite la limite exacte
coin = np.array([[-9300 + (0.25 * 584 + 4174.1) / 0.64, -2900 + (0.25 * 460 + 1986.5) / 0.64]])
Z = shapely.MultiPoint(np.r_[monde, coin]).convex_hull
vs = pickle.loads((RC / 'villas_fideles_catalogue_20261119' / 'plan_parcelles.pkl').read_bytes())['placed']
vs += pickle.loads((RC / 'villas_zones_rouges_20261119' / 'plan_parcelles.pkl').read_bytes())['placed']
par = [shape(ast.literal_eval(v['parcel']) if isinstance(v['parcel'], str) else v['parcel']) for v in vs]
proches = [p for p in par if p.distance(Z) < 30]
if proches: Z = Z.difference(shapely.union_all(proches).buffer(1.0))
if Z.geom_type != 'Polygon': Z = max(Z.geoms, key=lambda g: g.area)
Z = Z.simplify(0.4)
json.dump(dict(polygone=[list(map(float, p)) for p in Z.exterior.coords], aire=Z.area, cadre=list(Z.bounds),
               parcelles_retirees=len(proches)), open(ICI / 'zone.json', 'w'), indent=1)
print('pixels du trait', len(c), 'aire %.0f m2' % Z.area, 'cadre', np.round(Z.bounds, 1), 'parcelles retirées', len(proches))
