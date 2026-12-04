"""Textures of the stone retaining wall of the user's picture
tools/reality/sources/models9/mur_soutenement.jpeg (Gemini image, 2026-10-25),
for tools/build_mur_soutenement.py:
  - panel_a.jpg, panel_b.jpg: the two nearest wall panels straightened
    (PIL QUAD, corners read off the picture) to 10 m x 6.5 m, 160 px/m;
  - plants_*.png: the plants over the wall, cut out of the picture's white
    sky (alpha from the distance to white, soft edge), cropped to their box,
    each column slid down so the wall's top is the card's bottom;
  - signs: the round and square sign plates cropped.

    python3 tools/prep_mur_soutenement_tex.py <out dir>
"""
import sys, os, json
import numpy as np
from PIL import Image, ImageFilter

SRC = 'tools/reality/sources/models9/mur_soutenement.jpeg'
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
pic = Image.open(SRC).convert('RGB')
PX_M = 160
W, H = 10 * PX_M, int(6.5 * PX_M)

# the panels: top-left, bottom-left, bottom-right, top-right (picture px)
PANELS = {
    'panel_a': [(0, 312), (0, 1452), (902, 1424), (856, 492)],
    'panel_b': [(876, 556), (912, 1424), (1838, 1400), (1824, 742)],
}
for name, quad in PANELS.items():
    rect = pic.transform((W, H), Image.QUAD, sum(quad, ()), Image.BICUBIC)
    # (its lowest 0.6 m: the bollards and the walk in front, replaced by the
    # row above it, a little darker, as the dirt at the foot of a wall)
    a = np.asarray(rect, np.float32)
    foot = int(0.6 * PX_M)
    a[H - foot:] = a[H - 2 * foot:H - foot] * 0.93
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(os.path.join(out, name + '.jpg'), quality=90)

# plants over the wall: white sky made transparent
PLANTS = {
    'plants_left': (0, 0, 1060, 640),        # palms, cycads, shrubs over the first panel
    'plants_mid': (1000, 380, 1960, 820),    # the shrub bank over the second panel
    'plants_right': (2280, 480, 2752, 1000), # cypress, araucaria, olive
    'palm_far': (1080, 30, 1420, 500),       # the fan palm behind (its crown)
}
# the wall's top on the picture (panel by panel) and the lamp pole: not plants
TOP = [(0, 312), (856, 492), (866, 556), (1824, 742), (1830, 790), (2370, 895), (2372, 910), (2752, 985)]
POLE = (2636, 2672)
for name, box in PLANTS.items():
    a = np.asarray(pic.crop(box), np.float32)
    d = np.sqrt(((255 - a) ** 2).sum(2))      # distance to white
    alpha = np.clip((d - 18) / 30, 0, 1)
    xs = np.arange(box[0], box[2])
    top = np.interp(xs, [p[0] for p in TOP], [p[1] for p in TOP]) - box[1]
    alpha[np.arange(box[3] - box[1])[:, None] > top[None, :] - 4] = 0
    alpha[:, (xs >= POLE[0]) & (xs <= POLE[1])] = 0
    alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)), np.float32) / 255
    rgba = np.dstack([a, alpha * 255]).astype(np.uint8)
    # each column slid down so that the wall's top (slanting, in perspective
    # on the picture) is the card's bottom: no plant floats over the wall
    cut = np.clip(np.round(top - 4).astype(int), 1, rgba.shape[0])
    Hc = int(cut.max())
    card = np.zeros((Hc, rgba.shape[1], 4), np.uint8)
    for j, c in enumerate(cut):
        card[Hc - c:, j] = rgba[:c, j]
    Image.fromarray(card, 'RGBA').save(os.path.join(out, name + '.png'))
    print(name, card.shape[1], 'x', Hc, 'px')

# signs
pic.crop((2496, 1160, 2568, 1236)).resize((128, 128), Image.LANCZOS).save(os.path.join(out, 'sign_round.jpg'), quality=92)
pic.crop((2566, 1268, 2604, 1310)).resize((96, 96), Image.LANCZOS).save(os.path.join(out, 'sign_square.jpg'), quality=92)
json.dump({'px_per_m': PX_M, 'panel_size_m': [10, 6.5]}, open(os.path.join(out, 'tex.json'), 'w'))
print('TEX written', out)
