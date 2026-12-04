"""Vues de contrôle : tuiles de la carte interactive + tracés de l'utilisateur + données du jeu (routes, mur, rochers).
    python tools/retouches_20261123/apercu.py nom x0,y0,x1,y1 [nom x0,y0,x1,y1 ...]"""
from pathlib import Path
import json, re, sys, struct
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent)); from annotations import A
C = Path('C:/dev/game/resultats_codex/carte_interactive_casa'); OUT = Path('C:/dev/game/comparaisons/retouches_20261123')
m = json.loads(re.search(r'=(\{.*\})', (C / 'manifest.js').read_text(encoding='utf-8')).group(1)); V = C / m['version']
COUL = {'rouge': (255, 60, 60), 'vert': (60, 255, 160), 'passage': (255, 0, 170), 'passage_cible': (0, 255, 0), 'jaune': (240, 255, 0),
        'bleu': (60, 0, 255), 'mur_a_supprimer': (255, 0, 210), 'dos_ane': (255, 0, 180), 'bleu_ciel': (0, 255, 250), 'rouge_40': (255, 0, 0)}
D = Path('C:/dev/Casa-builds/Windows/Casa/Donnees')
sys.path.insert(0, 'C:/dev/game/tools/villas_reference'); from haies_taillees import lire
_, GI = lire((D / 'instances.bin').read_bytes())
ROCH = [(b, m_[:, 9:11] / 100) for (a, b), m_ in GI if ('rocher' in b.lower() or 'rock' in a.lower() or 'Rocher' in a) and len(m_)]
mur = json.loads(Path('C:/dev/game/tools/el_hank_mur/plan.json').read_text())
def vue(nom, x0, y0, x1, y1, S=None):
    S = S or max(1, 1600 / (x1 - x0))                 # px par m
    W, H = int((x1 - x0) * S), int((y1 - y0) * S)
    im = Image.new('RGB', (W, H), (30, 30, 30))
    for j in range(m['ny']):
        for i in range(m['nx']):
            tx0 = m['x'] + i * m['w']; ty0 = m['y'] + j * m['h']
            if tx0 > x1 or tx0 + m['w'] < x0 or ty0 > y1 or ty0 + m['h'] < y0: continue
            f = V / f'{i}_{j}.jpg'
            if not f.exists(): continue
            t = Image.open(f).resize((int(m['w'] * S), int(m['h'] * S)))
            im.paste(t, (int((tx0 - x0) * S), int((ty0 - y0) * S)))
    dr = ImageDraw.Draw(im); P = lambda p: ((p[0] - x0) * S, (p[1] - y0) * S)
    for b, pts in ROCH:
        for x, y in pts:
            if x0 < x < x1 and y0 < y < y1: dr.ellipse([P((x, y))[0] - 2, P((x, y))[1] - 2, P((x, y))[0] + 2, P((x, y))[1] + 2], fill=(255, 140, 0))
    for k in ('ligne', 'boucle'): dr.line([P(p) for p in mur[k]], fill=(0, 120, 0), width=3)
    for bt in mur['batiments']: dr.polygon([P(p) for p in bt['poly']], outline=(0, 200, 255))
    for n, (c, pts) in A.items():
        dr.line([P(p) for p in pts], fill=COUL[c], width=3)
        dr.text(P(pts[0]), str(n), fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    im.save(OUT / f'{nom}.jpg', quality=88); print(nom, im.size)
a = sys.argv[1:]
for k in range(0, len(a), 2): vue(a[k], *map(float, a[k + 1].split(',')))
