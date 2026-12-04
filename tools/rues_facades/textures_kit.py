# Textures du kit de rez-de-chaussée (étape « rues et façades », 2026-12-01) : affichettes, plaques de rue,
# façade de compteur, grille de climatiseur, rideau métallique (rouille et saleté). Tout est généré (PIL), sans
# marque réelle ni vrai numéro de téléphone (06 00 ...).
#   python tools/rues_facades/textures_kit.py  ->  assets/rues_facades/textures/*.png
import os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = r'C:\dev\game\assets\rues_facades\textures'
os.makedirs(OUT, exist_ok=True)
F = r'C:\Windows\Fonts'
def police(nom, t): return ImageFont.truetype(os.path.join(F, nom), t)
rnd = random.Random(12)

def bruit(w, h, echelle, graine):
    r = np.random.default_rng(graine)
    petit = r.random((max(2, h // echelle), max(2, w // echelle)))
    return np.array(Image.fromarray((petit * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255.0

def vieillir(im, graine, force=0.25):
    """papier un peu jauni, taches, bords sales"""
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    h, w = a.shape[:2]
    n = bruit(w, h, 24, graine) * 0.6 + bruit(w, h, 6, graine + 1) * 0.4
    jaune = np.array([0.93, 0.88, 0.72])
    a = a * (1 - force * 0.5 * n[..., None]) * (1 - 0.12 * force) + jaune * 0.12 * force
    yy, xx = np.mgrid[0:h, 0:w]
    bord = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / (0.08 * min(w, h))
    a *= (0.8 + 0.2 * np.clip(bord, 0, 1))[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

# --- affichettes (papier A4, 512 x 724)
AFFICHES = [
    ('A LOUER', 'MAGASIN 60 m²', '06 00 12 34 56', (250, 250, 245), (200, 20, 20)),
    ('SOLDES', '-50 %', 'TOUT DOIT PARTIR', (255, 220, 40), (20, 20, 20)),
    ('COURS DE SOUTIEN', 'MATHS - FRANÇAIS', '06 00 98 76 54', (240, 245, 255), (20, 60, 160)),
    ('ON CHERCHE', 'VENDEUR / VENDEUSE', 'SE PRÉSENTER ICI', (250, 250, 250), (20, 120, 50)),
    ('A VENDRE', 'APPARTEMENT 3 CH.', '06 00 45 67 89', (255, 255, 255), (220, 90, 10)),
    ('FERMÉ', 'LE VENDREDI', 'APRÈS-MIDI', (245, 240, 230), (30, 30, 30)),
]
for k, (t1, t2, t3, fond, encre) in enumerate(AFFICHES):
    im = Image.new('RGB', (512, 724), fond); d = ImageDraw.Draw(im)
    for y0, t, taille in ((80, t1, 84), (300, t2, 52), (560, t3, 44)):
        f = police('impact.ttf' if y0 < 100 else 'arialbd.ttf', taille)
        while d.textlength(t, font=f) > 470: taille -= 4; f = police('impact.ttf' if y0 < 100 else 'arialbd.ttf', taille)
        d.text((256, y0), t, font=f, fill=encre, anchor='mm')
    d.rectangle((20, 20, 491, 703), outline=encre, width=6)
    # bandes de « petites lignes » illisibles
    for y in range(400, 500, 22): d.rectangle((60, y, 60 + rnd.randint(250, 390), y + 9), fill=tuple(int(c * 0.6 + 100) for c in encre))
    im = vieillir(im, 100 + k, 0.35)
    im.save(os.path.join(OUT, 'affiche_%d.png' % k))

# --- plaques de numéro (émail bleu, chiffres blancs), 4 variantes, 256 x 192
for k, num in enumerate(('12', '37', '5', '104')):
    im = Image.new('RGB', (256, 192), (18, 58, 140)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, 249, 185), 18, outline=(235, 235, 235), width=6)
    d.text((128, 100), num, font=police('arialbd.ttf', 120), fill=(240, 240, 240), anchor='mm')
    vieillir(im, 200 + k, 0.2).save(os.path.join(OUT, 'plaque_%d.png' % k))

# --- façade du compteur électrique (boîtier beige, fenêtre sombre, étiquette), 256 x 384
im = Image.new('RGB', (256, 384), (196, 190, 172)); d = ImageDraw.Draw(im)
d.rectangle((48, 70, 208, 190), fill=(28, 32, 36)); d.rectangle((58, 80, 198, 120), fill=(60, 70, 72))
for x in range(70, 190, 22): d.rectangle((x, 90, x + 14, 110), fill=(205, 210, 205))
d.rectangle((80, 230, 176, 262), fill=(230, 200, 30)); d.text((128, 246), 'DANGER', font=police('arialbd.ttf', 20), fill=(10, 10, 10), anchor='mm')
for y in range(300, 360, 10): d.line((60, y, 196, y), fill=(150, 145, 130), width=4)
vieillir(im, 300, 0.45).save(os.path.join(OUT, 'compteur.png'))

# --- grille du climatiseur (face avant blanche, grand cercle de grille), 512 x 352
im = Image.new('RGB', (512, 352), (226, 226, 220)); d = ImageDraw.Draw(im)
cx, cy, R = 330, 176, 150
d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(60, 62, 64))
for r in range(R, 10, -14): d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(170, 172, 170), width=3)
d.line((cx - R, cy, cx + R, cy), fill=(170, 172, 170), width=4); d.line((cx, cy - R, cx, cy + R), fill=(170, 172, 170), width=4)
for y in range(40, 320, 16): d.line((30, y, 150, y), fill=(160, 160, 155), width=5)
vieillir(im, 400, 0.4).save(os.path.join(OUT, 'clim.png'))

# --- rideau métallique : tôle galvanisée, coulures de rouille et saleté en bas, quelques tags abstraits, 512 x 512
w = h = 512
n = bruit(w, h, 40, 7) * 0.5 + bruit(w, h, 8, 8) * 0.5
a = np.ones((h, w, 3)) * np.array([0.56, 0.57, 0.58])
a *= (0.85 + 0.25 * n)[..., None]
r = np.random.default_rng(9)
for _ in range(26):   # coulures de rouille verticales
    x = r.integers(0, w); y0 = r.integers(0, h // 2); L = r.integers(60, 300); lw = r.integers(2, 7)
    col = np.array([0.42, 0.24, 0.12])
    for y in range(y0, min(h, y0 + L)):
        t = 1 - (y - y0) / L
        a[y, max(0, x - lw):x + lw] = a[y, max(0, x - lw):x + lw] * (1 - 0.5 * t) + col * 0.5 * t
yy = np.mgrid[0:h, 0:w][0] / h
a *= (1 - 0.35 * np.clip((yy - 0.75) / 0.25, 0, 1))[..., None]   # bas plus sale
im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
for k in range(0):   # (tags retirés : trop criards)
    col = [(30, 30, 30), (40, 90, 200), (200, 40, 60)][k]
    pts = [(r.integers(40, 470), r.integers(220, 430)) for _ in range(7)]
    d.line(pts, fill=col, width=int(r.integers(6, 12)), joint='curve')
im.filter(ImageFilter.GaussianBlur(0.6)).save(os.path.join(OUT, 'rideau.png'))
print('textures ->', OUT, sorted(os.listdir(OUT)))
