"""Cherche les facteurs de saturation (global + cible sur les verts) qui rapprochent
notre rendu de la chroma des frames GTA 6, en rejouant la LUT sur une capture."""
import numpy as np
from PIL import Image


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


def teinte(r, g, b):
    """Teinte en degres (0=rouge, 120=vert, 240=bleu), comme colorsys mais vectorise."""
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    d = mx - mn
    with np.errstate(invalid='ignore', divide='ignore'):
        hr = ((g - b) / d) % 6
        hg = (b - r) / d + 2
        hb = (r - g) / d + 4
    h = np.where(mx == r, hr, np.where(mx == g, hg, hb)) * 60.0
    return np.where(d > 1e-6, h, np.nan)


def grade(img, sat, vert, contr=1.14, gain=(1.06, 1.00, 0.93), teal=(0.015, 0.030, 0.055)):
    r = (img[..., 0] - 0.5) * contr + 0.5
    g = (img[..., 1] - 0.5) * contr + 0.5
    b = (img[..., 2] - 0.5) * contr + 0.5
    r, g, b = r * gain[0], g * gain[1], b * gain[2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    ombre = np.clip(1.0 - lum * 2.2, 0, 1)
    r, g, b = r + teal[0] * ombre, g + teal[1] * ombre, b + teal[2] * ombre
    h = teinte(np.clip(r, 0, 1), np.clip(g, 0, 1), np.clip(b, 0, 1))
    # campanule de reduction autour du vert-jaune de la pelouse (60 a 170 degres)
    pres = np.clip(1.0 - (np.nan_to_num(h, nan=0.0) - 115.0) / 55.0, 0, 1) ** 2
    s = sat + (vert - sat) * pres
    gris = 0.2126 * r + 0.7152 * g + 0.0722 * b
    out = np.dstack([np.clip(gris + (c - gris) * s, 0, 1) for c in (r, g, b)])
    return out


img = np.asarray(Image.open(r'C:\dev\game\resultats_opencode\preuves\jeu_gta6.png').convert('RGB'),
                 dtype=float) / 255.0
print('capture sans LUT        chroma=%5.1f  L*sd=%5.1f' % chroma(img))
for sat in (0.90, 0.82, 0.75):
    for vert in (0.90, 0.70, 0.55, 0.40):
        out = grade(img, sat, vert)
        c, s = chroma(out)
        print('global %.2f  verts %.2f  -> chroma=%5.1f  L*sd=%5.1f' % (sat, vert, c, s))
