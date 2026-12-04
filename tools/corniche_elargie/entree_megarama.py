"""Entrée de la corniche au rond-point Megarama (2026-11-08, l'utilisateur, capture 2026-11-08_14-14 : trait jaune
« il faut couper le trottoir comme tracé, la route doit avoir la même largeur à l'entrée que le reste de la route ») :
la chaussée élargie (route_plan.json, commencée à l'échantillon START) est prolongée jusqu'au rond-point.
- bordure côté terre : dans l'alignement de la bordure de la corniche élargie (échantillon START), droite jusqu'au bout
  du trait jaune de l'utilisateur au rond-point (recalé sur nos vues : (-3289, 952) -> (-3258, 971)) ;
- côté mer : la chaussée existante (îlot / trottoir de l'accès Megarama), au plus la largeur de la corniche ;
- derrière la bordure, le trottoir de 3 m comme le reste ; le jardin de palmiers (opera_val_anfa) recoupé derrière lui.
Sortie : entree_megarama.json (lu par build_route.py et opera_val_anfa/build.py).
    python3 tools/corniche_elargie/entree_megarama.py"""
import os, sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import glb_reader
from matplotlib.path import Path as MPath
os.chdir(ROOT)
RP = json.load(open(HERE / 'route_plan.json'))
p_, n_, c_, s_, w_ = (np.array(RP[k]) for k in ('p', 'n', 'curb', 'sea_curb', 'sidewalk'))
W, I0 = RP['widen'], RP['start']
A = p_[I0] + n_[I0] * (c_[I0] + W)                  # bordure terre au début de la corniche élargie
WIDTH = c_[I0] + W + s_[I0]                         # largeur de la corniche (bordure mer -> bordure terre)
B_USER = np.array([-3258.0, 971.0])                 # bout du trait jaune (rond-point)
SIDE = float(w_[I0])

# chaussées des tuiles autour (grille 20 cm)
K = 5; X0, Z0, X1, Z1 = -3330, 915, -3230, 1000
Wd, Hd = (X1 - X0) * K, (Z1 - Z0) * K
road = np.zeros((Hd, Wd), bool)
def fill(grid, tri):
    lo = np.clip(np.floor((tri.min(0) - [X0, Z0]) * K).astype(int), 0, [Wd - 1, Hd - 1])
    hi = np.clip(np.ceil((tri.max(0) - [X0, Z0]) * K).astype(int), 0, [Wd - 1, Hd - 1])
    ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
    px = np.dstack([xs + 0.5, ys + 0.5]) / K + [X0, Z0]
    a, b, c = tri
    d = lambda p, q, r: (p[..., 0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[..., 1] - r[1])
    e1, e2, e3 = d(px, a, b), d(px, b, c), d(px, c, a)
    ins = ~(((e1 < 0) | (e2 < 0) | (e3 < 0)) & ((e1 > 0) | (e2 > 0) | (e3 > 0)))
    grid[ys[ins], xs[ins]] = True
for t in ('tile_-4_0', 'tile_-4_-1', 'tile_-3_0', 'tile_-3_-1'):
    f = f'assets/casablanca_tiles/{t}.glb'
    if not os.path.exists(f): continue
    for name, parts in glb_reader.read_meshes(f).items():
        if 'roads' not in name: continue
        for _, pos, idx in parts:
            T = pos[idx][:, :, [0, 2]]
            keep = (T[:, :, 0].max(1) >= X0) & (T[:, :, 0].min(1) <= X1) & (T[:, :, 1].max(1) >= Z0) & (T[:, :, 1].min(1) <= Z1)
            for tri in T[keep]: fill(road, tri)
road = ndimage.binary_closing(road, iterations=2)
def is_road(q):
    j, i = int((q[0] - X0) * K), int((q[1] - Z0) * K)
    return 0 <= i < Hd and 0 <= j < Wd and bool(road[i, j])

# la bordure : A -> rond-point, direction de la corniche élargie près de A ajustée sur le bout du trait jaune
d = B_USER - A; L = np.linalg.norm(d); d /= L
n = np.array([-d[1], d[0]])
if n @ n_[I0] < 0: n = -n                           # (n : vers la terre)
# le bout : là où la bordure touche le trottoir du rond-point (premier point hors chaussée et hors trottoir à traverser
# après le trait), au plus 4 m après le bout du trait
samples = []
for t in np.arange(0, L + 0.01, 1.0):
    land = A + d * t
    # côté mer : on traverse d'abord le jardin / l'ancien trottoir, puis la chaussée, jusqu'au premier « non chaussée »
    seen, sea = False, None
    for o in np.arange(0, WIDTH + 0.01, 0.2):
        r = is_road(land - n * o)
        if r: seen = True
        elif seen: sea = o; break
    if sea is None: sea = WIDTH
    samples.append([t, land, sea])
S = np.array([s[2] for s in samples])
S = ndimage.median_filter(S, 5, mode='nearest'); S = np.minimum(ndimage.uniform_filter1d(S, 3, mode='nearest'), WIDTH)
S[0] = WIDTH                                        # (raccord avec la corniche élargie)
out = []
for (t, land, _), sea in zip(samples, S):
    out.append({'u': round(float(t), 2), 'land': land.round(3).tolist(), 'sea': (land - n * sea).round(3).tolist(),
                'side': (land + n * SIDE).round(3).tolist()})
# le premier échantillon = celui de la corniche (bordure mer de START) pour un raccord exact
out[0]['sea'] = (p_[I0] - n_[I0] * s_[I0]).round(3).tolist()
# le jardin recoupé derrière le trottoir
PLAN = json.load(open(ROOT / 'tools/touche_claude/opera_val_anfa/plan.json'))
def clip(poly, q0, nn, m):                          # (Sutherland-Hodgman : garde nn . (x - q0) >= m)
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        fa, fb = nn @ (a - q0) - m, nn @ (b - q0) - m
        if fa >= 0: out.append(a)
        if (fa >= 0) != (fb >= 0): out.append(a + (b - a) * (fa / (fa - fb)))
    return out
G = [np.array(q, float) for q in PLAN['garden']]
area = lambda P: 0.5 * abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])))
a0 = area(G)
G = clip(G, A + n * SIDE, n, 0.3)                   # derrière le trottoir du prolongement
i1 = I0 + 30                                         # derrière le trottoir de la corniche élargie (début, presque droit)
q0 = p_[I0] + n_[I0] * (c_[I0] + W + w_[I0]); q1 = p_[i1] + n_[i1] * (c_[i1] + W + w_[i1])
dd = (q1 - q0) / np.linalg.norm(q1 - q0); nn = np.array([-dd[1], dd[0]])
if nn @ n_[I0] < 0: nn = -nn
G = clip(G, q0, nn, 0.3)
G2 = MPath(np.array(G))
palms = [pl for pl in PLAN['palms'] if G2.contains_point((pl[1], pl[3])) and min(nn @ (np.array([pl[1], pl[3]]) - q0), n @ (np.array([pl[1], pl[3]]) - A - n * SIDE)) > 1.0]
json.dump({'_doc': 'entree_megarama.py : prolongement de la corniche élargie jusqu\'au rond-point Megarama (trait jaune de l\'utilisateur, 2026-11-08)',
           'samples': out, 'garden': [[round(float(x), 2), round(float(z), 2)] for x, z in G],
           'palms': palms, 'palms_removed': len(PLAN['palms']) - len(palms)}, open(HERE / 'entree_megarama.json', 'w'), indent=0)
print('bordure %.1f m de %s à %s ; largeur côté mer %s' % (L, A.round(1), B_USER, S.round(1)))
print('jardin %.0f -> %.0f m2, palmiers %d -> %d' % (a0, area(G), len(PLAN['palms']), len(palms)))
