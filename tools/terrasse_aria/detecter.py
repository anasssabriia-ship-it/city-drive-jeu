# Détection automatique : têtes, dossiers de chaises, plateaux de tables, parasols -> detection.json + image de contrôle.
import numpy as np, cv2, json
c = np.load(r'C:\dev\game\tools\terrasse_aria\couches.npz')
X0, Y1, P = -16, 3, 0.02
def m2p(x, y): return int(round((x-X0)/P)), int(round((Y1-y)/P))
def comps(mask, amin):
    n, lab, st, ce = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), 8)
    out = []
    for i in range(1, n):
        if st[i, 4]*P*P < amin: continue
        ys, xs = np.nonzero(lab == i); pts = np.c_[X0+xs*P, Y1-ys*P].astype(np.float32)
        (cx, cy), (w, h), ang = cv2.minAreaRect(pts)
        L, l = max(w, h), min(w, h)
        # direction du grand axe
        cov = np.cov(pts.T); ev, evec = np.linalg.eigh(cov); ax = evec[:, 1]
        out.append(dict(c=[float(pts[:, 0].mean()), float(pts[:, 1].mean())], L=float(L), l=float(l), aire=float(st[i, 4]*P*P), axe=[float(ax[0]), float(ax[1])]))
    return out
# zone de la terrasse : y < 1.5 et hors façade
tetes = [d for d in comps(c['tete'], 0.05) if 0.3 < d['L'] < 0.62 and d['l'] > 0.28]
dossiers = [d for d in comps(c['dossier'], 0.06) if 0.55 < d['L'] < 1.5 and d['l'] < 0.34 and d['L']/max(d['l'], 1e-3) > 2.6]
# tables : transformée de distance du plateau fermé
pl = cv2.morphologyEx(c['plateau'], cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
dt = cv2.distanceTransform((pl > 0).astype(np.uint8), cv2.DIST_L2, 5)*P
mx = cv2.dilate(dt, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
ys, xs = np.nonzero((dt == mx) & (dt > 0.42))
tables = []
for x, y in sorted(zip(xs, ys), key=lambda p: -dt[p[1], p[0]]):
    X, Y = X0+x*P, Y1-y*P
    if any(np.hypot(X-t['c'][0], Y-t['c'][1]) < 0.9 for t in tables): continue
    tables.append(dict(c=[float(X), float(Y)], r=float(dt[y, x])))
json.dump(dict(tetes=tetes, dossiers=dossiers, tables=tables), open(r'C:\dev\game\tools\terrasse_aria\detection.json', 'w'), indent=1)
print(len(tetes), 'tetes', len(dossiers), 'dossiers', len(tables), 'tables')
img = cv2.imread(r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve\raster_couleur.png')
img = cv2.convertScaleAbs(img, alpha=1.8, beta=30)
for t in tables: cv2.circle(img, m2p(*t['c']), int(t['r']/P), (0, 255, 0), 2)
for d in dossiers:
    a = np.array(d['c']); u = np.array(d['axe'])*d['L']/2
    cv2.line(img, m2p(*(a-u)), m2p(*(a+u)), (0, 200, 255), 4)
for h in tetes: cv2.circle(img, m2p(*h['c']), 9, (255, 0, 255), -1)
for i, t in enumerate(tables): cv2.putText(img, 'T%d' % i, m2p(*t['c']), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
cv2.imwrite(r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve\detection.png', img)
