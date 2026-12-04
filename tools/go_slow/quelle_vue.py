"""Trouve la vue de la série vue_haut_valdanfa_mall_20261111 sous une capture de l'utilisateur (SIFT, similitude)."""
import cv2, numpy as np, json, sys, glob
VUES = 'comparaisons/vue_haut_valdanfa_mall_20261111/'
s = cv2.SIFT_create(3000)
for cap in sys.argv[1:]:
    u = cv2.imread(cap, 0); k1, d1 = s.detectAndCompute(u, None); best = None
    for f in sorted(glob.glob(VUES + '[0-9]*.jpg')):
        k2, d2 = s.detectAndCompute(cv2.imread(f, 0), None)
        m = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < .7 * b.distance]
        if len(m) < 10: continue
        A, inl = cv2.estimateAffinePartial2D(np.float32([k1[x.queryIdx].pt for x in m]), np.float32([k2[x.trainIdx].pt for x in m]), ransacReprojThreshold=2)
        if A is not None and (best is None or inl.sum() > best[1]): best = (f, int(inl.sum()), A.round(3).tolist())
    print(cap, best)
