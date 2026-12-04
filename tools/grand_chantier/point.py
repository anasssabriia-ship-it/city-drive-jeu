"""Ce qui recouvre un point (x, y) : triangles qui le contiennent, toutes sources (tuiles, repères, assets posés à l'identité).
    python tools/grand_chantier/point.py x y"""
import sys, json, glob
from pathlib import Path
import numpy as np, shapely
sys.path.insert(0, str(Path(__file__).parent)); from glb_outils import GLB
EX = Path('C:/dev/game/export_unreal'); J = Path('C:/dev/game'); man = json.loads((EX / 'manifeste.json').read_text())
x, y = float(sys.argv[1]), float(sys.argv[2])
cand = [(EX / t['fichier'], np.array(t['origine'], float)) for t in man['tuiles'] if t['bornes'][0] <= x < t['bornes'][1] and t['bornes'][2] <= y < t['bornes'][3]]
cand += [(EX / r['fichier'], np.array(r['origine'], float)) for r in man['reperesTraites'] if r['bornes'] and r['bornes'][0][0] - 5 <= x <= r['bornes'][1][0] + 5 and r['bornes'][0][2] - 5 <= y <= r['bornes'][1][2] + 5]
cand += [(J / r['url'], np.array(r['matrice']).reshape(4, 4)) for r in man['reperes'] if r['bornes'][0][0] - 5 <= x <= r['bornes'][1][0] + 5 and r['bornes'][0][2] - 5 <= y <= r['bornes'][1][2] + 5]
for f in glob.glob(str(J / 'assets/*/*.glb')) + glob.glob(str(J / 'assets/*/*/*.glb')):
    if any(k in f.replace(chr(92), '/') for k in ('/old/', '/source/', 'avant', '/cars/', '/personnages/')) or Path(f).stat().st_size > 80e6: continue
    cand.append((Path(f), np.zeros(3)))
for f, o in cand:
    try: geo = list(GLB(f).geometry((0, 0, 0)))
    except Exception: continue
    for node, prim, P, ids in geo:
        P = np.asarray(P, float)
        P = P @ o[:3, :3] + o[3, :3] if o.ndim == 2 else P + o
        I = np.asarray(ids).reshape(-1, 3)
        if not len(I): continue
        T = P[I]; mn = T[:, :, [0, 2]].min(1); mx = T[:, :, [0, 2]].max(1)
        k = np.nonzero((mn[:, 0] <= x) & (mx[:, 0] >= x) & (mn[:, 1] <= y) & (mx[:, 1] >= y))[0]
        for i in k:
            q = T[i]; A = np.c_[q[:, [0, 2]], np.ones(3)]
            try: w = np.linalg.solve(A.T, [x, y, 1])
            except Exception: continue
            if (w >= -1e-6).all(): print(f.relative_to(J) if J in f.parents else f, '|', node, '| h=%.2f' % (w @ q[:, 1]))
