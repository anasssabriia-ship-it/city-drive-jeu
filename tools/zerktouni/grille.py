"""Zerktouni : extrait agrandi d'une planche avec une grille de repérage en pixels (pour mesurer les façades).
    python tools/zerktouni/grille.py <cle> x0 y0 x1 y1 [pas] [zoom]  -> scratchpad/zk_<cle>_x0_y0.png"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
cle, x0, y0, x1, y1 = sys.argv[1], *map(int, sys.argv[2:6]); pas = int(sys.argv[6]) if len(sys.argv) > 6 else 20
z = float(sys.argv[7]) if len(sys.argv) > 7 else min(3.0, 1500 / max(x1 - x0, y1 - y0))
import glob as _g; DOS = lambda c: 'assets/%s/' % _g.glob('C:/dev/game/assets/*/planches/%s.png' % c)[0].replace(chr(92), '/').split('/')[-3]   # (dossier de la planche : zerktouni, bourgonne...)
im = Image.open('C:/dev/game/' + DOS(cle) + 'planches/%s.png' % cle).convert('RGB').crop((x0, y0, x1, y1))
im = im.resize((int((x1 - x0) * z), int((y1 - y0) * z)), Image.LANCZOS); d = ImageDraw.Draw(im)
f = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 11)
for x in range((x0 // pas + 1) * pas, x1, pas):
    X = (x - x0) * z; d.line([(X, 0), (X, im.size[1])], fill=(255, 0, 0) if x % (pas * 5) == 0 else (0, 200, 255), width=1)
    if x % (pas * 5) == 0 or pas >= 20: d.text((X + 2, 2), str(x), fill=(255, 0, 0), font=f)
for y in range((y0 // pas + 1) * pas, y1, pas):
    Y = (y - y0) * z; d.line([(0, Y), (im.size[0], Y)], fill=(255, 0, 0) if y % (pas * 5) == 0 else (0, 200, 255), width=1)
    if y % (pas * 5) == 0 or pas >= 20: d.text((2, Y + 1), str(y), fill=(255, 0, 0), font=f)
out = os.path.join(os.environ.get('ZK_TMP', 'C:/Users/anass/AppData/Local/Temp'), 'zk_%s_%d_%d.png' % (cle, x0, y0)); im.save(out); print(out)
