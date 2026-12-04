"""Quartier rose (2026-11-24, « modélise ce quartier », planche de l'utilisateur source/reference.png) : préparation.
Élévation du milieu de la planche (x 84..1366, sol y 781) -> 13 immeubles, 12 px = 1 m.
Sorties : assets/quartier_rose/facades.jpg (élévation agrandie x4 Lanczos + netteté) et tools/quartier_rose/plan.json
(par immeuble : x0, x1, hauteur, couleur d'enduit moyenne, hauteur de l'édicule de toit s'il dépasse)."""
import json
import numpy as np
from PIL import Image, ImageFilter
R = 'C:/dev/game/'
im = Image.open(R + 'assets/quartier_rose/source/reference.png').convert('RGB'); a = np.asarray(im).astype(int)
PX, SOL, CX0, CY0, CX1, CY1 = 12.0, 781, 84, 572, 1368, 792
X = [88, 218, 323, 430, 516, 668, 758, 920, 1003, 1072, 1237, 1289, 1337, 1363]
fg = np.abs(a - 255).sum(2) > 45
plan = []
for k, (x0, x1) in enumerate(zip(X, X[1:])):
    tops = []
    for x in range(x0 + 3, x1 - 3):
        col = fg[575:SOL, x]; t = next((y for y in range(len(col) - 8) if col[y:y + 8].all()), None)
        if t is not None: tops.append(t + 575)
    med, p10 = float(np.median(tops)), float(np.percentile(tops, 10))
    # enduit : médiane des pixels du milieu de façade (entre 30 % et 60 % de la hauteur), hors fenêtres sombres
    zone = a[int(med + (SOL - med) * 0.3):int(med + (SOL - med) * 0.6), x0 + 4:x1 - 4].reshape(-1, 3)
    clair = zone[zone.sum(1) > np.percentile(zone.sum(1), 45)]
    plan.append(dict(i=k, x0=(x0 - X[0]) / PX, x1=(x1 - X[0]) / PX, h=(SOL - med) / PX,
                     edicule=(med - p10) / PX if med - p10 > 10 else 0.0,
                     couleur=[int(v) for v in np.median(clair, 0)]))
cr = im.crop((CX0, CY0, CX1, CY1)); cr = cr.resize((cr.width * 4, cr.height * 4), Image.LANCZOS)
cr = cr.filter(ImageFilter.UnsharpMask(radius=2, percent=80, threshold=2)); cr.save(R + 'assets/quartier_rose/facades.jpg', quality=93)
json.dump(dict(px_m=PX, sol=SOL, crop=[CX0, CY0, CX1, CY1], x_ref=X[0], immeubles=plan,
               arbres_px=[675, 749, 866, 1061, 1185, 1285]), open(R + 'tools/quartier_rose/plan.json', 'w'), indent=1)
for p in plan: print(p)
