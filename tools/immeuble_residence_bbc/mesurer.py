"""Mesure de la planche de vues de l'immeuble résidentiel.
Source : C:\\Users\\anass\\Pictures\\bbbc38f4-4283-40a6-bca6-7e50feea0c09.png
Objectif : obtenir les proportions normalisées de la façade principale.
"""
import sys, math
from PIL import Image
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')
SRC = r'C:\Users\anass\Pictures\bbbc38f4-4283-40a6-bca6-7e50feea0c09.png'
im = Image.open(SRC)
W, H = im.size
print('planche', W, H)

# La vue de face est le grand rectangle de gauche. On le découpe approximativement :
# d'après l'aperçu, elle occupe le tiers gauche de l'image, du haut jusqu'aux deux-tiers de la hauteur.
face = im.crop((0, 0, W * 0.34, H * 0.72))
face.save(r'C:\Users\anass\AppData\Local\Temp\opencode\immeuble_face_crop.png')
print('face crop', face.size)

a = np.asarray(face.convert('RGBA'), np.int16)
alpha = a[..., 3]
# fond blanc de la planche : on considère opaque partout sauf si vraiment blanc pur
rgb = a[..., :3]
mask = ~((rgb > 240).all(2) & (alpha > 200))
ys, xs = np.nonzero(mask)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
print(' silhouette x %d..%d (%d px)  y %d..%d (%d px)' % (x0, x1, x1-x0, y0, y1, y1-y0))

# hauteur des étages : repérer les bandeaux horizontaux rouges par projection verticale du rouge
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
rouge = (r > 110) & (r < 190) & (g < 90) & (b < 70) & mask
proj_y = rouge.sum(1)
# pics = maxima locaux
seuil = proj_y.max() * 0.15
pics = []
for i in range(2, len(proj_y)-2):
    if proj_y[i] > seuil and proj_y[i] > proj_y[i-1] and proj_y[i] > proj_y[i+1]:
        pics.append(i)
print('bandeaux y approx:', sorted(set(pics)))

# bandes horizontales régulières pour estimer les étages
h_tot = y1 - y0
for i in range(10):
    ya, yb = y0 + i*h_tot//10, y0 + (i+1)*h_tot//10
    band = mask[ya:yb]
    if band.any():
        xs_b = np.nonzero(band.any(0))[0]
        print(' bande %d/10 y %4d..%4d  largeur %d px' % (i+1, ya, yb, xs_b.max()-xs_b.min() if len(xs_b) else 0))
