"""Builds the city texture kit (assets/textures/v2/) from the textures of two
reference models, extracted beforehand with tools/extract_textures.py:
  - Asian City Scene (golukumar, Sketchfab)  -> <asian_dir>
  - Procedural City 5 (abhayexe, Sketchfab)  -> <proc_dir>

Usage: python3 tools/build_textures.py <asian_dir> <proc_dir> assets/textures/v2

Writes the images and kit.json, which lists for each facade piece its size in
meters (read by src/main.js).
"""
import sys, os, glob, json
from PIL import Image, ImageOps, ImageEnhance, ImageDraw, ImageFont

asian, proc, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
kit = {'ground': [], 'upper': [], 'tower': []}
FLOOR = 3.2       # m per upper floor
GROUND = 4.2      # m, ground floor (shops) height


def img(d, i):
    return Image.open(glob.glob(f'{d}/{i:02d}.*')[0]).convert('RGB')


def crop(im, x0, y0, x1, y1):
    w, h = im.size
    return im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))


def save(im, name, size=None, quality=88):
    if size: im = im.resize(size, Image.LANCZOS)
    im.save(os.path.join(out, name), quality=quality)
    return name


def seamless(im):
    """Mirror-tile so the image wraps without seams (for ground textures)."""
    w, h = im.size
    t = Image.new('RGB', (w * 2, h * 2))
    t.paste(im, (0, 0)); t.paste(ImageOps.mirror(im), (w, 0))
    t.paste(ImageOps.flip(im), (0, h)); t.paste(ImageOps.flip(ImageOps.mirror(im)), (w, h))
    return t


# --- Facades: ground floor shops + upper floors (Asian City photos) ---------
# (image, ground band y0-y1, upper band y0-y1, floors in the upper band)
SHOPS = [
    (5, (0.53, 0.97), (0.22, 0.50), 1),
    (7, (0.66, 0.97), (0.16, 0.38), 1),
    (12, (0.66, 0.97), (0.12, 0.34), 2),
    (41, (0.50, 0.95), (0.10, 0.46), 1),
]
for k, (i, g, u, floors) in enumerate(SHOPS):
    im = img(asian, i)
    gb = crop(im, 0, g[0], 1, g[1])
    ub = crop(im, 0, u[0], 1, u[1])
    gw = GROUND * gb.width / gb.height
    uw = floors * FLOOR * ub.width / ub.height
    kit['ground'].append({'file': save(gb, f'shop_{k}.jpg', (512, int(512 * gb.height / gb.width))), 'size': [round(gw, 2), GROUND]})
    kit['upper'].append({'file': save(ub, f'floors_{k}.jpg', (512, int(512 * ub.height / ub.width))), 'size': [round(uw, 2), floors * FLOOR]})

# Extra upper floors and towers from the Procedural City facade atlas (2048²)
atlas = img(proc, 40)
APARTMENTS = [  # (x0, y0, x1, y1) in atlas fractions, floors
    ((0.347, 0.60, 0.576, 0.70), 1, 'upper'),     # pink brick
    ((0.347, 0.70, 0.576, 0.80), 1, 'upper'),     # white
    ((0.771, 0.60, 0.884, 0.77), 4, 'upper'),     # colorful apartments
    ((0.884, 0.60, 1.0, 0.77), 3, 'upper'),       # stone with arches
    ((0.347, 0.35, 0.576, 0.50), 2, 'tower'),     # dark modern
    ((0.0, 0.62, 0.345, 0.80), 2, 'tower'),       # grey office
    ((0.655, 0.60, 0.77, 0.75), 4, 'tower'),      # black glass grid
]
for k, ((x0, y0, x1, y1), floors, kind) in enumerate(APARTMENTS):
    c = crop(atlas, x0, y0, x1, y1)
    w = floors * FLOOR * c.width / c.height
    kit[kind].append({'file': save(c, f'{kind}_{k}.jpg', (512, max(64, int(512 * c.height / c.width)))), 'size': [round(w, 2), floors * FLOOR]})

# --- Ground surfaces --------------------------------------------------------
# Asphalt: dark grey with the grain and fine cracks of the cracked-asphalt photo
cracked = ImageOps.grayscale(seamless(img(asian, 56))).resize((1024, 1024))
cracked = ImageEnhance.Contrast(cracked).enhance(0.45)
asphalt = Image.blend(Image.new('RGB', (1024, 1024), (52, 53, 56)), Image.merge('RGB', [cracked] * 3), 0.32)
save(asphalt, 'asphalt.jpg')
save(seamless(img(asian, 49)), 'sidewalk.jpg', (1024, 1024))            # brick pavers
save(img(asian, 15), 'plaza.jpg', (1024, 1024))                          # red circle pavers
save(img(asian, 65), 'paving.jpg', (1024, 1024))                         # square slabs
save(img(proc, 10), 'curb.jpg', (512, 512))
save(img(proc, 28), 'grass.jpg', (1024, 1024))
save(ImageEnhance.Brightness(img(asian, 20)).enhance(1.25), 'ground.jpg', (1024, 1024))
save(img(proc, 33), 'roof.jpg', (1024, 1024))
save(img(asian, 14), 'plaster.jpg', (512, 512))
# Rooftop equipment
save(img(proc, 56), 'ac.jpg', (512, 512))

# --- Signs ------------------------------------------------------------------
save(img(asian, 55), 'sign_pedestrian.jpg', (256, 256))
save(img(asian, 58), 'sign_speed.jpg', (256, 256))
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 70)
small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)


def octagon(d, cx, cy, r, fill):
    import math
    pts = [(cx + r * math.cos(math.pi / 8 + k * math.pi / 4), cy + r * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    d.polygon(pts, fill=fill)


s = Image.new('RGB', (256, 256), 'white'); d = ImageDraw.Draw(s)
octagon(d, 128, 128, 127, '#ffffff'); octagon(d, 128, 128, 118, '#c8102e')
d.text((128, 128), 'STOP', font=font, fill='white', anchor='mm')
save(s, 'sign_stop.jpg')
s = Image.new('RGB', (256, 256), 'white'); d = ImageDraw.Draw(s)
d.ellipse((4, 4, 252, 252), fill='#c8102e'); d.ellipse((26, 26, 230, 230), fill='#1f4fa3')
d.line((50, 50, 206, 206), fill='#c8102e', width=24)
save(s, 'sign_noparking.jpg')
s = Image.new('RGB', (256, 256), '#1f4fa3'); d = ImageDraw.Draw(s)
d.rectangle((10, 10, 246, 246), outline='white', width=8)
d.text((128, 110), 'BUS', font=font, fill='white', anchor='mm')
d.text((128, 185), 'ARRÊT', font=small, fill='white', anchor='mm')
save(s, 'sign_bus.jpg')
s = Image.new('RGB', (512, 256), '#1f6f3f'); d = ImageDraw.Draw(s)
d.rectangle((8, 8, 504, 248), outline='white', width=6)
d.text((256, 70), '← Corniche', font=small, fill='white', anchor='mm')
d.text((256, 128), 'Hassan II →', font=small, fill='white', anchor='mm')
d.text((256, 186), '↑ Centre ville', font=small, fill='white', anchor='mm')
save(s, 'sign_direction.jpg')

json.dump(kit, open(os.path.join(out, 'kit.json'), 'w'), indent=1)
print(json.dumps({k: len(v) for k, v in kit.items()}))
