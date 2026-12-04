"""Tracés de l'utilisateur sur la carte interactive (2026-11-23, resultats_codex/elhank_trace_20261123.png, recalée :
coins (-2425, -547) -> (-1680, -178)) : rouge = murs de végétation comme celui du Cabestan, vert = bâtiments bas comme le
bâtiment blanc de la Cascade (derrière le mur). Sorties traces.json : 'boucle' (contour rouge fermé, le terrain aux palmiers),
'ligne' (trait rouge côté mer), 'vert' (polylignes vertes) en coordonnées de la carte (m) + controle.png.
    python tools/el_hank_mur/traces.py"""
from pathlib import Path
import json
import numpy as np, cv2
from skimage.morphology import skeletonize
from shapely.geometry import Polygon, LineString
ICI = Path(__file__).parent
im = cv2.imread(r'C:\dev\game\resultats_codex\elhank_trace_20261123.png'); H, W = im.shape[:2]
X0, Y0, X1, Y1 = -2425, -547, -1680, -178
mx = lambda px, py: (X0 + px * (X1 - X0) / W, Y0 + py * (Y1 - Y0) / H)
b, g, r = [im[..., k].astype(int) for k in range(3)]
ui = np.zeros((H, W), bool); ui[:130, :280] = True; ui[833:882, :835] = True; ui[884:935, :198] = True; ui[:145, W - 80:] = True
rouge = (r > 200) & (g < 110) & (b < 110) & ~ui
vert = (g > 190) & (r < 160) & (b > 100) & (b < 210) & ~ui
rouge = cv2.morphologyEx(rouge.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
vert = cv2.morphologyEx(vert.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
# boucle : plus grand contour fermé du rouge (trous remplis)
cs, hi = cv2.findContours(rouge, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
trous = [c for k, c in enumerate(cs) if hi[0][k][3] >= 0 and cv2.contourArea(c) > 5000]
boucle = max(trous, key=cv2.contourArea)[:, 0, :]
P_b = Polygon([mx(*p) for p in boucle]).simplify(0.6)
# ligne : squelette du rouge hors de la boucle (à plus de 12 px de son bord)
sq = skeletonize(rouge > 0).astype(np.uint8)
masque_b = np.zeros_like(rouge); cv2.drawContours(masque_b, [boucle.reshape(-1, 1, 2)], -1, 1, thickness=26)
sq[masque_b > 0] = 0
n, lab = cv2.connectedComponents(sq, connectivity=8)
garde = [k for k in range(1, n) if (lab == k).sum() >= 15]
ys, xs = np.nonzero(np.isin(lab, garde))
# ordonner les points : du bas (sud-ouest) vers le haut, par projection sur l'axe principal
pts = np.c_[xs, ys].astype(float); c0 = pts.mean(0); u = np.linalg.svd(pts - c0)[2][0]
o = np.argsort((pts - c0) @ u); pts = pts[o]
if pts[0][1] < pts[-1][1]: pts = pts[::-1]                                  # commence en bas de l'image
L = LineString([mx(*p) for p in pts[::3]]).simplify(1.0)
# vert : squelette, chaque composante -> polyligne ordonnée le long de son axe
sqv = skeletonize(vert > 0).astype(np.uint8); n2, lab2 = cv2.connectedComponents(sqv, connectivity=8)
verts = []
for k in range(1, n2):
    ys, xs = np.nonzero(lab2 == k)
    if len(xs) < 25: continue
    q = np.c_[xs, ys].astype(float); c1 = q.mean(0); v = np.linalg.svd(q - c1)[2][0]; q = q[np.argsort((q - c1) @ v)]
    verts.append([list(mx(*p)) for p in q[::4]])
# cases des bâtiments : bande de terre côté mer du trait rouge, découpée par les traits verts
mer = (b > r + 40) & (b > 90)
bloque = cv2.dilate(((rouge > 0) | (vert > 0)).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
terre = (~mer & ~bloque & ~ui).astype(np.uint8)
n3, lab3, st3, _ = cv2.connectedComponentsWithStats(terre, 4)
pres_vert = cv2.dilate((vert > 0).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
cases = []
for k in range(1, n3):
    if not (300 <= st3[k, cv2.CC_STAT_AREA] <= 40000): continue
    mk = (lab3 == k)
    if not (mk & pres_vert).any(): continue
    if (mk & (cv2.dilate(ui.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)).sum() > 40: continue      # (le long de la barre d'outils)
    c_, _ = cv2.findContours(mk.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); c_ = max(c_, key=cv2.contourArea)[:, 0, :]
    pg = Polygon([mx(*p) for p in c_]).buffer(0).simplify(0.5); pg = max(getattr(pg, 'geoms', [pg]), key=lambda g_: g_.area)
    if pg.area > 60: cases.append(list(map(list, pg.exterior.coords))); cv2.drawContours(im, [c_.reshape(-1, 1, 2)], -1, (0, 255, 255), 2)
json.dump(dict(boucle=list(map(list, P_b.exterior.coords)), ligne=list(map(list, L.coords)), vert=verts, cases=cases), open(ICI / 'traces.json', 'w'))
print('cases', len(cases), 'aires', sorted(round(Polygon(c).area) for c in cases))
ctl = im.copy() ; cv2.polylines(ctl, [boucle.reshape(-1, 1, 2)], True, (255, 0, 255), 3)
cv2.polylines(ctl, [pts[::3].astype(np.int32).reshape(-1, 1, 2)], False, (255, 255, 0), 3)
for k in range(1, n2):
    if (lab2 == k).sum() >= 25: ctl[lab2 == k] = (0, 0, 0)
cv2.imwrite(str(ICI / 'controle.png'), ctl)
print('boucle %.0f m2, ligne %.0f m, %d traits verts (%.0f m)' % (P_b.area, L.length, len(verts), sum(LineString(v).length for v in verts)))
