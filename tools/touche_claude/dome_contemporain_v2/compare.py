# python3 compare.py ref.png avant.png apres.png out.jpg
import sys
from PIL import Image, ImageDraw, ImageFont
ref, av, ap, out = sys.argv[1:5]
ims = [Image.open(p).convert('RGB') for p in (ref, av, ap)]
r = ims[0]; ims[0] = r.crop((0, 0, int(r.width), int(r.height * 0.46)))  # vue perspective de la planche
from PIL import ImageChops
bb = None  # recadrage commun Avant/Apres (meme camera conservee)
for i in ims[1:]:
    bg = Image.new('RGB', i.size, i.getpixel((2, 2)))
    b = ImageChops.difference(i, bg).convert('L').point(lambda v: 255 if v > 12 else 0).getbbox()
    bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
pad = 20; bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), bb[2] + pad, bb[3] + pad)
ims[1:] = [i.crop(bb) for i in ims[1:]]
H = 560; ims = [i.resize((int(i.width * H / i.height), H)) for i in ims]
W = sum(i.width for i in ims); c = Image.new('RGB', (W, H + 50), (245, 245, 245)); d = ImageDraw.Draw(c)
try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 28)
except Exception: f = ImageFont.load_default()
x = 0
for i, t in zip(ims, ['Référence', 'Avant (Codex)', 'Après (Claude)']):
    c.paste(i, (x, 50)); d.text((x + 15, 10), t, fill=(20, 20, 20), font=f); x += i.width
c.save(out, quality=88)
