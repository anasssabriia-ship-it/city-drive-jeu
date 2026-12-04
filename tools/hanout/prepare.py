"""Atlas unique du hanout (2048 x 2048) : éléments découpés dans la planche de l'utilisateur (reference.png,
agrandie x4 par tools/upscale_x4.py -> reference_x4.png) et redressés (quadrilatère -> rectangle), plus des
textures dessinées (pavés, store rayé, caisses, frigo sans marque, toit, pastilles de couleur unie).
    python3 tools/upscale_x4.py tools/hanout/reference.png tools/hanout/reference_x4.png
    python3 tools/hanout/prepare.py      -> assets/hanout/atlas.jpg + tools/hanout/atlas.json
Coordonnées des quadrilatères : pixels de reference.png (1448 x 1086), ordre HG, HD, BD, BG."""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'assets/hanout'; OUT.mkdir(parents=True, exist_ok=True)
SRC = Image.open(HERE / 'reference_x4.png').convert('RGB')
K = 4
rng = np.random.default_rng(11)
A = Image.new('RGB', (2048, 2048), (128, 128, 128))
RECTS = {}

def quad(q, size):
    """q = [(x,y) HG, HD, BD, BG] dans reference.png -> image redressée de taille size."""
    (a, b, c, d) = [(x * K, y * K) for x, y in q]
    return SRC.transform(size, Image.QUAD, (*a, *d, *c, *b), Image.BICUBIC)

def box(b): return [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]

def put(name, img, x, y):
    A.paste(img, (x, y)); RECTS[name] = [x, y, img.width, img.height]

def noise(h, w, scale, amp):
    n = rng.random((h // scale + 2, w // scale + 2)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    return 1 + (n - .5) * 2 * amp

def grain(img, amp=.06):
    a = np.asarray(img, np.float32)
    a *= (noise(a.shape[0], a.shape[1], 2, amp) * noise(a.shape[0], a.shape[1], 9, amp))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def sample(b):
    return tuple(int(v) for v in np.asarray(SRC.crop(tuple(v * K for v in b)), np.float32).reshape(-1, 3).mean(0))

# ---------- mur : enduit beige + soubassement rose (façade arrière, partie sans fenêtre), 7,5 m de large ----------
# trois morceaux sans fenêtre ni grille d'aération, raccords fondus (20 px)
pa = quad(box((1115, 393, 1278, 556)), (440, 512)); pb = quad(box((1012, 393, 1068, 556)), (150, 512))
pc = quad(box((1180, 393, 1278, 556)), (265, 512)).transpose(Image.FLIP_LEFT_RIGHT)
wall = np.zeros((512, 1024, 3), np.float32); x = 0
for piece in (pa, pb, pc, pa.transpose(Image.FLIP_LEFT_RIGHT)):
    a = np.asarray(piece, np.float32); w = min(a.shape[1], 1024 - x)
    if w <= 0: break
    if x > 0:
        f = np.linspace(0, 1, 20)[None, :, None]
        wall[:, x - 20:x] = wall[:, x - 20:x] * (1 - f) + a[:, :20] * f
        a = a[:, 20:]; w = min(a.shape[1], 1024 - x)
    wall[:, x:x + w] = a[:, :w]; x += w
wall = grain(Image.fromarray(wall.astype(np.uint8)), .05)
put('wall', wall, 0, 0)

# ---------- pavés du trottoir (dessinés, couleurs prises sur la planche), 8,4 x 6,3 m ----------
pave = np.zeros((768, 1024, 3), np.float32)
base = np.array((192, 154, 126), np.float32)
ppm = 1024 / 8.4
yy = 0
row = 0
while yy < 768:
    h = int(0.5 * ppm); off = (row % 2) * 0.3 * ppm; xx = -off
    while xx < 1024:
        w = int(rng.uniform(.45, .65) * ppm)
        c = base * rng.uniform(.9, 1.07) * np.array([1, rng.uniform(.97, 1.02), rng.uniform(.95, 1.03)])
        x0, x1 = int(max(xx, 0)), int(min(xx + w, 1024))
        pave[yy:yy + h, x0:x1] = c
        pave[yy:yy + h, x0:x0 + 3] = base * .55; pave[yy:yy + 3, x0:x1] = base * .55
        xx += w
    yy += h; row += 1
pave *= (noise(768, 1024, 3, .10) * noise(768, 1024, 40, .10))[..., None]
put('paving', Image.fromarray(np.clip(pave, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)), 1024, 0)

# ---------- enseigne (redressée depuis la vue principale) ----------
put('sign', grain(quad([(321, 127), (797, 173), (796, 271), (321, 244)], (1024, 160)), .03), 0, 512)

# ---------- store rayé rouge / crème (bandes de 0,2 m) ----------
CREAM, RED = sample((420, 300, 426, 312)), sample((440, 298, 444, 306))
print('store rouge', RED, 'crème', CREAM)
def stripes(w, h, n):
    a = np.zeros((h, w, 3), np.float32)
    for i in range(n):
        a[:, int(i * w / n):int((i + 1) * w / n)] = RED if i % 2 == 0 else CREAM
    a *= (noise(h, w, 4, .07) * noise(h, w, 30, .08))[..., None]
    a[int(h * .85):] *= .8                                  # bas sali
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
put('awning', stripes(512, 128, 26), 0, 704)              # 26 bandes de 0,2 m = largeur du store
put('valance', stripes(512, 64, 26), 512, 704)

# ---------- intérieurs, frigo, panneau, rideau ----------
put('window_in', quad(box((362, 345, 556, 487)), (384, 352)), 0, 832)
put('door_in', quad(box((585, 343, 652, 580)), (256, 512)), 384, 832)

fr = Image.new('RGB', (224, 640), (22, 22, 24)); d = ImageDraw.Draw(fr)
d.rectangle((0, 0, 224, 92), fill=(190, 28, 32))
try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf', 46)
except OSError: f = ImageFont.load_default()
d.text((112, 46), 'Cola', font=f, fill=(250, 250, 250), anchor='mm')
fr.paste(quad(box((707, 391, 761, 546)), (192, 470)), (16, 104))
d.rectangle((16, 104, 207, 573), outline=(200, 200, 205), width=4)
d.rectangle((0, 584, 224, 640), fill=(180, 26, 30))
for xg in range(14, 210, 14): d.rectangle((xg, 596, xg + 6, 628), fill=(30, 10, 10))
put('fridge', fr, 640, 832)

put('board', quad([(776, 381), (842, 384), (842, 528), (776, 527)], (192, 288)), 864, 832)
# rideau métallique dessiné : lames de 7 cm (2,6 m -> 37 lames), couleur prise sur la vue de face, coulures de rouille
sc = np.array(sample((1360, 150, 1405, 270)), np.float32)
sh = np.zeros((576, 320, 3), np.float32); n = 37; ph = 576 / n
for yy in range(576):
    t = (yy % ph) / ph
    sh[yy] = sc * (0.78 + 0.32 * math.sin(math.pi * t) ** .6) * (0.55 if t > .93 else 1)
rust = np.clip((noise(576, 320, 40, .9) * noise(576, 320, 14, .4) - 1.05) * 1.6, 0, 1) * np.clip(np.linspace(-.2, 1, 576), 0, 1)[:, None] ** 2
streak = np.clip(noise(1, 320, 4, 1)[0] - 1.0, 0, 1)[None, :] * np.linspace(0, 1, 576)[:, None]
r = np.clip(rust + streak * 1.5, 0, .8)[..., None]
sh = sh * (1 - r) + np.array((120, 70, 40), np.float32) * r
sh *= noise(576, 320, 24, .08)[..., None]
sh[-22:] = sc * .45                                   # barre basse
put('shutter', Image.fromarray(np.clip(sh, 0, 255).astype(np.uint8)), 1056, 832)
put('chips', quad(box((574, 378, 598, 440)), (96, 224)), 1376, 832)
put('ac_fan', quad(box((74, 197, 156, 292)), (192, 160)), 1472, 832)
put('oranges', quad(box((422, 541, 510, 572)), (192, 96)), 1664, 832)
put('potatoes', quad(box((522, 557, 576, 582)), (192, 96)), 1664, 928)
put('pink', quad(box((562, 548, 634, 570)), (192, 96)), 1664, 1024)
put('carton', quad(box((257, 386, 338, 410)), (192, 128)), 1856, 832)
put('blue_wood', quad(box((350, 352, 361, 500)), (128, 256)), 768, 1536)

# ---------- caisses en plastique (dessinées : alvéoles sombres) ----------
def crate(col, label=False):
    im = Image.new('RGB', (256, 128), col); d = ImageDraw.Draw(im)
    dark = tuple(int(c * .35) for c in col)
    for r in range(3):
        for cidx in range(8):
            x0 = 10 + cidx * 30; y0 = 22 + r * 34
            d.rounded_rectangle((x0, y0, x0 + 22, y0 + 24), 5, fill=dark)
    d.rectangle((0, 0, 256, 12), fill=tuple(int(c * 1.1) for c in col))
    if label:
        d.rounded_rectangle((70, 50, 186, 82), 6, fill=(240, 240, 240))
        try: f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf', 24)
        except OSError: f2 = ImageFont.load_default()
        d.text((128, 66), 'Cola', font=f2, fill=col, anchor='mm')
    return grain(im, .05)
put('crate_red', crate((178, 32, 36), True), 0, 1472)
put('crate_blue', crate((38, 78, 165)), 256, 1472)
put('crate_yellow', crate((228, 178, 30)), 512, 1472)

put('cap', grain(quad(box((1010, 377, 1330, 391)), (512, 48)), .05), 768, 1472)

# ---------- toit : dalles de béton ----------
rt = np.zeros((512, 512, 3), np.float32); rb = np.array(sample((180, 785, 260, 815)), np.float32)
for i in range(8):
    for j in range(8):
        rt[i * 64:(i + 1) * 64, j * 64:(j + 1) * 64] = rb * rng.uniform(.88, 1.08)
rt[::64] *= .6; rt[:, ::64] *= .6
rt *= (noise(512, 512, 3, .1) * noise(512, 512, 50, .12))[..., None]
put('roof', Image.fromarray(np.clip(rt, 0, 255).astype(np.uint8)), 1280, 1472)

# ---------- pastilles de couleur unie (32 px) ----------
SW = {
    'cage_yellow': (226, 182, 28), 'bottle_orange': (222, 92, 34),
    'bottle_green': (58, 135, 62), 'bottle_yellow': (228, 186, 42),
    'brass': (176, 140, 70), 'black': (28, 28, 30), 'ac_white': (222, 222, 216),
    'metal_grey': (120, 122, 125), 'sign_gold': (196, 148, 62), 'blue_paint': (48, 88, 150),
    'dark_glass': (22, 26, 30), 'water': (150, 190, 225), 'water_cap': (40, 90, 200), 'bag': (112, 116, 120),
    'fridge_red': (180, 26, 30), 'shelf': (214, 204, 188), 'rubber': (20, 20, 20),
    'tank': (175, 178, 180), 'floor_in': (150, 132, 112), 'interior_dark': (78, 66, 56), 'rust': (90, 55, 35),
    'pink': (178, 92, 82), 'grille_rust': (62, 48, 40), 'lamp': (35, 37, 40),
    'white': (235, 235, 230), 'label_white': (240, 240, 235), 'carton_side': (182, 140, 96),
}
for i, (n, c) in enumerate(SW.items()):
    x, y = 896 + (i % 12) * 32, 1536 + (i // 12) * 32
    put('sw_' + n, Image.new('RGB', (32, 32), c), x, y)

A.save(OUT / 'atlas.jpg', quality=92)
(HERE / 'atlas.json').write_text(json.dumps({'size': 2048, 'rects': RECTS}, indent=0))
print('atlas', len(RECTS), 'éléments')
