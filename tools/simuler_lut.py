"""Simule l'effet d'un facteur de saturation de la LUT sur une capture, sans reconstruire le jeu.

On rejoue le gradient de la LUT dans l'espace sRGB et on mesure la chroma Lab resultante,
comparee a celle des frames GTA 6 (chroma 4 a 10).
"""
import numpy as np
from PIL import Image
import sys


def chroma(a):
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722],
                  [0.0193, 0.1192, 0.9505]])
    xyz = lin @ m.T
    ref = np.array([0.9505, 1.0, 1.089])
    t = np.where(xyz / ref > 0.008856, (xyz / ref) ** (1 / 3),
                 7.787 * (xyz / ref) + 16 / 116)
    L = 116 * t[..., 0] - 16
    return np.hypot(500 * (t[..., 0] - t[..., 1]), 200 * (t[..., 1] - t[..., 2])).mean(), L.std()


def grade(r, g, b, sat, contr=1.14, gain=(1.06, 1.00, 0.93), teal=(0.015, 0.030, 0.055)):
    r = (r - 0.5) * contr + 0.5
    g = (g - 0.5) * contr + 0.5
    b = (b - 0.5) * contr + 0.5
    r, g, b = r * gain[0], g * gain[1], b * gain[2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    ombre = np.clip(1.0 - lum * 2.2, 0, 1)
    r, g, b = r + teal[0] * ombre, g + teal[1] * ombre, b + teal[2] * ombre
    gris = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return np.clip(gris + (r - gris) * sat, 0, 1), \
        np.clip(gris + (g - gris) * sat, 0, 1), \
        np.clip(gris + (b - gris) * sat, 0, 1)


chemin = sys.argv[1] if len(sys.argv) > 1 else r'C:\dev\game\resultats_opencode\preuves\jeu_gta6.png'
img = np.asarray(Image.open(chemin).convert('RGB'), dtype=float) / 255.0
c0, s0 = chroma(img)
print('capture          chroma=%5.1f  L*sd=%5.1f' % (c0, s0))
for sat in (1.00, 0.92, 0.85, 0.78, 0.72, 0.65):
    r, g, b = grade(img[..., 0], img[..., 1], img[..., 2], sat)
    c, s = chroma(np.dstack((r, g, b)))
    print('sat %.2f         chroma=%5.1f  L*sd=%5.1f' % (sat, c, s))
for nom in ('sample_00', 'sample_05', 'sample_10', 'sample_15'):
    a = np.asarray(Image.open(r'C:\dev\game\comparaisons\gta6_ref\%s.jpg' % nom).convert('RGB'),
                   dtype=float) / 255.0
    c, s = chroma(a)
    print('gta6 %s        chroma=%5.1f  L*sd=%5.1f' % (nom, c, s))
