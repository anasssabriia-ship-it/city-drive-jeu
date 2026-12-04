"""Les textures du petit taxi reconstruit (2026-11-09, l'utilisateur : « ce taxi n'est pas bien construit, essaie de le
reconstruire à l'aide de l'image » : la fiche assets/taxi_marocain/source/fiche.png, le modèle IA taxi_ia.glb).
- enseigne.png : la face de l'enseigne du toit, nette (le modèle IA a des lettres illisibles) : à gauche le panneau
  noir « PETIT TAXI », à droite le panneau jaune « TAXI » et sa grille de points, comme la fiche ;
- embleme.png (portières avant), n472.png (portières arrière), plaque_av.png / plaque_ar.png (plaques marocaines
  inventées), badge.png (un badge chromé sans marque, posé sur le logo de la calandre) ;
- roue.png : la face de la roue en tôle avec enjoliveur, prise sur la vue de gauche du modèle IA (vues/gauche.png) ;
- arriere_ref.png + arriere_ref.json : la vue arrière de la fiche, sans le nom ni le logo de la marque (repeints),
  et sa correspondance avec la vue arrière orthographique du modèle (vues/arriere.png, boîtes de la carrosserie
  rouge) : build.py la projette sur l'arrière, presque vide dans le modèle IA.
    python3 tools/taxi_marocain/prep.py        (après tools/taxi_marocain/vues.py)"""
import json, math
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
OUT = ROOT / 'assets/taxi_marocain/tex'; OUT.mkdir(parents=True, exist_ok=True)
F_NARROW = '/usr/share/fonts/opentype/urw-base35/NimbusSansNarrow-Bold.otf'
F_BOLD = '/usr/share/fonts/opentype/urw-base35/NimbusSans-Bold.otf'
F_SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
F_AR = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

def text_box(d, box, s, font, fill, pad=.86):
    """s centré dans la boîte (x, y, w, h), la plus grande taille qui tient"""
    xy, w, h = box[:2], box[2], box[3]
    size = int(h * 1.4)
    while size > 6:
        f = ImageFont.truetype(font, size); b = d.textbbox((0, 0), s, font=f)
        if b[2] - b[0] <= w * pad and b[3] - b[1] <= h * pad: break
        size -= 2
    b = d.textbbox((0, 0), s, font=f)
    d.text((xy[0] + (w - (b[2] - b[0])) / 2 - b[0], xy[1] + (h - (b[3] - b[1])) / 2 - b[1]), s, font=f, fill=fill)

# --- l'enseigne : 1024 x 160 (1,04 m x 0,16 m) ---
W, H = 1024, 160
im = Image.new('RGB', (W, H), (14, 14, 14)); d = ImageDraw.Draw(im)
B = 10; split = int(W * .42)
d.rectangle([B, B, split - 3, H - B], fill=(8, 8, 8))
d.rectangle([split + 3, B, W - B, H - B], fill=(246, 196, 28))
text_box(d, (B + 6, B, split - B - 12, H - 2 * B), 'PETIT TAXI', F_NARROW, (238, 226, 190), pad=.84)
text_box(d, (split + 20, B, int(W * .40), H - 2 * B), 'TAXI', F_BOLD, (12, 12, 12), pad=.8)
for i in range(6):                                                    # (la petite grille de points, à droite)
    for j in range(3):
        cx, cy = W - 120 + i * 15, H / 2 - 15 + j * 15
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(40, 34, 10))
im = im.filter(ImageFilter.GaussianBlur(.6)); im.save(OUT / 'enseigne.png')

# --- l'emblème des portières : disque doré ---
S = 512; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S / 2
GOLD, DARK = (226, 172, 52, 255), (150, 98, 22, 255)
d.ellipse([4, 4, S - 4, S - 4], fill=GOLD); d.ellipse([22, 22, S - 22, S - 22], outline=DARK, width=6)
d.ellipse([110, 110, S - 110, S - 110], fill=(196, 40, 30, 255), outline=DARK, width=8)
f = ImageFont.truetype(F_BOLD, 40); txt = 'CASABLANCA  ·  PETIT TAXI  ·  '
step = 2 * math.pi / len(txt)
for k, ch in enumerate(txt):
    a = -math.pi / 2 + k * step; r = (S / 2 - 22 + 110) / 2 + 2
    g = Image.new('RGBA', (60, 60), (0, 0, 0, 0)); ImageDraw.Draw(g).text((30, 30), ch, font=f, fill=DARK, anchor='mm')
    g = g.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
    im.alpha_composite(g, (int(c + r * math.cos(a) - 30), int(c + r * math.sin(a) - 30)))
pts = [(c + 120 * math.cos(-math.pi / 2 + k * 4 * math.pi / 5), c + 120 * math.sin(-math.pi / 2 + k * 4 * math.pi / 5)) for k in range(6)]
d.line(pts, fill=GOLD, width=14, joint='curve')
im.save(OUT / 'embleme.png')

# --- 472 ---
im = Image.new('RGBA', (512, 192), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
text_box(d, (0, 0, 512, 192), '472', F_SERIF, (22, 20, 18, 255), pad=.95); im.save(OUT / 'n472.png')

# --- les plaques (520 x 110 mm) ---
def plaque(name, num):
    im = Image.new('RGB', (1040, 220), (240, 240, 236)); d = ImageDraw.Draw(im)
    d.rectangle([4, 4, 1035, 215], outline=(20, 20, 20), width=8)
    a, l, n = num
    text_box(d, (30, 20, 520, 180), a, F_BOLD, (18, 18, 18), pad=.9)
    d.line([(575, 30), (575, 190)], fill=(18, 18, 18), width=8)
    text_box(d, (590, 20, 170, 180), l, F_AR, (18, 18, 18), pad=.8)
    d.line([(775, 30), (775, 190)], fill=(18, 18, 18), width=8)
    text_box(d, (790, 20, 220, 180), n, F_BOLD, (18, 18, 18), pad=.9)
    im.filter(ImageFilter.GaussianBlur(.8)).save(OUT / name)
plaque('plaque_av.png', ('38215', 'ب', '6')); plaque('plaque_ar.png', ('38215', 'ب', '6'))

# --- le badge sans marque ---
im = Image.new('RGBA', (256, 208), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
P = [(30, 20), (226, 20), (240, 70), (128, 196), (16, 70)]
d.polygon(P, fill=(196, 198, 202, 255)); d.line(P + [P[0]], fill=(120, 122, 126, 255), width=8)
d.polygon([(60, 46), (196, 46), (204, 74), (128, 160), (52, 74)], fill=(54, 56, 60, 255))
im.save(OUT / 'badge.png')

# --- la face de la roue, prise sur la vue de gauche (roue avant) ---
V = json.load(open(HERE / 'vues/vues.json')); PPM = V['ppm']
G = cv2.imread(str(HERE / 'vues/gauche.png'))
gw, gh = G.shape[1], G.shape[0]
cu, cv_ = gw / 2 + 1.245 * PPM, gh / 2 + (0.9 - 0.32) * PPM          # (centre estimé : y = -1,245, z = 0,32)
win = G[int(cv_ - 90):int(cv_ + 90), int(cu - 90):int(cu + 90)]
light = (win.min(2) > 150) & (np.ptp(win.astype(int), axis=2) < 40)  # (la jante gris clair)
ys, xs = np.nonzero(light)
cu, cv_ = cu - 90 + (xs.min() + xs.max()) / 2, cv_ - 90 + (ys.min() + ys.max()) / 2
R = int(.318 * PPM)
crop = G[int(cv_ - R):int(cv_ + R), int(cu - R):int(cu + R)]
crop = cv2.resize(crop, (512, 512), interpolation=cv2.INTER_CUBIC)
cv2.imwrite(str(OUT / 'roue.png'), crop)
centre_roue = {'y': round(-(cu - gw / 2) / PPM, 3), 'z': round(0.9 - (cv_ - gh / 2) / PPM, 3), 'r': .318}
print('roue avant (vue de gauche)', centre_roue)

# --- la vue arrière de la fiche, sans la marque ---
REF = cv2.imread(str(ROOT / 'assets/taxi_marocain/source/fiche.png'))
X0, Y0 = 790, 555; crop = REF[Y0:800, X0:1050].copy()
mask = np.zeros(crop.shape[:2], np.uint8)
cv2.rectangle(mask, (57, 120), (103, 134), 255, -1)       # (le nom du modèle)
cv2.rectangle(mask, (116, 105), (139, 128), 255, -1)      # (le logo)
crop = cv2.inpaint(crop, mask, 5, cv2.INPAINT_TELEA)
def red(im):
    h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    return ((h[..., 0] < 10) | (h[..., 0] > 170)) & (h[..., 1] > 110) & (h[..., 2] > 70)
def bbox(m, min_count=3):
    rows = np.nonzero(m.sum(1) >= min_count)[0]; cols = np.nonzero(m.sum(0) >= min_count)[0]
    return [int(cols.min()), int(cols.max()), int(rows.min()), int(rows.max())]
rb = bbox(red(crop))
A = cv2.imread(str(HERE / 'vues/arriere.png')); ma = red(A) & ~((A[..., 0] > 200) & (A[..., 2] > 200)); ma[:150] = False
ab = bbox(ma, 6)
big = cv2.resize(crop, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
cv2.imwrite(str(OUT / 'arriere_ref.png'), big)
fond = ((crop.min(2) > 225)).astype(np.uint8) * 255                 # (le fond blanc de la fiche)
cv2.imwrite(str(OUT / 'arriere_fond.png'), cv2.resize(fond, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST))
# plaque arrière de la fiche (floue) : sa place en coordonnées du recadrage
json.dump({'ref_bbox': rb, 'ia_bbox': ab, 'ref_scale': 4, 'ia_ppm': PPM, 'ia_size': [A.shape[1], A.shape[0]], 'ia_cam_z': .9,
           'plaque_ref': [91, 168, 164, 185], 'roue': centre_roue}, open(OUT / 'arriere_ref.json', 'w'), indent=1)
print('carrosserie fiche', rb, 'modèle', ab)
