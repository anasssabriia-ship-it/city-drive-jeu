"""Textures of Villa Haris (tools/build_villa_haris.py), cut from the user's
picture tools/reality/sources/models6/villa_haris.jpeg (2400 x 1792) and
straightened (homographies on the picture's quads):
  stucco.jpg (the ochre render, seamless), stone.jpg (the rusticated piers),
  glass_dark.jpg, frieze.jpg (the iron arabesque band), bronze.jpg (the lit
  bronze arabesque panels), pale.jpg (the frosted glass), gate.jpg, doors.jpg,
  sign.jpg (« Villa Haris »), fence.png (the low wall's iron panel, cut out).

    python3 tools/prep_villa_haris_tex.py
"""
import os
import numpy as np
import cv2

SRC = 'tools/reality/sources/models6/villa_haris.jpeg'
OUT = 'assets/models6/villa_haris'
os.makedirs(OUT, exist_ok=True)
im = cv2.imread(SRC)


def warp(quad, w, h):
    M = cv2.getPerspectiveTransform(np.float32(quad), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(im, M, (w, h), flags=cv2.INTER_CUBIC)


def seamless(t, k=0.25):
    t = t.astype(np.float32); h, w = t.shape[:2]
    bw = int(w * k); r = np.linspace(0, 1, bw)[None, :, None]
    t[:, :bw] = t[:, :bw] * r + t[:, w - bw:] * (1 - r); t = t[:, :w - bw]
    bh = int(t.shape[0] * k); r = np.linspace(0, 1, bh)[:, None, None]
    t[:bh] = t[:bh] * r + t[t.shape[0] - bh:] * (1 - r); t = t[:t.shape[0] - bh]
    return np.clip(t, 0, 255).astype(np.uint8)


def save(name, img):
    cv2.imwrite(os.path.join(OUT, name), img, [cv2.IMWRITE_JPEG_QUALITY, 90])


# the ochre render of the plain side wall (~3.5 m a tile)
st = im[620:1080, 20:400]
st = seamless(cv2.resize(st, (760, 920), interpolation=cv2.INTER_CUBIC), 0.2).astype(np.float32)
st = 0.75 * st + 0.25 * st.mean(2, keepdims=True)                           # (less saturated, its blotches kept)
save('stucco.jpg', np.clip(st, 0, 255).astype(np.uint8))
# the rusticated stone of a pier (~0.9 m x 2.7 m), its joints
stn = cv2.resize(im[900:1200, 470:552], (256, 820), interpolation=cv2.INTER_CUBIC).astype(np.float32)
stn = stn / stn.reshape(-1, 3).mean(0) * np.array([128, 158, 178])          # (BGR: the piers' light cream stone)
save('stone.jpg', np.clip(stn, 0, 255).astype(np.uint8))
# the mouldings: the render made a lighter, calmer stone (no joints)
tr = cv2.GaussianBlur(cv2.imread(os.path.join(OUT, 'stucco.jpg')).astype(np.float32), (0, 0), 3)
tr = 0.5 * tr + 0.5 * tr.mean(2, keepdims=True)
tr = tr / tr.reshape(-1, 3).mean(0) * np.array([158, 192, 212])
save('trim.jpg', np.clip(tr, 0, 255).astype(np.uint8))
# the left face's arch: its dark glazing and iron band (frontal)
save('glass_dark.jpg', warp([(600, 805), (900, 805), (900, 896), (600, 896)], 1024, 320))
save('frieze.jpg', warp([(578, 905), (925, 905), (925, 984), (578, 984)], 1024, 232))
# the front's lit bronze arabesque panel (arch 2), straightened
save('bronze.jpg', warp([(1140, 1010), (1405, 1052), (1405, 1150), (1140, 1112)], 1024, 400))
save('pale.jpg', cv2.resize(im[1150:1230, 1300:1390], (256, 256), interpolation=cv2.INTER_CUBIC))
save('gate.jpg', warp([(1182, 1258), (1402, 1268), (1402, 1526), (1182, 1530)], 768, 900))
save('doors.jpg', warp([(1829, 1263), (1938, 1269), (1938, 1505), (1829, 1500)], 384, 820))
save('sign.jpg', warp([(1062, 711), (1213, 716), (1213, 800), (1062, 799)], 512, 288))
# the low wall's iron panel: its bars against the white wall, cut out
fp = warp([(668, 1328), (1012, 1328), (1012, 1515), (668, 1515)], 1024, 560)
lum = cv2.GaussianBlur(fp.astype(np.float32).mean(2), (3, 3), 0)
a = ((lum < 125) * 255).astype(np.uint8)
cv2.imwrite(os.path.join(OUT, 'fence.png'), np.dstack([fp, a]))
# the canopy's iron fringe: the frieze's arabesque, its light gaps see-through
fr = cv2.imread(os.path.join(OUT, 'bronze.jpg'))
lum = cv2.GaussianBlur(fr.astype(np.float32).mean(2), (3, 3), 0)
cv2.imwrite(os.path.join(OUT, 'fringe.png'), np.dstack([(fr * 0.45).astype(np.uint8), ((lum < 105) * 255).astype(np.uint8)]))
print('written', OUT)
