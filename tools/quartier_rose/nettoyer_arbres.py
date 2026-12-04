"""Quartier rose (2026-11-25, l'utilisateur : « la couleur n'est pas uniforme » sur rose n°6 ; « corrige ce faux bâche ») :
  - arbres de la planche effacés par un flou (taches en croix sur les rez-de-chaussée) -> ENDUIT : couleur du mur clair
    (ni portes ni rideaux) par convolution normalisée large en x / étroite en y, immeuble par immeuble, bandeaux clairs
    rétablis, grain d'enduit propre des planches, fondu sur les bords ;
  - bâches peintes à plat sur la photo (remplacées par des stores modélisés dans build_v8.py) : même enduit à leur place.
Entrée assets/quartier_rose/facades.avant_arbres.jpg (sauvegarde) -> assets/quartier_rose/facades.jpg, puis build_v8.py.
    python tools/quartier_rose/nettoyer_arbres.py"""
import json, shutil, os
import numpy as np, cv2
from PIL import Image
R = 'C:/dev/game/'; F = R + 'assets/quartier_rose/facades.jpg'; SV = R + 'assets/quartier_rose/facades.avant_arbres.jpg'
if not os.path.exists(SV): shutil.copy2(F, SV)
P = json.load(open(R + 'tools/quartier_rose/plan.json')); PX, SOL, (CX0, CY0, CX1, CY1), XR = P['px_m'], P['sol'], P['crop'], P['x_ref']
a = np.asarray(Image.open(SV).convert('RGB')).astype(np.float32); H, W, _ = a.shape
K = W / (CX1 - CX0)                                                      # x4
pix = lambda x, z: ((XR + x * PX - CX0) * K, (SOL - z * PX - CY0) * K)
g = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
det = cv2.GaussianBlur(np.abs(g - cv2.GaussianBlur(g, (0, 0), 2.0)), (0, 0), 4)
sol = (SOL - CY0) * K; haut = sol - 5.2 * PX * K                         # houppiers jusqu'à ~5 m
xb = [pix(b['x0'], 0)[0] for b in P['immeubles']] + [pix(P['immeubles'][-1]['x1'], 0)[0]]
gr = np.asarray(Image.open(R + 'assets/zone24/base_agentic/enduit_beige.jpg').convert('L')).astype(np.float32)
gr = cv2.resize(gr, None, fx=0.2, fy=0.2, interpolation=cv2.INTER_AREA)   # (planche ~240 px/m -> 48 px/m)
gr = gr - cv2.GaussianBlur(gr, (0, 0), 2); gr = gr / (gr.std() + 1e-6) * 3.0
def grain(h, w, k):
    t = np.tile(gr, (h // gr.shape[0] + 2, w // gr.shape[1] + 2)); o = (k * 97) % 200
    return t[o:o + h, o:o + w]
out = a.copy()

def remplir(x0, x1, y0, y1, keep, k):
    """Repeint les pixels keep (masque de la fenêtre [y0:y1, x0:x1]) en enduit du mur de leur immeuble."""
    rempl = np.zeros((y1 - y0, x1 - x0, 3), np.float32)
    for bx0, bx1 in zip(xb, xb[1:]):                                     # immeuble par immeuble (couleurs différentes)
        if bx1 <= x0 or bx0 >= x1: continue
        ra0, ra1 = int(max(0, bx0 + 3)), int(min(W, bx1 - 3)); c0, c1 = max(x0, ra0), min(x1, ra1)
        if c1 <= c0: continue
        A = a[y0:y1, ra0:ra1]; D_ = det[y0:y1, ra0:ra1]; km = np.zeros(D_.shape, bool)
        km[:, c0 - ra0:c1 - ra0] = keep[:, c0 - x0:c1 - x0] > 0
        lum = A.sum(2); base = (D_ < 1.5) & ~km
        Lw = np.median(lum[base]) if base.any() else lum.mean()
        mur = (base & (lum > 0.8 * Lw)).astype(np.float32)               # mur clair : ni portes, ni rideaux, ni ombres
        num = cv2.GaussianBlur(A * mur[..., None], (0, 0), sigmaX=45, sigmaY=5); den = cv2.GaussianBlur(mur, (0, 0), sigmaX=45, sigmaY=5)[..., None]
        num2 = cv2.GaussianBlur(A * mur[..., None], (0, 0), sigmaX=120, sigmaY=25); den2 = cv2.GaussianBlur(mur, (0, 0), sigmaX=120, sigmaY=25)[..., None]
        champ = np.where(den > 0.02, num / np.maximum(den, 1e-6), num2 / np.maximum(den2, 1e-6))
        for j in range(y1 - y0):                                         # bandeaux clairs sur toute la largeur : rétablis
            hors = ~km[j]
            if hors.sum() < 0.25 * len(hors): continue
            med = np.median(A[j][hors], 0)
            if med.sum() > 1.12 * Lw: champ[j] = med
        rempl[:, c0 - x0:c1 - x0] = champ[:, c0 - ra0:c1 - ra0]
    rempl += grain(y1 - y0, x1 - x0, k)[..., None]
    w = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 3)[..., None]
    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - w) + rempl * w

Rr = int(36 * K)
for ka, xa in enumerate(P['arbres_px']):
    xt = (xa - CX0) * K
    x0, x1 = int(max(0, xt - Rr)), int(min(W, xt + Rr)); y0, y1 = int(haut), int(min(H, sol + 2))
    lisse = det[y0:y1, x0:x1] < 1.2                                      # tache floue (et mur lisse : repeint pareil)
    m = cv2.morphologyEx(lisse.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for k in range(1, n):
        if st[k, cv2.CC_STAT_AREA] > 900: keep[lab == k] = 1                 # grandes plages seulement
    keep = cv2.dilate(keep, np.ones((7, 7), np.uint8))
    remplir(x0, x1, y0, y1, keep, ka); print('arbre x %d : %d px repeints' % (xt, int(keep.sum())))
for ks, (xa_, xc_) in enumerate(json.load(open(R + 'tools/quartier_rose/stores.json'))['stores']):   # bâches peintes à plat
    (x0, y0), (x1, y1) = pix(xa_, 4.0), pix(xc_, 2.15); x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    keep = np.ones((y1 - y0, x1 - x0), np.uint8); remplir(x0, x1, y0, y1, keep, 10 + ks); print('bâche %.1f..%.1f repeinte' % (xa_, xc_))
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(F, quality=93)
print('FACADES OK')
