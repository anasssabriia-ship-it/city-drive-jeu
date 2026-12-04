"""Génère une LUT 32x32x32 (strip 1024x32) pour un étalonnage teal-orange type GTA 6."""
import numpy as np
import os
import sys
from PIL import Image

N = 32
SAT = float(sys.argv[1]) if len(sys.argv) > 1 else 0.82   # saturation globale
SAT_VERTS = float(sys.argv[2]) if len(sys.argv) > 2 else 0.55  # saturation ciblee sur les verts
out = r'C:\dev\game\assets\postprocess'
os.makedirs(out, exist_ok=True)

def clip(v):
    return max(0.0, min(1.0, v))

def teinte(r, g, b):
    """Teinte en degres (0 rouge, 120 vert, 240 bleu)."""
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d < 1e-6:
        return None
    if mx == r:
        h = ((g - b) / d) % 6
    elif mx == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return h * 60.0

def grade(r, g, b):
    # contraste autour du gris moyen
    r = (r - 0.5) * 1.14 + 0.5
    g = (g - 0.5) * 1.14 + 0.5
    b = (b - 0.5) * 1.14 + 0.5
    # gain chaud sur les hautes lumières
    r *= 1.06
    g *= 1.00
    b *= 0.93
    # ombres teal
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    ombre = max(0.0, 1.0 - luma * 2.2)
    r += 0.015 * ombre
    g += 0.030 * ombre
    b += 0.055 * ombre
    # saturation : globale + cible sur les verts (pelouse trop saturée face aux références GTA 6)
    h = teinte(clip(r), clip(g), clip(b))
    sat = SAT
    if h is not None:
        proche = max(0.0, min(1.0, 1.0 - abs(h - 115.0) / 55.0)) ** 2
        sat = SAT + (SAT_VERTS - SAT) * proche
    gris = 0.2126 * r + 0.7152 * g + 0.0722 * b
    r = gris + (r - gris) * sat
    g = gris + (g - gris) * sat
    b = gris + (b - gris) * sat
    return clip(r), clip(g), clip(b)

lut = np.zeros((N, N * N, 3), dtype=np.uint8)
for z in range(N):
    for y in range(N):
        for x in range(N):
            r = x / (N - 1)
            g = y / (N - 1)
            b = z / (N - 1)
            rr, gg, bb = grade(r, g, b)
            lut[y, z * N + x] = [int(round(rr * 255)), int(round(gg * 255)), int(round(bb * 255))]

p = sys.argv[3] if len(sys.argv) > 3 else os.path.join(out, 'T_LUT_GTA6.png')
Image.fromarray(lut, 'RGB').save(p)
print('OK', p, lut.shape, '| SAT', SAT, 'SAT_VERTS', SAT_VERTS)
