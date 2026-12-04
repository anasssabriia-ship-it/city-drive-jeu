"""Texture pierre de parement sombre (ledgestone) 1024 px = 2 m x 2 m, tuilable, + normal map.
python3 stone_tex.py <out_dir>"""
import sys, numpy as np
from PIL import Image
def blur(a, r=1):
    for ax in (0, 1):
        a = sum(np.roll(a, k, ax) for k in range(-r, r + 1)) / (2 * r + 1)
    return a
out = sys.argv[1]; N = 1024; rng = np.random.default_rng(7)
col = np.zeros((N, N, 3), np.float32); h = np.zeros((N, N), np.float32)
y = 0
while y < N:
    rh = int(rng.integers(26, 62))               # hauteur de rang 5–12 cm
    if N - y < 30: rh = N - y
    x = int(rng.integers(0, 200))
    while x < N + 200:
        L = int(rng.integers(90, 330))
        g = rng.uniform(34, 82); tint = rng.uniform(-4, 4)
        c = np.array([g + tint, g + tint * .5, g - tint * .3 + 2])
        bump = rng.uniform(.4, 1.0)
        for xx in range(x + 3, x + L - 3):
            xi = xx % N
            col[y + 3:y + rh - 3, xi] = c; h[y + 3:y + rh - 3, xi] = bump
        x += L
    y += rh
noise = rng.normal(0, 7, (N, N)).astype(np.float32)
noise = blur(noise)
mask = h > 0
col[~mask] = (14, 14, 15)
col += noise[..., None] * mask[..., None]
h = h + noise / 40 * mask
Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(f'{out}/opra_pierre_color.jpg', quality=90)
hb = blur(h, 2)
dx = (np.roll(hb, -1, 1) - np.roll(hb, 1, 1)) * 3.0; dy = (np.roll(hb, -1, 0) - np.roll(hb, 1, 0)) * 3.0
n = np.stack([-dx, dy, np.ones_like(dx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(f'{out}/opra_pierre_normal.png')
print('ok')
