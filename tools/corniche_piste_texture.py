"""La piste (chemin sinueux et bandes en travers) de la promenade de la corniche d'Aïn Diab : sa texture
assets/models9/corniche/ocre.jpg recolorée d'après l'image de l'utilisateur (2026-11-08,
~/Images/Captures d'écran/2026-11-08_20-46.png : béton beige rosé, fines taches sombres) : le grain de l'ancienne
texture (assets/old/corniche_piste_20261108/ocre.jpg) gardé, atténué, autour de la couleur mesurée sur son image.
    python3 tools/corniche_piste_texture.py   (puis les deux build_corniche_ain_diab.py)"""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
o = np.asarray(Image.open('assets/old/corniche_piste_20261108/ocre.jpg').convert('RGB')).astype(float)
lum = o.mean(-1, keepdims=True)
TARGET = np.array([178.0, 157.0, 143.0])            # (mesuré : 174.5, 154.1, 141.1 sur la piste de son image)
out = TARGET + (lum - lum.mean()) * 0.55
rng = np.random.default_rng(3); h, w = o.shape[:2]
spk = gaussian_filter(rng.random((h, w)), 1.0); spk = (spk < np.quantile(spk, 0.012))[..., None]   # (fines taches)
out = np.where(spk, out * 0.82, out)
out += gaussian_filter(rng.normal(0, 4, (h, w)), 18, mode='wrap')[..., None]
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save('assets/models9/corniche/ocre.jpg', quality=92)
print('ocre.jpg', out.reshape(-1, 3).mean(0).round(1))
