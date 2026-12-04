"""Rivage de la pointe d'El Hank relevé sur la capture de la carte (resultats_codex/carte-casa-annotee (3).png, recalée par
SIFT : X = -9300 + (0,5459 px + 4255,6) / 0,64, Y = -2900 + (0,5459 py + 1226,1) / 0,64 ; 0,85 m/px) : limite eau (bleu) /
terre de la plus grande terre, hors bords de l'image -> rivage.json (lignes en coordonnées carte = jeu x, z).
    python tools/el_hank/rivage.py"""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy import ndimage
from skimage import measure, morphology
import shapely
from shapely.geometry import Polygon, LineString, box
ICI = Path(__file__).resolve().parent
a = np.asarray(Image.open(r'C:\dev\game\resultats_codex\carte-casa-annotee (3).png').convert('RGB')).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
eau = (b > r + 45) & (b > g + 5)
terre = ~eau; terre = ndimage.binary_opening(terre, morphology.disk(2)); terre = ndimage.binary_closing(terre, morphology.disk(3))
lab, n = ndimage.label(terre); k = np.argmax(np.bincount(lab.ravel())[1:]) + 1; terre = ndimage.binary_fill_holes(lab == k)
H, W = terre.shape
WX = lambda px: -9300 + (0.5459 * px + 4255.6) / 0.64
WY = lambda py: -2900 + (0.5459 * py + 1226.1) / 0.64
c = max(measure.find_contours(np.pad(terre, 1).astype(float), 0.5), key=len)
P = Polygon([(WX(x - 1), WY(y - 1)) for y, x in c]).buffer(0).simplify(0.8)
cadre = box(WX(4), WY(4), WX(W - 5), WY(H - 5))                      # (bords de l'image : pas de rivage)
L = P.exterior.intersection(cadre)
lignes = [list(map(list, l.coords)) for l in getattr(L, 'geoms', [L]) if l.length > 20]
json.dump(dict(terre=[list(p) for p in P.exterior.coords], lignes=lignes), open(ICI / 'rivage.json', 'w'))
print('rivage', len(lignes), 'lignes, %.0f m' % sum(LineString(l).length for l in lignes), '; terre %.0f m2' % P.area)
