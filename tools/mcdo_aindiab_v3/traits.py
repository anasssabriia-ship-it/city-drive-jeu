"""Les traits de couleur de l'utilisateur (annotations.png, sa capture du 2026-11-09 de ma vue de dessus
comparaisons/mcdo_aindiab_haut_20261109/1_dessus.jpg : caméra œil (X+.1, 95, Z+.1) -> (X, 0, Z), fov 60°, 1600x900,
affichée en 1640x921) ramenés au sol en coordonnées monde (x, z) -> traits.json.
    python3 tools/mcdo_aindiab_v3/traits.py"""
import json, numpy as np
from pathlib import Path
from PIL import Image
D = Path(__file__).parent
X, Z = -4150, 963
eye = np.array([X + .1, 95, Z + .1]); c = np.array([X, 0, Z]); up = np.array([0, 1, 0.])
f = c - eye; f /= np.linalg.norm(f); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
foc = 450 / np.tan(np.radians(30)); s = 1640 / 1600
def sol(px, py, y=0.0):
    """pixel -> point du plan y (rayon depuis l'œil)"""
    a = (px / s - 800) / foc; b = -(py / s - 450) / foc
    d = f + a * r + b * u
    t = (y - eye[1]) / d[1]; p = eye + t * d
    return [round(float(p[0]), 2), round(float(p[2]), 2)]
A = np.array(Image.open(D / 'annotations.png').convert('RGB')).astype(int); R_, G_, B_ = A[..., 0], A[..., 1], A[..., 2]
M = {'vert': (G_ > 95) & (R_ < 50) & (B_ < 50) & (G_ - R_ > 70),
     'mauve': (R_ > 100) & (B_ > 100) & (G_ < 60) & (abs(R_ - B_) < 60) & (R_ < 190),
     'bleu': (B_ > 180) & (R_ < 60) & (G_ < 80),
     'rouge': (R_ > 200) & (G_ < 50) & (B_ < 50),
     'jaune': (R_ > 220) & (G_ > 220) & (B_ < 60),
     'cyan': (G_ > 200) & (B_ > 200) & (R_ < 90),
     'rose': (R_ > 200) & (B_ > 200) & (G_ < 90)}
out = {}
for k, m in M.items():
    ys, xs = np.nonzero(m)
    out[k] = {'pix': np.c_[xs, ys][::3].tolist()}
    out[k]['monde'] = [sol(x, y) for x, y in out[k]['pix']]
    print(k, m.sum(), 'pixels')
json.dump(out, open(D / 'traits.json', 'w'))
v = np.zeros_like(A); col = {'vert': (0, 255, 0), 'mauve': (200, 0, 200), 'bleu': (0, 0, 255), 'rouge': (255, 0, 0), 'jaune': (255, 255, 0), 'cyan': (0, 255, 255), 'rose': (255, 100, 200)}
for k, m in M.items(): v[m] = col[k]
Image.fromarray(v.astype(np.uint8)).save('/tmp/claude-1000/-home-videtics/dec12a08-cde9-4cae-a3d6-9248425184eb/scratchpad/masques.png')
