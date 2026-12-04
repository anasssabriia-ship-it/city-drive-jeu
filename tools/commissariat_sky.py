"""Puts an overcast sky (grey clouds, darker at the top, as in the user's picture)
behind a render of tools/build_commissariat.py made with a transparent film.

    python3 tools/commissariat_sky.py <render.png>
"""
import sys
import numpy as np
from PIL import Image

path = sys.argv[1]
im = Image.open(path).convert('RGBA'); w, h = im.size
yy = np.linspace(0, 1, h)[:, None, None]
rng = np.random.default_rng(2)
n = np.asarray(Image.fromarray((rng.random((9, 16)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32)[..., None] / 255
sky = (np.array([100, 99, 100]) + 55 * yy + 30 * (n - 0.5)).clip(0, 255)
bg = Image.fromarray(np.broadcast_to(sky, (h, w, 3)).astype(np.uint8)).convert('RGBA')
bg.alpha_composite(im)
bg.convert('RGB').save(path)
