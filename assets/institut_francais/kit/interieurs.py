"""Institut Français : fonds d'intérieur recadrés dans l'élévation (vus à travers le verre transparent) + drapeau.
    python assets/institut_francais/kit/interieurs.py"""
import numpy as np
from PIL import Image, ImageFilter
D = 'C:/dev/game/assets/institut_francais/'
im = Image.open(D + 'source/reference.png').convert('RGB')
def sans_jaune(c):
    a = np.asarray(c).astype(int); m = (a[..., 0] > 140) & (a[..., 1] > 120) & (a[..., 2] < a[..., 1] - 35)
    flou = np.asarray(c.filter(ImageFilter.GaussianBlur(18))).astype(int)
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(13))) > 0
    a[m] = flou[m]; return Image.fromarray(a.astype(np.uint8))
a_ = im.crop((430, 470, 900, 940)); a_.paste(a_.crop((0, 232, a_.width, 292)), (0, 170))       # bande des lettres jaunes remplacée par la bande juste en dessous
sans_jaune(a_).save(D + 'kit/int_atrium.jpg', quality=90)       # (« EXPOSITION » refait en 3D)
c = im.crop((960, 525, 1145, 940)); t = Image.new('RGB', (c.width * 3, c.height))
for i in range(3): t.paste(c if i % 2 == 0 else c.transpose(Image.FLIP_LEFT_RIGHT), (i * c.width, 0))
t.save(D + 'kit/int_droite.jpg', quality=90)
im.crop((262, 562, 402, 940)).save(D + 'kit/int_courbe.jpg', quality=90)
f = Image.new('RGB', (300, 200), (255, 255, 255)); f.paste((0, 35, 149), (0, 0, 100, 200)); f.paste((237, 41, 57), (200, 0, 300, 200))
f.save(D + 'kit/drapeau.jpg', quality=92); print('ok')
