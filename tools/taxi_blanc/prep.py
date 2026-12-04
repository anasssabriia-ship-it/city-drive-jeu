"""Le grand taxi blanc, les dessins nets (2026-11-09 ; référence assets/taxi_blanc/source/reference.png) :
- dome.png : la face du dôme de toit, blanc, « تاكسي » en noir au-dessus de « TAXI » en turquoise ;
- embleme.png : l'emblème des portières avant, ovale de lauriers vert foncé, petite couronne, « TAXI » et « تاكسي » ;
- plaque.png : une plaque marocaine inventée (520 x 110 mm).
    python3 tools/taxi_blanc/prep.py"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / 'assets/taxi_blanc/tex'; OUT.mkdir(parents=True, exist_ok=True)
F_BOLD = '/usr/share/fonts/opentype/urw-base35/NimbusSans-Bold.otf'
F_SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
F_AR = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
TURQ = (24, 190, 190); VERT = (28, 92, 62)

def text_box(d, box, s, font, fill, pad=.86, **kw):
    x, y, w, h = box; size = int(h * 1.6)
    while size > 6:
        f = ImageFont.truetype(font, size); b = d.textbbox((0, 0), s, font=f, **kw)
        if b[2] - b[0] <= w * pad and b[3] - b[1] <= h * pad: break
        size -= 2
    b = d.textbbox((0, 0), s, font=f, **kw)
    d.text((x + (w - (b[2] - b[0])) / 2 - b[0], y + (h - (b[3] - b[1])) / 2 - b[1]), s, font=f, fill=fill, **kw)

AR = dict(direction='rtl', language='ar')
# --- le dôme : 512 x 256 (0,36 m x 0,16 m), u de gauche à droite vu de face ---
im = Image.new('RGB', (512, 256), (238, 238, 232)); d = ImageDraw.Draw(im)
text_box(d, (120, 22, 272, 92), 'تاكسي', F_AR, (25, 25, 25), pad=.9, **AR)
text_box(d, (70, 112, 372, 118), 'TAXI', F_SERIF, TURQ, pad=.92)
im.filter(ImageFilter.GaussianBlur(.7)).save(OUT / 'dome.png')

# --- l'emblème : 512 x 640, fond transparent ---
W, H = 512, 640; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
cx, cy, rx, ry = W / 2, H / 2 + 40, 200, 255
for side in (-1, 1):                                      # (les deux branches de laurier)
    for k in range(13):
        t = math.radians(-70 + k * 12.5)                  # (du bas vers le haut, sur l'ovale)
        px, py = cx + side * rx * math.cos(t), cy - ry * math.sin(t)
        ang = math.atan2(-ry * math.cos(t), -side * rx * math.sin(t))
        for off in (-.55, .55):                            # (deux feuilles par nœud)
            a = ang + off
            L, w = 46, 15
            pts = [(px + math.cos(a) * L * s - math.sin(a) * w * math.sin(s * math.pi), py + math.sin(a) * L * s + math.cos(a) * w * math.sin(s * math.pi)) for s in [i / 8 for i in range(9)]]
            pts += [(px + math.cos(a) * L * s + math.sin(a) * w * math.sin(s * math.pi), py + math.sin(a) * L * s - math.cos(a) * w * math.sin(s * math.pi)) for s in [i / 8 for i in range(8, -1, -1)]]
            d.polygon(pts, fill=VERT + (255,))
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 90 - side * 20 if side > 0 else 160, 380 if side > 0 else 270, fill=VERT + (255,), width=6) if False else None
# la couronne
c0 = cy - ry - 30
d.polygon([(cx - 62, c0 + 46), (cx - 70, c0 - 8), (cx - 34, c0 + 16), (cx, c0 - 22), (cx + 34, c0 + 16), (cx + 70, c0 - 8), (cx + 62, c0 + 46)], fill=VERT + (255,))
d.rectangle([cx - 66, c0 + 50, cx + 66, c0 + 66], fill=VERT + (255,))
for x in (-70, 0, 70): d.ellipse([cx + x - 9, c0 - 34 + (12 if x else 0), cx + x + 9, c0 - 16 + (12 if x else 0)], fill=VERT + (255,))
text_box(d, (cx - 130, cy - 120, 260, 100), 'TAXI', F_SERIF, VERT + (255,), pad=.9)
text_box(d, (cx - 130, cy - 10, 260, 120), 'تاكسي', F_AR, VERT + (255,), pad=.9, **AR)
im.save(OUT / 'embleme.png')

# --- la plaque ---
im = Image.new('RGB', (1040, 220), (240, 240, 236)); d = ImageDraw.Draw(im)
d.rectangle([4, 4, 1035, 215], outline=(20, 20, 20), width=8)
text_box(d, (30, 20, 520, 180), '4127', F_BOLD, (18, 18, 18), pad=.9)
d.line([(575, 30), (575, 190)], fill=(18, 18, 18), width=8)
text_box(d, (590, 20, 170, 180), 'أ', F_AR, (18, 18, 18), pad=.8, **AR)
d.line([(775, 30), (775, 190)], fill=(18, 18, 18), width=8)
text_box(d, (790, 20, 220, 180), '6', F_BOLD, (18, 18, 18), pad=.9)
im.filter(ImageFilter.GaussianBlur(.8)).save(OUT / 'plaque.png')
print('écrit', sorted(p.name for p in OUT.iterdir()))
