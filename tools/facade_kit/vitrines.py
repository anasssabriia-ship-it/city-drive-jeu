"""Vitrines des boutiques (2026-12-03, l'utilisateur : « oui » au vrai verre sur les vitrines) : relève les vitrines sur
les bandes HD du rez-de-chaussée (orthos.py ... <z_rdc> -> rdc_<vue>.png, 150 px/m) : zones sombres / bleutées
(vitrage + intérieur), au moins 0,7 m x 1,2 m, pas de lames horizontales (rideaux métalliques exclus).
    python tools/facade_kit/vitrines.py <dossier kit>   -> <dossier kit>/vitrines.json, controle_vitrines_<vue>.jpg"""
import sys, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
DK = sys.argv[1]; I = json.load(open(DK + '/orthos/orthos_rdc.json')); pxm = I['px_m']; out = {}
for v in ('avant', 'arriere', 'gauche', 'droite'):
    im = Image.open(DK + '/orthos/rdc_%s.png' % v).convert('RGBA'); A = np.asarray(im).astype(float); al = A[..., 3] > 128
    rgb = A[..., :3]; lum = rgb.mean(2); sat = (rgb.max(2) - rgb.min(2)) / 255
    sombre = al & (((lum < 95) & (sat < 0.25)) | ((rgb[..., 2] > rgb[..., 0] + 10) & (lum < 150)))
    sombre = ndi.binary_opening(ndi.binary_closing(sombre, iterations=4), iterations=4)
    lab, n = ndi.label(sombre); H = A.shape[0]; res = []
    for sl in ndi.find_objects(lab):
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop; w, h = (x1 - x0) / pxm, (y1 - y0) / pxm
        if w < 0.7 or h < 1.2 or sombre[y0:y1, x0:x1].mean() < 0.55: continue
        L_ = lum[y0:y1, x0:x1]; lam = np.abs(np.diff(L_, axis=0)).mean() / (np.abs(np.diff(L_, axis=1)).mean() + 1e-6)
        if lam > 1.3: continue                                   # lames horizontales : rideau métallique
        if h > 0.88 * H / pxm: continue                          # toute la hauteur du RDC (terrasse, auvent) : pas une vitrine
        res.append(dict(u0=x0 / pxm, u1=x1 / pxm, z0=(H - y1) / pxm, z1=(H - y0) / pxm))
    out[v] = res
    c = im.convert('RGB'); d = ImageDraw.Draw(c)
    for r in res: d.rectangle([r['u0'] * pxm, H - r['z1'] * pxm, r['u1'] * pxm, H - r['z0'] * pxm], outline=(0, 160, 255), width=6)
    c.resize((c.width // 3, c.height // 3)).save(DK + '/controle_vitrines_%s.jpg' % v, quality=85)
    print(v, len(res), 'vitrines')
json.dump(out, open(DK + '/vitrines.json', 'w'), indent=1)
