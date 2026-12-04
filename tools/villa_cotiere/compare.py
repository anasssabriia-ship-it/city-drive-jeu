"""Planche de comparaison : vues de la planche de l'utilisateur (gauche) / rendus du modèle (droite).
    python3 tools/villa_cotiere/compare.py comparaisons/villa_cotiere_<date>"""
import sys
from pathlib import Path
from PIL import Image
D = Path(sys.argv[1]); ROOT = Path(__file__).resolve().parents[2]
r = Image.open(ROOT / 'tools/villa_cotiere/reference_x4.png').convert('RGB'); K = r.width / 2212
VUES = (('heros', (60, 90, 2200, 830)), ('face', (20, 860, 730, 1110)), ('cote', (775, 840, 1450, 1110)),
        ('arriere', (1500, 850, 2190, 1110)), ('aerien', (20, 1140, 980, 1600)))
W = 900; rows = []
for name, b in VUES:
    c = r.crop(tuple(int(v * K) for v in b)); c = c.resize((W, int(W * c.height / c.width)))
    p = D / f'rendu_{name}.png'
    if not p.exists(): continue
    a = Image.open(p).convert('RGB'); a = a.resize((W, int(W * a.height / a.width)))
    h = max(a.height, c.height); o = Image.new('RGB', (2 * W + 10, h), (255, 255, 255)); o.paste(c, (0, 0)); o.paste(a, (W + 10, 0)); rows.append(o)
out = Image.new('RGB', (2 * W + 10, sum(o.height + 10 for o in rows)), (255, 255, 255)); y = 0
for o in rows: out.paste(o, (0, y)); y += o.height + 10
out.save(D / 'comparaison.jpg', quality=88); print(D / 'comparaison.jpg')
