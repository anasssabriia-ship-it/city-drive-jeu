"""Textures of the classical two-floor building (tools/build_immeuble_classique.py),
from the user's picture tools/reality/sources/models6/immeuble_classique.jpeg
(2400 x 1792), and drawn where the picture has no clean piece:
  - plaster.jpg: the weathered cream render (the picture's wall colour, drawn
    stains, streaks and grime);
  - window.jpg: a window's glass and curtains (the picture's, straightened);
  - door.jpg: the arched entrance door (the picture's, straightened);
  - capital.jpg: a column's capital (the picture's, straightened);
  - brick.jpg: the basement's beige brick band (drawn);
  - railing.png, fence.png, gate.png: the wrought iron (drawn, cut-out):
    the balconies' scrolls round an oval medallion, the low fence's frames with
    their diagonals and medallion, the gate's bars.

    python3 tools/prep_immeuble_classique_tex.py
"""
import os
import numpy as np
import cv2

SRC = 'tools/reality/sources/models6/immeuble_classique.jpeg'
OUT = 'assets/models6/immeuble_classique'
os.makedirs(OUT, exist_ok=True)
im = cv2.imread(SRC)
rng = np.random.default_rng(5)


def warp(quad, w, h):
    M = cv2.getPerspectiveTransform(np.float32(quad), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(im, M, (w, h), flags=cv2.INTER_CUBIC)


def save(name, img, q=90):
    cv2.imwrite(os.path.join(OUT, name), img, [cv2.IMWRITE_JPEG_QUALITY, q] if name.endswith('.jpg') else [])


# --- plaster: the picture's own weathered render (its blind side wall: stains and dark streaks),
# its light levels kept, its colour brought to the lit front's cream; ~2 m x 5 m, seamless across
side = warp([(250, 600), (372, 620), (372, 1260), (250, 1262)], 256, 1280).astype(np.float32)
lum = side.mean(2)
lum = lum - cv2.GaussianBlur(lum, (0, 0), 60) + lum.mean()          # (the wall's shading gradient out)
rel = lum / lum.mean()
rel = 1 + (cv2.GaussianBlur(rel, (0, 0), 2.5) - 1) * 0.6            # (softened: the lit front shows them lighter)
# a square tile (3 m x 3 m in the model): the strip (~1.1 m x 5 m) side by side, mirrored, shifted
# up and down so the streaks don't line up, its top 1024 rows
strips = [rel, rel[:, ::-1], np.roll(rel, 420, 0), np.roll(rel, 820, 0)[:, ::-1]]
tile = np.concatenate(strips, 1)[:1024]
tile = cv2.resize(tile, (1024, 1024))
cream = np.array([218, 226, 230], np.float32)                         # (BGR) #e6e2da: the picture's lit greyish white
col = tile[..., None] * cream
save('plaster.jpg', np.clip(col, 0, 255).astype(np.uint8))

# --- the window: glass and curtains (the upper centre window), stretched to a full window ----------------
glass = warp([(1445, 548), (1652, 556), (1652, 712), (1445, 702)], 512, 384)
low = cv2.flip(glass, 0)
win = np.concatenate([glass, low[: 256]], 0)
win = cv2.resize(win, (512, 768))
# its frame: a dark mullion in the middle, a transom near the top
win[:, 250:262] = (38, 40, 44)
win[:10] = win[-10:] = (38, 40, 44); win[:, :10] = win[:, -10:] = (38, 40, 44)
save('window.jpg', win)

# --- the arched door ----------------------------------------------------------------------------------
save('door.jpg', warp([(1402, 948), (1570, 952), (1570, 1300), (1402, 1300)], 512, 1024))

# --- the capital --------------------------------------------------------------------------------------
save('capital.jpg', warp([(1336, 882), (1412, 882), (1408, 922), (1340, 922)], 512, 256))

# --- bricks of the basement: beige, mortar lines --------------------------------------------------------
B = np.zeros((256, 512, 3), np.float32)
for r in range(8):
    off = 32 if r % 2 else 0
    for c in range(-1, 9):
        x0, y0 = c * 64 + off, r * 32
        tone = np.array([150, 178, 196], np.float32) * rng.uniform(0.85, 1.08)
        B[y0 + 2:y0 + 30, max(0, x0 + 2):min(512, x0 + 62)] = tone
B[B.sum(2) == 0] = (175, 190, 200)
B *= (1 + 0.05 * rng.normal(0, 1, (256, 512)))[..., None]
save('brick.jpg', np.clip(B, 0, 255).astype(np.uint8))

# --- wrought iron, drawn (BGRA, transparent background) ------------------------------------------------------
IRON = (34, 38, 44)


def canvas(w, h):
    return np.zeros((h, w, 4), np.uint8)


def line(c, p, q, t):
    cv2.line(c, tuple(map(int, p)), tuple(map(int, q)), (*IRON, 255), t, cv2.LINE_AA)


def ellipse(c, ctr, ax, t, a0=0, a1=360, ang=0):
    cv2.ellipse(c, tuple(map(int, ctr)), tuple(map(int, ax)), ang, a0, a1, (*IRON, 255), t, cv2.LINE_AA)


def medallion(c, cx, cy, rx, ry, t):
    ellipse(c, (cx, cy), (rx, ry), t)
    ellipse(c, (cx, cy), (rx * 0.72, ry * 0.72), max(2, t // 2))
    # the inner ornament: a cross of leaves and a small ring
    for a in range(0, 360, 45):
        r = np.radians(a)
        ellipse(c, (cx + np.cos(r) * rx * 0.36, cy + np.sin(r) * ry * 0.36), (rx * 0.16, ry * 0.08), max(2, t // 2), ang=a)
    ellipse(c, (cx, cy), (rx * 0.12, ry * 0.12), max(2, t // 2))


# balcony railing: cut out of the picture (the upper floor's first centre window), its thin dark
# strokes kept (black-hat), its rails and end posts whole
rail = warp([(1022, 648), (1298, 688), (1296, 795), (1020, 770)], 1024, 384)
lg = cv2.cvtColor(rail, cv2.COLOR_BGR2GRAY)
bh = cv2.morphologyEx(lg, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
a = (bh > 6).astype(np.uint8)
a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
a[30:64] = 1; a[328:364] = 1; a[:, :28] = 1; a[:, -28:] = 1; a[:30] = 0; a[364:] = 0
rgb = np.minimum(rail.astype(np.float32), 90) * 0.75                  # (the iron's own dark brown)
cv2.imwrite(os.path.join(OUT, 'railing.png'), np.dstack([rgb.astype(np.uint8), a * 255]))

# low fence panel: the picture's (right end, against the white background): its X bars and medallion
fen = warp([(2138, 1288), (2304, 1290), (2304, 1392), (2138, 1390)], 1024, 620)
lf = cv2.cvtColor(fen, cv2.COLOR_BGR2GRAY).astype(np.float32)
bh = cv2.morphologyEx(lf.astype(np.uint8), cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
a = ((lf < 95) | (bh > 40)).astype(np.uint8)
a = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
a = cv2.dilate(a, np.ones((5, 5), np.uint8))                            # (the bars a little heavier: they read dark from the street)
cv2.imwrite(os.path.join(OUT, 'fence.png'), np.dstack([(np.minimum(fen, 60) * 0.6).astype(np.uint8), a * 255]))

# the gate (2:1): its frame and close vertical bars, a lock plate
W, H = 1024, 512
c = canvas(W, H)
for y in (14, 120, H - 14): line(c, (0, y), (W, y), 14)
for x in range(10, W, 46): line(c, (x, 0), (x, H), 9)
for x in (10, W // 2, W - 10): line(c, (x, 0), (x, H), 18)
cv2.rectangle(c, (W // 2 - 50, 200), (W // 2 + 50, 290), (60, 120, 150, 255), -1)   # (its brass lock plates)
cv2.imwrite(os.path.join(OUT, 'gate.png'), c)
print('written', OUT)
