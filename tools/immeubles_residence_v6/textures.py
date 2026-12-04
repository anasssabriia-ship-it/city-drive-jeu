"""Immeubles résidentiels v6 : photos de façade nettoyées du fond blanc de la planche (2026-11-24).
  1) espace blanc vertical vers un bout d'immeuble voisin (colonne blanche à > 50 %) : tout ce qui est au-delà remplacé par
     le mur en miroir ;
  2) fond blanc touchant un bord (gauche, droite, haut, bas) : rempli en miroir du mur voisin ;
  3) taches de fond restantes (blanc pur, > 150 px) reconstruites (cv2.inpaint).
Seul le blanc PUR du fond photo est visé (>= 0,94 partout, sans couleur) : les murs blancs peints (texturés) ne bougent pas.
    python tools/immeubles_residence_v6/textures.py   -> assets/immeubles_residence_v6/textures/<nom>/<fichier>.jpg"""
import json, os
import cv2
import numpy as np
R = 'C:/dev/game/'; B = json.load(open(R + 'tools/immeubles_residence_v6/mesures_opencode.json'))

def fond(a):
    f = a.astype(float) / 255; return (f.min(2) >= 0.94) & (f.max(2) - f.min(2) < 0.04)

def nettoyer(a):
    h, w = a.shape[:2]; fr = fond(a).mean(0)
    dr = [x for x in range(int(w * 0.6), w) if fr[x] > 0.5]
    if dr:
        e = dr[0]; a[:, e:] = a[:, [max(0, 2 * e - x - 1) for x in range(e, w)]]
    ga = [x for x in range(int(w * 0.4), -1, -1) if fr[x] > 0.5]
    if ga:
        e = ga[0]; a[:, :e + 1] = a[:, [min(w - 1, 2 * e - x + 1) for x in range(0, e + 1)]]
    b = fond(a)
    for y in range(h):
        r = np.argmax(~b[y, ::-1]) if not b[y].all() else w
        if 0 < r < w * 0.45: e = w - r; a[y, e:] = a[y, [max(0, 2 * e - x - 1) for x in range(e, w)]]
        l = np.argmax(~b[y]) if not b[y].all() else w
        if 0 < l < w * 0.45: a[y, :l] = a[y, [min(w - 1, 2 * l - x) for x in range(0, l)]]
    b = fond(a)
    for x in range(w):
        t = np.argmax(~b[:, x]) if not b[:, x].all() else h
        if 0 < t < h * 0.5: a[:t, x] = a[[min(h - 1, 2 * t - y) for y in range(0, t)], x]
        bo = np.argmax(~b[::-1, x]) if not b[:, x].all() else h
        if 0 < bo < h * 0.2: e = h - bo; a[e:, x] = a[[max(0, 2 * e - y - 1) for y in range(e, h)], x]
    b = fond(a).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(b)
    m = np.zeros_like(b)
    for k in range(1, n):
        if st[k, 4] > 150: m[lab == k] = 1
    if m.any(): a = cv2.inpaint(a, cv2.dilate(m, np.ones((5, 5), np.uint8)), 7, cv2.INPAINT_TELEA)
    return a, int(m.sum())

for cfg in B:
    d = R + 'assets/buildings/' + cfg['name']; o = R + 'assets/immeubles_residence_v6/textures/' + cfg['name']; os.makedirs(o, exist_ok=True)
    for f in (['facade_avant.jpg'] if len(cfg['volumes']) == 1 else ['facade_avant_A.jpg', 'facade_avant_B.jpg']):
        a = cv2.imread(os.path.join(d, f)); a, k = nettoyer(a); cv2.imwrite(os.path.join(o, f), a, [cv2.IMWRITE_JPEG_QUALITY, 93])
        print(cfg['name'], f, 'taches reconstruites', k)
