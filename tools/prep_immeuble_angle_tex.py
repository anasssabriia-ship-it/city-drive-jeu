"""Layout and textures of the corner building of the user's picture
tools/reality/sources/models8/immeuble_angle.jpeg (3168 x 1344 px), for
tools/build_immeuble_angle.py.

The picture's camera was solved from vertical correspondences (ground and
top band at 8 places along both wings; the corner at 90 deg, the wings 45 m
and 55 m): tools/reality/sources/models8/immeuble_angle_camera.json. With it,
the picture's columns are turned into positions along the wings (the
layout). The panels' textures are quads of the picture measured by hand
(the picture is not a true perspective: projected panels drift by up to a
storey), straightened (PIL QUAD). The left wing's ground floor is brought up
to the right wing's exposure.

Frame (metres, z up): the corner's foot at the origin; the left wing (Pizza
Hut, BMCI, the arched tower) runs along DL, the right wing (GALLERY,
pharmacy, the stepped end) along DR; s = distance from the corner along a
wing, w = out of its front (toward the street).

    python3 tools/prep_immeuble_angle_tex.py [contact.png]
writes assets/models8/immeuble_angle/*.jpg and layout.json
"""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageEnhance, ImageStat

SRC = 'tools/reality/sources/models8/immeuble_angle.jpeg'
CAM = json.load(open('tools/reality/sources/models8/immeuble_angle_camera.json'))
OUT = 'assets/models8/immeuble_angle'
os.makedirs(OUT, exist_ok=True)
im = Image.open(SRC).convert('RGB')

W, H, F = CAM['W'], CAM['H'], CAM['f_px']
C = np.array(CAM['C']); yaw, pitch = CAM['yaw'], CAM['pitch']
FWD = np.array([math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), -math.sin(pitch)])
RIGHT = np.array([math.sin(yaw), -math.cos(yaw), 0.0]); UPV = np.cross(RIGHT, FWD)
DIR = {'L': np.array([math.cos(CAM['aL']), math.sin(CAM['aL']), 0.0]), 'R': np.array([math.cos(CAM['aR']), math.sin(CAM['aR']), 0.0])}


def normal(wing):
    d = DIR[wing]; n = np.array([d[1], -d[0], 0.0])
    return n if n @ C > 0 else -n              # (out: toward the street, where the camera stands)


def wpt(wing, s, z, w=0.0):
    return DIR[wing] * s + normal(wing) * w + np.array([0, 0, z])


def proj(X):
    d = X - C; zc = d @ FWD
    return (W / 2 + F * (d @ RIGHT) / zc, H / 2 - F * (d @ UPV) / zc)


def lum(t): return ImageStat.Stat(t.convert('L')).mean[0]


# --- Layout ------------------------------------------------------------------------------------------
# (s of a picture column: the camera's ray at that x met with the wing's foot line)
LEN = {'L': 45.0, 'R': 55.0}
# band (bottom, top) levels and the walls' top, per wing (measured on the picture: the BMCI bay,
# ground 915 px to the roof ~57 px a metre; the GALLERY bay ~70 px a metre)
LEVELS = {'L': {'bands': [(4.55, 5.7), (7.8, 8.95), (10.95, 12.1)], 'top': 12.5},
          'R': {'bands': [(3.1, 4.2), (6.0, 7.05), (8.9, 10.0)], 'top': 10.4}}
# fins (s, half width): the corner's (x 1610-1650), between the bays
FINS = {'L': [(0.0, 0.45), (22.6, 0.9), (28.6, 0.6), (44.8, 0.35)],
        'R': [(12.95, 0.4), (31.0, 0.4), (35.3, 0.4), (45.4, 0.45), (53.0, 0.45), (54.8, 0.25)]}
TOWERS = {'L': [(4.26, 9.89, 11.3), (37.4, 41.6, 11.0)]}      # (s0, s1, the shaft's top) — the head: a half round over it
TOWER_W = 1.1                                                  # the towers' face, out of the wall
SHOPS = {'L': [('shop_gal_l', 0.45, 4.26), ('shop_bmci', 4.26, 21.3), ('shop_pizza', 21.3, 37.4)],
         'R': [('shop_gallery', 0.4, 12.6), ('shop_pharma', 13.3, 27.7), ('shop_door', 27.7, 30.6)]}
BAYS = {'L': [('apex', 0.45, 4.26), ('bmci', 10.0, 21.7), ('pizza', 23.5, 28.2), ('pizza', 29.2, 37.4)],
        'R': [('gallery', 0.4, 12.6), ('pharma', 13.3, 30.6), ('east', 31.4, 34.9), ('east', 35.7, 45.0), ('east', 45.8, 52.6)]}
FLOWERS = {'L': [(0, 0.45, 4.26), (0, 10.0, 21.7), (0, 29.2, 37.4), (1, 29.2, 37.4), (1, 23.5, 28.2)],
           'R': [(1, 0.4, 12.6), (1, 13.3, 30.6), (0, 35.7, 45.0)]}
SHOP_SET = 0.35                                    # the shop fronts set back under the first band

layout = {'DIR': {k: v.tolist() for k, v in DIR.items()}, 'NORMAL': {k: normal(k).tolist() for k in DIR},
          'LEN': LEN, 'LEVELS': LEVELS, 'FINS': FINS, 'TOWERS': TOWERS, 'TOWER_W': TOWER_W, 'SHOPS': SHOPS,
          'BAYS': BAYS, 'FLOWERS': FLOWERS, 'SHOP_SET': SHOP_SET, 'CAM': CAM}

# --- Textures: quads of the picture (TL, BL, BR, TR: the panel's picture-left end first) ---------------
QUADS = {
    'shop_gal_l':   (((1430, 655), (1430, 965), (1612, 968), (1612, 652)), (512, 768)),
    'shop_bmci':    (((790, 655), (790, 918), (1428, 1000), (1428, 680)), (1536, 512)),
    'shop_pizza':   (((372, 642), (372, 805), (772, 875), (772, 652)), (1280, 512)),
    'shop_gallery': (((1642, 785), (1642, 1000), (2155, 1022), (2155, 800)), (1536, 512)),
    'shop_pharma':  (((2165, 805), (2165, 1020), (2550, 995), (2550, 800)), (1280, 512)),
    'shop_door':    (((2552, 800), (2552, 995), (2600, 990), (2600, 798)), (256, 512)),
    'win_apex_1':   (((1430, 447), (1430, 580), (1612, 580), (1612, 445)), (512, 384)),
    'win_apex_2':   (((1430, 247), (1430, 370), (1612, 370), (1612, 245)), (512, 384)),
    'win_bmci_1':   (((760, 470), (760, 590), (1140, 585), (1140, 457)), (1024, 320)),
    'win_bmci_2':   (((760, 292), (760, 405), (1140, 395), (1140, 280)), (1024, 320)),
    'win_pizza_1':  (((382, 470), (382, 578), (550, 578), (550, 470)), (512, 320)),
    'win_pizza_2':  (((382, 300), (382, 410), (550, 410), (550, 300)), (512, 320)),
    'win_gallery_1': (((1645, 583), (1645, 705), (2155, 750), (2155, 628)), (1280, 320)),
    'win_gallery_2': (((1645, 378), (1645, 503), (2155, 551), (2155, 428)), (1280, 320)),
    'win_pharma_1': (((2165, 628), (2165, 750), (2600, 743), (2600, 620)), (1280, 320)),
    'win_pharma_2': (((2165, 428), (2165, 553), (2600, 548), (2600, 428)), (1280, 320)),
    'win_east_1':   (((2715, 605), (2715, 705), (2855, 705), (2855, 605)), (512, 384)),
    'win_east_2':   (((2715, 445), (2715, 550), (2855, 550), (2855, 445)), (512, 384)),
    'tower0_shaft': (((1170, 250), (1170, 640), (1385, 640), (1385, 250)), (512, 960)),
    'tower0_fan':   (((1150, 105), (1150, 252), (1398, 252), (1398, 105)), (768, 448)),
    'tower1_shaft': (((303, 322), (303, 612), (376, 615), (376, 322)), (256, 960)),
    'tower1_fan':   (((298, 226), (298, 324), (380, 324), (380, 226)), (384, 448)),
}
sheet = []
for name, (q, size) in QUADS.items():
    tl, bl, br, tr = q
    t = im.transform(size, Image.QUAD, (*tl, *bl, *br, *tr), Image.BICUBIC)
    t.save(os.path.join(OUT, name + '.jpg'), quality=92)
    sheet.append(t)
# the left wing's ground floor (in the shade in the picture) brought to the right wing's exposure
ref = np.mean([lum(Image.open(os.path.join(OUT, n + '.jpg'))) for n, _, _ in SHOPS['R']])
for name, s0, s1 in SHOPS['L']:
    t = Image.open(os.path.join(OUT, name + '.jpg'))
    k = min(1.7, ref / max(1, lum(t)))
    t = ImageEnhance.Brightness(t).enhance(k); t = ImageEnhance.Contrast(t).enhance(1.06)
    t.save(os.path.join(OUT, name + '.jpg'), quality=92)
# plain tiles
for name, box, size in (('band', (1700, 356, 2100, 418), (1024, 160)), ('plaster', (2655, 850, 2815, 950), (512, 320)),
                        ('penthouse', (1805, 222, 2200, 300), (1024, 200))):
    t = im.crop(box).resize(size, Image.BICUBIC)
    if name == 'band': t = ImageEnhance.Brightness(t).enhance(0.9)
    if name == 'plaster':
        t = ImageEnhance.Contrast(t).enhance(0.7); t = Image.blend(t, t.transpose(Image.FLIP_LEFT_RIGHT), 0.5)
    t.save(os.path.join(OUT, name + '.jpg'), quality=92)
    sheet.append(t)
json.dump(layout, open(os.path.join(OUT, 'layout.json'), 'w'), indent=1)

if len(sys.argv) > 1:
    Wc = 1600; x = y = h = 0
    c = Image.new('RGB', (Wc, 2400), 'white')
    for t in sheet:
        t2 = t.copy(); t2.thumbnail((300, 220))
        if x + t2.width > Wc: x, y, h = 0, y + h + 8, 0
        c.paste(t2, (x, y)); x += t2.width + 8; h = max(h, t2.height)
    c.crop((0, 0, Wc, y + h + 4)).save(sys.argv[1])
print('written', len(sheet), 'textures and layout.json to', OUT)
