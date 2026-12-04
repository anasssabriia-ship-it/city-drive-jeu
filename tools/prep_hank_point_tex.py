"""Textures of the El Hank point (tools/build_hank_point.py):
  - earth.jpg: the waste ground's bare earth, from the user's « ground
    vegetation » scan (its top view, tools/bake_top_view.py: only its earth,
    its plants left out): patches of it, turned and blended, a seamless tile
    of 8 m;
  - sand.jpg: the same, lighter and paler, the coastal band's sandy ground;
  - track.jpg: the track's concrete slabs (piste.png): smooth light
    concrete (the sidewalks' scan, calmed), joints every 4 m along and across.

    python3 tools/prep_hank_point_tex.py <ground_top.png>
"""
import sys, os
import numpy as np
import cv2

OUT = 'assets/hank_point'
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(11)

# --- Earth: patches of the scan's bare ground -----------------------------------------------------
top = cv2.imread(sys.argv[1]).astype(np.float32) / 255
top = cv2.resize(top, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)       # 4 mm a pixel
b, g, r = top[..., 0], top[..., 1], top[..., 2]
scan = cv2.erode((top.sum(2) > 0.15).astype(np.uint8), np.ones((25, 25), np.uint8)).astype(bool)
plants = ((g > r * 1.10) & (g > b * 1.12)).astype(np.uint8)
plants = cv2.morphologyEx(plants, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))           # (the plants, not green specks)
valid = scan & ~cv2.dilate(plants, np.ones((15, 15), np.uint8)).astype(bool)      # the scan, not its plants
P, STEP, FE = 256, 160, 80                                                       # patch, grid step, feather (px)
centers = [(y, x) for y in range(P // 2, top.shape[0] - P // 2, 16) for x in range(P // 2, top.shape[1] - P // 2, 16)
           if valid[y - P // 2:y + P // 2, x - P // 2:x + P // 2].mean() > 0.97]
print('earth patches to pick from:', len(centers))
S = 2048                                                                          # 8 m at 4 mm a pixel
acc = np.zeros((S, S, 3), np.float32); wsum = np.zeros((S, S), np.float32)
ramp = np.minimum(np.minimum(np.arange(P), np.arange(P)[::-1]) / FE, 1.0)
wpatch = np.outer(ramp, ramp).astype(np.float32) + 1e-4
for gy in range(0, S, STEP):
    for gx in range(0, S, STEP):
        cy, cx = centers[rng.integers(len(centers))]
        p = top[cy - P // 2:cy + P // 2, cx - P // 2:cx + P // 2]
        p = np.rot90(p, rng.integers(4))
        if rng.random() < 0.5: p = p[:, ::-1]
        ys = (np.arange(P) + gy - P // 2 + STEP // 2) % S; xs = (np.arange(P) + gx - P // 2 + STEP // 2) % S
        acc[np.ix_(ys, xs)] += p * wpatch[..., None]; wsum[np.ix_(ys, xs)] += wpatch
earth = acc / wsum[..., None]
# a little broad variation (darker and lighter patches, a few metres wide), seamless
noise = cv2.resize(rng.normal(0, 1, (8, 8)).astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC)
earth *= (1 + 0.07 * noise)[..., None]
earth *= np.array([0.84, 0.97, 1.06])                                              # (BGR) the scan is grey: the point's earth is tan
cv2.imwrite(os.path.join(OUT, 'earth.jpg'), (np.clip(earth, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])
lum = earth.mean(2, keepdims=True)
sand = np.clip((0.55 * earth + 0.45 * lum) * 1.30 * np.array([0.95, 1.0, 1.03]), 0, 1)           # (BGR) paler
cv2.imwrite(os.path.join(OUT, 'sand.jpg'), (sand * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])

# --- The track's slabs: 4 m x 4 m, a joint round each (smooth light concrete, piste.png) ----------------
con = cv2.imread('assets/textures/sidewalk/paving_grey.jpg').astype(np.float32) / 255
con = cv2.resize(con, (1024, 1024), interpolation=cv2.INTER_AREA)
con = 0.5 * con + 0.5 * cv2.GaussianBlur(con, (0, 0), 6)                                            # (calmer)
con = con.mean(2, keepdims=True) / con.mean() * np.array([0.68, 0.70, 0.71])                     # (grey: no moss)
j = 4
con[:j, :] *= 0.62; con[-j:, :] *= 0.62; con[:, :j] *= 0.62; con[:, -j:] *= 0.62
cv2.imwrite(os.path.join(OUT, 'track.jpg'), (np.clip(con, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])
print('written', OUT)
