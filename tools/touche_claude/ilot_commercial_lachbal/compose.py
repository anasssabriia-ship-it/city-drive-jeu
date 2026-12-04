"""comparaison.jpg : Référence | Avant (Codex) | Après (Claude). python3 compose.py <ref.png> <avant.png> <apres.png> <sortie>"""
import sys
from PIL import Image, ImageDraw, ImageFont
ref, old, new, out = sys.argv[1:5]
H = 640; T = 70
r = Image.open(ref).convert('RGB').crop((0, 0, 925, 450))          # panneau haut-gauche de la planche
ims = [r] + [Image.open(p).convert('RGB').crop((110, 110, 1270, 730)) for p in (old, new)]
ims = [im.resize((round(im.width * H / im.height), H), Image.LANCZOS) for im in ims]
W = sum(im.width for im in ims) + 20 * 4
c = Image.new('RGB', (W, H + T + 20), (245, 245, 242)); d = ImageDraw.Draw(c)
try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 40)
except OSError: f = ImageFont.load_default()
x = 20
for im, t in zip(ims, ('Référence', 'Avant (Codex)', 'Après (Claude)')):
    c.paste(im, (x, T)); d.text((x + im.width // 2, T // 2), t, fill=(30, 30, 30), font=f, anchor='mm'); x += im.width + 20
c.save(out, quality=88)
