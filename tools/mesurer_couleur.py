# Compare la colorimétrie de nos captures a celle des frames GTA 6 (chroma Lab + contraste).
import numpy as np
import os
import glob
from PIL import Image


def stats(path):
    a = np.asarray(Image.open(path).convert('RGB'), dtype=float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722],
                  [0.0193, 0.1192, 0.9505]])
    xyz = lin @ m.T
    t = np.where(xyz / [0.9505, 1.0, 1.089] > 0.008856,
                 (xyz / [0.9505, 1.0, 1.089]) ** (1 / 3),
                 7.787 * (xyz / [0.9505, 1.0, 1.089]) + 16 / 116)
    L = 116 * t[..., 0] - 16
    A = 500 * (t[..., 0] - t[..., 1])
    B = 200 * (t[..., 1] - t[..., 2])
    return np.hypot(A, B).mean(), L.std(), L.mean()


fichiers = sorted(glob.glob(r'C:\dev\game\resultats_opencode\preuves\*.png'))
fichiers += sorted(glob.glob(r'C:\dev\game\comparaisons\gta6_ref\sample_*.jpg'))
for p in fichiers:
    c, sd, lm = stats(p)
    print('%-46s chroma=%5.1f  L*sd=%5.1f  L*=%5.1f' % (os.path.basename(p), c, sd, lm))
