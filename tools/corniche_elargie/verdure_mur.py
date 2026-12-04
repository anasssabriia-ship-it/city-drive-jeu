"""La verdure des jardins par-dessus le mur blanc de la corniche (2026-11-08, l'utilisateur : « le mur sur la corniche
on ne voit plus les plantes comme sur Godot » ; Godot montre encore l'ancien mur des villas de
build_corniche_ain_diab.py avec ses plantes) : pour chaque mètre du mur (mur_plan_rouge.json), le côté terrain = celui sans
chaussée ni trottoir à 1,5..3,5 m (tuiles + corniche élargie) ; les tronçons entre deux rues sont sautés.
Écrit verdure.json (suites de points et la normale côté terrain), lu par build_mur.py (cartes de plantes de
assets/models9/mur_soutenement, comme l'ancien mur Opéra -> Val d'Anfa).
    python3 tools/corniche_elargie/verdure_mur.py"""
import os, sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools')); import glb_reader
os.chdir(ROOT)
LINES = json.loads((HERE / 'mur_plan_rouge.json').read_text())['lines']
allp = np.concatenate([np.array(l) for l in LINES])
K = 4; X0, Z0 = np.floor(allp.min(0) - 20); X1, Z1 = np.ceil(allp.max(0) + 20)
Wd, Hd = int((X1 - X0) * K), int((Z1 - Z0) * K)
import cv2
street = np.zeros((Hd, Wd), np.uint8)
srcs = [f'assets/casablanca_tiles/tile_{tx}_{-tz - 1}.glb' for tx in range(int(X0 // 1000), int(X1 // 1000) + 1) for tz in range(int(Z0 // 1000), int(Z1 // 1000) + 1)]
srcs += [f'assets/corniche_elargie/route_{k}.glb' for k in range(4)]
for path in srcs:
    if not os.path.exists(path): continue
    for name, parts in glb_reader.read_meshes(path).items():
        if not ('roads' in name or 'sidewalks' in name or 'pedestrian' in name): continue
        for _, pos, idx in parts:
            T = pos[idx][:, :, [0, 2]]
            keep = (T[:, :, 0].max(1) >= X0) & (T[:, :, 0].min(1) <= X1) & (T[:, :, 1].max(1) >= Z0) & (T[:, :, 1].min(1) <= Z1)
            for tri in T[keep]: cv2.fillPoly(street, [np.int32(np.round((tri - [X0, Z0]) * K))], 1)
street = street.astype(bool)
def is_street(P):
    i = ((P[:, 1] - Z0) * K).astype(int); j = ((P[:, 0] - X0) * K).astype(int)
    ok = (i >= 0) & (i < Hd) & (j >= 0) & (j < Wd); r = np.zeros(len(P), bool); r[ok] = street[i[ok], j[ok]]; return r
runs = []; total = 0.
for l in LINES:
    l = np.array(l, float); S = [l[0]]
    for a, b in zip(l[:-1], l[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a)))); S += [a + (b - a) * t for t in np.arange(1, n + 1) / n]
    S = np.array(S)
    if len(S) < 3: continue
    T = np.gradient(S, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1)[:, None], 1e-9); N = np.c_[-T[:, 1], T[:, 0]]
    sp = sum(is_street(S + N * o).astype(int) for o in (1.5, 2.5, 3.5)); sm = sum(is_street(S - N * o).astype(int) for o in (1.5, 2.5, 3.5))
    side = np.where((sp == 0) & (sm > 0), 1, np.where((sm == 0) & (sp > 0), -1, 0))
    side = ndimage.median_filter(side, 5, mode='nearest')
    i = 0
    while i < len(S):
        if side[i] == 0: i += 1; continue
        j = i
        while j + 1 < len(S) and side[j + 1] == side[i]: j += 1
        if j - i >= 3:
            runs.append({'pts': S[i:j + 1].round(2).tolist(), 'lot': (N[i:j + 1] * side[i]).round(3).tolist()}); total += j - i
        i = j + 1
json.dump({'_doc': __doc__.split('\n')[0], 'runs': runs}, open(HERE / 'verdure.json', 'w'))
print('verdure : %d suites, %.0f m de mur' % (len(runs), total))
