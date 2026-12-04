"""Panneau métallique perforé / grillagé de la clôture modulaire (2026-11-14, planche « clôture modulaire ») : opaque
(le grillage alpha à fil fin disparaissait dans Unreal), mailles en losange sombres sur tôle grise, l'ombre verte de la
haie derrière dans les trous. 512 px = 0,5 m.   python tools/hotel_cloture/panneau_perfore.py"""
import numpy as np
from PIL import Image, ImageFilter
from pathlib import Path
N = 512; y, x = np.mgrid[0:N, 0:N].astype(np.float32)
p = 32.0                                                # maille de ~3 cm
u = (x + y) / p; v = (x - y) / p
d = np.minimum(np.abs(u - np.round(u)), np.abs(v - np.round(v)))   # distance au fil (losanges)
fil = np.clip((.11 - d) / .04, 0, 1)                    # 1 sur le métal
rg = np.random.default_rng(5)
haie = np.array(Image.fromarray((rg.random((16, 16)) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32) / 255
trou = np.stack([26 + 16 * haie, 36 + 24 * haie, 25 + 10 * haie], -1)       # vert sombre de la haie vue au travers
metal = np.array([112, 116, 116], np.float32) * (.92 + .08 * rg.random((N, N, 1)))
img = metal * fil[..., None] + trou * (1 - fil[..., None])
out = Path(__file__).resolve().parents[2] / 'assets/hotel_cloture/tex/panneau_perfore.png'
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)).save(out); print(out)
