"""Textures des retouches Bourgogne (2026-11-26), en Python système (PIL) -> assets/bourgogne_retouches/tex/ :
  - briques_pied.jpg : briques_ciment.png (zone24, 5,76 x 3,35 m) salie en pied (rangée du bas du grand mur #7) ;
  - mur_photo.jpg / porte_photo.jpg : l'enduit à la chaux sale et la porte en bois écaillé, découpés dans la photo de
    référence de l'utilisateur (#18), l'enduit rendu raccordable horizontalement (fondu enchaîné des bords) ;
  - peint_<couleur>.jpg : l'enduit vieilli (hotel_cloture) avec des restes de peinture (ruines #6) ;
  - terre.jpg : terre battue avec herbes (hank_courts_soil) ;
  - gazon_terrain.jpg : le gazon de l'enceinte #26 comme les autres terrains du jeu (build_pitches.py : photo
    assets/textures/pitch/grass_photo.png à 5 px/m, bandes de tonte), pour tout le rectangle (22,7 x 71,1 m).
    python tools/bourgogne_retouches/textures.py"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
R = Path('C:/dev/game'); T = R / 'assets/bourgogne_retouches/tex'; T.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(26)


def bruit(h, w, cell, rng=rng):
    t = rng.random((h // cell + 2, w // cell + 2)).astype(np.float32)
    return np.asarray(Image.fromarray((t * 255).astype(np.uint8)).resize((w + 2 * cell, h + 2 * cell), Image.BICUBIC), np.float32)[cell:cell + h, cell:cell + w] / 255


# briques salies en pied
b = np.asarray(Image.open(R / 'assets/zone24/briques_ciment.png').convert('RGB'), np.float32); H, Wd = b.shape[:2]
y = np.arange(H)[:, None] / H                                       # 0 en haut, 1 en bas
n = bruit(H, Wd, 24) * .6 + bruit(H, Wd, 6) * .4
sale = np.clip((y - .62) / .38 + (n - .5) * .5, 0, 1) ** 1.3        # bas ~1,2 m
cs = np.array([92, 80, 66], np.float32)
o = b * (1 - .75 * sale[..., None]) + cs * .75 * sale[..., None]
o *= (1 - .12 * np.clip((y - .85) / .15, 0, 1))[..., None]           # éclaboussures plus sombres au ras du sol
Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)).save(T / 'briques_pied.jpg', quality=90)

# photo de référence (#18)
ph = Image.open(r'C:\Users\anass\Pictures\Image ChatGPT 26 nov. 2026, 18_37_34.png').convert('RGB')
m = np.asarray(ph.crop((515, 427, 855, 592)).resize((830, 420), Image.BICUBIC), np.float32) * np.array([1.05, 1.01, .93], np.float32)   # (avant la borne ; réchauffé : blanc cassé)
k = 120; a = np.linspace(0, 1, k)[None, :, None]                   # raccord horizontal : fin fondue dans le début
deb = m[:, :k].copy(); m[:, :k] = deb * a + m[:, -k:] * (1 - a); m = m[:, :-k]
Image.fromarray(np.clip(m, 0, 255).astype(np.uint8)).save(T / 'mur_photo.jpg', quality=92)
ph.crop((1073, 399, 1162, 582)).resize((256, 528), Image.BICUBIC).save(T / 'porte_photo.jpg', quality=92)

# enduits peints pour les ruines
e = np.asarray(Image.open(R / 'assets/hotel_cloture/tex/enduit_vieilli.jpg').convert('RGB').resize((1024, 512)), np.float32)
lum = e.mean(-1, keepdims=True); clair = np.clip((lum - 150) / 60, 0, 1)
for nom, c in (('bleu', (120, 165, 195)), ('rose', (214, 150, 140)), ('vert', (150, 180, 140)), ('ocre', (215, 175, 110))):
    nn = bruit(512, 1024, 60)[..., None] * .6 + bruit(512, 1024, 7)[..., None] * .4
    part = np.clip((nn - .22) * 5, 0, 1) * (.35 + .65 * clair) * .85                  # peinture écaillée (petites plaques)
    t = e * (np.array(c, np.float32) * .8 + 255 * .2) / 235; o = e * (1 - part) + t * part
    Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)).save(T / ('peint_%s.jpg' % nom), quality=90)

Image.open(R / 'assets/hank_courts_soil.jpg').convert('RGB').resize((1024, 1024), Image.LANCZOS).save(T / 'terre.jpg', quality=90)

# gazon du terrain #26 : 12 px/m sur 22,66 x 71,09 m, bandes de tonte le long du terrain (comme build_pitches.py)
g = np.asarray(Image.open(R / 'assets/textures/pitch/grass_photo.png').convert('RGB'), np.float32) / 255
gh, gw = g.shape[:2]; PPM, GPPM = 12, 5.0; LX, LY = 22.66, 71.09
w, h = int(LX * PPM), int(LY * PPM)
X, Y = np.meshgrid((np.arange(w) + .5) / PPM, (np.arange(h) + .5) / PPM)
rgb = g[(Y * GPPM).astype(int) % gh, (X * GPPM).astype(int) % gw]
band = np.floor(Y / (LY / 13)).astype(int) % 2
rgb = rgb * np.where(band[..., None] == 1, 1.06, .94) * (1 + rng.normal(0, .04, (h, w, 1)))
img = Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6))
img.save(T / 'gazon_terrain.jpg', quality=92)
print('textures écrites dans', T)

# gravats (ruines #6) : morceaux de briques et de béton mélangés, poussière
rg = np.random.default_rng(6); S = 1024
br = np.asarray(Image.open(R / 'assets/zone24/briques_ciment.png').convert('RGB'), np.float32)[60:560, 40:300]   # (briques seules)
be = np.asarray(Image.open(R / 'assets/hotel_cloture/tex/beton_cloture.jpg').convert('RGB').resize((S, S)), np.float32)
o = be * .85
for _ in range(1400):                                                  # éclats : petits polygones de brique ou béton
    w, h = rg.integers(10, 46, 2); x, y = rg.integers(0, S - 46, 2)
    if rg.random() < .6:
        sx, sy = rg.integers(0, br.shape[1] - w), rg.integers(0, br.shape[0] - h); piece = br[sy:sy + h, sx:sx + w]
    else:
        piece = be[y:y + h, x:x + w] * rg.uniform(.6, 1.05)
    m = np.ones((h, w), bool); yy, xx = np.mgrid[:h, :w]; m &= (xx / w + yy / h) < rg.uniform(1.2, 2) ; m &= (xx / w - yy / h) > -rg.uniform(.6, 1)
    piece = piece * rg.uniform(.7, 1.1)
    o[y:y + h, x:x + w][m] = piece[m] * .85 + o[y:y + h, x:x + w][m] * .15
    sh = np.zeros((h, w), bool); sh[1:, 1:] = m[:-1, :-1] & ~m[1:, 1:]; o[y:y + h, x:x + w][sh] *= .55   # ombre portée
dust = bruit(S, S, 64)[..., None]; o = o * (1 - .35 * dust) + np.array([196, 186, 170], np.float32) * .35 * dust
Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)).save(T / 'gravats.jpg', quality=90)
print('gravats.jpg')

# enduit sali pour les ruines (enduit_vieilli assombri, traînées de suie / poussière)
nn = bruit(512, 1024, 30) * .5 + bruit(512, 1024, 120) * .5
yy = np.linspace(0, 1, 512)[:, None]
f = (.78 - .18 * nn - .08 * yy)[..., None]
Image.fromarray(np.clip(e * f * np.array([1., .97, .92], np.float32), 0, 255).astype(np.uint8)).save(T / 'enduit_sale.jpg', quality=90)
print('enduit_sale.jpg')
