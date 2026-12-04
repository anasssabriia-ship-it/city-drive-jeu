# Planches avant / après (même point, même heure) : python tools/rues_facades/planche.py avant/1600 apres/1600 [nom]
import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
R = r'C:\dev\game\comparaisons\rues_facades_20261201'
a, b = sys.argv[1], sys.argv[2]; nom = sys.argv[3] if len(sys.argv) > 3 else 'planche'
f = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', 26)
fs = sorted(glob.glob(os.path.join(R, a, '*.png')))
lignes = []
for fa in fs:
    fb = os.path.join(R, b, os.path.basename(fa))
    if not os.path.exists(fb): continue
    ia, ib = Image.open(fa).convert('RGB').resize((960, 540)), Image.open(fb).convert('RGB').resize((960, 540))
    l = Image.new('RGB', (1930, 580), (20, 20, 24)); l.paste(ia, (0, 40)); l.paste(ib, (970, 40))
    d = ImageDraw.Draw(l); n = os.path.splitext(os.path.basename(fa))[0]
    d.text((10, 6), 'AVANT  ' + n, font=f, fill=(255, 210, 120)); d.text((980, 6), 'APRÈS  ' + n, font=f, fill=(140, 220, 255))
    lignes.append(l)
for k in range(0, len(lignes), 4):
    g = lignes[k:k + 4]
    p = Image.new('RGB', (1930, 580 * len(g)))
    for i, l in enumerate(g): p.paste(l, (0, 580 * i))
    p.save(os.path.join(R, '%s_%d.jpg' % (nom, k // 4 + 1)), quality=88)
    print(os.path.join(R, '%s_%d.jpg' % (nom, k // 4 + 1)))
