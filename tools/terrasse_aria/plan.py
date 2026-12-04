# Relevé de la terrasse du café Aria -> plan.json (repère du modèle en mètres : x, y du glb Blender x33,687, h au-dessus
# du sol de la terrasse) + image de contrôle. Entrées : cafe_m.npz (exporter_npz.py), couches.npz (couches.py).
import numpy as np, cv2, json, math
D = r'C:\dev\game\tools\terrasse_aria'
d = np.load(D + r'\cafe_m.npz'); v, t, comp = d['v'], d['t'], d['comp']
c = np.load(D + r'\couches.npz')
X0, Y1, P = -16, 3, 0.02
tex = d['tex']; uvt = d['uvt']
n = comp.max()+1
mn = np.full((n, 3), 1e9); mx = np.full((n, 3), -1e9); np.minimum.at(mn, comp, v); np.maximum.at(mx, comp, v)
# ---- tables : plateaux (îlot plat entre 1,08 et 1,40 m, >= 0,7 m de côté)
tables = []
for i in range(n):
    e = mx[i]-mn[i]
    if 1.08 <= mn[i, 2] <= 1.2 and 1.15 <= mx[i, 2] <= 1.4 and e[0] > 0.68 and e[1] > 0.68 and e[2] < 0.3 and mx[i, 1] < 1.5:
        p = v[comp == i][:, :2]
        cen = (p.min(0)+p.max(0))/2
        if any(np.hypot(*(cen-np.array(tt['c']))) < 0.5 for tt in tables): continue
        (cx, cy), (w, h), ang = cv2.minAreaRect(p.astype(np.float32))
        L, l = max(w, h), min(w, h)
        cov = np.cov(p.T); ev, evec = np.linalg.eigh(cov); ax = evec[:, 1]
        tables.append(dict(c=[float(cx), float(cy)], L=float(L), l=float(l), axe=[float(ax[0]), float(ax[1])], h=float(mx[i, 2]), ile=int(i)))
# ---- têtes et dossiers (couches)
def comps(mask, amin):
    nn, lab, st, ce = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), 8)
    out = []
    for i in range(1, nn):
        if st[i, 4]*P*P < amin: continue
        ys, xs = np.nonzero(lab == i); pts = np.c_[X0+xs*P, Y1-ys*P].astype(np.float32)
        (cx, cy), (w, h), ang = cv2.minAreaRect(pts)
        cov = np.cov(pts.T); ev, evec = np.linalg.eigh(cov)
        out.append(dict(c=[float(pts[:, 0].mean()), float(pts[:, 1].mean())], L=float(max(w, h)), l=float(min(w, h)), axe=[float(evec[0, 1]), float(evec[1, 1])]))
    return out
tetes = [x for x in comps(c['tete'], 0.05) if 0.3 < x['L'] < 0.62 and x['l'] > 0.28 and x['c'][1] < 1.5]
dossiers = [x for x in comps(c['dossier'], 0.06) if 0.55 < x['L'] < 1.5 and x['l'] < 0.34 and x['L']/max(x['l'], 1e-3) > 2.6]
json.dump(dict(tables=tables, tetes=tetes, dossiers=dossiers), open(D + r'\releve_brut.json', 'w'), indent=1)
print(len(tables), 'tables', len(tetes), 'tetes', len(dossiers), 'dossiers')
def m2p(x, y): return int(round((x-X0)/P)), int(round((Y1-y)/P))
img = cv2.imread(r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve\raster_couleur.png')
img = cv2.convertScaleAbs(img, alpha=1.8, beta=30)
for i, tt in enumerate(tables):
    rect = ((int((tt['c'][0]-X0)/P), int((Y1-tt['c'][1])/P)), (tt['L']/P, tt['l']/P), -math.degrees(math.atan2(tt['axe'][1], tt['axe'][0])))
    cv2.drawContours(img, [cv2.boxPoints(rect).astype(np.int32)], 0, (0, 255, 0), 2)
    cv2.putText(img, 'T%d' % i, m2p(*tt['c']), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
for i, x in enumerate(dossiers):
    a = np.array(x['c']); u = np.array(x['axe'])*x['L']/2
    cv2.line(img, m2p(*(a-u)), m2p(*(a+u)), (0, 200, 255), 4); cv2.putText(img, 'D%d' % i, m2p(*a), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 120, 255), 1)
for i, x in enumerate(tetes):
    cv2.circle(img, m2p(*x['c']), 9, (255, 0, 255), -1); cv2.putText(img, 'P%d' % i, m2p(x['c'][0]+0.2, x['c'][1]), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 255), 1)
cv2.imwrite(r'C:\dev\game\comparaisons\terrasse_aria_20261201\releve\releve_brut.png', img)
