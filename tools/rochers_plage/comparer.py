"""Comparaison chiffrée source / allégé (2026-11-23) : les deux images de contrôle sont prises par rendu.py au même
cadre, donc l'écart pixel à pixel mesure vraiment ce qui a été perdu, et non un recadrage.

Écrit un `compare_<nom>.jpg` côte à côte et affiche :
  - l'écart moyen (0-255),
  - la part des pixels où l'oeil voit une différence (écart > 12 niveaux).

    python tools/rochers_plage/comparer.py dossier_de_controle source.png lite.png nom
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

base = Path(sys.argv[1]).resolve()
source, lite, nom = sys.argv[2], sys.argv[3], sys.argv[4]
ia = Image.open(base / source).convert('RGB')
ib = Image.open(base / lite).convert('RGB')
assert ia.size == ib.size, 'cadrages différents : %s vs %s' % (ia.size, ib.size)
W, H = ia.size
to = Image.new('RGB', (W * 2 + 12, H + 34), (28, 28, 30))
to.paste(ia, (0, 34)); to.paste(ib, (W + 12, 34))
dr = ImageDraw.Draw(to)
dr.text((8, 10), 'SOURCE', fill=(240, 240, 240))
dr.text((W + 20, 10), 'LITE', fill=(240, 240, 240))
to.save(base / ('compare_%s.jpg' % nom), quality=88)

x = np.abs(np.asarray(ia, float) - np.asarray(ib, float)).mean(2)
print('%-22s ecart moyen %.2f/255 ; pixels sensiblement differents %.2f%% ; ecart max %.0f' % (
    nom, x.mean(), 100 * (x > 12).mean(), x.max()))
