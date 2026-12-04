"""Textures procédurales des six planches (2026-11-11) : bruit fractal teinté avec les couleurs relevées sur les
planches, joints, plaques ; les découpes propres (enduit, lattes, porte, enseigne) sont prises sur les planches.
    python3 tools/touche_claude/planches_20261111/textures.py"""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'assets', 'models_touche_claude')
rng = np.random.default_rng(11)

def fbm(h, w, octaves=6, seed=0):
    r = np.random.default_rng(seed); out = np.zeros((h, w))
    for o in range(octaves):
        n = 2 ** (o + 2); g = r.random((n, n))
        g = np.pad(g, ((0, 1), (0, 1)), mode='wrap')               # tileable
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w + w // n, h + h // n), Image.BICUBIC)
        out += np.asarray(im, float)[:h, :w] / 255 * 0.5 ** o
    out -= out.min(); return out / out.max()

def tint(n, c0, c1):
    c0, c1 = np.array(c0, float), np.array(c1, float); return (c0 + (c1 - c0) * n[..., None]).clip(0, 255)

def save(key, name, arr):
    d = os.path.join(OUT, key, 'textures'); os.makedirs(d, exist_ok=True)
    Image.fromarray(arr.astype(np.uint8)).save(os.path.join(d, name), quality=90)

def speckle(h, w, seed, density=.08):
    r = np.random.default_rng(seed); return (r.random((h, w)) < density) * r.random((h, w))

# granite (fence plinth): grey-beige speckles, joints every 0.5 m (texture = 1 m x 0.5 m)
h, w = 256, 512
n = fbm(h, w, 5, 1); a = tint(n, (150, 147, 140), (205, 202, 195))
a -= speckle(h, w, 2, .12)[..., None] * 90; a += speckle(h, w, 3, .06)[..., None] * 40
a[:, 254:258] *= .72; a[:, 0:2] *= .72; a[0:3] *= .8
save('cloture_vegetalisee_portail', 'granit.jpg', a.clip(0, 255))

# hedge: thousands of small leaves (texture = 1 m x 0.5 m)
def hedge(key, seed=5, base=(38, 62, 24)):
    r = np.random.default_rng(seed); im = Image.new('RGB', (512, 256), base); d = ImageDraw.Draw(im)
    for i in range(9000):
        x, y = r.random() * 512, r.random() * 256; s = r.uniform(5, 11); a = r.uniform(0, np.pi)
        g = r.uniform(.55, 1.25); col = tuple(int(c * g) for c in (74, 118, 40)) if r.random() < .8 else tuple(int(c * g) for c in (120, 150, 52))
        pts = [(x + np.cos(a) * s, y + np.sin(a) * s * .5), (x - np.sin(a) * s * .35, y + np.cos(a) * s * .35), (x - np.cos(a) * s, y - np.sin(a) * s * .5), (x + np.sin(a) * s * .35, y - np.cos(a) * s * .35)]
        for dx in (-512, 0, 512):
            for dy in (-256, 0, 256):d.polygon([(p[0] + dx, p[1] + dy) for p in pts], fill=col)
    im = im.filter(ImageFilter.UnsharpMask(2, 60)); im.save(os.path.join(OUT, key, 'textures', 'haie.jpg'), quality=90)
for k in ['cloture_vegetalisee_portail', 'entree_gazelle_babylone', 'escalier_cloture_paysager', 'grillage_vert_paysager', 'mur_mediterraneen_fortifie']:
    os.makedirs(os.path.join(OUT, k, 'textures'), exist_ok=True); hedge(k)

# concrete pavers (Gazelle forecourt): 3 tones, 0.3 x 0.15 m stretcher bond (texture = 1.2 m x 0.6 m)
im = Image.new('RGB', (512, 256), (120, 112, 108)); d = ImageDraw.Draw(im); r = np.random.default_rng(4)
tones = [(172, 162, 156), (150, 140, 136), (196, 188, 180), (130, 122, 120)]
for row in range(8):
    off = 64 if row % 2 else 0
    for col in range(-1, 5):
        x0 = col * 128 + off; t = tones[r.integers(4)]; t = tuple(int(c * r.uniform(.94, 1.05)) for c in t)
        d.rectangle([x0 + 2, row * 32 + 2, x0 + 125, row * 32 + 29], fill=t)
a = np.asarray(im, float) * (.9 + .2 * fbm(256, 512, 5, 6))[..., None]; save('entree_gazelle_babylone', 'paves.jpg', a.clip(0, 255))

# light concrete (stairs, planter, bench, plinths): warm beige, grime at the bottom (texture = 2 m x 1 m)
for key, name, c0, c1, grime in [('escalier_cloture_paysager', 'beton.jpg', (198, 184, 160), (232, 222, 200), True),
                                 ('grillage_vert_paysager', 'beton_soubassement.jpg', (200, 198, 190), (238, 236, 230), True),
                                 ('entree_gazelle_babylone', 'travertin.jpg', (214, 200, 176), (238, 228, 208), False),
                                 ('cloture_vegetalisee_portail', 'beton.jpg', (190, 188, 182), (225, 223, 218), False)]:
    n = fbm(256, 512, 6, hash(name) % 99); a = tint(n, c0, c1); a -= speckle(256, 512, 8, .03)[..., None] * 35
    if grime:
        streak = fbm(256, 512, 3, 9)[0:1].repeat(256, 0) * np.linspace(0, 1, 256)[:, None] ** 3
        a *= (1 - .35 * streak)[..., None]
    save(key, name, a.clip(0, 255))

# Mediterranean wall: ochre stone (crenels, arch surround), olive glazed tiles
n = fbm(128, 512, 5, 12); a = tint(n, (150, 122, 80), (196, 170, 120)); a[:, ::128] *= .7; a[::64] *= .8
save('mur_mediterraneen_fortifie', 'pierre_ocre.jpg', a.clip(0, 255))
im = Image.new('RGB', (512, 256)); d = ImageDraw.Draw(im)
for row in range(8):
    for col in range(16):
        x0 = col * 32; y0 = row * 32; t = tuple(int(c * np.random.default_rng(row * 31 + col).uniform(.82, 1.12)) for c in (118, 124, 78))
        d.rectangle([x0, y0, x0 + 31, y0 + 31], fill=t); d.line([x0, y0, x0, y0 + 31], fill=(70, 74, 48), width=3); d.line([x0, y0 + 28, x0 + 31, y0 + 28], fill=(64, 66, 44), width=4)
save('mur_mediterraneen_fortifie', 'tuiles.jpg', np.asarray(im, float) * (.88 + .24 * fbm(256, 512, 4, 13))[..., None])

# ruined bridge: weathered limestone blocks with white render patches peeling (texture = 4 m x 2 m)
h, w = 512, 1024
n = fbm(h, w, 7, 21); a = tint(n, (128, 114, 92), (188, 172, 146))
dirt = fbm(h, w, 4, 22); a *= (.82 + .3 * dirt)[..., None]
patch = fbm(h, w, 6, 23) > .62; patch = np.asarray(Image.fromarray((patch * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
render = tint(fbm(h, w, 5, 24), (205, 198, 182), (238, 232, 218)); a[patch] = render[patch]
edge = np.asarray(Image.fromarray((patch * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES)) > 0; a[edge] *= .6
for y in range(0, h, 128): a[y:y + 3] *= .65                       # course joints every 0.5 m
for y0 in range(0, h, 128):
    off = 128 if (y0 // 128) % 2 else 0
    for x in range(off, w, 256): a[y0:y0 + 128, x:x + 3] *= .7
save('pont_en_ruine', 'pierre_pont.jpg', a.clip(0, 255))
a2 = tint(fbm(256, 512, 6, 31), (150, 136, 112), (200, 188, 164)) * (.85 + .25 * fbm(256, 512, 4, 32))[..., None]
save('pont_en_ruine', 'parapet_pont.jpg', a2.clip(0, 255))
a3 = tint(fbm(256, 512, 5, 41), (70, 70, 68), (110, 108, 104)); a3 -= speckle(256, 512, 42, .05)[..., None] * 25
save('pont_en_ruine', 'chaussee.jpg', a3.clip(0, 255))
print('ok')
