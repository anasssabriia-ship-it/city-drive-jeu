"""The user's annotated screenshots (tools/corniche_elargie/mur_user/*.png: my top views zoomed in an image viewer,
red arrows drawn on them) registered on my top views (comparaisons/corniche_vue_haut_20261103/vue_haut_u*.png, ortho,
north up, 220/900 m per px, centred on topspots): ORB features + a similarity (scale, shift; rotation ~0) by RANSAC.
Then the red strokes -> skeleton -> world points. Writes tools/corniche_elargie/mur_user.json and overlays.
    python3 tools/corniche_elargie/register_user.py
"""
import cv2, json, glob, os
import numpy as np
from skimage.morphology import skeletonize
HERE = 'tools/corniche_elargie'
SPOTS = json.load(open('/tmp/claude-1000/-home-videtics/258e9995-7e88-4875-9958-e71f7a8b967c/scratchpad/topspots.json'))
TOP = {u: cv2.imread(f'comparaisons/corniche_vue_haut_20261103/vue_haut_u{u:04d}.png') for _, _, u in SPOTS}
M_PX = 220 / 900
orb = cv2.ORB_create(6000)
def red_mask(im):
    b, g, r = [im[..., i].astype(int) for i in range(3)]
    return (r > 200) & (g < 70) & (b < 70)
res = {}
for f in sorted(glob.glob(f'{HERE}/mur_user/*.png')):
    im = cv2.imread(f); red = red_mask(im)
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); gray[red] = 0
    k1, d1 = orb.detectAndCompute(gray, None)
    best = None
    for x, z, u in SPOTS:
        t = cv2.cvtColor(TOP[u], cv2.COLOR_BGR2GRAY)
        k2, d2 = orb.detectAndCompute(t, None)
        ms = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2)
        if len(ms) < 20: continue
        A = np.float32([k1[m.queryIdx].pt for m in ms]); B = np.float32([k2[m.trainIdx].pt for m in ms])
        T, inl = cv2.estimateAffinePartial2D(A, B, method=cv2.RANSAC, ransacReprojThreshold=3.0, maxIters=5000)
        if T is None: continue
        n = int(inl.sum())
        if not best or n > best[0]: best = (n, u, x, z, T)
    n, u, x, z, T = best
    sc = np.hypot(T[0, 0], T[1, 0]); rot = np.degrees(np.arctan2(T[1, 0], T[0, 0]))
    ys, xs = np.nonzero(red)
    P = np.c_[xs, ys, np.ones(len(xs))] @ T.T             # -> top view px
    # not the user's: red already in my picture (a red building), the HUD (credits, health bar, stars, minimap)
    tv = TOP[u]; pi = np.clip(P[:, 1].astype(int), 0, 899); pj = np.clip(P[:, 0].astype(int), 0, 1599)
    tb, tg, tr = [tv[pi, pj, i].astype(int) for i in range(3)]
    keep = ~((tr > 150) & (tg < 90) & (tb < 90)) & (P[:, 1] < 770) & ~((P[:, 0] > 1350) & (P[:, 1] < 140)) & (np.hypot(P[:, 0] - 120, P[:, 1] - 770) > 125)
    keep &= (P[:, 0] >= 0) & (P[:, 0] < 1600) & (P[:, 1] >= 0)
    P = P[keep]; xs = xs[keep]
    W = np.c_[(P[:, 0] - 800) * M_PX + x, (P[:, 1] - 450) * M_PX + z]
    res[os.path.basename(f)] = {'top': u, 'inliers': n, 'scale': float(sc), 'rot_deg': float(rot), 'points': W.round(2).tolist()}
    # overlay on the top view, to check the registration
    ov = TOP[u].copy()
    for px, py in P[:, :2].astype(int): cv2.circle(ov, (px, py), 1, (0, 0, 255), -1)
    warped = cv2.warpAffine(im, T, (1600, 900))
    cv2.imwrite(f'{HERE}/mur_user/check_{os.path.basename(f)[:-4]}.jpg', np.hstack([cv2.resize(ov, (800, 450)), cv2.resize(cv2.addWeighted(TOP[u], .5, warped, .5, 0), (800, 450))]))
    print(os.path.basename(f), 'top', u, 'inliers', n, 'scale', round(sc, 3), 'rot', round(rot, 2), 'red px', len(xs))
json.dump(res, open(f'{HERE}/mur_user.json', 'w'))
