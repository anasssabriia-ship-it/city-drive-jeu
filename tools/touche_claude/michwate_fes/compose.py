"""Assemble comparaison.jpg : Référence | Avant (Codex) | Après (Claude).
python3 compose.py <reference.png> <avant.png> <apres.png> <sortie.jpg>
La référence est recadrée sur la vue 3/4 avant-droite (haut droite) de la planche ; Avant/Après même caméra, même recadrage."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageChops
ref, before, after, out = sys.argv[1:5]
H = 560
r = Image.open(ref).convert('RGB'); r = r.resize((1774, 887)).crop((880, 0, 1774, 460))
b_im, a_im = Image.open(before).convert('RGB'), Image.open(after).convert('RGB')
def bbox(im):
    return ImageChops.difference(im, Image.new('RGB', im.size, (255, 255, 255))).convert('L').point(lambda v: 255 if v > 12 else 0).getbbox()
bb = [bbox(b_im), bbox(a_im)]
box = (min(b[0] for b in bb) - 20, min(b[1] for b in bb) - 20, max(b[2] for b in bb) + 20, max(b[3] for b in bb) + 20)
box = (max(0, box[0]), max(0, box[1]), min(b_im.width, box[2]), min(b_im.height, box[3]))
def fit(im): return im.resize((round(im.width * H / im.height), H), Image.LANCZOS)
panels = [('Référence', fit(r)), ('Avant (Codex)', fit(b_im.crop(box))), ('Après (Claude)', fit(a_im.crop(box)))]
pad, top = 16, 66
W = sum(p.width for _, p in panels) + pad * (len(panels) + 1)
canvas = Image.new('RGB', (W, H + top + pad), (246, 246, 242)); d = ImageDraw.Draw(canvas)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 38)
except OSError: font = ImageFont.load_default()
x = pad
for title, im in panels:
    canvas.paste(im, (x, top)); tw = d.textlength(title, font=font)
    d.text((x + (im.width - tw) / 2, 12), title, fill=(30, 40, 60), font=font); x += im.width + pad
canvas.save(out, quality=88); print(out, canvas.size)
