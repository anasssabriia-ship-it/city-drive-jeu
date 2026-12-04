"""Stitch Reference Sheet (left) | New 3D 4-view grid (right) for any building key."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import os
ROOT = Path(r'C:\dev\game\gemini_results\immeubles_refaits')
SUF = os.environ.get('RENDER_SUFFIX', '')
PLANCHES = ROOT / ('planches_comparaison' + SUF)
PLANCHES.mkdir(parents=True, exist_ok=True)


def stitch(cle, info_str=''):
    ref_p = Path(rf'C:\dev\game\assets\bourgonne\planches\{cle}.png')
    rend = ROOT / ('rendus' + SUF)
    ref = Image.open(ref_p).convert('RGB')
    H = 980
    rw = int(ref.width * H / ref.height)
    ref = ref.resize((rw, H), Image.LANCZOS)

    cw, ch = 560, H // 2
    grid = Image.new('RGB', (cw * 2, H), (242, 242, 242))
    views = [('hero', 0, 0), ('face', cw, 0), ('arriere', 0, ch), ('dessus', cw, ch)]
    for nm, x, y in views:
        im = Image.open(rend / f'{cle}_{nm}.png').convert('RGB').resize((cw, ch), Image.LANCZOS)
        grid.paste(im, (x, y))

    canvas = Image.new('RGB', (rw + 10 + cw * 2, H + 44), (24, 26, 30))
    canvas.paste(ref, (0, 44))
    canvas.paste(grid, (rw + 10, 44))
    dr = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 22)
    except Exception:
        font = ImageFont.load_default()
    dr.text((16, 10), f'REFERENCE : {cle}', fill=(245, 245, 248), font=font)
    dr.text((rw + 24, 10), f'NOUVEAU MODELE 3D (Gemini)  {info_str}', fill=(110, 235, 160), font=font)
    out = PLANCHES / f'{cle}_comparaison.jpg'
    canvas.save(out, quality=88)
    print(f'STITCHED {out}')


if __name__ == '__main__':
    cle = sys.argv[1]
    info = ' '.join(sys.argv[2:])
    stitch(cle, info)
