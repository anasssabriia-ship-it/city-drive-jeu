"""Cuts the two Wydad graffiti out of the user's photos (tools/reality/sources/
tag_8mai_1937.jpeg, tag_wydad.jpeg): the paint kept, the photographed wall
behind made transparent (saturated or dark paint, holes inside filled).

    python3 tools/touche_claude/zone_mosquee/prep_tags.py
"""
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'tools/reality/sources'
OUT = ROOT / 'assets/zone_mosquee'


def cut(name, crop, out, close=7, hole=.03):
    im = cv2.imread(str(SRC / name))
    x0, y0, x1, y1 = crop
    im = im[y0:y1, x0:x1]
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
    s, v = hsv[..., 1] / 255, hsv[..., 2] / 255
    red = (s > .45) & (v > .3)
    dark = (v < .2)
    # white outlines and fills count only right next to the red paint
    near = cv2.dilate(red.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0
    white = (v > .75) & (s < .25) & near
    m = (red | (dark & near) | white).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
    h, w = m.shape
    # small holes inside the paint filled (letter counters), large ones (the wall) kept
    n, lab, st, _ = cv2.connectedComponentsWithStats(255 - m)
    for i in range(1, n):
        x, y, bw, bh, a = st[i]
        if a < hole * h * w and x > 0 and y > 0 and x + bw < w and y + bh < h: m[lab == i] = 255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i, 4] > 0.01 * h * w: keep[lab == i] = 255
    a = cv2.GaussianBlur(keep, (0, 0), 1.2)
    rgba = np.dstack([im, a])
    scale = 1024 / max(h, w)
    rgba = cv2.resize(rgba, (int(w * scale) // 4 * 4, int(h * scale) // 4 * 4), interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(str(OUT / out), rgba)
    print(out, rgba.shape)


def mural(name, crop, out):
    """A painted panel covering its wall: the whole crop, its edges sprayed
    (ragged, soft), the concrete above the red band transparent."""
    im = cv2.imread(str(SRC / name))
    x0, y0, x1, y1 = crop
    im = im[y0:y1, x0:x1]
    h, w = im.shape[:2]
    rng = np.random.default_rng(5)
    edge = np.minimum(np.minimum(np.arange(w)[None, :], w - 1 - np.arange(w)[None, :]),
                      np.minimum(np.arange(h)[:, None], h - 1 - np.arange(h)[:, None])).astype(np.float32)
    ragged = cv2.GaussianBlur(rng.random((h, w)).astype(np.float32), (0, 0), 3) * 18
    a = np.clip((edge - ragged) / 4, 0, 1)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
    concrete = (hsv[..., 1] < 60) & (hsv[..., 2] > 70) & (hsv[..., 2] < 200) & (np.arange(h)[:, None] < h * .2)
    a[cv2.dilate(concrete.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
    a = cv2.GaussianBlur(a, (0, 0), 1.0)
    rgba = np.dstack([im, np.uint8(a * 255)])
    scale = 1024 / max(h, w)
    rgba = cv2.resize(rgba, (int(w * scale) // 4 * 4, int(h * scale) // 4 * 4), interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(str(OUT / out), rgba)
    print(out, rgba.shape)


OUT.mkdir(parents=True, exist_ok=True)
cut('tag_8mai_1937.jpeg', (10, 70, 352, 385), 'tag_8mai.png')       # without the logos and the bushes
mural('tag_wydad.jpeg', (0, 92, 453, 360), 'tag_wydad.png')
