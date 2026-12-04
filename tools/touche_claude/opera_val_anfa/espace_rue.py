"""Espace de rue actuel autour du mur Opéra -> Val d'Anfa (2026-11-07, l'utilisateur : « le mur doit être droit et ne
dépasse pas le trottoir ») : chaussées + trottoirs des tuiles du jeu + la corniche élargie (nouvelle chaussée et nouveau
trottoir, tools/corniche_elargie/route_plan.json), en grille de 25 cm, comme tools/corniche_elargie/plan_mur.py.
Sortie : tools/touche_claude/opera_val_anfa/espace_rue.npz (lu par build.py quand MUR_DROIT=1).
    python3 tools/touche_claude/opera_val_anfa/espace_rue.py"""
import os, sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import glb_reader
os.chdir(ROOT)

PLAN = json.loads((HERE / 'plan.json').read_text())
pts = np.concatenate([np.array(r) for r in PLAN['runs']])
K = 4
lo_, hi_ = pts.min(0) - 40, pts.max(0) + 40
X0, Z0 = np.floor(lo_); X1, Z1 = np.ceil(hi_)
Wd, Hd = int((X1 - X0) * K), int((Z1 - Z0) * K)
street = np.zeros((Hd, Wd), bool)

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

names = {f'tile_{tx}_{-tz - 1}' for tx in range(int(X0 // 1000), int(X1 // 1000) + 1) for tz in range(int(Z0 // 1000), int(Z1 // 1000) + 1)}
for t in sorted(names):
    path = f'assets/casablanca_tiles/{t}.glb'
    if not os.path.exists(path): continue
    for name, parts in glb_reader.read_meshes(path).items():
        if not ('roads' in name or name == 'sidewalks' or 'pedestrian' in name): continue
        for _, pos, idx in parts:
            T = pos[idx][:, :, [0, 2]]
            keep = (T[:, :, 0].max(1) >= X0) & (T[:, :, 0].min(1) <= X1) & (T[:, :, 1].max(1) >= Z0) & (T[:, :, 1].min(1) <= Z1)
            for tri in T[keep]: fill(street, tri)
    print('raster', t, flush=True)
# la corniche élargie : nouvelle chaussée et nouveau trottoir (comme plan_mur.py)
RP = json.load(open('tools/corniche_elargie/route_plan.json'))
p_, n_, c_, w_, g_, s_ = (np.array(RP[k]) for k in ('p', 'n', 'curb', 'sidewalk', 'gap', 'sea_curb'))
W, I0, I1 = RP['widen'], RP['start'], RP['end']
for a in range(I0, I1 - 1):
    b = a + 1
    v1a = c_[a] + W + (0 if g_[a] else w_[a]); v1b = c_[b] + W + (0 if g_[b] else w_[b])
    q = np.array([p_[a] - n_[a] * s_[a], p_[b] - n_[b] * s_[b], p_[b] + n_[b] * v1b, p_[a] + n_[a] * v1a])
    fill(street, q[[0, 1, 2]]); fill(street, q[[0, 2, 3]])
street = ndimage.binary_closing(street, iterations=2)
np.savez_compressed(HERE / 'espace_rue.npz', street=street, x0=X0, z0=Z0, k=K)
print('espace_rue.npz', street.shape, f'{street.mean() * 100:.0f} % rue')
