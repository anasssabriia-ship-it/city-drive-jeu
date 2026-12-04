"""Tracé rouge de l'utilisateur (2026-11-14, trace_utilisateur.png, sur la vue Unreal pres_02 de Val d'Anfa -> mall) ->
polyligne au sol (coordonnées du jeu, m). SIFT de l'image annotée sur la capture d'origine, puis projection sur le sol
(caméra du tour : export_unreal/tour_val_anfa_mall_pres.txt, ACameraActor 90° horizontal, 1920 x 1080).
    python tools/mur_foret/traits.py  ->  traits.json"""
import json, math
from pathlib import Path
import cv2, numpy as np
ICI = Path(__file__).parent; JEU = ICI.parents[1]
ann = cv2.imread(str(ICI / 'trace_utilisateur.png')); ref = cv2.imread(str(JEU / 'comparaisons/val_anfa_mall_20261113/pres/001_pres_02.png'))
sift = cv2.SIFT_create(8000)
g = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
ka, da = sift.detectAndCompute(g(ann), None); kr, dr = sift.detectAndCompute(g(ref), None)
m = [a for a, b in cv2.BFMatcher().knnMatch(da, dr, k=2) if a.distance < .7 * b.distance]
H, ok = cv2.findHomography(np.float32([ka[x.queryIdx].pt for x in m]), np.float32([kr[x.trainIdx].pt for x in m]), cv2.RANSAC, 4.0)
print('appariements', len(m), 'gardés', int(ok.sum()))
# rouge du tracé
hsv = cv2.cvtColor(ann, cv2.COLOR_BGR2HSV)
rouge = (((hsv[..., 0] < 8) | (hsv[..., 0] > 172)) & (hsv[..., 1] > 150) & (hsv[..., 2] > 120)).astype(np.uint8)
rouge = cv2.morphologyEx(rouge, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
from skimage.morphology import skeletonize
sq = skeletonize(rouge > 0); ys, xs = np.nonzero(sq)
pts = np.float32(np.stack([xs, ys], 1)).reshape(-1, 1, 2)
pr = cv2.perspectiveTransform(pts, H).reshape(-1, 2)
# caméra
l = (JEU / 'export_unreal/tour_val_anfa_mall_pres.txt').read_text().splitlines()[1].split(';')
E = np.array(list(map(float, l[1:4]))); T = np.array(list(map(float, l[4:7])))
f = (T - E) / np.linalg.norm(T - E); r = np.cross([0, 0, 1], f); r /= np.linalg.norm(r); u = np.cross(f, r)
W, Hh = 1920, 1080; foc = (W / 2) / math.tan(math.radians(45))
sol = []
for x, y in pr:
    d = f * foc + r * (x - W / 2) - u * (y - Hh / 2)   # (Unreal : main gauche ; r = z x f pointe à droite à l'écran)
    t = (0 - E[2]) / d[2]; p = E + d * t
    sol.append((p[0] / 100, p[1] / 100))               # jeu x = X/100, z = Y/100
sol = np.array(sol)
# ordre le long du tracé, dans l'image (pixels voisins), depuis une extrémité du squelette
q = np.stack([xs, ys], 1).astype(float)
voisins = lambda k: np.nonzero((np.abs(q[:, 0] - q[k, 0]) <= 1.5) & (np.abs(q[:, 1] - q[k, 1]) <= 1.5))[0]
bouts = [k for k in range(len(q)) if len(voisins(k)) == 2]
i = min(bouts, key=lambda k: q[k, 0]) if bouts else int(np.argmin(q[:, 0]))
reste = set(range(len(q))); chemin = [i]; reste.discard(i)
while reste:
    R = np.array(sorted(reste)); d = np.hypot(*(q[R] - q[chemin[-1]]).T); k = int(np.argmin(d))
    if d[k] > 6: break
    chemin.append(int(R[k])); reste.discard(int(R[k]))
P = sol[chemin]
k = 9; P = np.array([P[max(0, j - k):j + k + 1].mean(0) for j in range(len(P))])   # lissage du tremblé du trait
# simplification (Douglas-Peucker 1 m)
P2 = cv2.approxPolyDP(np.float32(P).reshape(-1, 1, 2), 1.0, False).reshape(-1, 2)
L = float(np.hypot(*np.diff(P2, axis=0).T).sum())
json.dump({'rouge': [[round(float(a), 2), round(float(b), 2)] for a, b in P2], 'longueur': round(L, 1)}, open(ICI / 'traits.json', 'w'), indent=1)
print(len(P2), 'sommets,', round(L, 1), 'm ; de', P2[0].round(1), 'à', P2[-1].round(1), '; points non reliés', len(reste))
# contrôle : tous les points projetés (gris) et la polyligne gardée (rouge), vue de dessus
x0, z0 = sol.min(0) - 5; ech = 4
img = np.full((int((sol[:, 1].max() - z0 + 5) * ech), int((sol[:, 0].max() - x0 + 5) * ech), 3), 255, np.uint8)
for a, b in sol: cv2.circle(img, (int((a - x0) * ech), int((b - z0) * ech)), 1, (150, 150, 150), -1)
cv2.polylines(img, [np.int32((P2 - [x0, z0]) * ech)], False, (0, 0, 255), 2)
cv2.imwrite(str(ICI / 'controle_traits.png'), img)
