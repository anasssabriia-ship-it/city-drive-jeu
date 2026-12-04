"""Bourgogne 4 : empreinte au sol (vue de dessus, h < 6 m en gris, tout en contour) des modèles utilisés + bornes,
façade avant (z = 0) en rouge, x vers la droite -> comparaisons/bourgogne4_20261127/modeles_dessus.jpg
    python tools/bourgogne4/empreintes_modeles.py"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/zone24')); from glb_monde import triangles
M = ['bourgonne/creme_balcons', 'bourgonne/quatre_couleurs', 'bourgonne/beige_climatiseurs', 'bourgonne/zzaim_chawarma', 'bourgonne/pluriel',
     'bourgonne/saham', 'bourgonne/creme_angle', 'bourgonne/blanc_antenne', 'zerktouni/rangee_sans_chantier', 'bourgonne/blanc_vitre']
S = 6; W = 80 * S; im = Image.new('RGB', (W * 5, W * 2), (255, 255, 255)); dr = ImageDraw.Draw(im)
F = ImageFont.truetype('arialbd.ttf', 14)
for k, m in enumerate(M):
    T = triangles(J / 'assets' / (m + '.glb')); P = T.reshape(-1, 3); q = np.percentile(P, [0.2, 99.8], axis=0)
    ox, oy = (k % 5) * W + W // 2, (k // 5) * W + 60
    px = lambda x, z: (ox + x * S - (q[0, 0] + q[1, 0]) / 2 * S, oy - z * S)
    c = T.mean(1)
    for t, cc in zip(T, c):
        col = (150, 150, 150) if t[:, 1].max() < 6 else None
        if np.ptp(t[:, 1]) < 0.3 and abs(t[:, 1].mean() - q[1, 1]) < 40:   # faces horizontales = toits/dalles
            dr.polygon([px(p[0], p[2]) for p in t], fill=(200, 200, 230) if t[:, 1].mean() > 6 else (150, 150, 150))
    dr.line([px(q[0, 0], 0), px(q[1, 0], 0)], fill=(255, 0, 0), width=3)
    dr.text((k % 5 * W + 5, k // 5 * W + 5), '%s\nx %.1f..%.1f  z %.1f..%.1f  h %.1f' % (m.split('/')[1], q[0, 0], q[1, 0], q[0, 2], q[1, 2], q[1, 1]), fill=(0, 0, 0), font=F)
    print(m, q.round(2).tolist())
im.save(J / 'comparaisons/bourgogne4_20261127/modeles_dessus.jpg', quality=88)
