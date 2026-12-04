"""Textures of the white villa (tools/build_villa_blanche.py), cut from the
user's picture tools/reality/sources/models6/villa_blanche.jpeg (2400 x 1792):
straightened windows (sliding glass, roller shutters), the garage door, the
balustrade, the stone cladding, a white render tile, the terracotta jars, the
shrubs and the garden (pruned trees, bushes) cut out as cards.

    python3 tools/prep_villa_blanche_tex.py
"""
import os
import numpy as np
import cv2

SRC = 'tools/reality/sources/models6/villa_blanche.jpeg'
OUT = 'assets/models6/villa_blanche'
os.makedirs(OUT, exist_ok=True)
im = cv2.imread(SRC)


def warp(quad, w, h):
    M = cv2.getPerspectiveTransform(np.float32(quad), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(im, M, (w, h), flags=cv2.INTER_CUBIC)


def save(name, img, q=90):
    cv2.imwrite(os.path.join(OUT, name), img, [cv2.IMWRITE_JPEG_QUALITY, q] if name.endswith('.jpg') else [])


def seamless(t, k=0.25):
    h, w = t.shape[:2]
    t = t.astype(np.float32)
    bw = int(w * k); r = np.linspace(0, 1, bw)[None, :, None]
    t[:, :bw] = t[:, :bw] * r + t[:, w - bw:] * (1 - r); t = t[:, :w - bw]
    bh = int(h * k); r = np.linspace(0, 1, bh)[:, None, None]
    t[:bh] = t[:bh] * r + t[h - bh:] * (1 - r); t = t[:h - bh]
    return np.clip(t, 0, 255).astype(np.uint8)


# windows: (picture quad TL, TR, BR, BL), out size (px for ~1 m = 256)
save('win_slide.jpg', warp([(190, 418), (363, 420), (362, 562), (190, 563)], 512, 420))       # two panes, frame
save('win_shutter.jpg', warp([(497, 386), (662, 386), (662, 540), (497, 540)], 512, 480))    # roller shutter down
save('win_half.jpg', warp([(1125, 410), (1362, 428), (1362, 580), (1125, 563)], 640, 420))   # shutter half, glass half
save('win_small.jpg', warp([(1652, 508), (1755, 512), (1755, 572), (1652, 568)], 384, 224))
save('win_right.jpg', warp([(1880, 543), (1996, 550), (1996, 645), (1880, 640)], 384, 300))
save('garage.jpg', warp([(1407, 940), (1693, 946), (1693, 1222), (1407, 1226)], 768, 768))
# the balustrade: its balusters cut out against the wall behind (light) -> alpha
bal = warp([(1532, 592), (1898, 634), (1898, 684), (1532, 660)], 1024, 192).astype(np.float32)
lum = bal.mean(2)
a = np.ones(lum.shape, np.float32)
gaps = (lum < 175)                                            # (shadowed wall between balusters)
a[40:150][gaps[40:150]] = 0
save('balustrade.png', np.dstack([bal.astype(np.uint8), (cv2.medianBlur((a * 255).astype(np.uint8), 5))]))
# stone cladding of the garden wall (pale travertine courses)
stone = warp([(112, 1030), (345, 1030), (345, 1195), (112, 1195)], 512, 384)
save('stone.jpg', seamless(stone, 0.2))
pillar = warp([(1225, 790), (1360, 790), (1360, 1015), (1225, 1015)], 256, 512)
save('pillar.jpg', pillar)
# white render: a lit piece of wall, its stains kept, made seamless; a darker one for shade
render = warp([(1030, 245), (1110, 248), (1110, 560), (1030, 560)], 384, 1024)    # (an evenly lit piece: block C, left of its window)
r = render.astype(np.float32); r = r / r.reshape(-1, 3).mean(0) * np.array([226, 230, 232])
save('render.jpg', seamless(np.clip(r, 0, 255).astype(np.uint8), 0.25))


# cards: crop + mask of what is not the white house / white background
def card(name, box, poly=None, keep=None):
    x0, y0, x1, y1 = box
    c = im[y0:y1, x0:x1].astype(np.int32)
    lum = c.mean(2); sat = c.max(2) - c.min(2)
    m = ((lum < 175) | (sat > 45)) if keep is None else keep(c, lum, sat)
    if poly is not None:
        pm = np.zeros(m.shape, np.uint8)
        cv2.fillPoly(pm, [np.array([(x - x0, y - y0) for x, y in poly], np.int32)], 1)
        m &= pm.astype(bool)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    a = cv2.GaussianBlur(m.astype(np.float32), (3, 3), 0)
    cv2.imwrite(os.path.join(OUT, name + '.png'), np.dstack([c.astype(np.uint8), (a * 255).astype(np.uint8)]))


# the garden behind the stone wall: pruned trees, bushes (above the wall's top)
card('garden', (100, 420, 1370, 1060), poly=[(100, 470), (175, 440), (175, 575), (375, 575), (375, 430), (480, 520), (700, 600), (1020, 620), (1370, 760),
                                           (1370, 1060), (100, 1060)])   # (not over the window of block A)
card('front_plants', (100, 880, 1300, 1260), poly=[(230, 900), (520, 880), (700, 990), (1300, 980), (1300, 1260), (100, 1260), (100, 1150), (230, 1100)])
card('jar1', (742, 1135, 833, 1250), keep=lambda c, l, s: (s > 25) | (l < 200))
card('jar2', (958, 1090, 1062, 1245), keep=lambda c, l, s: (s > 25) | (l < 200))
card('jar3', (1248, 1050, 1342, 1228), keep=lambda c, l, s: (s > 25) | (l < 200))
card('jar4', (1328, 1015, 1402, 1228), keep=lambda c, l, s: (s > 25) | (l < 200))
card('shrubs', (1770, 1035, 2360, 1185))
card('slab_plants', (1440, 835, 1720, 882))
card('slab_plants2', (1990, 828, 2210, 890))
# one seamless weathered white: patches of the picture's clean wall (white render, no
# window, no plant), each brought to the same brightness, blended into a 3 m tile
rng = np.random.default_rng(3)
f = im.astype(np.float32) / 255
lum = f.mean(2); sat = f.max(2) - f.min(2)
clean = (lum > 0.62) & (sat < 0.14)
clean = cv2.erode(clean.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)
P_, STEP, FE = 96, 64, 32
cands = [(y, x) for y in range(P_ // 2, im.shape[0] - P_ // 2, 12) for x in range(P_ // 2, im.shape[1] - P_ // 2, 12)
         if clean[y - P_ // 2:y + P_ // 2, x - P_ // 2:x + P_ // 2].mean() > 0.995
         and lum[y - P_ // 2:y + P_ // 2, x - P_ // 2:x + P_ // 2].std() < 0.035
         and lum[y - P_ // 2:y + P_ // 2, x - P_ // 2:x + P_ // 2].mean() > 0.78]       # (lit, even: no edge, no shade)
print('wall patches', len(cands))
S = 768
acc = np.zeros((S, S, 3), np.float32); ws = np.zeros((S, S), np.float32)
ramp = np.minimum(np.minimum(np.arange(P_), np.arange(P_)[::-1]) / FE, 1.0)
wp = np.outer(ramp, ramp).astype(np.float32) + 1e-4
target = np.array([0.90, 0.93, 0.96])                       # (BGR) the lit white, a little warm
for gy_ in range(0, S, STEP):
    for gx_ in range(0, S, STEP):
        cy, cx = cands[rng.integers(len(cands))]
        p = f[cy - P_ // 2:cy + P_ // 2, cx - P_ // 2:cx + P_ // 2].copy()
        pl = p.mean(2, keepdims=True)
        p = pl / pl.mean() * target                          # (its grey detail only, at one brightness: no light / shade squares)
        if rng.random() < 0.5: p = p[:, ::-1]
        ys = (np.arange(P_) + gy_) % S; xs = (np.arange(P_) + gx_) % S
        acc[np.ix_(ys, xs)] += p * wp[..., None]; ws[np.ix_(ys, xs)] += wp
t = acc / ws[..., None]
# (its stains kept, a little stronger)
m = t.mean(2, keepdims=True); t = m.mean() + (t - m.mean()) * 1.4
cv2.imwrite(os.path.join(OUT, 'render.jpg'), (np.clip(t, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
# run-off streaks (alpha decal, 1 m wide x 0.8 m high): dark grey streaks fading downward
H, W = 256, 320
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
a = np.zeros((H, W), np.float32)
for k in range(14):
    x0 = rng.uniform(0.03, 0.97); w = rng.uniform(0.006, 0.03); L = rng.uniform(0.3, 1.0)
    a += np.exp(-((xx - x0) / w) ** 2) * np.clip(1 - yy / L, 0, 1) ** 1.5 * rng.uniform(0.25, 0.6)
a += 0.25 * np.clip(1 - yy / 0.12, 0, 1)                    # (a darker band right under the edge)
a = np.clip(cv2.GaussianBlur(a, (0, 0), 1.6), 0, 0.5)
col = np.full((H, W, 3), (0.36, 0.38, 0.40), np.float32)
cv2.imwrite(os.path.join(OUT, 'streaks.png'), np.dstack([(col * 255).astype(np.uint8), (a * 255).astype(np.uint8)]))
print('written', OUT)
