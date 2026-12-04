# Planches avant / après de la terrasse du café Aria (mêmes points de vue, 16h) -> comparaisons/bache_aria_20261202/
import os
from PIL import Image, ImageDraw, ImageFont
R = r'C:\dev\game\comparaisons\bache_aria_20261202'
try: F = ImageFont.truetype('arial.ttf', 30); f2 = ImageFont.truetype('arial.ttf', 22)
except Exception: F = f2 = ImageFont.load_default()
def planche(paires, sortie, titre, w=960):
    ims = []
    for a, b, leg in paires:
        if not (os.path.exists(a) and os.path.exists(b)): continue
        A = Image.open(a).convert('RGB'); B = Image.open(b).convert('RGB')
        h = int(A.height * w / A.width); A = A.resize((w, h)); B = B.resize((w, int(B.height * w / B.width)))
        row = Image.new('RGB', (2*w + 10, max(A.height, B.height) + 40), (20, 20, 20))
        row.paste(A, (0, 40)); row.paste(B, (w + 10, 40))
        d = ImageDraw.Draw(row); d.text((10, 6), 'AVANT  ' + leg, fill=(255, 220, 120), font=f2); d.text((w + 20, 6), 'APRÈS  ' + leg, fill=(140, 255, 160), font=f2)
        ims.append(row)
    if not ims: return
    H = sum(i.height for i in ims) + 60
    out = Image.new('RGB', (ims[0].width, H), (10, 10, 10)); ImageDraw.Draw(out).text((10, 12), titre, fill=(255, 255, 255), font=F)
    y = 60
    for i in ims: out.paste(i, (0, y)); y += i.height
    out.save(os.path.join(R, sortie), quality=88); print('planche', sortie)
for h in ('1600', '2130'):
    av, ap = os.path.join(R, 'avant', h), os.path.join(R, 'apres', h)
    noms = sorted(f for f in os.listdir(av) if f.endswith('.jpg'))
    planche([(os.path.join(av, f), os.path.join(ap, f), f[4:-4]) for f in noms if 'pres' in f], 'planche_%s_pres.jpg' % h, 'Bâche du café Aria — de près (%sh%s)' % (h[:2], h[2:]))
    planche([(os.path.join(av, f), os.path.join(ap, f), f[4:-4]) for f in noms if 'pres' not in f], 'planche_%s_loin.jpg' % h, 'Bâche du café Aria — 15-25 m et vue haute (%sh%s)' % (h[:2], h[2:]))
