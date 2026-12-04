import numpy as np, cv2
c = np.load(r'C:\dev\game\tools\terrasse_aria\couches.npz')
X0, Y1, P = -16, 3, 0.02
for k in ('tete', 'dossier'):
    n, lab, st, ce = cv2.connectedComponentsWithStats((c[k] > 0).astype(np.uint8), 8)
    print('==', k)
    for i in range(1, n):
        a = st[i, 4]*P*P
        if a < 0.02: continue
        ys, xs = np.nonzero(lab == i)
        pts = np.c_[X0+xs*P, Y1-ys*P]
        (cx, cy), (w, h), ang = cv2.minAreaRect(pts.astype(np.float32))
        print('%s %d  c=(%.2f,%.2f) aire=%.2f rect=%.2fx%.2f ang=%.0f' % (k, i, cx, cy, a, max(w, h), min(w, h), ang))
