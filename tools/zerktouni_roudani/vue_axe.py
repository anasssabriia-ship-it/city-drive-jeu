import json, sys, glob
from pathlib import Path
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools'))
from geo import to_game
from PIL import ImageDraw
exec(open(J / 'tools/zerktouni_roudani/vues_carte.py', encoding='utf-8').read().split('F = ImageFont')[0].replace("OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)", ''))
W = []
for f in glob.glob(str(J / 'tools/osm/roads_parts/*.json')):
    for e in json.load(open(f, encoding='utf-8'))['elements']:
        n = e.get('tags', {}).get('name', '')
        if 'geometry' in e and e.get('tags', {}).get('highway') in ('primary', 'secondary', 'trunk', 'tertiary'):
            W.append((('Zerktouni' in n) * 1 + ('Roudani' in n) * 2, [to_game(g['lat'], g['lon']) for g in e['geometry']]))
for nom, (x0, y0, x1, y1) in dict(axe_nord=(-700, 0, -400, 800), axe_centre=(-560, 700, -200, 1560), axe_sud=(-320, 1450, 380, 2150)).items():
    ppm = 2.0; im = mosaique(x0, y0, x1, y1, ppm); d = ImageDraw.Draw(im)
    for k, P in W:
        col = {0: (80, 160, 255), 1: (255, 40, 40), 2: (255, 220, 0), 3: (255, 0, 255)}[k]
        d.line([((x - x0) * ppm, (y - y0) * ppm) for x, y in P], fill=col, width=3 if k else 1)
    im.save(J / ('comparaisons/zerktouni_roudani_20261204/%s.jpg' % nom), quality=85)
