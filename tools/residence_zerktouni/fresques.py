"""Résidence Zerktouni : deux fresques murales « plus artistiques » (2026-12-04, l'utilisateur : « change le graffiti, fais
un truc plus artistique, fais-le des deux côtés droite et gauche »). Rendu peint : fonds en taches de couleur fondues,
coups de pinceau suivant un champ d'écoulement, halos de bombe, éclats, coulures, grain d'enduit.
  - droite « Atlantique » : nuit bleu profond, grande rosace de zellige à 16 branches qui éclate en fragments, volutes
    calligraphiques dorées, vagues de l'Atlantique, « الدار البيضاء » (Casablanca) en or ;
  - gauche « Sahara » : crépuscule magenta / or, soleil à halos, dunes en couches, caravane de chameaux sur la crête,
    grande khamsa (main de Fatma) remplie de zellige avec l'œil, « مرحبا » (bienvenue).
    python tools/residence_zerktouni/fresques.py  -> assets/zerktouni/textures/residence_zerktouni/fresque{,_g}.jpg"""
import math, random, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
R = 'C:/dev/game/assets/zerktouni/'; OUT = R + 'textures/residence_zerktouni/'; FONT = 'C:/Windows/Fonts/'
W, H = 1400, 3400
AR_CASA = ''.join(['\uFE80', '\uFE8E', '\uFEC0', '\uFEF4', '\uFE92', '\uFEDF', '\uFE8D']) + ' ' + ''.join(['\uFEAD', '\uFE8D', '\uFEAA', '\uFEDF', '\uFE8D'])   # الدار البيضاء
AR_MARHABA = ''.join(['\uFE8E', '\uFE92', '\uFEA3', '\uFEAE', '\uFEE3'])                                                                                # مرحبا

def degrade(c0, c1, c2):
    y = np.linspace(0, 1, H)[:, None, None]
    a = np.where(y < 0.5, np.array(c0) * (1 - y * 2) + np.array(c1) * (y * 2), np.array(c1) * (2 - y * 2) + np.array(c2) * (y * 2 - 1))
    return Image.fromarray(np.clip(a * np.ones((1, W, 1)), 0, 255).astype(np.uint8)).convert('RGBA')

def taches(im, couleurs, n, rng, flou=90):
    """Taches de couleur fondues (fond peint)."""
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for _ in range(n):
        x, y = rng.uniform(-200, W + 200), rng.uniform(-200, H + 200); r = rng.uniform(120, 420); c = rng.choice(couleurs)
        d.ellipse([x - r, y - r * rng.uniform(0.5, 1.2), x + r, y + r * rng.uniform(0.5, 1.2)], fill=(*c, rng.randint(40, 110)))
    return Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(flou)))

def pinceau(im, couleurs, n, rng, zone=(0, 0, W, H), long_=(40, 160), ep=(3, 9), alpha=(60, 150)):
    """Coups de pinceau courbes suivant un champ d'écoulement (sinus croisés)."""
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for _ in range(n):
        x, y = rng.uniform(zone[0], zone[2]), rng.uniform(zone[1], zone[3]); c = rng.choice(couleurs); a = rng.randint(*alpha)
        L = rng.uniform(*long_); e = rng.uniform(*ep); pts = [(x, y)]
        for k in range(int(L / 8)):
            ang = math.sin(x * 0.004) * 1.6 + math.cos(y * 0.003) * 1.6
            x += 8 * math.cos(ang); y += 8 * math.sin(ang); pts.append((x, y))
        d.line(pts, fill=(*c, a), width=int(e), joint='curve')
    return Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(1.2)))

def halo(im, forme, couleur, r=40, force=1.6):
    """Halo de bombe autour d'une forme (masque L) : flou coloré additif, puis la forme nette par-dessus."""
    g = forme.filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * force)))
    lay = Image.new('RGBA', im.size, (*couleur, 0)); lay.putalpha(g)
    return Image.alpha_composite(im, lay)

def volute(d, pts, e0, e1, c):
    """Trait calligraphique : épaisseur qui diminue le long du tracé (Bézier cubique)."""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts; n = 600
    for i in range(n):
        t = i / n; u = 1 - t
        x = u ** 3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x3; y = u ** 3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t ** 3 * y3
        r = e0 + (e1 - e0) * t; d.ellipse([x - r, y - r, x + r, y + r], fill=c)

def finition(im, rng, coul_coulures):
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(14):                                             # coulures
        x = rng.uniform(40, W - 40); y = rng.uniform(H * 0.1, H * 0.85); l = rng.uniform(40, 220); c = rng.choice(coul_coulures)
        d.line([(x, y), (x, y + l)], fill=(*c, 170), width=rng.randint(3, 7)); d.ellipse([x - 5, y + l - 4, x + 5, y + l + 6], fill=(*c, 170))
    for _ in range(2500):                                           # éclaboussures fines
        x, y = rng.uniform(0, W), rng.uniform(0, H); r = rng.uniform(0.8, 3.5); c = rng.choice(coul_coulures + [(255, 255, 255)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*c, rng.randint(60, 160)))
    a = np.asarray(im.convert('RGB')).astype(float)
    grain = np.random.default_rng(5).normal(0, 7, a.shape[:2])[..., None]                 # grain d'enduit
    return Image.fromarray(np.clip(a + grain, 0, 255).astype(np.uint8))

def rosace(cx, cy, rr, couleurs):
    """Rosace de zellige à 16 branches : couronnes de cerfs-volants alternés, étoile centrale à 8 branches."""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for anneau, (r0, r1, n) in enumerate(((rr * 0.98, rr * 0.62, 16), (rr * 0.62, rr * 0.36, 16), (rr * 0.36, rr * 0.12, 8))):
        for i in range(n):
            a0 = 2 * math.pi * i / n; a1 = a0 + math.pi / n; a2 = a0 + 2 * math.pi / n
            p = [(cx + r1 * math.cos(a0), cy + r1 * math.sin(a0)), (cx + r0 * math.cos(a1), cy + r0 * math.sin(a1)), (cx + r1 * math.cos(a2), cy + r1 * math.sin(a2)), (cx + (r1 * 0.55) * math.cos(a1), cy + (r1 * 0.55) * math.sin(a1))]
            d.polygon(p, fill=couleurs[(i + anneau) % len(couleurs)] + (255,), outline=(214, 172, 74, 255))
            d.line(p + [p[0]], fill=(214, 172, 74, 255), width=6)
    d.ellipse([cx - rr * 0.1, cy - rr * 0.1, cx + rr * 0.1, cy + rr * 0.1], fill=(214, 172, 74, 255))
    return lay

def atlantique():
    rng = random.Random(11)
    im = degrade((8, 14, 46), (18, 52, 96), (10, 70, 110))
    im = taches(im, [(30, 60, 140), (10, 110, 130), (70, 30, 110), (12, 20, 60)], 70, rng)
    im = pinceau(im, [(40, 90, 170), (20, 140, 160), (90, 60, 160), (220, 230, 255)], 1600, rng, alpha=(30, 90))
    # étoiles
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(260):
        x, y = rng.uniform(0, W), rng.uniform(0, H * 0.45); r = rng.uniform(1, 3.2); d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 220, rng.randint(120, 255)))
    # rosace qui éclate : partie entière + éclats qui s'envolent vers le bas à droite
    cx, cy, rr = W * 0.48, H * 0.3, W * 0.4; pal = [(20, 110, 90), (28, 70, 150), (236, 226, 204), (180, 46, 52), (16, 40, 80), (214, 172, 74)]
    ros = rosace(cx, cy, rr, pal); masque = ros.split()[3]
    # zone d'éclatement : coin bas-droit de la rosace effacé puis dispersé en fragments
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).pieslice([cx - rr * 1.1, cy - rr * 1.1, cx + rr * 1.1, cy + rr * 1.1], 10, 75, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(25)); ros.putalpha(ImageChops.subtract(masque, m))
    im = halo(im, ros.split()[3], (120, 200, 255), 50, 0.8); im = Image.alpha_composite(im, ros)
    d = ImageDraw.Draw(im, 'RGBA')
    for k in range(260):
        t = rng.random() ** 0.7; ang = math.radians(rng.uniform(10, 75)); dist = rr * (0.7 + 1.6 * t)
        x, y = cx + dist * math.cos(ang) + rng.uniform(-60, 60), cy + dist * math.sin(ang) + rng.uniform(-60, 60); s = rng.uniform(6, 40) * (1.2 - t)
        rot = rng.uniform(0, 6.28); c = rng.choice(pal)
        pts = [(x + s * math.cos(rot + j * 2.1), y + s * math.sin(rot + j * 2.1)) for j in range(3)] if rng.random() < 0.5 else [(x + s * math.cos(rot + j * 1.57) * (1 if j % 2 else 0.5), y + s * math.sin(rot + j * 1.57) * (1 if j % 2 else 0.5)) for j in range(4)]
        d.polygon(pts, fill=(*c, rng.randint(170, 255)), outline=(214, 172, 74, 200))
    # volutes calligraphiques dorées autour de la rosace (avec halo)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    VOL = [(((80, H * 0.62), (W * 0.2, H * 0.48), (W * 0.1, H * 0.12), (W * 0.62, H * 0.04)), 16, 2),
           (((W - 60, H * 0.08), (W * 1.1, H * 0.35), (W * 0.75, H * 0.55), (W * 0.3, H * 0.58)), 14, 2),
           (((W * 0.15, H * 0.75), (W * 0.45, H * 0.62), (W * 0.8, H * 0.8), (W * 0.95, H * 0.66)), 12, 1)]
    for (p, e0, e1) in VOL:
        volute(dl, p, e0, e1, (232, 192, 96, 255))
    im = halo(im, lay.split()[3], (255, 210, 120), 22, 0.9); im = Image.alpha_composite(im, lay)
    # vagues de l'Atlantique (bas)
    d = ImageDraw.Draw(im, 'RGBA')
    for j, (c, y0) in enumerate((((16, 60, 110), 0.8), ((14, 90, 130), 0.84), ((20, 120, 150), 0.88), ((40, 150, 170), 0.92))):
        ys = H * y0; pts = [(x, ys + 40 * math.sin(x * 0.012 + j * 1.3) + 25 * math.sin(x * 0.031 + j)) for x in range(0, W + 10, 10)]
        d.polygon(pts + [(W, H), (0, H)], fill=(*c, 255))
        d.line(pts, fill=(235, 245, 255, 200), width=6)
        for x, y in pts[::6]: d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(240, 250, 255, 180))
    # « الدار البيضاء » en or avec halo
    t = Image.new('RGBA', (W, H), (0, 0, 0, 0)); f = ImageFont.truetype(FONT + 'tahomabd.ttf', 170)
    bb = ImageDraw.Draw(t).textbbox((0, 0), AR_CASA, font=f); ImageDraw.Draw(t).text(((W - (bb[2] - bb[0])) / 2 - bb[0], H * 0.69), AR_CASA, font=f, fill=(240, 200, 100, 255), stroke_width=6, stroke_fill=(70, 40, 10, 255))
    im = halo(im, t.split()[3], (255, 200, 90), 30, 1.0); im = Image.alpha_composite(im, t)
    return finition(im, rng, [(232, 192, 96), (120, 200, 255), (180, 46, 52)])

def main_fatma(cx, cy, s):
    """Silhouette de khamsa (masque) : paume arrondie, trois doigts, deux pouces symétriques écartés."""
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    d.rounded_rectangle([cx - 0.5 * s, cy - 0.35 * s, cx + 0.5 * s, cy + 0.6 * s], radius=int(0.35 * s), fill=255)
    for dx, h in ((-0.27, 0.95), (0, 1.08), (0.27, 0.95)):
        d.rounded_rectangle([cx + dx * s - 0.12 * s, cy - h * s, cx + dx * s + 0.12 * s, cy], radius=int(0.12 * s), fill=255)
    for sg in (-1, 1):
        pts = [(cx + sg * 0.42 * s, cy + 0.1 * s), (cx + sg * 0.78 * s, cy - 0.25 * s), (cx + sg * 0.85 * s, cy - 0.12 * s), (cx + sg * 0.5 * s, cy + 0.4 * s)]
        d.polygon(pts, fill=255); d.ellipse([cx + sg * 0.81 * s - 0.11 * s, cy - 0.31 * s, cx + sg * 0.81 * s + 0.11 * s, cy - 0.09 * s], fill=255)
    return m.filter(ImageFilter.GaussianBlur(2))

def sahara():
    rng = random.Random(23)
    im = degrade((70, 20, 80), (225, 80, 90), (250, 175, 70))
    im = taches(im, [(150, 40, 110), (240, 120, 60), (255, 200, 90), (90, 30, 100)], 70, rng)
    im = pinceau(im, [(255, 170, 90), (200, 60, 110), (255, 220, 150), (120, 40, 120)], 1500, rng, alpha=(30, 90))
    # soleil à halos
    d = ImageDraw.Draw(im, 'RGBA'); sx, sy = W * 0.5, H * 0.56
    for k, (r, a) in enumerate(((560, 40), (440, 60), (330, 90), (240, 255))):
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 214 - k * 8, 110 + k * 20, a))
    # khamsa remplie de zellige, contour or, œil au centre
    cx, cy, s = W * 0.5, H * 0.3, W * 0.36; m = main_fatma(cx, cy, s)
    z = Image.new('RGBA', (W, H), (236, 226, 204, 255)); dz = ImageDraw.Draw(z); pas = 70; pal = [(20, 110, 90), (28, 70, 150), (180, 46, 52), (214, 172, 74)]
    for j in range(int(H / pas) + 1):
        for i in range(int(W / pas) + 1):
            x, y = i * pas + (pas / 2 if j % 2 else 0), j * pas; c = pal[(i + j) % 4]
            for rot in (0, 45):
                q = [(x + 28 * math.cos(math.radians(rot + 90 * k + 45)), y + 28 * math.sin(math.radians(rot + 90 * k + 45))) for k in range(4)]
                dz.polygon(q, fill=c + (255,))
    z.putalpha(m)
    im = halo(im, m, (255, 230, 150), 45, 1.2); im = Image.alpha_composite(im, z)
    bord = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(15)), m); lay = Image.new('RGBA', (W, H), (214, 172, 74, 0)); lay.putalpha(bord)
    im = Image.alpha_composite(im, lay)
    d = ImageDraw.Draw(im, 'RGBA'); ex, ey = cx, cy + 0.12 * s
    d.ellipse([ex - 0.2 * s, ey - 0.11 * s, ex + 0.2 * s, ey + 0.11 * s], fill=(250, 250, 245, 255), outline=(20, 20, 30, 255), width=8)
    d.ellipse([ex - 0.08 * s, ey - 0.08 * s, ex + 0.08 * s, ey + 0.08 * s], fill=(28, 70, 150, 255)); d.ellipse([ex - 0.035 * s, ey - 0.035 * s, ex + 0.035 * s, ey + 0.035 * s], fill=(10, 10, 20, 255))
    # dunes en couches + caravane sur la crête
    couches = (((205, 110, 60), 0.62, 90), ((180, 80, 50), 0.7, 120), ((140, 55, 45), 0.8, 110), ((95, 35, 40), 0.9, 80))
    crete = None
    for j, (c, y0, amp) in enumerate(couches):
        ys = H * y0; pts = [(x, ys - amp * math.sin(x * 0.004 + j * 1.7) - 0.4 * amp * math.sin(x * 0.011 + j)) for x in range(0, W + 10, 10)]
        d.polygon(pts + [(W, H), (0, H)], fill=(*c, 255))
        d.line(pts, fill=(255, 200, 130, 150), width=5)
        if j == 1: crete = pts
    for k in range(5):                                                                 # chameaux + chameliers en silhouette
        x = W * (0.18 + 0.15 * k); y = min(p[1] for p in crete if abs(p[0] - x) < 12)
        c = (40, 15, 30, 255); sc = 0.9 + 0.05 * (k % 2)
        d.ellipse([x - 55 * sc, y - 95 * sc, x + 50 * sc, y - 40 * sc], fill=c)                    # corps
        d.ellipse([x - 25 * sc, y - 125 * sc, x + 15 * sc, y - 80 * sc], fill=c)                   # bosse
        d.line([(x + 40 * sc, y - 75 * sc), (x + 78 * sc, y - 120 * sc), (x + 98 * sc, y - 118 * sc)], fill=c, width=int(16 * sc))   # cou, tête
        for dx in (-40, -20, 20, 38): d.line([(x + dx * sc, y - 50 * sc), (x + dx * sc + 4, y)], fill=c, width=int(9 * sc))
        d.polygon([(x - 12 * sc, y - 120 * sc), (x + 6 * sc, y - 120 * sc), (x + 2 * sc, y - 170 * sc), (x - 6 * sc, y - 170 * sc)], fill=c)
        d.ellipse([x - 12 * sc, y - 190 * sc, x + 8 * sc, y - 168 * sc], fill=c)
    # volutes blanches + « مرحبا »
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    volute(dl, ((60, H * 0.08), (W * 0.5, H * 0.0), (W * 1.05, H * 0.15), (W * 0.8, H * 0.46)), 14, 2, (255, 245, 225, 255))
    volute(dl, ((W - 80, H * 0.5), (W * 0.6, H * 0.6), (W * 0.1, H * 0.48), (W * 0.05, H * 0.2)), 12, 2, (255, 245, 225, 255))
    f = ImageFont.truetype(FONT + 'tahomabd.ttf', 230); bb = dl.textbbox((0, 0), AR_MARHABA, font=f)
    dl.text(((W - (bb[2] - bb[0])) / 2 - bb[0], H * 0.475), AR_MARHABA, font=f, fill=(255, 245, 225, 255), stroke_width=7, stroke_fill=(110, 30, 60, 255))
    im = halo(im, lay.split()[3], (255, 240, 200), 20, 0.9); im = Image.alpha_composite(im, lay)
    return finition(im, rng, [(255, 214, 120), (180, 46, 52), (28, 70, 150)])

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for nom, f in (('fresque', atlantique), ('fresque_g', sahara)):
        im = f(); im.save(OUT + nom + '.jpg', quality=90); im.resize((W // 4, H // 4)).save(R + 'planches/residence_zerktouni_%s_apercu.jpg' % nom, quality=88); print('FRESQUE', nom)
