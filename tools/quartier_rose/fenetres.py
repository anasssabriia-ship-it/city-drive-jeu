"""Quartier rose, affinage (2026-11-24, « affine le plus que ça ») :
1) texture nettoyée : arbres peints (vert) et ciel au-dessus des acrotères bouchés (cv2.inpaint) -> assets/quartier_rose/facades.jpg ;
2) fenêtres repérées sur l'élévation (zones nettement plus sombres que l'enduit de l'immeuble, au-dessus du rez-de-chaussée)
   -> plan.json['fenetres'] = [immeuble, x0, x1, z0, z1] en m, creusées ensuite par build.py.
    python tools/quartier_rose/fenetres.py   (après prep.py)
Contrôle : comparaisons/quartier_rose_20261124/fenetres.png"""
import json
import cv2
import numpy as np
from PIL import Image, ImageFilter
R = 'C:/dev/game/'
P = json.load(open(R + 'tools/quartier_rose/plan.json'))
PX, SOL, (CX0, CY0, CX1, CY1), XR = P['px_m'], P['sol'], P['crop'], P['x_ref']
im = np.asarray(Image.open(R + 'assets/quartier_rose/source/reference.png').convert('RGB'))[CY0:CY1, CX0:CX1].copy()
a = im.astype(int); H, W = a.shape[:2]
lum = a.mean(2)
# --- masque à boucher : vert des arbres + fond blanc à l'intérieur des boîtes d'immeubles ---
hsv = cv2.cvtColor(im, cv2.COLOR_RGB2HSV).astype(int)                       # feuillage jaune-vert : teinte 45..100°, saturé
vert = (hsv[:, :, 0] >= 22) & (hsv[:, :, 0] <= 50) & (hsv[:, :, 1] > 90)
vert = cv2.morphologyEx(vert.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
fond = np.abs(a - 255).sum(2) < 45
boite = np.zeros((H, W), bool)
for b in P['immeubles']:
    x0, x1 = int(XR + b['x0'] * PX - CX0), int(XR + b['x1'] * PX - CX0); yt = int(SOL - b['h'] * PX - CY0)
    boite[max(0, yt):SOL - CY0, x0:x1] = True
tronc = np.zeros((H, W), bool)                                             # troncs peints sous les feuillages
for px in P['arbres_px']: tronc[int(SOL - 5.0 * PX - CY0):SOL - CY0, int(px - CX0 - 6):int(px - CX0 + 7)] = True
trou = ((vert | fond) & boite) | tronc
trou = cv2.dilate(trou.astype(np.uint8), np.ones((3, 3), np.uint8))
propre = cv2.inpaint(im[:, :, ::-1].copy(), trou, 5, cv2.INPAINT_TELEA)[:, :, ::-1]
big = Image.fromarray(propre).resize((W * 4, H * 4), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=80, threshold=2))
big.save(R + 'assets/quartier_rose/facades.jpg', quality=93)
# --- fenêtres ---
ctl = propre.copy(); fen = []
lp = cv2.cvtColor(propre, cv2.COLOR_RGB2GRAY).astype(float)
for b in P['immeubles']:
    x0, x1 = int(XR + b['x0'] * PX - CX0) + 2, int(XR + b['x1'] * PX - CX0) - 2
    yt, yb = int(SOL - (b['h'] - 1.2) * PX - CY0), int(SOL - 4.6 * PX - CY0)          # sous l'acrotère, au-dessus du RDC
    if yb <= yt: continue
    z = propre[yt:yb, x0:x1].astype(int); d = np.abs(z - np.array(b['couleur'])).sum(2)   # écart à l'enduit de l'immeuble
    lp_enduit = float(np.mean(b['couleur']))
    m = cv2.morphologyEx((d > 110).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    # étages : lignes où plus de 18 % de la largeur s'écarte de l'enduit ; fenêtres : colonnes à plus de 50 % dans l'étage
    lig = m.mean(1) > 0.18; y = 0
    while y < len(lig):
        if not lig[y]: y += 1; continue
        y2 = y
        while y2 < len(lig) and lig[y2]: y2 += 1
        if 8 <= y2 - y <= 30:
            col = m[y:y2].mean(0) > 0.5; x = 0
            while x < len(col):
                if not col[x]: x += 1; continue
                x2 = x
                while x2 < len(col) and col[x2]: x2 += 1
                if 7 <= x2 - x <= 36:
                    X0, X1 = (x + x0 + CX0 - XR) / PX, (x2 + x0 + CX0 - XR) / PX
                    Z1, Z0 = (SOL - (y + yt + CY0)) / PX, (SOL - (y2 + yt + CY0)) / PX
                    hh, ww = y2 - y, x2 - x; sombre = lp[y + yt:y2 + yt, x + x0:x2 + x0].mean() < 0.8 * lp_enduit
                    if X0 >= b['x0'] + 0.3 and X1 <= b['x1'] - 0.3 and 0.7 <= hh / ww <= 2.6 and sombre:
                        fen.append([b['i'], round(X0, 3), round(X1, 3), round(Z0, 3), round(Z1, 3)])
                        cv2.rectangle(ctl, (x + x0, y + yt), (x2 + x0, y2 + yt), (0, 255, 0), 1)
                x = x2
        y = y2
# fenêtres manquées par la détection, relevées à la main sur fenetres.png affiché à 2000 px (x0, x1, y0, y1 ; 1 px affiché = 0,64 px)
MANUELLES = [(105, 130, 172, 212), (415, 445, 170, 205), (470, 500, 170, 205), (715, 745, 105, 138), (780, 815, 105, 138),
             (845, 875, 105, 138), (845, 878, 178, 210), (953, 1007, 120, 148), (955, 1007, 187, 218), (1340, 1365, 130, 158),
             (1378, 1420, 130, 158), (1340, 1365, 193, 222), (1380, 1420, 193, 222), (1850, 1870, 135, 163)]
for dx0, dx1, dy0, dy1 in MANUELLES:
    X0, X1, Z1, Z0 = (dx0 * 0.64 + CX0 - XR) / PX, (dx1 * 0.64 + CX0 - XR) / PX, (SOL - CY0 - dy0 * 0.64) / PX, (SOL - CY0 - dy1 * 0.64) / PX
    if any(f[1] < X1 and X0 < f[2] and f[3] < Z1 and Z0 < f[4] for f in fen): continue
    i = next(b['i'] for b in P['immeubles'] if b['x0'] <= (X0 + X1) / 2 < b['x1'])
    fen.append([i, round(X0, 3), round(X1, 3), round(Z0, 3), round(Z1, 3)])
    cv2.rectangle(ctl, (int(dx0 * 0.64), int(dy0 * 0.64)), (int(dx1 * 0.64), int(dy1 * 0.64)), (0, 120, 255), 1)
P['fenetres'] = fen
json.dump(P, open(R + 'tools/quartier_rose/plan.json', 'w'), indent=1)
Image.fromarray(ctl).resize((W * 2, H * 2), Image.NEAREST).save(R + 'comparaisons/quartier_rose_20261124/fenetres.png')
print('FENETRES', len(fen), 'pixels bouchés', int(trou.sum()))
