"""Textures of the seafront railing (tools/build_garde_corps.py), cut from the
user's picture tools/reality/sources/models6/garde_corps.jpeg (2752 x 1536):
  - concrete.jpg: the parapet beam's long face (stains, pits), straightened,
    and its end block's face, side by side: a weathered white concrete tile;
  - post.jpg: the near post's lit face, straightened (its streaks, pits);
  - rail.jpg: the near upper rail, straightened along its length (blue paint,
    rust spots at its end: its UVs put the end where the rail ends);
    rail_plain.jpg: its painted part, seamless (the rails' run);
  - cabinet.jpg, plinth.jpg: the electrical cabinet's front (rust, vent) and
    its concrete plinth;
  - manhole.jpg: the round cover, unwarped from its ellipse to a circle;
  - cover.jpg: the square inspection cover, straightened;
  - asphalt.jpg: the sidewalk's asphalt with its cracks, one large crop (for the render).

    python3 tools/prep_garde_corps_tex.py
"""
import os
import numpy as np
import cv2

SRC = 'tools/reality/sources/models6/garde_corps.jpeg'
OUT = 'assets/models6/garde_corps'
os.makedirs(OUT, exist_ok=True)
im = cv2.imread(SRC)


def warp(quad, w, h):
    M = cv2.getPerspectiveTransform(np.float32(quad), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(im, M, (w, h), flags=cv2.INTER_CUBIC)


def save(name, img, q=90):
    cv2.imwrite(os.path.join(OUT, name), img, [cv2.IMWRITE_JPEG_QUALITY, q])


def mirror_tile(t):
    """A seamless tile: the picture and its mirror images."""
    return np.concatenate([np.concatenate([t, t[:, ::-1]], 1), np.concatenate([t[::-1], t[::-1, ::-1]], 1)], 0)


def flatten(t, k=41):
    """Evens out the light across a crop (the picture's shading), keeps its detail."""
    t = t.astype(np.float32)
    low = cv2.GaussianBlur(t, (0, 0), k)
    return np.clip(t / np.maximum(low, 1) * low.reshape(-1, 3).mean(0), 0, 255).astype(np.uint8)


# the beam's long face (between its coping and the sidewalk), the end block's face
face = flatten(warp([(1520, 790), (2440, 1060), (2440, 1185), (1520, 832)], 1024, 256))
block = flatten(warp([(2505, 985), (2655, 1000), (2645, 1265), (2512, 1290)], 512, 768))
block = cv2.resize(block, (256, 384))
tile = np.full((512, 1024, 3), 0, np.uint8)
tile[:256] = face
tile[256:] = np.concatenate([cv2.resize(block, (512, 256)), cv2.resize(block[:, ::-1], (512, 256))], 1)
save('concrete.jpg', tile)
# the near post: its left (lit) face
post = flatten(warp([(2152, 492), (2205, 492), (2178, 860), (2088, 845)], 256, 512), 31)
save('post.jpg', post)
# the near upper rail, from where it leaves the post to its end
rail = warp([(2295, 584), (2625, 629), (2625, 657), (2295, 611)], 512, 64)
save('rail.jpg', rail)
# the plain rail (its painted part, away from the end), seamless along it
plain = rail[:, 20:250]
save('rail_plain.jpg', np.concatenate([plain, plain[:, ::-1]], 1))
# the cabinet's front, its plinth
save('cabinet.jpg', warp([(566, 322), (676, 322), (678, 640), (568, 640)], 256, 768))
save('plinth.jpg', flatten(warp([(505, 645), (700, 645), (700, 742), (505, 742)], 512, 256), 21))
# the manhole: its ellipse (center 1420, 1076; half axes 192 x 54) stretched to a circle
cx, cy, ax, ay = 1420, 1076, 192, 54
M = np.float32([[256 / ax, 0, 256 - cx * 256 / ax], [0, 256 / ay, 256 - cy * 256 / ay]])
man = cv2.warpAffine(im, M, (512, 512), flags=cv2.INTER_CUBIC)
yy, xx = np.mgrid[0:512, 0:512]
r = np.hypot(xx - 256, yy - 256)
man[r > 250] = man[(r > 230) & (r < 245)].mean(0)
save('manhole.jpg', man)
# the square inspection cover (near the curb)
save('cover.jpg', warp([(301, 1067), (637, 1038), (749, 1150), (396, 1188)], 512, 384))
# asphalt (render only): a patch of the sidewalk, tiled
# (one large crop, no mirroring: its cracks never repeat side by side; tiled plainly)
asp = flatten(im[1250:1530, 650:1700], 61)
asp = cv2.resize(asp, (1536, 512))
b = 64; ramp = np.linspace(0, 1, b)[None, :, None]
asp = asp.astype(np.float32); asp[:, :b] = asp[:, :b] * ramp + asp[:, -b:] * (1 - ramp); asp = asp[:, :-b]
save('asphalt.jpg', np.clip(asp, 0, 255).astype(np.uint8))
print('written', OUT)
