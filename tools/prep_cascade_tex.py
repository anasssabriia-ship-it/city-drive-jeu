"""Textures of the Cascade frontage (tools/build_cascade.py), cut from the
user's picture tools/reality/sources/models6/cascade.jpeg (its background
white; coordinates measured on a 2000 x 1116 view of it):
  - planks.jpg: the portico's planked frieze (its side, straightened);
  - post.jpg: a portico post's panelled face;
  - wall.jpg, wpost.jpg: the low wall's weathered white face and one of its
    tapered posts;
  - planter.jpg: a white planter's leaf relief (its front face, straightened);
  - shrub.jpg: the clipped dark shrubs' leaves (a tile);
  - cards/plants_right.png, cards/plants_left.png: the planting behind the
    wall cut out (its leaves: green, dark or yellow; the white wall and the
    blue rails left out).

    python3 tools/prep_cascade_tex.py
"""
import os
import numpy as np
import cv2

SRC = 'tools/reality/sources/models6/cascade.jpeg'
OUT = 'assets/models6/cascade'
os.makedirs(os.path.join(OUT, 'cards'), exist_ok=True)
im0 = cv2.imread(SRC)
K = im0.shape[1] / 2000.0


def warp(quad, w, h):
    q = np.float32([[x * K, y * K] for x, y in quad])
    M = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(im0, M, (w, h), flags=cv2.INTER_CUBIC)


def seamless(t, k=0.2, both=True):
    h, w = t.shape[:2]
    t = t.astype(np.float32)
    bw = int(w * k)
    ramp = np.linspace(0, 1, bw)[None, :, None]
    t[:, :bw] = t[:, :bw] * ramp + t[:, w - bw:] * (1 - ramp)
    t = t[:, :w - bw]
    if both:
        bh = int(h * k)
        ramp = np.linspace(0, 1, bh)[:, None, None]
        t[:bh] = t[:bh] * ramp + t[h - bh:] * (1 - ramp)
        t = t[:h - bh]
    return np.clip(t, 0, 255).astype(np.uint8)


def save(name, img, q=90):
    cv2.imwrite(os.path.join(OUT, name), img, [cv2.IMWRITE_JPEG_QUALITY, q])


save('planks.jpg', seamless(warp([(1500, 92), (1950, 97), (1950, 212), (1500, 212)], 1024, 256), 0.15, False))
save('post.jpg', warp([(1004, 300), (1097, 300), (1088, 770), (999, 770)], 192, 960))
save('wall.jpg', seamless(warp([(1520, 870), (1940, 935), (1940, 1035), (1520, 960)], 1024, 256), 0.2, False))
save('wpost.jpg', warp([(1778, 578), (1876, 578), (1888, 835), (1768, 835)], 256, 640))
save('planter.jpg', warp([(1152, 708), (1302, 712), (1296, 912), (1160, 908)], 384, 512))
save('shrub.jpg', np.clip(seamless(cv2.resize(im0[int(575 * K):int(690 * K), int(1180 * K):int(1380 * K)], (512, 300)), 0.2).astype(np.float32) * 1.25, 0, 255).astype(np.uint8))   # (lighter: the render's light is dimmer than the picture's)

# the planting: its leaves (green / dark / yellow), not the white wall nor the blue rails
hsv = cv2.cvtColor(im0, cv2.COLOR_BGR2HSV).astype(np.float32)
b, g, r = [im0[..., i].astype(np.float32) for i in range(3)]
sat, val = hsv[..., 1] / 255, hsv[..., 2] / 255
blue = (b > r + 25) & (b > g + 5)
leaf = ((sat > 0.18) | (val < 0.42)) & ~blue
leaf = cv2.morphologyEx(leaf.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
for name, (x0, y0, x1, y1) in (('plants_right', (1440, 320, 2000, 880)), ('plants_left', (90, 470, 960, 660))):
    X0, Y0, X1, Y1 = [int(v * K) for v in (x0, y0, x1, y1)]
    a = leaf[Y0:Y1, X0:X1].astype(np.float32)
    a = cv2.GaussianBlur(a, (3, 3), 0)
    rgba = np.dstack([im0[Y0:Y1, X0:X1], (np.clip(a, 0, 1) * 255).astype(np.uint8)])
    cv2.imwrite(os.path.join(OUT, 'cards', name + '.png'), rgba)

# leaf clumps for the foliage masses (crossed cards): a square of the picture's leaves,
# its leaves kept (the mask above), its edge faded round
def clump(name, box, dark_keep=None):
    x0, y0, x1, y1 = [int(v * K) for v in box]
    t = cv2.resize(im0[y0:y1, x0:x1], (512, 512), interpolation=cv2.INTER_CUBIC)
    if dark_keep is None:
        a = cv2.resize(leaf[y0:y1, x0:x1], (512, 512), interpolation=cv2.INTER_NEAREST)
    else:                                   # (a dense shrub: its lit leaves kept, its dark gaps see-through)
        lum = cv2.GaussianBlur(t.astype(np.float32).mean(2), (0, 0), 1.0)
        a = (lum > np.percentile(lum, 100 * (1 - dark_keep))).astype(np.uint8)
    yy, xx = np.mgrid[0:512, 0:512]
    a[np.hypot(xx - 256, yy - 256) > 240] = 0
    t = np.clip(t.astype(np.float32) * (1.5 if 'shrub' in name else 1.55), 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, name), np.dstack([t, a * 255]))


clump('leaves_shrub.png', (1200, 590, 1360, 680))                      # (its leaves: the dark mask)
clump('leaves_green.png', (1450, 480, 1600, 610))
clump('leaves_mixed.png', (1800, 430, 1990, 620))
print('written', OUT)
