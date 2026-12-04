"""Mesure de la planche de vues du deuxième immeuble résidentiel.
Source : C:\\Users\\anass\\Pictures\\6e853269-12a6-46e6-ad26-428f59071217.png
"""
import sys
from PIL import Image
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')
SRC = r'C:\Users\anass\Pictures\6e853269-12a6-46e6-ad26-428f59071217.png'
im = Image.open(SRC)
W, H = im.size
print('planche', W, H)

# La vue de face est le grand rectangle de gauche, occupant ~la moitié gauche et ~2/3 de la hauteur
face = im.crop((0, 0, W * 0.50, H * 0.65))
face.save(r'C:\Users\anass\AppData\Local\Temp\opencode\immeuble2_face_crop.png')
print('face crop', face.size)

a = np.asarray(face.convert('RGBA'), np.int16)
rgb, alpha = a[..., :3], a[..., 3]
mask = ~((rgb > 240).all(2) & (alpha > 200))
ys, xs = np.nonzero(mask)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
print(' silhouette x %d..%d (%d px)  y %d..%d (%d px)' % (x0, x1, x1-x0, y0, y1, y1-y0))

h_tot = y1 - y0
for i in range(10):
    ya, yb = y0 + i*h_tot//10, y0 + (i+1)*h_tot//10
    band = mask[ya:yb]
    if band.any():
        xs_b = np.nonzero(band.any(0))[0]
        print(' bande %d/10 y %4d..%4d  largeur %d px' % (i+1, ya, yb, xs_b.max()-xs_b.min() if len(xs_b) else 0))
