"""Côtés et arrières des immeubles (2026-11-25, l'utilisateur : planches complètes des immeubles — vue de face, perspective,
côtés gauche / droit, arrière, vue aérienne, détails — « pour les côtés des immeubles fais-les comme cette dernière image »).
Découpe dans chaque planche (assets/immeubles_residence_v6/planches/<nom>.png) les vues de côté et d'arrière :
  - mur principal seulement (lignes où le mur occupe > 85 % de la largeur : sans édicule, sans étiquette sous l'image) ;
  - bord « façade » = côté où dépassent les corniches (pixels hors du mur) -> json, pour orienter la texture ;
  - fond blanc restant reconstruit (cv2.inpaint), agrandi x4 (Lanczos + netteté) -> assets/immeubles_residence_v6/cotes/*.jpg
6e85 n'a pas de nouvelle planche : il prend le côté de bbc (même enduit ocre).
    python tools/immeubles_residence_v6/cotes.py"""
import json, os
import cv2
import numpy as np
from PIL import Image, ImageFilter
R = 'C:/dev/game/assets/immeubles_residence_v6/'; O = R + 'cotes/'; os.makedirs(O, exist_ok=True)
VUES = {  # (x0, y0, x1, y1) dans la planche, repérés par blocs non blancs (2026-11-25)
    '9fd5': {'g': (981, 17, 1218, 326), 'd': (1257, 15, 1503, 326), 'arriere': (983, 344, 1208, 730)},
    'atlas': {'g': (977, 9, 1199, 323), 'd': (1260, 9, 1495, 323), 'arriere': (977, 349, 1203, 744)},
    '974a': {'d': (979, 12, 1187, 318), 'g': (1267, 10, 1460, 318), 'arriere': (983, 335, 1194, 737)},
    'bbc': {'g': (856, 31, 1112, 614), 'arriere': (1170, 40, 1405, 604)},
    '14f6': {'g': (70, 665, 335, 1066), 'arriere': (472, 663, 810, 1066)},
}
meta = {}
for nom, vues in VUES.items():
    a = np.asarray(Image.open(R + 'planches/%s.png' % nom).convert('RGB'))
    for v, (x0, y0, x1, y1) in vues.items():
        c = a[y0:y1, x0:x1].copy(); fg = np.abs(c.astype(int) - 255).sum(2) > 40
        n_l = fg.sum(1); mx = n_l.max()
        rows = np.nonzero(n_l > 0.6 * mx)[0]; top = np.nonzero(n_l > 0.85 * mx)[0][0]; bot = rows[-1]
        n_c = fg[top:bot].sum(0); cols = np.nonzero(n_c > 0.6 * (bot - top))[0]; l, r = cols[0], cols[-1]
        # bord façade : pixels du bâtiment qui dépassent à gauche / à droite du mur (corniches, appuis)
        gauche = fg[top:bot, :max(l - 1, 0)].sum(); droite = fg[top:bot, r + 2:].sum()
        front = 0 if gauche >= droite else 1
        w = c[top:bot, l:r + 1]; fgw = fg[top:bot, l:r + 1]
        m = (~fgw).astype(np.uint8)
        if m.any(): w = cv2.inpaint(w[:, :, ::-1].copy(), cv2.dilate(m, np.ones((3, 3), np.uint8)), 5, cv2.INPAINT_TELEA)[:, :, ::-1]
        im = Image.fromarray(w).resize((w.shape[1] * 4, w.shape[0] * 4), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=70, threshold=2))
        im.save(O + '%s_%s.jpg' % (nom, v), quality=92)
        meta['%s_%s' % (nom, v)] = dict(front=front, taille=list(im.size))
        print(nom, v, 'mur', (r - l + 1, bot - top), 'façade à', 'gauche' if front == 0 else 'droite', '(%d / %d px dehors)' % (gauche, droite))
json.dump(meta, open(O + 'cotes.json', 'w'), indent=1)
