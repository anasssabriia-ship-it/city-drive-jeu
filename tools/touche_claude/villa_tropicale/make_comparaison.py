"""Assemble comparaison.jpg : Référence | Avant (Codex) | Après (Claude).
usage : python3 make_comparaison.py reference.png before_ref.png after_ref.png out.jpg"""
import sys
from PIL import Image, ImageDraw, ImageFont
r, b, a, out = sys.argv[1:5]
H = 600
ref = Image.open(r).convert('RGB').crop((0, 0, 1000, 420))
crop = (60, 0, 1600, 730)
ims = [ref, Image.open(b).convert('RGB').crop(crop), Image.open(a).convert('RGB').crop(crop)]
ims = [i.resize((int(i.width * H / i.height), H)) for i in ims]
W = sum(i.width for i in ims) + 40
o = Image.new('RGB', (W, H + 70), (245, 245, 245)); d = ImageDraw.Draw(o)
try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
except Exception: f = ImageFont.load_default()
x = 10
for im, t in zip(ims, ['Référence', 'Avant (Codex)', 'Après (Claude)']):
    o.paste(im, (x, 60)); d.text((x + 10, 12), t, fill=(20, 20, 20), font=f); x += im.width + 10
o.save(out, quality=88)
