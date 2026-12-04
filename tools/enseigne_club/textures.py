"""Textures du panneau de beach club (2026-11-08, image de l'utilisateur : poteaux bleus, drapeaux, ovale, tableau) :
drapeaux, ovale « Riviera Space / BEACH CLUB », tableau (illustration de plage, activités, photos), dessinés ici ->
assets/enseigne_club/*.png|jpg (nom inventé : celui de l'image est une vraie marque).
    python3 tools/enseigne_club/textures.py"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = 'assets/enseigne_club'; os.makedirs(OUT, exist_ok=True)
SANS_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
SERIF_I = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf'
W, H = 400, 600                      # (drapeaux suspendus : la hampe en haut, le tissu tombe)
def star(d, cx, cy, r, fill, outline=None, width=0):
    pts = [(cx + r * math.sin(2 * math.pi * k / 5), cy - r * math.cos(2 * math.pi * k / 5)) for k in range(5)]
    if outline: [d.line([pts[a], pts[b]], fill=outline, width=width) for a, b in zip([0, 2, 4, 1, 3], [2, 4, 1, 3, 0])]
    else:
        P = []
        for k in range(10):
            rr = r if k % 2 == 0 else r * 0.4
            P.append((cx + rr * math.sin(math.pi * k / 5), cy - rr * math.cos(math.pi * k / 5)))
        d.polygon(P, fill=fill)
def vflag(name, draw):
    im = Image.new('RGB', (W, H)); draw(ImageDraw.Draw(im), im); im.save(f'{OUT}/drapeau_{name}.png')
def maroc(d, im):
    d.rectangle([0, 0, W, H], fill=(193, 39, 45)); star(d, W / 2, H / 2, 95, None, (0, 98, 51), 14)
def france(d, im):          # (suspendue : bandes horizontales)
    for k, c in enumerate([(0, 35, 149), (255, 255, 255), (237, 41, 57)]): d.rectangle([0, k * H / 3, W, (k + 1) * H / 3], fill=c)
def allemagne(d, im):       # (suspendue : bandes verticales)
    for k, c in enumerate([(0, 0, 0), (221, 0, 0), (255, 206, 0)]): d.rectangle([k * W / 3, 0, (k + 1) * W / 3, H], fill=c)
def espagne(d, im):
    d.rectangle([0, 0, W / 4, H], fill=(170, 21, 27)); d.rectangle([W / 4, 0, 3 * W / 4, H], fill=(241, 191, 0)); d.rectangle([3 * W / 4, 0, W, H], fill=(170, 21, 27))
def uk(d, im):
    d.rectangle([0, 0, W, H], fill=(1, 33, 105))
    for a, b in (((0, 0), (W, H)), ((W, 0), (0, H))): d.line([a, b], fill=(255, 255, 255), width=90); d.line([a, b], fill=(200, 16, 46), width=30)
    d.rectangle([W / 2 - 60, 0, W / 2 + 60, H], fill=(255, 255, 255)); d.rectangle([0, H / 2 - 60, W, H / 2 + 60], fill=(255, 255, 255))
    d.rectangle([W / 2 - 36, 0, W / 2 + 36, H], fill=(200, 16, 46)); d.rectangle([0, H / 2 - 36, W, H / 2 + 36], fill=(200, 16, 46))
def usa(d, im):             # (suspendu : bandes verticales, le canton en haut à gauche)
    for k in range(13): d.rectangle([k * W / 13, 0, (k + 1) * W / 13, H], fill=(178, 34, 52) if k % 2 == 0 else (255, 255, 255))
    d.rectangle([0, 0, W * 7 / 13, H * 0.4], fill=(60, 59, 110))
    for i in range(5):
        for j in range(6): star(d, 18 + i * 38, 22 + j * 38, 9, (255, 255, 255))
for n, f in (('maroc', maroc), ('france', france), ('allemagne', allemagne), ('espagne', espagne), ('uk', uk), ('usa', usa)): vflag(n, f)

# l'ovale : bleu nuit, liseré clair, le nom en italique, BEACH CLUB
im = Image.new('RGBA', (1200, 480), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.ellipse([4, 4, 1196, 476], fill=(205, 208, 212)); d.ellipse([22, 22, 1178, 458], fill=(22, 32, 58)); d.ellipse([40, 40, 1160, 440], outline=(150, 160, 175), width=4)
f = ImageFont.truetype(SERIF_I, 118); t = 'Riviera Space'; d.text(((1200 - d.textlength(t, font=f)) / 2, 115), t, font=f, fill=(238, 238, 236))
f = ImageFont.truetype(SANS, 62); t = 'BEACH CLUB'; d.text(((1200 - d.textlength(t, font=f)) / 2 + 120, 285), t, font=f, fill=(225, 226, 228))
im.save(f'{OUT}/ovale.png')

# le tableau : à gauche une plage dessinée et la liste des activités, à droite des « photos »
rng = np.random.default_rng(4)
BW, BH = 1200, 900
im = Image.new('RGB', (BW, BH), (236, 233, 224)); d = ImageDraw.Draw(im)
# (la plage : ciel, mer, sable, palmier, parasol, jet-ski)
d.rectangle([30, 30, 560, 380], fill=(120, 196, 236)); d.rectangle([30, 210, 560, 290], fill=(30, 120, 190)); d.polygon([(30, 290), (560, 260), (560, 380), (30, 380)], fill=(238, 205, 140))
d.ellipse([420, 60, 500, 140], fill=(255, 214, 80))
d.line([(110, 380), (140, 120)], fill=(120, 80, 40), width=14)
for a in range(0, 360, 45):
    d.line([(140, 120), (140 + 90 * math.cos(math.radians(a)), 120 + 45 * math.sin(math.radians(a)) + 20)], fill=(40, 140, 60), width=16)
d.pieslice([260, 250, 420, 330], 180, 360, fill=(230, 60, 50)); d.line([(340, 290), (340, 360)], fill=(80, 80, 80), width=6)
d.polygon([(400, 240), (470, 240), (480, 225), (420, 225)], fill=(240, 240, 240)); d.polygon([(400, 240), (470, 240), (460, 250), (410, 250)], fill=(220, 40, 40))
# (les activités)
acts = ['SPORTS NAUTIQUES', 'LOCATION DE BATEAUX', 'PLONGÉE', 'SNORKELING', 'BAR DE PLAGE', 'RESTAURANT', 'ÉVÉNEMENTS']
f = ImageFont.truetype(SANS_B, 35)
for k, a in enumerate(acts):
    y = 410 + k * 66
    d.rounded_rectangle([40, y, 96, y + 50], 8, outline=(40, 44, 50), width=4)
    d.ellipse([56, y + 13, 80, y + 37], fill=(40, 44, 50))
    d.text((112, y + 3), a, font=f, fill=(40, 44, 50))
    d.line([(40, y + 58), (560, y + 58)], fill=(190, 186, 176), width=2)
# (les photos : une grande, des vignettes de mer, de bateaux, de couchers de soleil)
def photo(x0, y0, x1, y1, kind):
    w, h = x1 - x0, y1 - y0; a = np.zeros((h, w, 3))
    t = np.linspace(0, 1, h)[:, None]
    if kind == 0: top, bot = np.array([250, 170, 90]), np.array([60, 60, 110])
    elif kind == 1: top, bot = np.array([150, 205, 240]), np.array([20, 100, 170])
    else: top, bot = np.array([235, 215, 170]), np.array([200, 160, 100])
    a[:] = top * (1 - t[..., None]) + bot * t[..., None] if a.ndim == 3 else 0
    a += rng.normal(0, 6, a.shape)
    p = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); pd = ImageDraw.Draw(p)
    if kind == 0: pd.ellipse([w * .4, h * .35, w * .6, h * .35 + w * .2], fill=(255, 220, 120)); pd.rectangle([0, h * .6, w, h], fill=(40, 50, 90))
    if kind == 1: pd.polygon([(w * .3, h * .7), (w * .7, h * .7), (w * .62, h * .8), (w * .36, h * .8)], fill=(250, 250, 250)); pd.line([(w * .5, h * .7), (w * .5, h * .3)], fill=(90, 90, 90), width=3); pd.polygon([(w * .5, h * .32), (w * .5, h * .66), (w * .7, h * .66)], fill=(245, 245, 245))
    if kind == 2: pd.rectangle([0, 0, w, h * .45], fill=(130, 195, 235)); pd.ellipse([w * .2, h * .5, w * .5, h * .9], fill=(220, 70, 60))
    im.paste(p.filter(ImageFilter.GaussianBlur(1.2)), (x0, y0)); d.rectangle([x0, y0, x1, y1], outline=(250, 250, 250), width=6)
photo(600, 30, 1170, 360, 0)
f = ImageFont.truetype(SERIF_I, 60); d.text((640, 270), 'Riviera Space', font=f, fill=(255, 255, 255))
for i in range(3):
    for j in range(4): photo(600 + j * 145, 390 + i * 165, 600 + j * 145 + 135, 390 + i * 165 + 155, (i + j) % 3)
d.rectangle([0, 0, BW - 1, BH - 1], outline=(220, 220, 215), width=10)
im.save(f'{OUT}/tableau.jpg', quality=92)
print(sorted(os.listdir(OUT)))
