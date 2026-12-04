"""Textures of the corniche coffee shop cut from the user's sheet (tools/cafe_corniche/reference.png, the hero
view, 1448 x 1086): a storefront pane, the COFFEESHOP sign panel, the terrace's sign box, the charcoal brick
pier, the beige stone of the steps, a glazed terrace panel. Boxes measured on the sheet (pixels); the
slight perspective of the hero view is straightened by a resize to the element's real proportions.
    python3 tools/cafe_corniche/prepare.py
"""
from PIL import Image, ImageFilter
from pathlib import Path
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'assets/cafe_corniche/tex'; OUT.mkdir(parents=True, exist_ok=True)
ref = Image.open(HERE / 'reference.png').convert('RGB')
CROPS = {   # name: (box, size px)  (real proportions: pane 2.1 x 3.9 m, sign 1.8 x 3.4 m, terrace sign 2.4 x 0.9 m)
    'vitrine': ((970, 202, 1056, 352), (256, 448)),
    'enseigne': ((729, 212, 814, 356), (256, 432)),
    'enseigne_terrasse': ((337, 285, 400, 320), (512, 192)),
    'brique': ((640, 226, 676, 330), (128, 368)),
    'marches': ((930, 455, 1080, 495), (512, 128)),
    'vitrage_terrasse': ((205, 305, 320, 385), (512, 384)),
    'store': ((1090, 125, 1190, 160), (256, 96)),
}
for name, (box, size) in CROPS.items():
    ref.crop(box).resize(size, Image.LANCZOS).filter(ImageFilter.SHARPEN).save(OUT / f'{name}.jpg', quality=92)
    print('written', name)
