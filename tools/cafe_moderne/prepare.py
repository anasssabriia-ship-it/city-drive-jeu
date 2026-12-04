"""Atlas du café moderne (planche de l'utilisateur tools/cafe_moderne/reference.png, agrandie x4 par
tools/upscale_x4.py -> reference_x4.png) : intérieur éclairé et bardage bois découpés dans la vue de face,
fenêtres/porte/clim découpées dans les vues de côté et arrière ; pierre, panneaux anthracite, pavés, toile,
rotin, marbre, ventelles dessinés avec les couleurs de la planche ; feuillage dessiné (PNG avec alpha).
    python3 tools/cafe_moderne/prepare.py  -> assets/cafe_moderne/atlas.jpg, feuillage.png ; tools/cafe_moderne/atlas.json
Coordonnées : pixels de reference.png (1536 x 1024)."""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'assets/cafe_moderne'; OUT.mkdir(parents=True, exist_ok=True)
SRC = Image.open(HERE / 'reference_x4.png').convert('RGB')
K = 4
rng = np.random.default_rng(3)
A = Image.new('RGB', (2048, 2048), (128, 128, 128))
RECTS = {}

def crop(b, size):
    return SRC.crop(tuple(v * K for v in b)).resize(size, Image.LANCZOS)

def put(name, img, x, y):
    A.paste(img, (x, y)); RECTS[name] = [x, y, img.width, img.height]

def noise(h, w, scale, amp):
    n = rng.random((h // scale + 2, w // scale + 2)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    return 1 + (n - .5) * 2 * amp

def arr(a): return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def sample(b):
    return np.asarray(SRC.crop(tuple(v * K for v in b)), np.float32).reshape(-1, 3).mean(0)

# intérieur éclairé (vue de face, vitrage entier)
put('interior', crop((1024, 126, 1461, 254), (2048, 620)), 0, 0)

# pierre beige : panneaux 1,2 x 0,6 m, joints fins ; grain pris sur la façade arrière (zone sans fenêtre)
STONE = sample((1050, 610, 1290, 680)); print('pierre', STONE.astype(int))
def panels(w, h, ppm, pw, ph, col, joint, var, grain_src=None, stagger=False):
    a = np.zeros((h, w, 3), np.float32)
    for j in range(int(h / (ph * ppm)) + 2):
        off = (j % 2) * pw * ppm / 2 if stagger else 0
        for i in range(-1, int(w / (pw * ppm)) + 2):
            x0, y0 = int(i * pw * ppm + off), int(j * ph * ppm)
            x1, y1 = int(x0 + pw * ppm), int(y0 + ph * ppm)
            a[max(y0, 0):max(min(y1, h), 0), max(x0, 0):max(min(x1, w), 0)] = col * rng.uniform(1 - var, 1 + var)
            a[max(y0, 0):max(min(y0 + joint, h), 0), max(x0, 0):max(min(x1, w), 0)] = col * .62
            a[max(y0, 0):max(min(y1, h), 0), max(x0, 0):max(min(x0 + joint, w), 0)] = col * .62
    if grain_src is not None:
        g = np.asarray(grain_src.convert('L').resize((w, h), Image.BICUBIC), np.float32)
        a *= (g / g.mean())[..., None] * .5 + .5
    return a * noise(h, w, 2, .04)[..., None] * noise(h, w, 25, .05)[..., None]
put('stone', arr(panels(1024, 512, 1024 / 6.0, 1.2, 0.6, STONE, 2, .04, crop((1050, 605, 1290, 672), (512, 160)))), 0, 620)

ANTH = np.array((52, 54, 58), np.float32)
put('anth', arr(panels(512, 256, 512 / 4.0, 1.0, 2.0, ANTH, 1, .02)), 0, 1132)
put('wood', crop((1347, 32, 1506, 98), (512, 256)), 512, 1132)

PAVE = sample((1330, 965, 1385, 995)); print('pavé', PAVE.astype(int))
put('pavers', arr(panels(768, 660, 768 / 11.6, 0.6, 0.3, PAVE, 1, .05, stagger=True)), 1024, 620)

# rotin des chaises (tressage)
RAT = np.array((196, 156, 88), np.float32)
r = np.zeros((256, 256, 3), np.float32); yy, xx = np.mgrid[0:256, 0:256]
wv = (np.sin((xx + yy) * math.pi / 8) * np.sin((xx - yy) * math.pi / 8))
r[:] = RAT; r *= (0.78 + 0.3 * (wv > 0))[..., None]; r[(xx % 16 < 2) | (yy % 16 < 2)] *= .55
put('rattan', arr(r * noise(256, 256, 4, .06)[..., None]), 1792, 620)
m = np.full((128, 128, 3), 236, np.float32) * noise(128, 128, 6, .03)[..., None]
put('marble', arr(m), 1792, 876)

ROOF = np.array((168, 168, 166), np.float32)
put('roof', arr(panels(512, 512, 512 / 9.0, 3.0, 1.0, ROOF, 2, .03)), 1024, 1280)

lv = np.zeros((128, 256, 3), np.float32)
for y in range(128): lv[y] = (25, 26, 28) if (y % 16) < 5 else (64, 66, 70)
put('louvre', arr(lv), 0, 1388)
put('rear_win', crop((1096, 580, 1150, 601), (256, 128)), 256, 1388)
put('door', crop((1361, 596, 1400, 690), (128, 256)), 512, 1388)
put('ac', crop((1019, 352, 1057, 386), (192, 160)), 1536, 1280)

BLUE = np.array((30, 42, 105), np.float32)
aw = np.zeros((128, 256, 3), np.float32); aw[:] = BLUE
aw *= noise(128, 256, 3, .05)[..., None] * (1 + .06 * np.sin(np.arange(256) * .5))[None, :, None]
put('awning', arr(aw), 640, 1388)

SW = {'black': (20, 20, 22), 'alu': (200, 202, 205), 'steel': (165, 168, 172), 'cream_light': (255, 236, 196),
      'warm_light': (255, 200, 120), 'pot': (78, 80, 82), 'soil': (60, 45, 35), 'white': (238, 238, 235),
      'glass_dark': (30, 34, 38), 'wood_floor': (92, 62, 40), 'ceiling': (40, 32, 26), 'anth': tuple(int(v) for v in ANTH),
      'blue': tuple(int(v) for v in BLUE), 'menu': (240, 236, 225), 'stone': tuple(int(v) for v in STONE)}
for i, (n, c) in enumerate(SW.items()):
    put('sw_' + n, Image.new('RGB', (32, 32), c), 1792 + (i % 8) * 32, 1004 + (i // 8) * 32)

A.save(OUT / 'atlas.jpg', quality=92)
(HERE / 'atlas.json').write_text(json.dumps({'size': 2048, 'rects': RECTS}))

# feuillage : feuilles dessinées sur fond transparent (cartes croisées des jardinières)
F = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(F)
for k in range(1400):
    a = rng.uniform(0, 2 * math.pi); rr = 230 * math.sqrt(rng.random()) * (1 - .25 * max(0, math.sin(a)))
    cx, cy = 256 + rr * math.cos(a), 270 + rr * math.sin(a) * .95
    L, Wd = rng.uniform(16, 30), rng.uniform(7, 12); t = rng.uniform(0, math.pi)
    g = rng.uniform(.6, 1.15); shade = 0.75 + 0.35 * (1 - (cy - 40) / 470)
    col = (int(48 * g * shade), int(120 * g * shade), int(38 * g * shade), 255)
    pts = [(cx + L * math.cos(t) * s - Wd * math.sin(t) * q, cy + L * math.sin(t) * s + Wd * math.cos(t) * q)
           for s, q in ((-1, 0), (-.3, 1), (.4, .8), (1, 0), (.4, -.8), (-.3, -1))]
    d.polygon(pts, fill=col)
F.save(OUT / 'feuillage.png')
print('atlas', len(RECTS))
