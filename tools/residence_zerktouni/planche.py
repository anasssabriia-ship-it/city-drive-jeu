"""Résidence Zerktouni (2026-12-03, l'utilisateur : élévation d'une tour + photo réelle avec une pub Coca-Cola sur le flanc ;
« change les panneaux : un seul panneau uni, Résidence Zerktouni en arabe et en français comme sur la photo ; du côté droit,
à la place de la publicité, un graffiti que tu génères, en rapport avec le Maroc »).
  1. planche : les 5 enseignes du socle (BMCE, Orange, CIH, Pharmacie, aramex) remplacées par UN bandeau uni sur toute la
     largeur : « Résidence Zerktouni » | « إقامة الزرقطوني » (formes arabes contextuelles écrites à la main : pas de moteur
     de mise en forme sur ce PC) ; cadre rouge d'aramex repeint en pierre.
  2. fresque graffiti du flanc droit (portrait, 12 x 30 m) : coucher de soleil sur Casablanca, minaret de la mosquée
     Hassan II à bandes de zellige, étoile verte du drapeau dans un disque rouge, « CASA » en lettres bulles et « المغرب »,
     frise de zellige à étoiles à 8 branches, coulures et éclaboussures de bombe.
    python tools/residence_zerktouni/planche.py [fresque]   -> assets/zerktouni/planches/residence_zerktouni.png
                                                              (fresque : assets/zerktouni/textures/residence_zerktouni/fresque.jpg)"""
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = 'C:/dev/game/assets/zerktouni/'
FONT = 'C:/Windows/Fonts/'
AR_RESIDENCE = ''.join(['\uFEF2', '\uFEE7', '\uFEEE', '\uFEC4', '\uFED7', '\uFEAD', '\uFEB0', '\uFEDF', '\uFE8D']) + ' ' + ''.join(['\uFE94', '\uFEE3', '\uFE8E', '\uFED7', '\uFE87'])   # إقامة الزرقطوني (ordre visuel)
AR_MAGHRIB = ''.join(['\uFE8F', '\uFEAE', '\uFED0', '\uFEE4', '\uFEDF', '\uFE8D'])                                                                                    # المغرب (ordre visuel)

def planche():
    im = Image.open(R + 'source_photos/residence_zerktouni_origine.png').convert('RGB'); a = np.asarray(im).copy()
    # cadre rouge d'aramex (montants rouges autour du rideau) -> pierre des piliers voisins
    zone = a[1185:1300, 900:1080].astype(int); rouge = (zone[..., 0] > 150) & (zone[..., 1] < 90) & (zone[..., 2] < 90)
    pierre = np.median(a[1220:1290, 880:890].reshape(-1, 3), 0).astype(np.uint8)          # (pilier de pierre voisin)
    zone = zone.astype(np.uint8); zone[rouge] = pierre; a[1185:1300, 900:1080] = zone
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    # bandeau uni sur toute la largeur du socle (y 1146..1213)
    x0, x1, y0, y1 = 16, 1081, 1146, 1213
    fond = (241, 239, 234); d.rectangle([x0, y0, x1, y1], fill=fond)
    d.line([(x0, y0), (x1, y0)], fill=(205, 203, 198), width=2); d.line([(x0, y1), (x1, y1)], fill=(150, 148, 143), width=3)
    # (2026-12-04, l'utilisateur : « l'écriture est un peu grande, fais-la comme sur la photo ») : comme sur la photo réelle,
    # lettres capitales sombres en relief, espacées, posées directement sur le socle blanc (plus de panneau ni de filet)
    K = 4; W, H = (x1 - x0) * K, (y1 - y0) * K; g = Image.new('RGB', (W, H), fond); dg = ImageDraw.Draw(g)
    fr = ImageFont.truetype(FONT + 'arialbd.ttf', 22 * K); fa = ImageFont.truetype(FONT + 'tahomabd.ttf', 28 * K)
    encre = (58, 54, 50); ombre = (200, 198, 193)
    x = int(W * 0.26)
    for c in 'RÉSIDENCE  ZERKTOUNI':
        bb = dg.textbbox((0, 0), c, font=fr); yy = (H - (bb[3] - bb[1])) // 2 - bb[1] + 4 * K
        dg.text((x + 2 * K, yy + 2 * K), c, font=fr, fill=ombre); dg.text((x, yy), c, font=fr, fill=encre)   # (ombre portée : lettres en relief)
        x += (bb[2] - bb[0]) + 7 * K
    ba = dg.textbbox((0, 0), AR_RESIDENCE, font=fa); xa = int(W * 0.72); ya = (H - (ba[3] - ba[1])) // 2 - ba[1]
    dg.text((xa + 2 * K, ya + 2 * K), AR_RESIDENCE, font=fa, fill=ombre); dg.text((xa, ya), AR_RESIDENCE, font=fa, fill=encre)
    im.paste(g.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    im.save(R + 'planches/residence_zerktouni.png'); im.crop((0, 1130, 1122, 1310)).save(R + 'planches/residence_zerktouni_bandeau.jpg', quality=92)
    print('PLANCHE ok')

def fresque(W=1200, H=3000, out=None):
    rng = random.Random(7)
    y = np.linspace(0, 1, H)[:, None]
    haut, bas = np.array([24, 42, 92]), np.array([238, 132, 52])                   # ciel du soir -> orange
    grad = (haut * (1 - y) + bas * y)[..., None].repeat(W, 1).reshape(H, 3, W).transpose(0, 2, 1) if False else None
    ciel = (haut[None, None, :] * (1 - y[..., None]) + bas[None, None, :] * y[..., None]) * np.ones((H, W, 1))
    im = Image.fromarray(ciel.astype(np.uint8)); d = ImageDraw.Draw(im, 'RGBA')
    # soleil
    d.ellipse([W * 0.55, H * 0.55, W * 0.95, H * 0.55 + W * 0.4], fill=(255, 200, 80, 255))
    # silhouette de la ville (immeubles, palmiers) en bas
    xb = 0
    while xb < W:
        w_ = rng.randint(60, 150); h_ = rng.randint(180, 420); d.rectangle([xb, H * 0.86 - h_, xb + w_, H], fill=(48, 26, 52, 255)); xb += w_ + rng.randint(0, 20)
    # minaret de la mosquée Hassan II (à gauche) : fût à bandes de zellige vert / bleu, lanterne, flèche
    mx0, mx1, mt = W * 0.08, W * 0.3, H * 0.18
    d.rectangle([mx0, mt, mx1, H], fill=(232, 214, 180, 255), outline=(20, 20, 20, 255), width=8)
    for k in range(9):
        yy = mt + 60 + k * 230
        for i in range(6):
            cx = mx0 + (mx1 - mx0) * (i + 0.5) / 6; c = (20, 120, 90, 255) if (i + k) % 2 else (30, 80, 160, 255)
            d.polygon([(cx, yy), (cx + 18, yy + 30), (cx, yy + 60), (cx - 18, yy + 30)], fill=c)
        d.rectangle([mx0 + 15, yy + 90, mx1 - 15, yy + 160], fill=(30, 100, 80, 255))
        d.arc([mx0 + 40, yy + 85, mx1 - 40, yy + 200], 180, 360, fill=(20, 20, 20, 255), width=6)
    d.rectangle([mx0 + 20, mt - 160, mx1 - 20, mt], fill=(232, 214, 180, 255), outline=(20, 20, 20, 255), width=8)
    d.polygon([((mx0 + mx1) / 2 - 30, mt - 160), ((mx0 + mx1) / 2 + 30, mt - 160), ((mx0 + mx1) / 2, mt - 330)], fill=(212, 170, 60, 255), outline=(20, 20, 20, 255))
    for k in range(3): d.ellipse([(mx0 + mx1) / 2 - 16, mt - 360 - k * 50, (mx0 + mx1) / 2 + 16, mt - 328 - k * 50], fill=(230, 190, 70, 255), outline=(20, 20, 20, 255), width=3)
    # étoile du drapeau : disque rouge + pentagramme vert (traits épais, contour noir façon graffiti)
    cx, cy, rr = W * 0.62, H * 0.3, W * 0.33
    d.ellipse([cx - rr - 14, cy - rr - 14, cx + rr + 14, cy + rr + 14], fill=(15, 15, 15, 255))
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(198, 30, 45, 255))
    pts = [(cx + rr * 0.78 * math.sin(math.radians(90 + 144 * i + 90)) * -1, cy - rr * 0.78 * math.cos(math.radians(144 * i))) for i in range(6)]
    pts = [(cx + rr * 0.78 * math.sin(math.radians(144 * i)), cy - rr * 0.78 * math.cos(math.radians(144 * i))) for i in range(6)]
    d.line(pts, fill=(10, 10, 10, 255), width=58, joint='curve'); d.line(pts, fill=(0, 122, 61, 255), width=40, joint='curve')
    # coulures sous les lettres + éclaboussures
    for i in range(70):
        x = rng.uniform(80, W - 80); y0 = H * 0.66 + rng.uniform(0, 60); l = rng.uniform(40, 260); c = rng.choice([(255, 214, 40, 220), (198, 30, 45, 200), (0, 122, 61, 200)])
        d.line([(x, y0), (x, y0 + l)], fill=c, width=rng.randint(5, 11)); d.ellipse([x - 7, y0 + l - 6, x + 7, y0 + l + 8], fill=c)
    # « CASA » en lettres bulles (contour noir épais, reflets blancs), légèrement inclinées
    lettres = Image.new('RGBA', (W, 700), (0, 0, 0, 0)); dl = ImageDraw.Draw(lettres)
    f = ImageFont.truetype(FONT + 'segoeuib.ttf', 360)
    dl.text((60, 120), 'CASA', font=f, fill=(255, 214, 40, 255), stroke_width=26, stroke_fill=(15, 15, 15, 255))
    dl.text((60, 120), 'CASA', font=f, fill=(255, 214, 40, 255))                               # (remplissage plein)
    dl.text((48, 104), 'CASA', font=ImageFont.truetype(FONT + 'segoeuib.ttf', 360), fill=None, stroke_width=0) if False else None
    lettres = lettres.rotate(8, resample=Image.BICUBIC, expand=False)
    im.paste(lettres, (0, int(H * 0.55)), lettres)
    # « المغرب » en dessous, vert bordé de blanc
    fa = ImageFont.truetype(FONT + 'tahomabd.ttf', 230)
    d.text((W * 0.12, H * 0.73), AR_MAGHRIB, font=fa, fill=(0, 140, 70, 255), stroke_width=16, stroke_fill=(250, 250, 250, 255))
    for i in range(900):
        x, y_ = rng.uniform(0, W), rng.uniform(0, H); r_ = rng.uniform(1, 6); c = rng.choice([(255, 255, 255, 120), (255, 214, 40, 150), (198, 30, 45, 140), (10, 10, 10, 120)])
        d.ellipse([x - r_, y_ - r_, x + r_, y_ + r_], fill=c)
    # frise de zellige (étoiles à 8 branches) en haut et en bas
    def frise(y0, h):
        d.rectangle([0, y0, W, y0 + h], fill=(242, 236, 222, 255))
        n = int(W / h)
        for i in range(n + 1):
            cx, cy = (i + 0.5) * W / n, y0 + h / 2; s = h * 0.42
            for rot in (0, 45):
                q = [(cx + s * math.cos(math.radians(rot + 90 * k + 45)) * 0.75, cy + s * math.sin(math.radians(rot + 90 * k + 45)) * 0.75) for k in range(4)]
                d.polygon(q, fill=(28, 90, 150, 255) if rot else (20, 125, 95, 255))
            d.ellipse([cx - s * 0.2, cy - s * 0.2, cx + s * 0.2, cy + s * 0.2], fill=(212, 170, 60, 255))
        d.line([(0, y0), (W, y0)], fill=(20, 20, 20, 255), width=8); d.line([(0, y0 + h), (W, y0 + h)], fill=(20, 20, 20, 255), width=8)
    frise(0, 150); frise(H - 150, 150)
    # grain de mur peint (la peinture suit l'enduit)
    g = np.asarray(im).astype(float); bruit = np.random.default_rng(3).normal(0, 6, g.shape[:2])[..., None]
    im = Image.fromarray(np.clip(g + bruit, 0, 255).astype(np.uint8)).filter(ImageFilter.SMOOTH)
    out = out or (R + 'textures/residence_zerktouni/fresque.jpg'); os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, quality=90); im.resize((W // 4, H // 4)).save(R + 'planches/residence_zerktouni_fresque_apercu.jpg', quality=88)
    print('FRESQUE', out)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'fresque': fresque()
    else: planche()                        # (fresques : tools/residence_zerktouni/fresques.py)
