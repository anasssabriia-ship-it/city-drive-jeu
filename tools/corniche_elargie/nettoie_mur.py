"""Nettoyage du tracé du mur unique de la corniche (2026-11-08, l'utilisateur : « des murs au milieu de la route
entre Megarama et l'hôtel Val d'Anfa » et « des doubles murs ») : mur_plan_cut.json -> mur_plan_net.json (lu par
build_mur.py).
- les morceaux posés sur une chaussée (routes des tuiles + nouvelle chaussée de la corniche élargie, rétrécies de 0,5 m)
  sont retirés (bouts de squelette, ex. le bloc de 3 m au milieu de la corniche vers (-3609, 853)) ;
- puis les tronçons en double, entre les morceaux restants (le squelette des traits de l'utilisateur donnait certains bords deux fois, aller et retour, et
  des boucles) : en partant des lignes les plus longues, un passage de plus de 3 m à moins de 3 m d'un mur déjà gardé
  est retiré ;
- les tronçons qui doublent le mur halle -> Val d'Anfa (assets/opera_val_anfa/mur_jardin.glb, à moins de 3 m) sont retirés.
    python3 tools/corniche_elargie/nettoie_mur.py   (puis blender -b --python tools/corniche_elargie/build_mur.py)"""
import os, sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools')); import glb_reader
os.chdir(ROOT)
LINES = json.loads((HERE / 'mur_plan_cut.json').read_text())['lines']
STEP, NEAR, RUN = 0.25, 3.0, 3.0

# chaussées (grille 25 cm) autour du mur
allp = np.concatenate([np.array(l)[:, :2] for l in LINES])
K = 4; X0, Z0 = np.floor(allp.min(0) - 30); X1, Z1 = np.ceil(allp.max(0) + 30)
Wd, Hd = int((X1 - X0) * K), int((Z1 - Z0) * K)
road = np.zeros((Hd, Wd), bool)
def fill(tri):
    lo = np.clip(np.floor((tri.min(0) - [X0, Z0]) * K).astype(int), 0, [Wd - 1, Hd - 1])
    hi = np.clip(np.ceil((tri.max(0) - [X0, Z0]) * K).astype(int), 0, [Wd - 1, Hd - 1])
    if (hi < lo).any(): return
    ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
    px = np.dstack([xs + 0.5, ys + 0.5]) / K + [X0, Z0]
    a, b, c = tri
    d = lambda p, q, r: (p[..., 0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[..., 1] - r[1])
    e1, e2, e3 = d(px, a, b), d(px, b, c), d(px, c, a)
    ins = ~(((e1 < 0) | (e2 < 0) | (e3 < 0)) & ((e1 > 0) | (e2 > 0) | (e3 > 0)))
    road[ys[ins], xs[ins]] = True
srcs = [f'assets/casablanca_tiles/tile_{tx}_{-tz - 1}.glb' for tx in range(int(X0 // 1000), int(X1 // 1000) + 1) for tz in range(int(Z0 // 1000), int(Z1 // 1000) + 1)]
srcs += [f'assets/corniche_elargie/route_{k}.glb' for k in range(4)]
for path in srcs:
    if not os.path.exists(path): continue
    for name, parts in glb_reader.read_meshes(path).items():
        if 'roads' not in name: continue
        for _, pos, idx in parts:
            T = pos[idx][:, :, [0, 2]]
            keep = (T[:, :, 0].max(1) >= X0) & (T[:, :, 0].min(1) <= X1) & (T[:, :, 1].max(1) >= Z0) & (T[:, :, 1].min(1) <= Z1)
            for tri in T[keep]: fill(tri)
road = ndimage.binary_erosion(ndimage.binary_closing(road, iterations=2), iterations=2)
def on_road(P):
    i = ((P[:, 1] - Z0) * K).astype(int); j = ((P[:, 0] - X0) * K).astype(int)
    ok = (i >= 0) & (i < Hd) & (j >= 0) & (j < Wd); r = np.zeros(len(P), bool); r[ok] = road[i[ok], j[ok]]; return r

ova = []
for name, parts in glb_reader.read_meshes('assets/opera_val_anfa/mur_jardin.glb').items():
    if name == 'ova_mur':
        for _, pos, idx in parts: ova.append(pos[:, [0, 2]])
OVA = cKDTree(np.concatenate(ova))

def sample(l):
    P = np.array(l)[:, :2]; out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / STEP)))
        out += [a + (b - a) * (k / n) for k in range(1, n + 1)]
    return np.array(out)

def runs(mask):          # (début, fin) des suites de True
    r, s = [], None
    for i, m in enumerate(list(mask) + [False]):
        if m and s is None: s = i
        if not m and s is not None: r.append((s, i)); s = None
    return r

# 1) hors chaussée et hors mur halle -> Val d'Anfa ; 2) les doubles, entre les morceaux restants (les plus longs gardés)
S = [sample(l) for l in LINES]
pieces, stats = [], dict(route=0, ova=0, double=0)
for P in S:
    drop = on_road(P); stats['route'] += int(drop.sum())
    d_ova, _ = OVA.query(P); m = d_ova < NEAR
    for a, b in runs(m):
        if (b - a) * STEP > RUN: drop[a:b] = True; stats['ova'] += b - a
    pieces += [P[a:b] for a, b in runs(~drop) if (b - a) * STEP >= 1.5]
kept = []
for P in sorted(pieces, key=lambda P: -len(P)):
    drop = np.zeros(len(P), bool)
    if kept:
        T = cKDTree(np.concatenate(kept)); d, _ = T.query(P); m = d < NEAR
        for a, b in runs(m):
            if (b - a) * STEP > RUN: drop[a:b] = True; stats['double'] += b - a
    kept += [P[a:b] for a, b in runs(~drop) if (b - a) * STEP >= 1.5]
out = []
for P in kept:            # (re-simplifié : un point par mètre, extrémités gardées)
    idx = sorted(set(list(range(0, len(P), 4)) + [len(P) - 1]))
    out.append([[round(float(x), 2), round(float(z), 2)] for x, z in P[idx]])
L0 = sum(len(sample(l)) for l in LINES) * STEP; L1 = sum(len(P) for P in kept) * STEP
json.dump({'_doc': 'nettoie_mur.py : mur_plan_cut.json sans les morceaux sur la chaussée, les doubles, le long du mur halle -> Val d\'Anfa',
           'lines': out}, open(HERE / 'mur_plan_net.json', 'w'))
print('lignes %d -> %d ; longueur %.0f -> %.0f m ; retiré : chaussée %.0f m, mur halle %.0f m, doubles %.0f m'
      % (len(LINES), len(out), L0, L1, stats['route'] * STEP, stats['ova'] * STEP, stats['double'] * STEP))
if os.environ.get('DETAIL'):
    for P in S:
        for a, b in runs(on_road(P)):
            if b - a > 2: print('  sur chaussée %.1f m' % ((b - a) * STEP), P[a].round(1), '->', P[b - 1].round(1))
