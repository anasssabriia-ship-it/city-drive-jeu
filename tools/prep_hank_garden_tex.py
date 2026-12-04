"""Textures of the seafront garden (tools/build_hank_garden.py), from the
user's pictures in tools/reality/sources/hank_garden/:
  - toilet_panels.jpg: three of the toilets' perforated white panels
    (toilette_publique.jpeg, straightened), repeated along its front;
  - plaster.jpg, fascia.jpg: its weathered white wall and roof edge;
  - side_wall.jpg: the stepped seats' end wall, white with graffiti
    (marche_side.png, its tall part straightened);
  - paving.jpg: the promenade's irregular grey and beige stones (as in
    toilette_publique.jpeg), drawn: 6 m x 6 m, seamless.

    python3 tools/prep_hank_garden_tex.py
"""
import os
import numpy as np
import cv2

SRC = 'tools/reality/sources/hank_garden'
OUT = 'assets/hank_garden'
os.makedirs(OUT, exist_ok=True)


def warp(img, quad, w, h):
    """The picture's quad (TL, TR, BR, BL) straightened to w x h."""
    M = cv2.getPerspectiveTransform(np.float32(quad), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(img, M, (w, h), flags=cv2.INTER_CUBIC)


# --- The toilets (coordinates measured on a 2000 px wide view) ---------------------------------
toil = cv2.imread(os.path.join(SRC, 'toilette_publique.jpeg'))
k = toil.shape[1] / 2000.0
q = lambda pts: [[x * k, y * k] for x, y in pts]
panels = warp(toil, q([(205, 343), (597, 347), (597, 622), (205, 622)]), 768, 540)     # 3 panels, ~3.3 m x 2.4 m
cv2.imwrite(os.path.join(OUT, 'toilet_panels.jpg'), panels, [cv2.IMWRITE_JPEG_QUALITY, 90])
plaster = warp(toil, q([(125, 360), (185, 360), (185, 630), (125, 630)]), 256, 768)
plaster = np.concatenate([plaster, plaster[:, ::-1]], 1)                               # (mirrored: a wider tile)
cv2.imwrite(os.path.join(OUT, 'plaster.jpg'), plaster, [cv2.IMWRITE_JPEG_QUALITY, 90])
fascia = warp(toil, q([(140, 292), (1000, 312), (1000, 338), (140, 335)]), 1536, 64)
cv2.imwrite(os.path.join(OUT, 'fascia.jpg'), fascia, [cv2.IMWRITE_JPEG_QUALITY, 90])

# --- The seats' end wall --------------------------------------------------------------------------
side = cv2.imread(os.path.join(SRC, 'marche_side.png'))
wall = warp(side, [(268, 200), (590, 126), (590, 548), (268, 435)], 1024, 512)
cv2.imwrite(os.path.join(OUT, 'side_wall.jpg'), wall, [cv2.IMWRITE_JPEG_QUALITY, 90])

# --- The promenade's stones: a periodic Voronoi of stretched cells -----------------------------------
rng = np.random.default_rng(5)
S, PX = 6.0, 1024                          # meters, pixels
pts = []
for i in range(9):
    for j in range(9):
        pts.append(((i + rng.uniform(0.15, 0.85)) * S / 9, (j + rng.uniform(0.15, 0.85)) * S / 9))
pts = np.array(pts)
# (one stretch for all: the cells' edges stay straight, the stones long and slanted)
A = np.array([[1 / 1.7, 0], [0, 1.0]]) @ np.array([[np.cos(0.5), np.sin(0.5)], [-np.sin(0.5), np.cos(0.5)]])
yy, xx = (np.mgrid[0:PX, 0:PX] + 0.5) * S / PX
best = np.full((PX, PX), np.inf); second = np.full((PX, PX), np.inf); idx = np.zeros((PX, PX), int)
for n, (px, pz) in enumerate(pts):
    for ox in (-S, 0, S):
        for oz in (-S, 0, S):
            dx, dz = xx - px - ox, yy - pz - oz
            a, b = A[0, 0] * dx + A[0, 1] * dz, A[1, 0] * dx + A[1, 1] * dz
            d = np.sqrt(a * a + b * b)
            closer = d < best
            second = np.where(closer, best, np.minimum(second, d))
            idx = np.where(closer, n, idx); best = np.where(closer, d, best)
palette = np.array([[0.40, 0.41, 0.43], [0.47, 0.48, 0.49], [0.35, 0.36, 0.38], [0.62, 0.59, 0.53], [0.53, 0.52, 0.51]])
weights = np.array([0.3, 0.25, 0.15, 0.18, 0.12])
col = palette[rng.choice(len(palette), len(pts), p=weights)] * rng.uniform(0.94, 1.06, (len(pts), 1))
rgb = col[idx]
grain = cv2.GaussianBlur(rng.normal(0, 1, (PX, PX)).astype(np.float32), (0, 0), 1.2)
rgb = rgb * (1 + 0.05 * grain)[..., None]
joint = (second - best) < 0.02                          # the joints, ~1.5 cm
rgb[joint] = (0.28, 0.28, 0.27)
cv2.imwrite(os.path.join(OUT, 'paving.jpg'), (np.clip(rgb[..., ::-1], 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
print('textures written to', OUT)
