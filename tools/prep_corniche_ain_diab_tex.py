"""Ground textures of the Ain Diab corniche, after the user's pictures
(tools/reality/sources/models9/corniche_ain_diab_1/2.jpeg), for
tools/build_corniche_ain_diab.py:
  - beton.jpg: the promenade's smooth grey concrete, mottled, with the fine
    dark speckles of its aggregate (4 m a tile);
  - ocre.jpg: the winding path's ochre slabs, ~0.8 x 0.55 m in running bond,
    each its own shade, thin darker joints (3.2 m a tile).
Both tile seamlessly (noise and layout wrap).

    python3 tools/prep_corniche_ain_diab_tex.py assets/models9/corniche
"""
import sys, os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(3)
N = 1024


def noise(sigma):
    return gaussian_filter(rng.standard_normal((N, N)), sigma, mode='wrap')


def norm(a):
    return (a - a.mean()) / a.std()


# concrete: 4 m over 1024 px (4 mm a px)
base = np.array([138, 137, 134], np.float32)
mott = norm(noise(60)) * 0.045 + norm(noise(14)) * 0.03 + norm(noise(1.2)) * 0.035
c = base[None, None, :] * (1 + mott[..., None])
spk = rng.random((N, N))
dark = gaussian_filter((spk < 0.0035).astype(np.float32), 0.9, mode='wrap')
dark = np.clip(dark / dark.max() * 1.6, 0, 1)
c *= (1 - 0.55 * dark)[..., None]
light = gaussian_filter((rng.random((N, N)) < 0.002).astype(np.float32), 0.7, mode='wrap')
c += (np.clip(light / light.max(), 0, 1) * 30)[..., None]
Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(os.path.join(out, 'beton.jpg'), quality=92)

# ochre slabs: 3.2 m over 1024 px; 4 slabs across (0.8 m), rows of 0.55 m (~176 px; 1024/176 -> 6 rows of 170.7 px)
o = np.zeros((N, N, 3), np.float32)
rows, cols = 6, 4
rh, cw = N / rows, N / cols
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
r = np.floor(yy / rh).astype(int)
shift = (r % 2) * cw / 2
cidx = np.floor(((xx + shift) % N) / cw).astype(int)
sid = r * 31 + cidx * 7
shades = rng.uniform(-0.08, 0.08, (rows * 31 + cols * 7 + 8,))
tint = rng.uniform(-0.04, 0.04, (rows * 31 + cols * 7 + 8,))
ochre = np.array([224, 178, 104], np.float32)
o[:] = ochre
o *= (1 + shades[sid])[..., None]
o[..., 0] *= 1 + tint[sid]; o[..., 2] *= 1 - tint[sid]
o *= (1 + norm(noise(1.0)) * 0.035 + norm(noise(18)) * 0.03)[..., None]
jy = np.minimum(yy % rh, rh - yy % rh)
jx = np.minimum((xx + shift) % cw, cw - (xx + shift) % cw)
joint = np.clip(1 - np.minimum(jy, jx) / 3.0, 0, 1)
o *= (1 - 0.4 * joint)[..., None]
Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)).save(os.path.join(out, 'ocre.jpg'), quality=92)
print('TEX written', out)

# --- The beach clubs below the promenade (the user's third picture, corniche_paillotes.jpeg) -----------------
M = 512
yy, xx = np.mgrid[0:M, 0:M].astype(np.float32)


def nz(sigma, shape=(M, M)):
    return norm(gaussian_filter(rng.standard_normal(shape), sigma, mode='wrap'))


def save(name, a):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(out, name), quality=90)


# thatch: 2 m a tile, 8 courses (0.25 m), straw streaks down each, the course's lower fringe darker
course = M / 8
streak = gaussian_filter(rng.standard_normal((M, M)), (6, 0.8), mode='wrap')
t = np.array([92, 74, 56], np.float32)[None, None, :] * (1 + 0.16 * norm(streak)[..., None] + 0.06 * nz(20)[..., None])
f = (yy % course) / course                               # (0 top of a course .. 1 its fringe)
t *= (1.05 - 0.45 * f ** 3)[..., None]
save('chaume.jpg', t)
# reed fence: 2 m a tile, stalks ~2.5 cm (6 px), tan to brown, two bindings
stalk = np.floor(xx / 6.4).astype(int)
tone = rng.uniform(-0.18, 0.12, stalk.max() + 2)
r = np.array([150, 118, 74], np.float32)[None, None, :] * (1 + tone[stalk])[..., None]
r *= (0.82 + 0.18 * np.sin(np.pi * (xx % 6.4) / 6.4))[..., None]
r *= (1 + 0.1 * gaussian_filter(rng.standard_normal((M, M)), (10, 0.5), mode='wrap'))[..., None]
for yb in (M * 0.2, M * 0.7):
    r[np.abs(yy - yb) < 4] *= 0.55
save('roseau.jpg', r)
# green corrugated sheet: 1 m a tile, 13 waves
g = np.array([78, 112, 96], np.float32)[None, None, :] * (0.78 + 0.22 * np.sin(2 * np.pi * xx / (M / 13)))[..., None]
g *= (1 + 0.08 * nz(30)[..., None]); g[..., 0] += 10 * np.clip(nz(8), 0, None)
save('tole_verte.jpg', g)
# white gravel: 1 m a tile
gr = 205 + 22 * nz(1.2) + 10 * nz(6)
gr = np.dstack([gr, gr * 0.98, gr * 0.94])
save('gravier.jpg', gr)
# sand: 4 m a tile
sd = np.array([214, 194, 160], np.float32)[None, None, :] * (1 + 0.05 * nz(30)[..., None] + 0.03 * nz(2)[..., None])
save('sable.jpg', sd)
# drain grate: 1 m a tile (along), slots across
gt = np.full((M, M), 46.0)
gt[(xx % 32) < 18] = 14
gt[(yy < 30) | (yy > M - 30)] = 58
gt *= 1 + 0.12 * nz(4)
save('grille.jpg', np.dstack([gt * 1.15, gt * 0.95, gt * 0.8]))
print('CLUB TEX written', out)

# --- The reeds cut out of the user's picture itself (corniche_paillotes.jpeg), straightened (PIL QUAD,
# corners read off it), made to repeat; they replace the drawn ones above
pic = Image.open('tools/reality/sources/models9/corniche_paillotes.jpeg').convert('RGB')


def wrap_x(a, n):
    w = np.linspace(0, 1, n, dtype=np.float32)[None, :, None]
    a = a.copy(); a[:, :n] = a[:, :n] * w + a[:, -n:] * (1 - w)
    return a[:, :-n]


def stack_y(a, copies, n):
    """The band repeated downward, each seam cross-faded over n rows, the whole made to wrap."""
    out_ = a
    for _ in range(copies - 1):
        w = np.linspace(0, 1, n, dtype=np.float32)[:, None, None]
        out_ = np.concatenate([out_[:-n], out_[-n:] * (1 - w) + a[:n] * w, a[n:]], axis=0)
    return np.transpose(wrap_x(np.transpose(out_, (1, 0, 2)), n), (1, 0, 2))


# (the thatch: the drawn one above is kept — the picture's roof is too small there, its hips across every patch)
# reeds: the fence between two of the railing's tubes, 2 m wide, its band stacked to 2 m
q = [(1700, 745), (1700, 875), (2100, 995), (2100, 845)]
band = np.asarray(pic.transform((768, 256), Image.QUAD, sum(q, ()), Image.BICUBIC), np.float32)
rd = stack_y(wrap_x(band, 48), 4, 40)
Image.fromarray(np.clip(rd, 0, 255).astype(np.uint8)).resize((768, 768), Image.LANCZOS).save(os.path.join(out, 'roseau.jpg'), quality=90)
print('PHOTO TEX written', out)

# --- The thatch cut out of the user's picture (2026-10-29): the big roof's front facet, left of its hip,
# straightened (PIL QUAD: top-left, bottom-left, bottom-right, top-right, read off the picture), the
# light's slope across it evened out, its strands' columns cross-faded to repeat across and 6 courses
# (the rows' period, ~150 px of the straightened facet) made to repeat down. 2 m (along the eave) x 1.5 m
# (down the slope) a tile in tools/build_corniche_ain_diab.py; it replaces the drawn chaume.jpg above.
from scipy.ndimage import gaussian_filter as _gf
q = [(1380, 430), (1450, 575), (2080, 565), (1600, 430)]
th = np.asarray(pic.transform((2048, 1024), Image.QUAD, sum(q, ()), Image.BICUBIC), np.float32)[:, :1220]
lum = th.mean(2, keepdims=True)
th *= lum.mean() / np.maximum(_gf(lum, (90, 90, 0)), 1)                     # (evened: the light's gradient)
th = th[:900 + 96]                                                          # (6 courses, + the fade)
w = np.linspace(0, 1, 96, dtype=np.float32)[:, None, None]
th[:96] = th[:96] * w + th[-96:] * (1 - w); th = th[:-96]                   # (wraps down)
th = wrap_x(th, 128)                                                         # (wraps across)
th = th * 0.95                                                               # (the picture's haze)
Image.fromarray(np.clip(th, 0, 255).astype(np.uint8)).resize((1024, 768), Image.LANCZOS).save(os.path.join(out, 'chaume.jpg'), quality=90)
print('PHOTO THATCH written', out)
