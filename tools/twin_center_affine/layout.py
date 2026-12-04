"""Twin Center refait au kit de façades (2026-12-03, l'utilisateur : « le twin center n'est pas bien fait, corrige ça »).
Relève les ouvertures sur la photo (verre = bleu sombre, composantes connexes), normalisées 0..1 sur la face avant de chaque
tour (u de gauche à droite, z du sol au sommet) ; triangles du haut de la tour gauche ; bandeau violet « ibwi » de la tour
droite (image tirée de tour_d.jpg). -> assets/twin_center_affine/layout.json, bandeau_ibwi.jpg
    python tools/twin_center_affine/layout.py"""
import json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
D = 'C:/dev/game/assets/twin_center_affine/'
im = np.asarray(Image.open(D + 'reference.png').convert('RGB')).astype(int)
Y0, Y1 = 117, 1434
out = {}
for nom, (x0, x1) in (('G', (80, 444)), ('D', (628, 1008))):
    a = im[Y0:Y1, x0:x1]; lum = a.mean(2); verre = (lum < 150) & (a[..., 2] > a[..., 0] + 5)
    verre = ndi.binary_opening(ndi.binary_closing(verre, iterations=2), iterations=1)
    lab, n = ndi.label(verre); B = [(s[1].start, s[0].start, s[1].stop, s[0].stop) for s in ndi.find_objects(lab)]
    B = [b for b in B if b[2] - b[0] > 8 and b[3] - b[1] > 8]
    B = [b for b in B if not any(c != b and c[0] <= b[0] and c[1] <= b[1] and c[2] >= b[2] and c[3] >= b[3] for c in B)]
    W, H = x1 - x0, Y1 - Y0; f = []
    for (bx0, by0, bx1, by1) in B:
        r = dict(u0=bx0 / W, u1=bx1 / W, z0=1 - by1 / H, z1=1 - by0 / H)
        if nom == 'G' and by1 < 45: r['triangle'] = True
        if nom == 'D' and by0 < 60: continue                       # rien sous le bandeau violet
        f.append(r)
    out[nom] = dict(fenetres=f)
    print(nom, len(f), 'ouvertures')
out['D']['bande'] = 1 - 60 / (Y1 - Y0)                            # bas du bandeau violet (0..1)
b = Image.open(D + 'tour_d.jpg'); b.crop((0, 0, b.width, int(b.height * 58 / (Y1 - Y0)))).save(D + 'bandeau_ibwi.jpg', quality=92)
json.dump(out, open(D + 'layout.json', 'w'), indent=1)
