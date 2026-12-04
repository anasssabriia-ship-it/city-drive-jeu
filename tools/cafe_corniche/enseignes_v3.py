"""Inscriptions nettes du coffee shop devant l'Opéra (2026-11-09, l'utilisateur : « refine ce coffee : l'écriture
"coffee shop", les fenêtres, les escaliers »). Les découpes de la planche (85 x 145 px) donnaient des lettres
illisibles : tout est redessiné ici, d'après la planche (tools/cafe_corniche/reference.png).
- enseigne_v3.jpg : le panneau vertical noir de la travée de gauche (1,8 x 3,4 m) : COFFEESHOP, CAFÉ & ROASTERY,
  le médaillon vert à la tasse, « Specialty Coffee / Pastries » en cursive ;
- enseigne_terrasse_v3.jpg : le caisson noir au-dessus de la terrasse (2,4 x 0,9 m) ;
- logo_v3.png : le médaillon gravé blanc sur les vitrines (transparence) ;
- store_v3.jpg : la toile noire des stores, médaillon gris ;
- salle_v3.jpg : la salle vue à travers les vitrines (suspensions allumées : celle du café Les Vagues) ;
- marches_v3.jpg : la pierre beige des marches (crépi du jeu teinté, veines et joints).
    python3 tools/cafe_corniche/enseignes_v3.py"""
import math, shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
OUT = ROOT / 'assets/cafe_corniche/tex'
F_BOLD = '/usr/share/fonts/opentype/urw-base35/NimbusSansNarrow-Bold.otf'
F_ROUND = '/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf'
F_SMALL = '/usr/share/fonts/truetype/lato/Lato-Bold.ttf' if Path('/usr/share/fonts/truetype/lato/Lato-Bold.ttf').exists() else F_ROUND
F_SCRIPT = '/usr/share/fonts/opentype/urw-base35/Z003-MediumItalic.otf'
font = lambda f, s: ImageFont.truetype(f, s)
VERT, BLANC, NOIR = (22, 104, 70), (246, 244, 236), (20, 21, 23)


def ajuste(d, txt, f_file, taille, largeur):
    """La police la plus grande (<= taille) qui fait tenir txt dans largeur px."""
    while taille > 8 and d.textlength(txt, font=font(f_file, taille)) > largeur: taille -= 2
    return font(f_file, taille)


def espace(d, xy, txt, f, fill, track, anchor='mm'):
    """Texte espacé (lettres écartées de track px), centré sur xy."""
    w = sum(d.textlength(c, font=f) for c in txt) + track * (len(txt) - 1)
    x = xy[0] - w / 2
    for c in txt:
        d.text((x, xy[1]), c, font=f, fill=fill, anchor='lm'); x += d.textlength(c, font=f) + track


def tasse(d, cx, cy, r, col, lw):
    """La tasse fumante du médaillon (traits)."""
    w, h = r * .9, r * .62
    d.rounded_rectangle((cx - w / 2, cy - h * .2, cx + w / 2, cy + h * .8), radius=r * .22, outline=col, width=lw)
    d.arc((cx + w / 2 - lw, cy - h * .05, cx + w / 2 + r * .32, cy + h * .45), -90, 90, fill=col, width=lw)
    d.line((cx - w * .75, cy + h * .95, cx + w * .75, cy + h * .95), fill=col, width=lw)
    for k in (-1, 0, 1):
        x = cx + k * w * .25
        d.arc((x - r * .08, cy - h * .95, x + r * .08, cy - h * .55), 90, 270, fill=col, width=max(2, lw // 2))
        d.arc((x - r * .08, cy - h * .6, x + r * .08, cy - h * .25), -90, 90, fill=col, width=max(2, lw // 2))


def texte_cercle(img, cx, cy, r, txt, f, fill, debut, sens=1):
    """Lettres posées sur un cercle (sens 1 : en haut, lues de gauche à droite ; -1 : en bas)."""
    d = ImageDraw.Draw(img)
    larg = [d.textlength(c, font=f) for c in txt]; tot = sum(larg) + 2 * (len(txt) - 1)
    a = debut - sens * (tot / r) / 2
    for c, w in zip(txt, larg):
        a_c = a + sens * (w / 2) / r
        tile = Image.new('RGBA', (int(f.size * 1.6), int(f.size * 1.6)), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((tile.width / 2, tile.height / 2), c, font=f, fill=fill, anchor='mm')
        rot = math.degrees(-a_c) - 90 if sens == 1 else math.degrees(-a_c) + 90
        tile = tile.rotate(rot, resample=Image.BICUBIC)
        x, y = cx + r * math.cos(a_c), cy + r * math.sin(a_c)
        img.alpha_composite(tile, (int(x - tile.width / 2), int(y - tile.height / 2)))
        a += sens * (w + 2) / r


def medaillon(size, anneau, fond, texte, trait, haut='COFFEE SHOP', bas='CAFÉ', alpha_fond=255):
    S = size * 2                                                  # (dessiné en double puis réduit : bords nets)
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(img); c = S / 2
    d.ellipse((4, 4, S - 4, S - 4), fill=(*anneau, alpha_fond), outline=(*trait, 255), width=int(S * .025))
    d.ellipse((S * .2, S * .2, S * .8, S * .8), fill=(*fond, alpha_fond), outline=(*trait, 255), width=int(S * .02))
    f = font(F_ROUND, int(S * .1))
    texte_cercle(img, c, c, S * .4, haut, f, (*texte, 255), -math.pi / 2, 1)
    texte_cercle(img, c, c, S * .4, bas, f, (*texte, 255), math.pi / 2, -1)
    for a in (math.pi, 0):
        x, y = c + S * .4 * math.cos(a), c + S * .4 * math.sin(a)
        d.ellipse((x - S * .018, y - S * .018, x + S * .018, y + S * .018), fill=(*texte, 255))
    tasse(d, c, c + S * .02, S * .26, (*trait, 255), int(S * .022))
    return img.resize((size, size), Image.LANCZOS)


# --- le panneau vertical (1,8 x 3,4 m) --------------------------------------------------------------------------------
W, H = 540, 1020
img = Image.new('RGBA', (W, H), (*NOIR, 255)); d = ImageDraw.Draw(img)
d.rectangle((6, 6, W - 7, H - 7), outline=(70, 72, 76, 255), width=5)
d.text((W / 2, 120), 'COFFEESHOP', font=ajuste(d, 'COFFEESHOP', F_BOLD, 130, W - 70), fill=BLANC, anchor='mm')
espace(d, (W / 2, 205), 'CAFÉ & ROASTERY', font(F_SMALL, 36), (220, 218, 210), 6)
m = medaillon(340, VERT, VERT, BLANC, BLANC)
img.alpha_composite(m, ((W - 340) // 2, 280))
fs = ajuste(d, 'Specialty Coffee', F_SCRIPT, 96, W - 60)
d.text((W / 2, 760), 'Specialty Coffee', font=fs, fill=BLANC, anchor='mm')
d.text((W / 2, 880), 'Pastries', font=fs, fill=BLANC, anchor='mm')
img.convert('RGB').save(OUT / 'enseigne_v3.jpg', quality=93)
# --- le caisson de la terrasse (2,4 x 0,9 m) --------------------------------------------------------------------------
W, H = 768, 288
img = Image.new('RGB', (W, H), NOIR); d = ImageDraw.Draw(img)
d.rectangle((5, 5, W - 6, H - 6), outline=(70, 72, 76), width=5)
d.text((W / 2, 118), 'COFFEE SHOP', font=ajuste(d, 'COFFEE SHOP', F_ROUND, 122, W - 70), fill=BLANC, anchor='mm')
espace(d, (W / 2, 222), 'CAFÉ & ROASTERY', font(F_SMALL, 40), (220, 218, 210), 8)
img.save(OUT / 'enseigne_terrasse_v3.jpg', quality=93)
# --- le médaillon gravé des vitrines (blanc, fond transparent) --------------------------------------------------------
m = medaillon(512, (240, 240, 236), (60, 66, 70), (60, 66, 70), (236, 236, 232), bas='COFFEE', alpha_fond=225)
m.save(OUT / 'logo_v3.png')
# --- la toile des stores --------------------------------------------------------------------------------------------
W, H = 1024, 384
rng = np.random.default_rng(3)
toile = (np.full((H, W, 3), 30.0) + rng.normal(0, 4, (H, W, 1))).clip(0, 255).astype(np.uint8)
img = Image.fromarray(toile).filter(ImageFilter.GaussianBlur(.6)).convert('RGBA')
m = medaillon(150, (52, 54, 57), (30, 31, 33), (95, 98, 102), (95, 98, 102), alpha_fond=255)
img.alpha_composite(m, ((W - 150) // 2, 40))
img.convert('RGB').save(OUT / 'store_v3.jpg', quality=92)
# --- la salle derrière les vitrines ----------------------------------------------------------------------------------
shutil.copy(ROOT / 'assets/cafe_vagues/cafe_salle.jpg', OUT / 'salle_v3.jpg')
# --- la vitrine : la 3e baie de la planche, agrandie x4 (tools/upscale_x4.py -> reference_x4.png) : reflets de palmiers,
# suspension allumée, banquette ; sans médaillon (posé net par-dessus dans build.py)
Image.open(HERE / 'reference_x4.png').convert('RGB').crop((1105 * 4, 186 * 4, 1197 * 4, 402 * 4)).save(OUT / 'vitrine_v3.jpg', quality=92)
# --- la pierre des marches --------------------------------------------------------------------------------------------
P = np.asarray(Image.open(ROOT / 'assets/textures/v2/plaster.jpg').convert('RGB').resize((512, 512)), float)
P = (P / P.mean((0, 1)) - 1) * .45 + 1
pierre = P * np.array([214, 198, 170])
for y in (0, 1, 2, 255, 256, 257, 511):                            # (joints horizontaux)
    pierre[y % 512] *= .78
for x in (0, 1, 340, 341):                                       # (joints verticaux, décalés)
    pierre[:256, x] *= .8
for x in (170, 171, 500, 501):
    pierre[256:, x] *= .8
Image.fromarray(pierre.clip(0, 255).astype(np.uint8)).save(OUT / 'marches_v3.jpg', quality=92)
print('écrit', sorted(p.name for p in OUT.glob('*_v3.*')))
