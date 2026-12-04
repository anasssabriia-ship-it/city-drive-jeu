"""Bourgogne 4 (2026-11-27) : image des tracés 1..10 de l'utilisateur (comparaisons/annotations_carte_20261127b.json) sur la
carte HD (resultats_codex/carte_interactive_casa/v_0c17e0000000ad/<i>_<j>.jpg : x = -9300 + 250 i, y = -2900 + 140,625 j).
    python tools/bourgogne4/annotations.py [x0 y0 x1 y1 px_par_m sortie]"""
import json, sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
J = Path('C:/dev/game'); T = J / 'resultats_codex/carte_interactive_casa/v_0c17e0000000ad'; CMP = J / 'comparaisons/bourgogne4_20261127'
a_ = sys.argv[1:]
X0, Y0, X1, Y1, PPM = (float(v) for v in a_[:5]) if len(a_) >= 5 else (-540.0, 50.0, 60.0, 640.0, 2.0)
OUTF = Path(a_[5]) if len(a_) >= 6 else CMP / 'annotations.jpg'
TW, TH = 250.0, 140.625
def fond(X0, Y0, X1, Y1, PPM):
    im = Image.new('RGB', (int((X1 - X0) * PPM), int((Y1 - Y0) * PPM)), (90, 90, 90))
    for i in range(int(math.floor((X0 + 9300) / TW)), int(math.floor((X1 + 9300) / TW)) + 1):
        for j in range(int(math.floor((Y0 + 2900) / TH)), int(math.floor((Y1 + 2900) / TH)) + 1):
            f = T / ('%d_%d.jpg' % (i, j))
            if not f.exists(): continue
            t = Image.open(f).convert('RGB').resize((int(round(TW * PPM)), int(round(TH * PPM))), Image.LANCZOS)
            im.paste(t, (int(round((-9300 + TW * i - X0) * PPM)), int(round((-2900 + TH * j - Y0) * PPM))))
    return im
if __name__ == '__main__':
    im = fond(X0, Y0, X1, Y1, PPM); dr = ImageDraw.Draw(im)
    px = lambda p: ((p[0] - X0) * PPM, (p[1] - Y0) * PPM)
    try: FG = ImageFont.truetype('arialbd.ttf', max(14, int(11 * PPM))); F = ImageFont.truetype('arialbd.ttf', 12)
    except OSError: FG = F = ImageFont.load_default()
    A = json.load(open(J / 'comparaisons/annotations_carte_20261127b.json'))
    for a in A:
        pts = [px(p) for p in a['points']]
        dr.line(pts, fill=(255, 30, 30), width=3)
        for k, p in enumerate(pts): dr.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=(255, 255, 0))
        c = np.mean(np.array(a['points']), 0)
        dr.text(px(c), str(a['num']), fill=(255, 0, 0), font=FG, stroke_width=3, stroke_fill=(255, 255, 255))
    for x in range(int(X0 // 50 * 50), int(X1), 50):
        dr.text(((x - X0) * PPM + 2, 2), str(x), fill=(0, 0, 0), font=F, stroke_width=2, stroke_fill=(255, 255, 255))
    for y in range(int(Y0 // 50 * 50), int(Y1), 50):
        dr.text((2, (y - Y0) * PPM + 2), str(y), fill=(0, 0, 0), font=F, stroke_width=2, stroke_fill=(255, 255, 255))
    im.save(OUTF, quality=88); print('IMAGE', OUTF, im.size)
