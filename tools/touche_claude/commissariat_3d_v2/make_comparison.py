"""Assemble comparaison.jpg: Reference | Avant (Codex) | Apres (Claude)."""
import sys
from PIL import Image, ImageDraw, ImageFont
ref, old, new, out = sys.argv[1:5]
H = 640
ims = []
for p in (ref, old, new):
    im = Image.open(p).convert('RGB')
    ims.append(im.resize((round(im.width * H / im.height), H)))
titles = ['Référence', 'Avant (Codex)', 'Après (Claude)']
W = sum(i.width for i in ims) + 40
canvas = Image.new('RGB', (W, H + 70), (245, 245, 242))
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
except OSError:
    font = ImageFont.load_default()
d = ImageDraw.Draw(canvas)
x = 10
for im, t in zip(ims, titles):
    canvas.paste(im, (x, 60))
    tw = d.textlength(t, font=font)
    d.text((x + (im.width - tw) / 2, 12), t, fill=(30, 30, 30), font=font)
    x += im.width + 10
canvas.save(out, quality=88)
