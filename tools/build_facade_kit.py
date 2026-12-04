"""Moroccan facade kit for the city's box buildings (step 4 of the look plan,
2026-10-24): pieces cut from straight-on views of the Hi3D scans
(tools/scan_facade_views.py), replacing the Korean / New York photos of
assets/textures/v2.

Usage: python3 tools/build_facade_kit.py <views_dir> <out_dir>
  views_dir: <scan>/<side>.png per scan (~/.cache/facade_views)
  out_dir:   assets/textures/v3 -> <name>.jpg + kit.json (as v2's kit.json)

Pieces (PIECES below, rectangles in fractions of the view):
  upper: n floors; the floor height is found again from the picture (row
         profile autocorrelation) so the piece repeats floor after floor;
         a floor is FLOOR m
  ground: the ground floor band, GROUND m high
Both wrap left-right (and uppers top-bottom) by cross-fading their edges.
"""
import sys, os, json
import numpy as np
from PIL import Image

FLOOR = 3.2       # m per upper floor (as src/main.js)
GROUND = 4.2      # m, ground floor
FADE = 0.06       # share of the width (height) cross-faded at the wrap
MAX_W = 2048

# name: (scan/side, kind, [x0, y0, x1, y1], floors)
PIECES = {
    'maroc_arcs': ('s8/front', 'upper', [0.548, 0.185, 0.988, 0.49], 2),
    'maroc_arcs_g': ('s8/front', 'upper', [0.012, 0.185, 0.275, 0.49], 2),
    'cafe_beige': ('s3/front', 'upper', [0.115, 0.095, 0.885, 0.48], 2),
    'mixte_rose': ('s4/front', 'upper', [0.012, 0.175, 0.455, 0.40], 2),
    'mixte_arcs': ('s4/front', 'upper', [0.465, 0.07, 0.985, 0.29], 2),
    'coursives': ('s5/left', 'upper', [0.25, 0.30, 0.758, 0.63], 2),
    't_moderne': ('s7/front', 'tower', [0.075, 0.165, 0.465, 0.385], 2),
    'g_cafe': ('s3/front', 'ground', [0.065, 0.685, 0.935, 0.985], 0),
    'g_rideaux': ('s10/front', 'ground', [0.565, 0.82, 0.77, 0.985], 0),
    'g_vitrines': ('s10/front', 'ground', [0.775, 0.82, 0.95, 0.985], 0),
    'g_volets_bleus': ('s3/back', 'ground', [0.065, 0.665, 0.935, 0.975], 0),
    'g_rose': ('s9/back', 'ground', [0.10, 0.825, 0.89, 0.975], 0),
    'g_portes': ('s3/left', 'ground', [0.065, 0.715, 0.455, 0.985], 0),
    'g_grilles': ('s8/front', 'ground', [0.55, 0.80, 0.985, 0.99], 0),
}


def load(views, view):
    im = Image.open(os.path.join(views, view + '.png')).convert('RGBA')
    bg = Image.new('RGBA', im.size, (235, 232, 225, 255))
    return np.asarray(Image.alpha_composite(bg, im).convert('RGB'), np.float32)


def floor_period(a, guess):
    """Floor height in px: the row profile's autocorrelation peak near guess."""
    g = np.abs(np.diff(a.mean(axis=2), axis=0)).mean(axis=1)
    g = g - g.mean()
    ac = np.correlate(g, g, 'full')[len(g) - 1:]
    lo, hi = int(guess * 0.75), min(len(ac) - 1, int(guess * 1.3))
    return lo + int(np.argmax(ac[lo:hi]))


def wrap(a, axis, n):
    """Cross-fades the last n px into the first ones and drops them."""
    a = np.moveaxis(a, axis, 0)
    w = np.linspace(0, 1, n, dtype=np.float32)[:, None, None]
    head = a[:n] * w + a[-n:] * (1 - w)
    out = np.concatenate([head, a[n:-n]], axis=0)
    return np.moveaxis(out, 0, axis)


views, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
kit = {'ground': [], 'upper': [], 'tower': []}
for name, (view, kind, (x0, y0, x1, y1), floors) in PIECES.items():
    full = load(views, view)
    H, W = full.shape[:2]
    X0, X1, Y0 = int(x0 * W), int(x1 * W), int(y0 * H)
    if kind in ('upper', 'tower'):
        guess = (y1 - y0) * H / floors
        p = floor_period(full[Y0:Y0 + int(guess * floors * 1.6), X0:X1], guess)
        fade = int(p * FADE)
        a = full[Y0:Y0 + p * floors + fade, X0:X1]
        fx = int((X1 - X0) * FADE)
        a = wrap(wrap(a, 1, fx), 0, fade)
        size = [round(a.shape[1] / p * FLOOR, 2), FLOOR * floors]
    else:
        a = full[Y0:int(y1 * H), X0:X1]
        fx = int((X1 - X0) * FADE)
        a = wrap(a, 1, fx)
        size = [round(a.shape[1] / a.shape[0] * GROUND, 2), GROUND]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if im.width > MAX_W:
        im = im.resize((MAX_W, round(im.height * MAX_W / im.width)), Image.LANCZOS)
    im.save(os.path.join(out, name + '.jpg'), quality=90)
    kit[{'ground': 'ground', 'upper': 'upper', 'tower': 'tower'}[kind]].append({'file': name + '.jpg', 'size': size})
    print(name, im.size, size)
json.dump(kit, open(os.path.join(out, 'kit.json'), 'w'), indent=1)
