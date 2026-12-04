# Carte des hauteurs (max sous 2,5 m) et de la couleur du dessus, pas de 2 cm. Sortie raster.npz + images de contrôle.
import numpy as np, cv2
d = np.load(r'C:\dev\game\tools\terrasse_aria\cafe_m.npz')
v, t, uvt, tex = d['v'], d['t'], d['uvt'], d['tex']
X0, X1, Y0, Y1, P = -16, 16, -16, 3, 0.02
W = int((X1-X0)/P); H = int((Y1-Y0)/P)
hm = np.full((H, W), -1.0, np.float32); col = np.zeros((H, W, 3), np.uint8); tri = np.full((H, W), -1, np.int64)
CUT = 2.5
tv = v[t]                       # nt,3,3
ok = (tv[:, :, 2].min(1) < CUT) & (tv[:, :, 0].max(1) > X0) & (tv[:, :, 0].min(1) < X1) & (tv[:, :, 1].max(1) > Y0) & (tv[:, :, 1].min(1) < Y1)
idx = np.nonzero(ok)[0]
TH, TW = tex.shape[:2]
for i in idx:
    a, b, c = tv[i]
    e = max(np.linalg.norm(b-a), np.linalg.norm(c-a), np.linalg.norm(c-b))
    k = int(np.ceil(e/(P*0.5))) + 1
    u, w = np.meshgrid(np.linspace(0, 1, k), np.linspace(0, 1, k)); m = (u+w) <= 1
    u, w = u[m], w[m]
    p = a + np.outer(u, b-a) + np.outer(w, c-a)
    s = p[:, 2] < CUT
    if not s.any(): continue
    p = p[s]; uu, ww = u[s], w[s]
    ix = ((p[:, 0]-X0)/P).astype(int); iy = ((Y1-p[:, 1])/P).astype(int)
    q = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
    ix, iy, p, uu, ww = ix[q], iy[q], p[q], uu[q], ww[q]
    sup = p[:, 2] > hm[iy, ix]
    if not sup.any(): continue
    ix, iy, p, uu, ww = ix[sup], iy[sup], p[sup], uu[sup], ww[sup]
    hm[iy, ix] = p[:, 2]; tri[iy, ix] = i
    ta, tb, tc = uvt[i]
    uvp = ta + np.outer(uu, tb-ta) + np.outer(ww, tc-ta)
    tx = np.clip((uvp[:, 0]*TW).astype(int), 0, TW-1); ty = np.clip((uvp[:, 1]*TH).astype(int), 0, TH-1)
    col[iy, ix] = tex[ty, tx]
np.savez_compressed(r'C:\dev\game\tools\terrasse_aria\raster.npz', hm=hm, col=col, tri=tri, geo=np.array([X0, X1, Y0, Y1, P]))
vis = np.clip(hm/2.5*255, 0, 255).astype(np.uint8)
cv2.imwrite(r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve\raster_haut.png', cv2.applyColorMap(vis, cv2.COLORMAP_JET))
cv2.imwrite(r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve\raster_couleur.png', cv2.cvtColor(col, cv2.COLOR_RGB2BGR))
print('ok', W, H, len(idx))
