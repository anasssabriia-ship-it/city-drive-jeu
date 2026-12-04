"""Textures of the Sûreté Nationale police station (tools/build_commissariat.py),
cut from the user's picture tools/reality/sources/models6/commissariat.png and
straightened with its solved camera (tools/commissariat_camera.py):
  - fascia.jpg: the roof slab's dark stone face;
  - clad.jpg: the walls' dark grey stone panels (under the screen);
  - screen.png: the Moroccan mashrabiya band, its openings see-through;
  - sign.jpg: the white board « SÛRETÉ NATIONALE / الأمن الوطني » and its van;
  - doors.jpg: the entrance's dark glass doors;
  - flag.png: the Moroccan flag (drawn: red, the green pentagram).

    python3 tools/prep_commissariat_tex.py
"""
import os, sys
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commissariat_camera as K

SRC = 'tools/reality/sources/models6/commissariat.png'
OUT = 'assets/models6/commissariat'
os.makedirs(OUT, exist_ok=True)
im = cv2.imread(SRC)


def rect(corners3d, w, h):
    """A 3D rectangle (bottom-left, bottom-right, top-right, top-left) seen in the
    picture, straightened to w x h (row 0 at its top)."""
    bl, br, tr, tl = [K.project(p) for p in corners3d]
    M = cv2.getPerspectiveTransform(np.float32([tl, tr, br, bl]), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(im, M, (w, h), flags=cv2.INTER_CUBIC)


def seamless_x(t, k=0.2):
    t = t.astype(np.float32); w = t.shape[1]; bw = int(w * k)
    ramp = np.linspace(0, 1, bw)[None, :, None]
    t[:, :bw] = t[:, :bw] * ramp + t[:, w - bw:] * (1 - ramp)
    return np.clip(t[:, :w - bw], 0, 255).astype(np.uint8)


X2 = K.LONG + 0.45                          # (the fascia's front on the short side)
fascia = rect([(X2, 1.4, 3.05), (X2, 7.8, 3.05), (X2, 7.8, 4.58), (X2, 1.4, 4.58)], 1024, 244)
cv2.imwrite(os.path.join(OUT, 'fascia.jpg'), seamless_x(fascia), [cv2.IMWRITE_JPEG_QUALITY, 90])
clad = rect([(K.LONG, 1.4, 0.06), (K.LONG, 7.8, 0.06), (K.LONG, 7.8, 1.28), (K.LONG, 1.4, 1.28)], 1024, 196)
cv2.imwrite(os.path.join(OUT, 'clad.jpg'), seamless_x(clad), [cv2.IMWRITE_JPEG_QUALITY, 90])
# the screen: 14.5 m of the long side (6.4 m a tile, 1.47 m tall); its openings: darker than around them
band = rect([(11.6, 0, 1.32), (26.0, 0, 1.32), (26.0, 0, 2.79), (11.6, 0, 2.79)], 2048, 210)
lum = band.astype(np.float32).mean(2)
local = cv2.GaussianBlur(lum, (0, 0), 6)
holes = (lum < local * 0.82) | (lum < 38)
holes = cv2.morphologyEx(holes.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
alpha = np.where(holes, 0, 255).astype(np.uint8)
alpha[:6] = 255; alpha[-6:] = 255                       # (its frame)
col = band.copy()
col[holes] = cv2.GaussianBlur(band, (0, 0), 8)[holes]  # (the colour under the holes: the screen's)
col = np.clip(col.astype(np.float32) * 1.0 + 2, 0, 255).astype(np.uint8)
cv2.imwrite(os.path.join(OUT, 'screen.png'), np.dstack([col, alpha]))
# the sign board (its corners in the picture)
M = cv2.getPerspectiveTransform(np.float32([(522, 360), (1068, 310), (1070, 362), (522, 413)]), np.float32([[0, 0], [1600, 0], [1600, 104], [0, 104]]))
cv2.imwrite(os.path.join(OUT, 'sign.jpg'), cv2.warpPerspective(im, M, (1600, 104), flags=cv2.INTER_CUBIC), [cv2.IMWRITE_JPEG_QUALITY, 92])
# the entrance's glass doors (their part of the picture, nearly square on)
cv2.imwrite(os.path.join(OUT, 'doors.jpg'), cv2.resize(im[470:640, 200:362], (512, 540)), [cv2.IMWRITE_JPEG_QUALITY, 90])
# the flag: red, the green pentagram (an outline, as on Morocco's)
fw, fh = 600, 400
flag = np.zeros((fh, fw, 3), np.uint8); flag[:] = (38, 33, 193)          # (BGR) #C1272D
pts = [(fw / 2 + 105 * np.sin(2 * np.pi * k * 2 / 5), fh / 2 - 105 * np.cos(2 * np.pi * k * 2 / 5)) for k in range(5)]
cv2.polylines(flag, [np.int32(pts)], True, (51, 98, 0), 14, lineType=cv2.LINE_AA)
cv2.imwrite(os.path.join(OUT, 'flag.png'), flag)
cv2.imwrite(os.path.join(OUT, 'fascia_light.jpg'), np.clip(fascia.astype(np.float32) * 1.22, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
# the sidewalk's weathered slabs (for the render): straightened from the picture's foreground
walk = rect([(2.0, -4.5, 0), (22.0, -4.5, 0), (22.0, -0.6, 0), (2.0, -0.6, 0)], 1024, 200)
cv2.imwrite(os.path.join(OUT, 'walk.jpg'), seamless_x(walk), [cv2.IMWRITE_JPEG_QUALITY, 88])
print('written', OUT, 'screen openings %.0f %%' % (holes.mean() * 100))
