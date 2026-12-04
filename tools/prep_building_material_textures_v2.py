"""Create small tile textures for only the procedural EuroLUX and Suisse GLBs."""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/image_models_20261025/buildings_3d_v2/material_textures'
SIZE = 384


def noise(seed, scale=24, amplitude=1.0):
    rng = np.random.default_rng(seed)
    small = rng.normal(0, 1, (scale, scale)).astype(np.float32)
    coarse = Image.fromarray(np.uint8(np.clip(small * 32 + 128, 0, 255))).resize((SIZE, SIZE), Image.Resampling.BICUBIC)
    coarse = (np.asarray(coarse, dtype=np.float32) - 128) / 32
    fine = rng.normal(0, 1, (SIZE, SIZE)).astype(np.float32)
    return coarse * amplitude + fine * amplitude * .3


def plaster(name, color, seed, strength=1.0):
    grain = noise(seed, 32, 2.2 * strength)
    broad = noise(seed + 100, 18, 1.5 * strength)
    rgb = np.empty((SIZE, SIZE, 3), dtype=np.float32)
    for c, amount in enumerate((1.0, .92, .78)):
        rgb[:, :, c] = color[c] + (grain + broad) * amount
    Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(OUT / name, quality=92, optimize=True)


def glass(name, bottom, mid, highlight, seed):
    rng = np.random.default_rng(seed)
    y = np.linspace(0, 1, SIZE, dtype=np.float32)[:, None]
    stops = np.array([0.0, .48, .82, 1.0], dtype=np.float32)
    colors = np.array([bottom, mid, highlight, mid], dtype=np.float32)
    grad = np.stack([np.interp(y[:, 0], stops, colors[:, c]) for c in range(3)], axis=1)
    yy = np.linspace(0, 1, SIZE, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, SIZE, dtype=np.float32)[None, :]
    # A broad sky reflection and restrained vertical reflections, inspired by the
    # blue-grey windows in the reference photos; no baked edges or shadows.
    band = np.exp(-((yy - .73) / .12) ** 2) * .22
    streaks = (np.exp(-((xx - .20) / .035) ** 2) * .08 +
               np.exp(-((xx - .68) / .06) ** 2) * .06)
    noise_layer = rng.normal(0, 1.8, (SIZE, SIZE)).astype(np.float32)
    rgb = np.broadcast_to(grad[:, None, :], (SIZE, SIZE, 3)).copy()
    rgb += (band + streaks)[:, :, None] * np.array([65, 78, 86], dtype=np.float32)
    rgb += noise_layer[:, :, None] * np.array([.65, .85, 1.0], dtype=np.float32)
    Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(OUT / name, quality=93, optimize=True)


def brushed(name, color, seed):
    rng = np.random.default_rng(seed)
    # Fine horizontal anisotropic variation reads as satin-finished aluminium.
    row = rng.normal(0, 5.0, (SIZE, 1, 1)).astype(np.float32)
    grain = rng.normal(0, 1.2, (SIZE, SIZE, 1)).astype(np.float32)
    rgb = np.broadcast_to(np.array(color, dtype=np.float32), (SIZE, SIZE, 3)).copy()
    rgb += row + grain
    Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(OUT / name, quality=92, optimize=True)


OUT.mkdir(parents=True, exist_ok=True)
plaster('eurolux_enduit.jpg', (222, 224, 220), 22)
plaster('eurolux_beton.jpg', (205, 210, 211), 44, .75)
glass('eurolux_vitrage.jpg', (32, 48, 61), (76, 104, 120), (131, 161, 173), 73)
brushed('eurolux_aluminium.jpg', (150, 162, 166), 91)
plaster('suisse_enduit.jpg', (235, 231, 219), 117)
glass('suisse_vitrage.jpg', (23, 36, 51), (54, 78, 95), (121, 151, 165), 139)
print('TEXTURES', *sorted(str(p) for p in OUT.glob('*.jpg')), sep='\n')
