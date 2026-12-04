"""Traits de l'utilisateur du 2026-11-11 (captures 14-50 sur 01_rond_point_val_anfa, 14-51 sur 02_corniche_0000m de
comparaisons/vue_haut_valdanfa_mall_20261111) -> monde. rouge = hôtel (Codex refine), vert = clôture végétalisée,
jaune = mur méditerranéen, bleu = immeuble courbe blanc (Codex refine).
    python3 tools/hotel_cloture/traits.py"""
import cv2, numpy as np, json
from pathlib import Path
from skimage.morphology import skeletonize
HERE = Path(__file__).resolve().parent
CAP = '/home/videtics/Images/Captures d’écran/'
VUES = 'comparaisons/vue_haut_valdanfa_mall_20261111/'
VV = {v['name']: v for v in json.load(open(VUES + 'vues.json'))}
REG = {'2026-11-11_14-50': '01_rond_point_val_anfa', '2026-11-11_14-51': '02_corniche_0000m'}
sift = cv2.SIFT_create(4000); A_ = {}
for f, v in REG.items():
    u = cv2.imread(CAP + f + '.png', 0); r = cv2.imread(VUES + v + '.jpg', 0)
    k1, d1 = sift.detectAndCompute(u, None); k2, d2 = sift.detectAndCompute(r, None)
    m = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < .7 * b.distance]
    A_[f], _ = cv2.estimateAffinePartial2D(np.float32([k1[x.queryIdx].pt for x in m]), np.float32([k2[x.trainIdx].pt for x in m]), ransacReprojThreshold=2)
def monde(f, pts):
    A = A_[f]; V = VV[REG[f]]; p = np.asarray(pts, float) @ A[:, :2].T + A[:, 2]; c, h = V['center'], V['half']
    return np.c_[c[0] + (p[:, 0] - 800) / 450 * h, c[2] + (p[:, 1] - 450) / 450 * h]
def masque(f, c, tol=70):
    u = cv2.imread(CAP + f + '.png').astype(int)[..., ::-1]
    return np.abs(u - c).sum(-1) < tol
def chemins(mk, eps=3, mini=25):
    """toutes les polylignes du squelette (une par composante, du bout au bout ; boucle si fermée)."""
    mk = cv2.morphologyEx(mk.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(mk.astype(np.uint8)); out = []
    for i in range(1, n):
        if st[i, 4] < mini: continue
        sk = skeletonize(lab == i); ys, xs = np.nonzero(sk); P = np.c_[xs, ys]; S = {tuple(p) for p in P}
        nb = lambda p: [q for q in ((p[0] + a, p[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b) if q in S]
        def bfs(a):
            prev = {a: None}; q = [a]; i = 0
            while i < len(q):
                c = q[i]; i += 1
                for d in nb(c):
                    if d not in prev: prev[d] = c; q.append(d)
            return q[-1], prev
        far, _ = bfs(min(S)); end, prev = bfs(far); path = [end]          # (le plus long chemin du squelette)
        while prev[path[-1]] is not None: path.append(prev[path[-1]])
        out.append(cv2.approxPolyDP(np.array(path, np.int32)[:, None], eps, False)[:, 0].tolist())
    return out
out = {}
for k, f, c in (('rouge', '2026-11-11_14-50', (255, 0, 0)), ('vert', '2026-11-11_14-50', (0, 128, 0)),
                ('jaune_a', '2026-11-11_14-50', (255, 255, 0)), ('jaune_b', '2026-11-11_14-51', (255, 255, 0)),
                ('bleu', '2026-11-11_14-51', (0, 0, 255))):
    px = chemins(masque(f, c)); out[k + '_px'] = px
    out[k] = [np.round(monde(f, p), 2).tolist() for p in px]
    for p, w in zip(px, out[k]): print(k, len(p), p, '\n    ', w)
(HERE / 'traits.json').write_text(json.dumps(out, indent=1))
