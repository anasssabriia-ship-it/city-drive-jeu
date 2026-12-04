"""Textures de l'agence Société Générale (planche de l'utilisateur
« resultats_codex/Fiche architecturale GTA V – Société Générale.png », 1448 x 1086).
    python tools/societe_generale/prepare.py
      -> assets/societe_generale/{pierre,pavage,toit,granit,jalouse,barreaux,feuillage,dracaena}.jpg/png
         assets/societe_generale/atlas.jpg ; tools/societe_generale/atlas.json

Deux familles, parce que le mapping n'a rien à voir :
  - ce qui se répète sur des murs de 20 m (parement 1,20 x 0,60, pavage 0,90, dalles de toiture, bordure de granit,
    jalousies grises du fond, barreaudage) : **une texture par matière, tuilée en mètres** par build.py ;
  - ce qui est unique (l'enseigne avec son texte arabe, le logo rouge/noir, les reflets de palmiers dans les grands
    vitrages, les portes d'entrée, le soubassement) : **découpé dans la vue héros**, la plus grande de la planche,
    et posé dans un atlas 2048² en un seul rect par élément.

Les couleurs sont levées sur la planche (pas choisies à l'oeil) ; le grain du parement vient du grand mur plein de la
vue de côté, sans ouverture ni ombre portée.
"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'assets' / 'societe_generale'
OUT.mkdir(parents=True, exist_ok=True)
PLANCHA = sorted((HERE.parents[1] / 'resultats_codex').glob('Fiche*GTA V*.png'))[0]
SRC = Image.open(PLANCHA).convert('RGB')
rng = np.random.default_rng(7)

def arr(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def noise(h, w, scale, amp):
    n = rng.random((h // scale + 2, w // scale + 2)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    return 1 + (n - .5) * 2 * amp

def echantillon(box):
    return np.asarray(SRC.crop(box), np.float32).reshape(-1, 3).mean(0)

def crop(box, size):
    return SRC.crop(box).resize(size, Image.LANCZOS)

def panneaux(w, h, m_larg, col, pw, ph, joint_px, var, grain=None, decale=False, lumegle=1.0):
    """Panneaux avec joints creux, de w x h pixels pour m_larg metres de large (donc ppm = w / m_larg).
    Le joint se demande en pixels : à 12 mm réels (2 px à 170 px/m), la trame disparaissait totalement du rendu,
    alors que la planche montre une grille de panneaux très lisible."""
    ppm = w / m_larg
    a = col * .72                                # le joint est plus foncé que la pierre
    fond = np.zeros((h, w, 3), np.float32) + a
    for j in range(int(h / (ph * ppm)) + 2):
        off = (j % 2) * pw * ppm / 2 if decale else 0
        for i in range(-1, int(w / (pw * ppm)) + 2):
            x0, y0 = int(i * pw * ppm + off), int(j * ph * ppm)
            x1, y1 = int(x0 + pw * ppm), int(y0 + ph * ppm)
            cj = joint_px
            teinte = col * rng.uniform(1 - var, 1 + var) * lumegle
            fond[max(y0 + cj, 0):max(min(y1 - cj, h), 0), max(x0 + cj, 0):max(min(x1 - cj, w), 0)] = teinte
    if grain is not None:
        # mélange doux : à 45 %, l'ombre d'un palmier levée sur un mur se lisait en bande sombre dans les panneaux
        g = np.asarray(grain.convert('L').resize((w, h), Image.BICUBIC), np.float32)
        fond *= (g / max(g.mean(), 1e-3))[..., None] * .26 + .74
    return fond * noise(h, w, 2, .05)[..., None] * noise(h, w, 31, .04)[..., None]

# ---------------------------------------------------------------- couleurs relevées
PIERRE = echantillon((660, 300, 730, 350))                  # parement clair de la vue héros
GRAIN = crop((620, 590, 780, 660), (512, 512))              # grand mur plein de la vue de côté
print('pierre relevée', np.round(PIERRE).astype(int), 'hex #%s' % ''.join('%02x' % int(v) for v in PIERRE))
COPE = np.clip(PIERRE * 1.07, 0, 255)
GRANIT = np.array((156, 156, 158), np.float32)
BETON = np.array((196, 193, 187), np.float32)               # un ton sous le parement, sinon toit et mur se confondent
JALOUSIE = np.array((126, 130, 134), np.float32)
ARRAS = np.array((40, 42, 45), np.float32)

# ---------------------------------------------------------------- tuilées
# Le grain pris sur un mur réel (joints + ombre d'un palmier) se répétait en tiles et imprimait des fantômes de
# fenêtres sur toute la façade : le parement reste donc purement bruité, à deux longueurs d'onde.
# Joints en pixels : à 12 mm réels (2 px), la grille de panneaux disparaissait du rendu.
arr(panneaux(1024, 512, 6.0, PIERRE, 1.2, .6, 4, .075, None)).save(OUT / 'pierre.jpg', quality=92)     # 6 x 3 m
arr(panneaux(512, 256, 3.0, COPE, .6, .3, 4, .03)).save(OUT / 'coping.jpg', quality=92)                # 3 x 1,5 m
arr(panneaux(512, 512, 3.6, PIERRE * .98, .9, .9, 4, .05, decale=True)).save(OUT / 'pavage.jpg', quality=90)
arr(panneaux(512, 256, 9.0, BETON, 3.0, 1.5, 3, .04)).save(OUT / 'toit.jpg', quality=90)               # 9 x 4,5 m
# Bordure de voirie presque unie : une bande de 0,45 m ne montre qu'une tranche de la trame, et le coup d'œil cille.
arr(panneaux(512, 256, 6.0, GRANIT, 1.5, 1.0, 2, .05)).save(OUT / 'granit.jpg', quality=92)            # 6 x 3 m

jl = np.zeros((256, 256, 3), np.float32)
for y in range(256):
    clair = (y % 16) < 9
    jl[y] = JALOUSIE * (1.0 if clair else .58)
jl *= noise(256, 256, 5, .06)[..., None]
arr(jl).save(OUT / 'jalouse.jpg', quality=92)

# ---------------------------------------------------------------- barreaudage (alpha)
B = Image.new('RGBA', (512, 256), (0, 0, 0, 0))
d = ImageDraw.Draw(B)
for i in range(0, 512, 16):                                  # 16 barreaux pour 2,24 m -> 0,14 m d'entraxe
    d.rectangle([i, 8, i + 5, 256], fill=(30, 32, 34, 255))
    d.rectangle([i, 8, i + 5, 12], fill=(30, 32, 34, 255))
d.rectangle([0, 20, 512, 28], fill=(30, 32, 34, 255))        # lisse haute
d.rectangle([0, 150, 512, 158], fill=(30, 32, 34, 255))      # lisse basse
B.save(OUT / 'barreaux.png')

# ---------------------------------------------------------------- végétal (cartes alpha)
def feuilles(nom, taille, nb, couleur, forme, dens):
    F = Image.new('RGBA', (taille, taille), (0, 0, 0, 0))
    d = ImageDraw.Draw(F)
    for k in range(nb):
        a = rng.uniform(0, 2 * math.pi)
        rr = (taille * .46) * math.sqrt(rng.random())
        cx, cy = taille / 2 + rr * math.cos(a), taille * .55 + rr * math.sin(a) * .8
        L, Wd = rng.uniform(*forme[0]), rng.uniform(*forme[1])
        t = rng.uniform(0, 2 * math.pi)
        g = rng.uniform(*dens)
        lueur = .72 + .28 * (1 - (cy / taille))               # le dessus de haie est plus clair, comme sur la planche
        col = (int(couleur[0] * g * lueur), int(couleur[1] * g * lueur), int(couleur[2] * g * lueur), 255)
        pts = [(cx + L * math.cos(t) * s - Wd * math.sin(t) * q, cy + L * math.sin(t) * s + Wd * math.cos(t) * q)
               for s, q in ((-1, 0), (-.3, 1), (.4, .8), (1, 0), (.4, -.8), (-.3, -1))]
        d.polygon(pts, fill=col)
    F.save(OUT / nom)

# Haie taillée : bande rectangulaire pleine (et non un disque de feuilles) — posée côte à côte, une carte disque se
# lit en boule séparée, ce que la planche ne montre pas : le parement de haie est un ruban continu.
F = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
d = ImageDraw.Draw(F)
for k in range(15000):
    x = rng.uniform(0, 512)
    ytop = 26 + 14 * math.sin(x * .021) + 8 * math.sin(x * .05 + 1.3)   # silhouette supérieure à peine ondulée
    y = rng.uniform(ytop, 512)
    L, Wd = rng.uniform(8, 17), rng.uniform(4, 8)
    t = rng.uniform(0, 2 * math.pi)
    g = rng.uniform(.55, 1.25)
    lueur = .70 + .30 * (1 - (y - ytop) / max(512 - ytop, 1))            # le dessus est plus clair, comme planche
    col = (int(86 * g * lueur), int(150 * g * lueur), int(58 * g * lueur), 255)
    pts = [(x + L * math.cos(t) * s - Wd * math.sin(t) * q, y + L * math.sin(t) * s + Wd * math.cos(t) * q)
           for s, q in ((-1, 0), (-.3, 1), (.4, .8), (1, 0), (.4, -.8), (-.3, -1))]
    d.polygon(pts, fill=col)
F.save(OUT / 'feuillage.png')

F = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
d = ImageDraw.Draw(F)
for k in range(240):
    a = rng.uniform(-math.pi * .96, -math.pi * .04)
    L = rng.uniform(110, 250)
    cx, cy = 256 + rng.uniform(-46, 46), 500
    x2, y2 = cx + math.cos(a) * L, cy + math.sin(a) * L
    g = rng.uniform(.55, 1.25)
    col = (int(64 * g), int(132 * g), int(52 * g), 255)
    d.line([(cx, cy), (x2, y2)], fill=col, width=int(rng.uniform(3, 8)))
F = F.filter(ImageFilter.GaussianBlur(.5))
F.save(OUT / 'dracaena.png')

# ---------------------------------------------------------------- atlas : l'unique
A = Image.new('RGB', (2048, 2048), (128, 128, 128))
RECTS = {}

def put(nom, img, x, y):
    A.paste(img, (x, y))
    RECTS[nom] = [x, y, img.width, img.height]

def vitrage(w, h, nx, nz, teinte, cadre_c, cadre_px, bande_ciel=True):
    """Carte de vitrage à petits bois dessinée (les grands vitrages visibles viennent d'un découpage de la planche) :
    le haut du carreau voit le ciel, le bas la végétation. Les palmiers dessinés faisaient des astérisques lisibles :
    seul un dégradé propre reste."""
    a = np.zeros((h, w, 3), np.float32)
    haut, bas = np.array((74, 138, 196), np.float32), np.array((44, 62, 44), np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    t = (yy / max(h - 1, 1))[..., None]
    p = (1 - t) ** 1.5
    a[:] = (haut * p + bas * (1 - p)) * teinte
    if bande_ciel:
        a *= (0.78 + 0.34 * np.clip(1 - 0.7 * ((xx - yy * .5) / max(w, 1)), 0, 1))[..., None]
    for i in range(nx + 1):
        x = int(i * w / nx) - cadre_px // 2
        a[:, max(x, 0):min(x + cadre_px, w)] = cadre_c
    for j in range(nz + 1):
        y = int(j * h / nz) - cadre_px // 2
        a[max(y, 0):min(y + cadre_px, h), :] = cadre_c
    return a * noise(h, w, 3, .03)[..., None]

CADRE_ALU = np.array((198, 200, 202), np.float32)
CADRE_NOIR = np.array((38, 40, 43), np.float32)

put('enseigne', crop((598, 86, 898, 148), (1024, 194)), 0, 0)            # logo + arabe + SOCIETE GENERALE
put('logo', crop((610, 96, 652, 130), (208, 170)), 1024, 0)              # carré rouge/noir seul
put('verre_haut', crop((556, 243, 682, 315), (504, 288)), 1232, 0)        # reflet de palmier, sans le rebord clair
put('verre_vide', crop((754, 238, 862, 306), (432, 272)), 0, 194)         # vitrage du vide, sans l'appui clair du bas
put('porte', crop((786, 392, 850, 468), (300, 355)), 456, 194)           # doubles portes vitrées, sans le buisson
put('soubassement', crop((472, 464, 618, 499), (600, 148)), 784, 194)    # muret + bordure de granit
put('enseigne_petite', crop((598, 86, 898, 148), (512, 97)), 1232, 368)  # plaque du mur de côté
put('win_alu', arr(vitrage(512, 256, 3, 2, np.array((1., 1., 1.), np.float32), CADRE_ALU, 12)), 0, 1412)
put('win_noir', arr(vitrage(512, 256, 2, 2, np.array((.72, .82, .74), np.float32), CADRE_NOIR, 10)), 512, 1412)
put('win_slot', arr(vitrage(160, 512, 1, 4, np.array((.62, .7, .62), np.float32), CADRE_NOIR, 12, False)), 1024, 1412)
put('win_bande', arr(vitrage(1024, 256, 6, 1, np.array((.9, .95, .9), np.float32), CADRE_ALU, 10)), 1184, 0)
# intérieur vu derrière la porte : sombre, plafond éclairé (rect 320 x 256)
it = np.zeros((256, 320, 3), np.float32)
it[:] = (26, 24, 22)
it[0:64] = (232, 224, 204)
for k in range(4):
    it[16:40, 30 + k * 74:58 + k * 74] = (255, 242, 212)
put('interior', arr(it * noise(256, 320, 5, .05)[..., None]), 1536, 1412)

SW = {'black': (26, 27, 29), 'alu': (198, 200, 202), 'steel': (150, 152, 156), 'soil': (72, 52, 38),
      'pot': (74, 76, 78), 'white': (236, 234, 228), 'lght': (255, 238, 200), 'red': (200, 24, 34),
      'dark': (24, 26, 30), 'roof_dark': (104, 106, 108), 'bitume': (58, 58, 60), 'pierre': tuple(int(v) for v in PIERRE)}
for i, (n, c) in enumerate(SW.items()):
    put('sw_' + n, Image.new('RGB', (32, 32), c), 1536 + (i % 8) * 32, 1668 + (i // 8) * 32)

A.save(OUT / 'atlas.jpg', quality=92)
(HERE / 'atlas.json').write_text(json.dumps({'size': 2048, 'rects': RECTS}, indent=1))

# ---------------------------------------------------------------- calques alpha (une seule matière transparente)
CAL = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
CALQ = {}
for nom, (x, y) in (('feuillage', (0, 0)), ('dracaena', (512, 0)), ('barreaux', (0, 512))):
    im = Image.open(OUT / ('%s.png' % nom)).convert('RGBA')
    CAL.paste(im, (x, y))
    CALQ[nom] = [x, y, im.width, im.height]
CAL.save(OUT / 'calques.png')
at = json.loads((HERE / 'atlas.json').read_text())
at['calques'] = {'size': 1024, 'rects': CALQ}
(HERE / 'atlas.json').write_text(json.dumps(at, indent=1))
print('atlas', len(RECTS), 'rects ; tuilées : pierre coping pavage toit granit jalouse ; calques : feuillage dracaena barreaux')
