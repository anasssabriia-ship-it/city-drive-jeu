"""Bourgogne (2026-11-26) : retire de la zone #24 (assets/zone24/placements.json, coins.json) les immeubles en rangées et
les immeubles d'angle posés sous les annotations de l'utilisateur #2 (complexe allongé), #5 (abtal), #6 (ruines),
#8 (jardin), #9 (nouveaux immeubles), #18 (enclos de la maison à arcades) : emprise recouverte à plus de 30 %.
Sauvegardes .avant_bourgogne. ATTENTION : relancer tools/zone24/implanter.py remettrait ces immeubles (refaire ce filtre).
    python tools/bourgogne_retouches/filtrer_zone24.py   (puis coins.py, manifeste.py...)"""
import json, shutil
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon
J = Path('C:/dev/game'); Z = J / 'assets/zone24'
A = {a['num']: a for a in json.load(open(J / 'comparaisons/annotations_carte_20261126.json'))}
G = shapely.union_all([Polygon(A[n]['points']).buffer(0) for n in (2, 5, 6, 8, 9, 18)])
MJ = json.load(open(Z / 'modules/modules.json'))
for f in ('placements.json', 'coins.json'):
    sv = Z / (f + '.avant_bourgogne')
    if not sv.exists(): shutil.copy2(Z / f, sv)
P = json.load(open(Z / 'placements.json.avant_bourgogne')); gard = []; ret = []
for p in P['poses']:
    M = np.array(p['matrice']).reshape(4, 4); m = MJ[p['module']]
    o = M[3, [0, 2]]; dx = M[0, [0, 2]] * m['largeur']; dz = M[2, [0, 2]] * m['profondeur']
    fp = Polygon([o, o + dx, o + dx - dz, o - dz]).buffer(0)
    (ret if fp.area > 0 and fp.intersection(G).area > 0.3 * fp.area else gard).append(p)
P['poses'] = gard; json.dump(P, open(Z / 'placements.json', 'w'))
C = json.load(open(Z / 'coins.json.avant_bourgogne')); cg = []; cr = 0
for c in C['coins']:
    g = Polygon(c['poly']).buffer(0)
    if g.area > 0 and g.intersection(G).area > 0.3 * g.area: cr += 1
    else: cg.append(c)
C['coins'] = cg; json.dump(C, open(Z / 'coins.json', 'w'))
print('ZONE24 : %d immeubles en rangée retirés (%s), %d immeubles d\'angle retirés' % (len(ret), ' '.join(sorted({p['module'] for p in ret})), cr))
