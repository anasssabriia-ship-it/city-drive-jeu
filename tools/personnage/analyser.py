import numpy as np, colorsys
from PIL import Image
from glb_lire import lire, rasteriser
m = lire('C:/dev/game/assets/characters/morocco/morocco_tissu.glb')['model']
D = np.asarray(Image.open('tex/texture_diffuse.jpg').convert('RGB')).astype(np.float32) / 255
H, W = D.shape[:2]
import os
if os.path.exists('raster.npz'):
    z = np.load('raster.npz'); pos, nor, tri = z['pos'], z['nor'], z['tri']
else:
    pos, nor, tri = rasteriser(m['P'], m['N'], m['UV'], m['I'], W, H)
np.savez_compressed('raster.npz', pos=pos, nor=nor, tri=tri)

hsv = np.asarray(Image.open('tex/texture_diffuse.jpg').convert('HSV')).astype(np.float32) / 255
y = pos[..., 1]; occ = tri >= 0
print('occupation', occ.mean())
for nom, sel in [('tete', occ & (y > 1.55)), ('bras', occ & (np.abs(pos[..., 0]) > 0.2) & (y > 0.9) & (y < 1.45))]:
    h = hsv[sel]; c = D[sel]
    print(nom, sel.sum())
    for lo, hi in [(0, .05), (.05, .1), (.1, .15), (.15, .5), (.5, 1.01)]:
        s = (h[:, 0] >= lo) & (h[:, 0] < hi)
        print('  teinte %.2f-%.2f n=%d sat=%.2f val=%.2f rgb=%s' % (lo, hi, s.sum(), h[s, 1].mean() if s.any() else 0, h[s, 2].mean() if s.any() else 0, (c[s].mean(0) * 255).round() if s.any() else ''))
