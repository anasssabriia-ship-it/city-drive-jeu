"""Sharp paving of the Hassan II esplanade, drawn instead of photographed.

The Airbus captures only give 4 px/m (blurry from a walker's eye). Here every
texture is drawn: crazy paving (irregular stones, the whole esplanade), the
frieze of stepped chevrons with eight-point stars (the bands of the 'T') and
the rosette where they meet. Colours sampled on the captures
(render-backups/esplanade_hassan2_20261030/reference_2.png).

    python3 tools/touche_claude/esplanade_hassan2/textures.py
"""
from pathlib import Path
import cv2
import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'assets/textures/esplanade_hassan2'
STONE = np.array([196, 182, 162], np.float32)   # RGB, plaza mean on the capture
JOINT = np.array([150, 137, 120], np.float32)
rng = np.random.default_rng(1993)


def crazy(n, metres, cell, seed):
    """Seamless irregular stones: periodic Voronoi, a grey joint between cells."""
    r = np.random.default_rng(seed)
    k = int(metres / cell)
    g = (np.stack(np.meshgrid(np.arange(k), np.arange(k)), -1).reshape(-1, 2) + .5) * cell
    pts = g + r.uniform(-.42, .42, g.shape) * cell
    # a few big flags and clusters of small stones, as on the capture
    pts = np.vstack([pts, r.uniform(0, metres, (k * k // 3, 2))])
    pts %= metres
    tiled = np.vstack([pts + [dx, dy] for dx in (-metres, 0, metres) for dy in (-metres, 0, metres)])
    ids = np.tile(np.arange(len(pts)), 9)
    c = (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2) + .5) * metres / n
    d, i = cKDTree(tiled).query(c, k=2, workers=4)
    gap = (d[:, 1] - d[:, 0]).reshape(n, n)          # 2x distance to the joint, m
    cellid = ids[i[:, 0]].reshape(n, n)
    shade = r.normal(0, 1, len(pts)).astype(np.float32)
    joint = 1 - np.clip((gap - .025) / .02, 0, 1)      # joint ~3 cm wide
    edge = np.clip(gap / .12, 0, 1)                    # worn, rounded stone edges
    return joint, edge, shade[cellid]


def wrap_blur(img, sigma):
    """Gaussian blur that wraps around the edges (seamless tile)."""
    f = np.fft.fftfreq(img.shape[0])
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(img) * g)).astype(np.float32)


def stone_colour(joint, edge, shade, n, metres):
    grain = cv2.GaussianBlur(rng.normal(0, 1, (n, n)).astype(np.float32), (0, 0), .8)
    cloud = wrap_blur(rng.normal(0, 1, (n, n)).astype(np.float32), n / metres * .6)
    cloud /= cloud.std() + 1e-6
    c = STONE[None, None] * (1 + .035 * shade[..., None] + .015 * grain[..., None] + .02 * cloud[..., None])
    c *= (.94 + .06 * edge)[..., None]
    c = c * (1 - joint[..., None]) + JOINT * joint[..., None]
    return c


def maps(name, colour, height, metres, rough=.86):
    n = colour.shape[0]
    cv2.imwrite(str(OUT / f'{name}.jpg'), np.uint8(np.clip(colour, 0, 255))[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    px = metres / n
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * px)
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * px)
    nr = np.dstack([-dx, dy, np.ones_like(dx)])
    nr /= np.linalg.norm(nr, axis=2, keepdims=True)
    nm = np.uint8(np.clip((nr * .5 + .5) * 255, 0, 255))
    nm = cv2.resize(nm, (n // 2, n // 2), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(OUT / f'{name}_n.jpg'), nm[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    orm = np.zeros((256, 256, 3), np.uint8); orm[:] = [0, int(rough * 255), 255]   # BGR: metal, rough, AO
    cv2.imwrite(str(OUT / f'{name}_orm.jpg'), orm)


def base():
    n, m = 2048, 16.0                                  # 128 px/m
    joint, edge, shade = crazy(n, m, 1.05, 7)
    maps('dalles', stone_colour(joint, edge, shade, n, m), -.004 * cv2.GaussianBlur(joint, (0, 0), 1.2), m)


def chevron_mask(n, W):
    """Band frieze, u across (W m), v along (W m = 4 periods): stepped chevrons
    of light raised stone outlined in grey, an eight-point star in each lozenge."""
    px = W / n
    v, u = np.mgrid[:n, :n].astype(np.float32) * px
    P = W / 4
    s = u - W / 2                                      # across, from the band's middle
    half = W / 2 - .9
    strip = np.zeros((n, n), np.float32)
    outline = np.zeros((n, n), np.float32)
    star = np.zeros((n, n), np.float32)
    def add(d, width):
        """d: signed distance (m) to a centre line; strip of that width."""
        a = np.abs(d)
        strip[:] = np.maximum(strip, (a < width / 2))
        outline[:] = np.maximum(outline, (np.abs(a - width / 2) < .07))
    slope = .55                                        # chevron arms rise P*.55 per half width
    for k in range(-1, 6):
        v0 = k * P
        inside = np.abs(s) < half
        # chevron: v = v0 + slope*|s|, two parallel strips per chevron
        for off, w in ((0, .42), (.62, .22)):
            d = (v - (v0 + off + slope * np.abs(s))) / np.sqrt(1 + slope ** 2)
            dd = np.where(inside, d, 9)
            add(dd, w)
        # stepped hooks at both ends (the 'key' of the capture)
        for side in (-1, 1):
            hx, hv = side * half, v0 + slope * half
            box = (np.abs(s - hx + side * .45) < .45) & (np.abs(v - hv - .35) < .3)
            strip[:] = np.maximum(strip, box)
        # eight-point star in the lozenge between two chevrons, on the axis
        cy, cx = v0 + P * .55, 0.0
        for c_s in (cx, -W / 4.2, W / 4.2):
            cv = cy + slope * abs(c_s)
            dx, dy = s - c_s, v - cv
            r = .9 if c_s == cx else .55
            sq1 = np.maximum(np.abs(dx), np.abs(dy))
            sq2 = np.maximum(np.abs(dx + dy), np.abs(dx - dy)) / np.sqrt(2)
            d8 = np.minimum(sq1, sq2)                  # union of two squares: 8 points
            star[:] = np.maximum(star, d8 < r)
            outline[:] = np.maximum(outline, np.abs(d8 - r) < .05)
            star[:] = np.maximum(star, (d8 < r * .38) * 1.0)
    # border lines along both edges of the band
    for e in (W / 2 - .35, W / 2 - .75):
        add(np.abs(s) - e, .18)
    return strip, outline, star


def frieze():
    n, W = 2048, 16.0
    joint, edge, shade = crazy(n, W, .8, 11)
    col = stone_colour(joint, edge, shade, n, W)
    strip, outline, star = chevron_mask(n, W)
    strip = cv2.GaussianBlur(strip, (0, 0), 1.0); outline = cv2.GaussianBlur(outline, (0, 0), .8)
    light = np.array([236, 228, 210], np.float32); grey = np.array([104, 109, 114], np.float32)
    col *= .86                                         # the band's field: greyer stones
    col = col * (1 - strip[..., None]) + light * strip[..., None] * (1 + .02 * shade[..., None])
    col = col * (1 - star[..., None] * .8) + grey * star[..., None] * .8
    dark = np.array([96, 86, 74], np.float32)
    col = col * (1 - outline[..., None] * .85) + dark * outline[..., None] * .85
    h = .006 * strip - .003 * outline - .003 * cv2.GaussianBlur(joint, (0, 0), 1.2)
    maps('frise', col, h, W)


def rosette():
    n, D = 2048, 24.0
    joint, edge, shade = crazy(n, D, .7, 23)
    col = stone_colour(joint, edge, shade, n, D)
    y, x = (np.mgrid[:n, :n].astype(np.float32) + .5) * D / n - D / 2
    r = np.hypot(x, y); a = np.arctan2(y, x)
    light = np.array([224, 214, 196], np.float32); grey = np.array([132, 132, 130], np.float32)
    def ring(r0, w):
        return (np.abs(r - r0) < w / 2).astype(np.float32)
    # 16-point star: polar zigzag radius
    k = 16
    t = np.abs(((a / (2 * np.pi) * k) % 1) - .5) * 2           # 0 at points, 1 between
    star16 = (r < 3.2 + 4.2 * (1 - t)).astype(np.float32)
    star8 = (r < 1.6 + 1.6 * (1 - np.abs(((a / (2 * np.pi) * 8) % 1) - .5) * 2)).astype(np.float32)
    rays = ((np.abs(((a / (2 * np.pi) * 32 + .5) % 1) - .5) < .06) & (r > 7.6) & (r < 10.2)).astype(np.float32)
    lightm = np.clip(ring(11.4, .45) + ring(10.6, .25) + ring(7.6, .3) + rays + star16 - star8 * .0, 0, 1)
    outline = np.clip(np.abs(r - (3.2 + 4.2 * (1 - t))) < .06, 0, 1).astype(np.float32)
    lightm = cv2.GaussianBlur(lightm, (0, 0), 1.0)
    col = col * (1 - lightm[..., None]) + light * lightm[..., None]
    g = cv2.GaussianBlur(star8 + ring(9.0, .5), (0, 0), 1.0)
    col = col * (1 - g[..., None] * .6) + grey * g[..., None] * .6
    col = col * (1 - outline[..., None] * .5) + JOINT * outline[..., None] * .5 * .8
    h = .006 * lightm - .003 * cv2.GaussianBlur(joint, (0, 0), 1.2)
    maps('rosace', col, h, D)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    base(); frieze(); rosette()
    for f in sorted(OUT.glob('*')):
        if f.stem.split('_')[0] in ('dalles', 'frise', 'rosace'): print(f.name, f.stat().st_size // 1024, 'ko')
