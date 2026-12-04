"""Planches avant / après de l'étape nuit (même lieu, même heure).
    python -X utf8 tools/nuit/planche.py <nom> <colonnes> <lignes>
  colonnes : sous-dossiers séparés par des virgules (ex. avant,apres)
  lignes   : <tour_hhmm>/<point> séparés par des virgules (ex. bugs_2130/000_lampadaires,bugs_2130p/002_aria)
Sortie : comparaisons/nuit_20261201/<nom>.jpg"""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
R = Path(r'C:\dev\game\comparaisons\nuit_20261201')
nom, cols, lignes = sys.argv[1], sys.argv[2].split(','), sys.argv[3].split(',')
W, H = 960, 540
try: fonte = ImageFont.truetype('arial.ttf', 26)
except Exception: fonte = ImageFont.load_default()
pl = Image.new('RGB', (W * len(cols), H * len(lignes)), (20, 20, 20))
d = ImageDraw.Draw(pl)
for j, l in enumerate(lignes):
    dos, pt = l.split('/')
    for i, c in enumerate(cols):
        f = next(iter(sorted((R / c / dos).glob(pt + '*.png'))), None)
        if f:
            im = Image.open(f).convert('RGB').resize((W, H), Image.LANCZOS); pl.paste(im, (i * W, j * H))
        t = '%s  %s  %s' % (c, dos, pt)
        d.rectangle((i * W, j * H, i * W + 14 * len(t) + 12, j * H + 36), fill=(0, 0, 0))
        d.text((i * W + 6, j * H + 4), t, fill=(255, 230, 120), font=fonte)
pl.save(R / (nom + '.jpg'), quality=88)
print(R / (nom + '.jpg'))
