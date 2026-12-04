"""Dessine les plans (mur végétalisé, mur blanc prolongé, escaliers) sur la vue verticale r1_c01 -> controle_plan.png"""
import json, cv2, numpy as np, sys
from pathlib import Path
R = Path('C:/dev/game'); C = json.load(open(R / 'tools/corniche_escaliers/calage.json'))
f, r, pxm, cam = np.array(C['f']), np.array(C['r']), C['pxm'] * 2, np.array(C['cam']) / 100
im = cv2.imread(str(R / 'comparaisons/val_anfa_mall_haut_20261114/009_haut_r1_c01.png'))
def px(pts):
    w = np.array(pts, float) - cam
    return np.c_[960 + (w @ r) * pxm, 540 - (w @ f) * pxm].astype(np.int32)
def trace(pts, col, ferme=False, ep=2): cv2.polylines(im, [px(pts)], ferme, col, ep, cv2.LINE_AA)
trace(json.load(open(R / 'tools/mur_vegetalise/plan.json'))['ligne'], (0, 0, 255))
trace(json.load(open(R / 'tools/mur_foret/plan.json'))['mur'], (0, 220, 255))
trace(json.load(open(R / 'tools/corniche_escaliers/emprise_complexe.json'))['enveloppe'], (255, 0, 255), True, 1)
sites = R / 'tools/corniche_escaliers/sites.json'
if sites.exists():
    for s in json.load(open(sites))['sites']: trace(s['emprise'], (255, 80, 0), True)
x0, y0, x1, y1 = [int(v) for v in sys.argv[1:5]] if len(sys.argv) > 4 else (1000, 0, 1920, 700)
cv2.imwrite(str(R / 'tools/corniche_escaliers/controle_plan.png'), im[y0:y1, x0:x1]); print('ok')
