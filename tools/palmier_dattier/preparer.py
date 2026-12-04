"""Textures du palmier dattier « façon planche PNG » (outils/palmier_dattier).

Référence : C:\\Users\\anass\\Pictures\\pngtree-date-palm-tree-on-transparent-background-png-image_12747333.png
(360 x 360). Ce qu'on en a relevé, bande par bande (script de lecture) :

  bande 1..7/10  largeur 0,63 -> 1,00 -> 0,79 de la largeur max   feuillage gris-vert (89,94,72) -> (103,104,77)
  bande 8..9/10  largeur 0,11, 0,10                               tronc (105,86,60) puis (126,111,85)
  bande 10/10    largeur 0,18                                      pied évasé (136,113,84)

Donc : couronne sur ~70 % de la hauteur, diamètre de couronne 0,82 de la hauteur, tronc ~0,62 m, pied ~1,05 m.

Deux images, dans le format déjà utilisé par assets/plants (tronc JPEG, palmes PNG avec alpha) :
  tronc.jpg   512 x 1024 — armure de bases de feuilles en écailles losangées, plus claire vers le pied ;
  palmes.png  512 x 1024 — six cellules, chacune une palmes pennée (rachis + pinnes effilées) que build.py
               plaque sur des rubans courbes ; le vert varie cellule par cellule, comme sur la photo.
    python tools/palmier_dattier/preparer.py
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ICI = Path(__file__).resolve().parent
JEU = ICI.parents[1]
D = JEU / 'assets' / 'plants' / 'palmier_dattier'
D.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(23)


def bruit(h, w, scale, amp):
    n = rng.random((h // scale + 2, w // scale + 2)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    return 1 + (n - .5) * 2 * amp


# ---------------------------------------------------------------- tronc : armure de bases de feuilles
TW, TH = 512, 1024
tronc = np.zeros((TH, TW, 3), np.float32)
BAS = np.array((176, 151, 118), np.float32)       # pied, relevé sur l'image (136,113,84 est la moyenne ombre+lumière)
HAUT = np.array((126, 104, 74), np.float32)       # sous la couronne
for y in range(TH):
    tronc[y] = HAUT + (BAS - HAUT) * (y / (TH - 1)) ** 1.25
tronc *= bruit(TH, TW, 3, .10)[..., None] * bruit(TH, TW, 40, .05)[..., None]

T = Image.fromarray(np.clip(tronc, 0, 255).astype(np.uint8))
dr = ImageDraw.Draw(T)
# spirale de losanges : 26 rangs, 16 colonnes, rangs pairs décalés. Trop de rangs (38) faisait un tricot fin ;
# la planche montre des bases de feuilles en losanges larges, avec un relief marqué.
RH, RV, COL = TH / 26.0, TW / 16.0, 16
for j in range(26):
    yc = (j + .5) * RH
    dec = (COL / 2 if j % 2 else 0) * RV
    for i in range(-1, COL + 1):
        xc = (i + .5) * RV + dec
        dr.polygon([(xc, yc - RH * .48), (xc + RV * .48, yc), (xc, yc + RH * .48), (xc - RV * .48, yc)],
                   fill=(74, 57, 38), outline=(66, 51, 34))
        k = rng.uniform(.90, 1.12)
        clair = (196, 170, 133) if yc > TH * .62 else (156, 129, 95)
        dr.polygon([(xc, yc - RH * .40), (xc + RV * .40, yc - RH * .04), (xc, yc + RH * .40), (xc - RV * .40, yc - RH * .04)],
                   fill=tuple(int(c * k) for c in clair))
        dr.line([(xc, yc - RH * .32), (xc, yc + RH * .32)], fill=(94, 74, 51), width=3)
        dr.polygon([(xc - RV * .13, yc - RH * .08), (xc + RV * .13, yc - RH * .08), (xc, yc + RH * .18)],
                   fill=(108, 86, 59))
T = T.filter(ImageFilter.GaussianBlur(.7))
T.save(D / 'tronc.jpg', quality=92)

# ---------------------------------------------------------------- palmes : six cellules pennées
PW, PH, COLS, ROWS = 512, 1024, 2, 3
P = Image.new('RGBA', (PW, PH), (0, 0, 0, 0))
d = ImageDraw.Draw(P)
# palette relevée sur la photo, du gris-vert sombre au vert pâle quasi sec
TEINTES = [((86, 100, 68), (150, 156, 118)), ((78, 92, 62), (136, 146, 106)), ((94, 106, 74), (164, 166, 126)),
           ((80, 94, 64), (126, 136, 96)), ((100, 110, 78), (176, 174, 134)), ((72, 86, 58), (116, 126, 88))]
CW, CH = PW // COLS, PH // ROWS
for r in range(ROWS):
    for c in range(COLS):
        x0, y0 = c * CW, r * CH
        sombre, claire = TEINTES[(r * COLS + c) % len(TEINTES)]
        # rachis : une courbe douce du tiers bas vers le sommet (la palme est pliante)
        pts = []
        for k in range(29):
            t = k / 28
            yy = y0 + CH * (0.97 - 0.94 * t)
            xx = x0 + CW * (0.5 + 0.20 * math.sin(math.pi * t) * (1 - t))
            pts.append((xx, yy))
        # pinnes : deux paires par cran (a une seule, la palme laisse voir le fond entre les lanières), lanières fines
        # et serrées — la planche donne une masse souple, pas des plumes larges
        for kk in range(2, 56):
            k = kk // 2
            t = kk / 56
            ax, ay = pts[min(k, 28)]
            bx, by = pts[max(k - 1, 0)]
            dx, dy = ax - bx, ay - by
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L, dx / L                       # perpendiculaire au rachis
            pleine = math.sin(math.pi * min(max((t - .03) / .94, 0), 1)) ** .45
            for sens in (1, -1):
                ln = CW * 0.42 * pleine * rng.uniform(.84, 1.02)
                fx, fy = ax + nx * sens * ln, ay + ny * sens * ln - ln * 0.30   # pendent vers le bas
                g = rng.uniform(.84, 1.20)
                col = tuple(int(min(max(v * g, 0), 255)) for v in (
                    sombre[0] + (claire[0] - sombre[0]) * t, sombre[1] + (claire[1] - sombre[1]) * t,
                    sombre[2] + (claire[2] - sombre[2]) * t))
                d.polygon([(ax, ay), (ax + (fx - ax) * .50 + ny * 1.5, ay + (fy - ay) * .50 - nx * 1.5),
                           (fx, fy), (ax + (fx - ax) * .50 - ny * 1.5, ay + (fy - ay) * .50 + nx * 1.5)], fill=col + (255,))
        d.line(pts, fill=(92, 96, 66, 255), width=5)
        d.line(pts, fill=tuple(int(v) for v in claire) + (255,), width=2)
P = P.filter(ImageFilter.GaussianBlur(.4))
P.save(D / 'palmes.png')

print('écrit', D / 'tronc.jpg', '(512x1024) et', D / 'palmes.png', '(512x1024, alpha, 6 palmes)')
