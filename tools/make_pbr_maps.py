"""PBR maps for the city's photo textures (the user, 2026-10-23: "GTA-like, not
a beginner's look"): next to each <name>.jpg, written:
  <name>_n.jpg    normal map (OpenGL, +y up), from the picture's luminance
                  (fine relief: a high-pass of it as the height)
  <name>_orm.jpg  r: 1 (no occlusion), g: roughness, b: metalness
and, for the facades (--facade), <name>_c.jpg: the color with the windows
(the near-black panes of the photos) made glass: a grey-blue that reflects
the sky (metalness 1, roughness ~0.1, in the ORM), their frames' recess in
the normal map. src/retexture.js loads them for a surface with pbr: true.

    python3 tools/make_pbr_maps.py [--facade] [--strength s] [--detail d] [--rough lo hi] <name.jpg> ...
"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter

args = sys.argv[1:]
FACADE = '--facade' in args
args = [a for a in args if a != '--facade']
STRENGTH, ROUGH, DETAIL = 2.0, (0.75, 0.95), 1.0
SMOOTH = None
if '--smooth' in args:      # (px the relief is smoothed over; default ~1/300 of the picture)
    i = args.index('--smooth'); SMOOTH = float(args[i + 1]); del args[i:i + 2]
if '--detail' in args:      # (the picture's own relief, 0..1; the facades' panes keep theirs)
    i = args.index('--detail'); DETAIL = float(args[i + 1]); del args[i:i + 2]
if '--strength' in args:
    i = args.index('--strength'); STRENGTH = float(args[i + 1]); del args[i:i + 2]
if '--rough' in args:
    i = args.index('--rough'); ROUGH = (float(args[i + 1]), float(args[i + 2])); del args[i:i + 3]


def blur(a, r):
    return gaussian_filter(np.asarray(a, np.float32), r, mode='wrap')


def normal_from_height(h, strength):
    # (wraps: the textures tile)
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    nx, ny, nz = -dx * strength * 50, dy * strength * 50, np.ones_like(h)
    L = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / L, ny / L, nz / L], -1)


for path in args:
    base = path[:-4]
    rgb = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    H, W = lum.shape
    # height: the luminance's detail (high-pass), darker = deeper (joints, cracks, pores)
    r = max(2.0, min(H, W) / 96)
    h = lum - blur(lum, r)
    h = np.clip(h / (np.abs(h).std() * 3 + 1e-6), -1, 1) * DETAIL
    rough = ROUGH[0] + (ROUGH[1] - ROUGH[0]) * np.clip(1 - (lum - lum.min()) / (np.ptp(lum) + 1e-6), 0, 1)
    metal = np.zeros_like(lum)
    color = rgb
    if FACADE:
        # the panes: near-black, little color (the photos' windows), grown a pixel
        sat = rgb.max(-1) - rgb.min(-1)
        pane = ((lum < 0.09) & (sat < 0.08)).astype(np.float32)
        pane = np.asarray(Image.fromarray((pane * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3)), np.float32) / 255
        soft = np.clip(blur(pane, 1.0) * 1.4, 0, 1)
        # glass: a dark grey-blue with a soft vertical gradient (the sky's light on it), a few panes
        # darker or lighter (blinds, curtains, open windows)
        yy = np.linspace(0, 1, H)[:, None]
        cells = np.asarray(Image.fromarray((np.random.default_rng(5).random((max(1, H // 24), max(1, W // 24))) * 255).astype(np.uint8)).resize((W, H), Image.NEAREST), np.float32) / 255
        glass = np.stack([0.20 + 0.05 * yy, 0.25 + 0.05 * yy, 0.30 + 0.05 * yy], -1) * (0.8 + 0.4 * cells[..., None])
        color = rgb * (1 - soft[..., None]) + glass * soft[..., None]
        rough = rough * (1 - soft) + 0.08 * soft
        metal = 0.85 * soft
        # the panes set back in their frames: the height drops into them
        h = h * (1 - soft) - 0.9 * blur(pane, 1.5)
    # (smoothed over ~1/300 of the picture: shapes, not its pixels' noise)
    n = normal_from_height(blur(h, SMOOTH or max(1.0, W / 300)), STRENGTH)
    Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(base + '_n.jpg', quality=92)
    orm = np.stack([np.ones_like(lum), rough, metal], -1)
    Image.fromarray((np.clip(orm, 0, 1) * 255).astype(np.uint8)).save(base + '_orm.jpg', quality=92)
    if FACADE:
        Image.fromarray((np.clip(color, 0, 1) * 255).astype(np.uint8)).save(base + '_c.jpg', quality=92)
    print(os.path.basename(path), W, 'x', H, 'panes %.0f %%' % (100 * metal.mean() / 0.85) if FACADE else '')
