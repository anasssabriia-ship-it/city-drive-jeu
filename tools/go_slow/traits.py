"""Traits de l'utilisateur du 2026-11-11 (capture 14-45 sur ma vue de haut vue_haut_valdanfa_mall_20261111/06_corniche_0504m)
-> monde : vert = mur végétal, bleu = emprise du bâtiment GO SLOW (le GO DEEP de Codex renommé).
    python3 tools/go_slow/traits.py"""
import cv2, numpy as np, json
from pathlib import Path
from skimage.morphology import skeletonize
HERE = Path(__file__).resolve().parent
CAP = '/home/videtics/Images/Captures d’écran/2026-11-11_14-45.png'
VUES = 'comparaisons/vue_haut_valdanfa_mall_20261111/'
V = {v['name']: v for v in json.load(open(VUES + 'vues.json'))}['06_corniche_0504m']
u = cv2.imread(CAP); ref = cv2.imread(VUES + '06_corniche_0504m.jpg')
# recalage SIFT (similitude) capture -> vue
s = cv2.SIFT_create(4000)
k1, d1 = s.detectAndCompute(cv2.cvtColor(u, cv2.COLOR_BGR2GRAY), None)
k2, d2 = s.detectAndCompute(cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY), None)
m = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < .7 * b.distance]
A, inl = cv2.estimateAffinePartial2D(np.float32([k1[x.queryIdx].pt for x in m]), np.float32([k2[x.trainIdx].pt for x in m]), ransacReprojThreshold=2)
print('appariements', len(m), 'inliers', int(inl.sum()), 'A', A.round(4).tolist())
def monde(pts):
    p = np.asarray(pts, float) @ A[:, :2].T + A[:, 2]; c, h = V['center'], V['half']
    return np.c_[c[0] + (p[:, 0] - 800) / 450 * h, c[2] + (p[:, 1] - 450) / 450 * h]
rgb = u[..., ::-1].astype(int)
def masque(c, tol=60):
    return (np.abs(rgb - c).sum(-1) < tol) & (np.abs(ref[..., ::-1].astype(int) - c).sum(-1) >= tol if ref.shape == u.shape else True)
def ligne(mk, eps=3):
    mk = cv2.morphologyEx(mk.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(mk.astype(np.uint8)); mk = lab == 1 + np.argmax(st[1:, 4])
    sk = skeletonize(mk); ys, xs = np.nonzero(sk); P = np.c_[xs, ys]
    nb = lambda p: P[np.abs(P - p).max(1) == 1]
    deg = np.array([len(nb(p)) for p in P]); start = P[np.argmax(deg == 1)]
    seen = {tuple(start)}; path = [start]; cur = start
    while True:
        nx = [q for q in nb(cur) if tuple(q) not in seen]
        if not nx: break
        cur = nx[0]; seen.add(tuple(cur)); path.append(cur)
    return cv2.approxPolyDP(np.array(path, np.int32)[:, None], eps, False)[:, 0]
out = {'A': A.tolist()}
out['vert_px'] = ligne(masque((0, 128, 0))).tolist()
out['bleu_px'] = ligne(masque((0, 0, 255))).tolist()
for k in ('vert', 'bleu'):
    out[k] = np.round(monde(out[k + '_px']), 2).tolist(); print(k, out[k + '_px'], '\n   ', out[k])
(HERE / 'traits.json').write_text(json.dumps(out, indent=1))
