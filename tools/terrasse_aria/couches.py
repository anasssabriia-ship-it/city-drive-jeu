# Masques par couche de hauteur (triangles dont le centre est dans [h0,h1]), pas 2 cm, vus de dessus.
import numpy as np, cv2, sys
d = np.load(r'C:\dev\game\tools\terrasse_aria\cafe_m.npz')
v, t = d['v'], d['t']
X0, X1, Y0, Y1, P = -16, 16, -16, 3, 0.02
W = int((X1-X0)/P); H = int((Y1-Y0)/P)
tv = v[t]; ctr = tv.mean(1)
nrm = np.cross(tv[:, 1]-tv[:, 0], tv[:, 2]-tv[:, 0]); nn = np.linalg.norm(nrm, axis=1); nz = nrm[:, 2]/np.maximum(nn, 1e-12)
def couche(h0, h1, nzmin=-2):
    m = np.zeros((H, W), np.uint8)
    idx = np.nonzero((ctr[:, 2] >= h0) & (ctr[:, 2] < h1) & (nz >= nzmin))[0]
    for i in idx:
        pts = np.c_[(tv[i, :, 0]-X0)/P, (Y1-tv[i, :, 1])/P].astype(np.int32)
        cv2.fillConvexPoly(m, pts, 255)
    return m
COUCHES = {'plateau': (1.08, 1.30, 0.7), 'assise': (0.6, 0.85, 0.7), 'dossier': (1.28, 1.6, -2), 'tete': (1.75, 2.45, -2),
           'bas': (0.02, 0.35, -2), 'tout': (0.02, 2.5, -2)}
out = {}
for k, (a, b, n) in COUCHES.items():
    out[k] = couche(a, b, n)
    cv2.imwrite(r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve\couche_%s.png' % k, out[k])
np.savez_compressed(r'C:\dev\game\tools\terrasse_aria\couches.npz', **out)
