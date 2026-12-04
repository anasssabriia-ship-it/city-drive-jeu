"""Traits de l'utilisateur du 2026-11-09 (captures 02-34, 02-35, 02-29 sur mes vues de haut vue_haut_kosakura_valdanfa_20261109)
-> coordonnées monde : bleu = café, rose = bâtiment, jaune = mur végétal, vert = vieux mur blanc 4 m.
    python3 tools/cafe_vagues/traits.py"""
import cv2, numpy as np, json
from pathlib import Path
from skimage.morphology import skeletonize
HERE = Path(__file__).resolve().parent
CAP = '/home/videtics/Images/Captures d’écran/'
V = {v['name']: v for v in json.load(open('comparaisons/vue_haut_kosakura_valdanfa_20261109/vues.json'))}
# décalage capture -> vue (SIFT, échelle 1)
REG = {'2026-11-09_02-34': ('05_hotel_bellevue', (0.999, -2.997)),
       '2026-11-09_02-35': ('07_val_danfa', (0.998, 1.003)),
       '2026-11-09_02-29': ('04_hotel_nassa', (0.0, 0.0))}
def monde(f, pts):
    v, (dx, dy) = REG[f]; c, h = V[v]['center'], V[v]['half']
    p = np.asarray(pts, float) + [dx, dy]
    return np.c_[c[0] + (p[:, 0] - 800) / 450 * h, c[2] + (p[:, 1] - 450) / 450 * h]
def masque(f, rgb):
    u = cv2.imread(CAP + f + '.png').astype(int)[..., ::-1]
    return (np.abs(u - rgb).sum(-1) < 40)
def poly(f, rgb, eps=6):
    m = masque(f, rgb).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)
    a = cv2.approxPolyDP(c, eps, True)[:, 0]
    return a
def ligne(f, rgb, eps=4):
    m = masque(f, rgb)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
    sk = skeletonize(m); ys, xs = np.nonzero(sk); P = np.c_[xs, ys]
    nb = lambda p: [(q) for q in P[(np.abs(P - p).max(1) == 1)]]
    deg = np.array([len(nb(p)) for p in P]); start = P[np.argmax(deg == 1)]
    seen = {tuple(start)}; path = [start]; cur = start
    while True:
        nx = [q for q in nb(cur) if tuple(q) not in seen]
        if not nx: break
        cur = nx[0]; seen.add(tuple(cur)); path.append(cur)
    a = cv2.approxPolyDP(np.array(path, np.int32)[:, None], eps, False)[:, 0]
    return a
out = {}
out['bleu_px'] = poly('2026-11-09_02-34', (0, 0, 255)).tolist()
out['rose_px'] = poly('2026-11-09_02-34', (255, 0, 255)).tolist()
out['jaune1_px'] = ligne('2026-11-09_02-34', (255, 255, 0)).tolist()
out['jaune2_px'] = ligne('2026-11-09_02-35', (255, 255, 0)).tolist()
out['vert_px'] = ligne('2026-11-09_02-29', (0, 128, 0)).tolist()
for k, f in (('bleu', '2026-11-09_02-34'), ('rose', '2026-11-09_02-34'), ('jaune1', '2026-11-09_02-34'), ('jaune2', '2026-11-09_02-35'), ('vert', '2026-11-09_02-29')):
    out[k] = np.round(monde(f, out[k + '_px']), 2).tolist()
    print(k, out[k + '_px'], '\n   ', out[k])
(HERE / 'traits.json').write_text(json.dumps(out, indent=1))
