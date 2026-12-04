"""Les arbres de la corniche, de Mégarama à Val d'Anfa (2026-11-09, l'utilisateur : « supprime tous les arbres dans cette
zone et remplace tous les palmiers par de grands palmiers californiens, très grands » ; réponses : la corniche seulement,
trottoirs et promenade ; Washingtonia très hauts).
- le couloir : la route élargie (tools/corniche_elargie/route_plan.json), de la promenade côté mer (60 m) au bord du
  trottoir côté ville (+1 m) ; les arbres de la carte y sont retirés (zone 'noStreetTrees', arbres_zone.json) ;
- les arbres posés à la main dans le couloir (fichiers de PROPS) : les palmiers deviennent des Washingtonia (palm_la_tall,
  25 m ; un sur trois palm_la, 19 m), les autres arbres (ficus...) sont retirés ; les originaux dans
  render-backups/corniche_palmiers_20261109/ ;
- le trottoir côté ville, où il n'y avait que les arbres de la carte : une rangée de Washingtonia à 1,1 m de la
  bordure, tous les 14 m, hors des entrées (gap) et loin des palmiers existants (washingtonia.props.json).
    python3 tools/corniche_palmiers.py"""
import json, shutil
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
ROOT = Path(__file__).resolve().parents[1]
RP = json.loads((ROOT / 'tools/corniche_elargie/route_plan.json').read_text())
p, n = np.array(RP['p']), np.array(RP['n']); c_, w_, g_, s_ = (np.array(RP[k]) for k in ('curb', 'sidewalk', 'gap', 'sea_curb'))
W, I0, I1 = RP['widen'], 5, 1401                          # (de Mégarama au rond-point de Val d'Anfa, cf. captures)
TERRE = lambda i: c_[i] + W + w_[i]                       # (bord du trottoir côté ville, depuis l'axe)
quads = []
for a in range(I0, I1, 4):
    b = min(a + 4, I1)
    q = Polygon([p[a] - n[a] * 60, p[b] - n[b] * 60, p[b] + n[b] * (TERRE(b) + 1), p[a] + n[a] * (TERRE(a) + 1)]).buffer(0)
    if q.area > 1: quads.append(q)
COULOIR = unary_union(quads).buffer(.5)
r2 = lambda P: [[round(float(x), 2), round(float(z), 2)] for x, z in P]
json.dump({'_doc': __doc__.split('\n')[0], 'replace': [], 'noStreetTrees': [r2(list(q.exterior.coords)[:-1]) for q in quads]},
          open(ROOT / 'assets/corniche_elargie/arbres_zone.json', 'w'))
PROPS = ['assets/corniche_ain_diab.props.json', 'assets/corniche_ain_diab_sud.props.json', 'assets/azur_quartier/palmiers.props.json']
BK = ROOT / 'render-backups/corniche_palmiers_20261109'; BK.mkdir(parents=True, exist_ok=True)
PALM = ('palm_free', 'palm_small_free', 'palm_tall_free', 'palm_date_free', 'palm_la_free', 'palm_la_tall_free',
        'palm_canary_jeune_free', 'palm_canary_petit_free', 'palm_canary_moyen_free', 'palm_canary_grand_free')
ARBRE = ('ficus_free', 'ficus_villa_free', 'ficus_villa_small_free', 'pine_norfolk_free')
gardes = []
stats = {'palmiers': 0, 'arbres retirés': 0}
for f in PROPS:
    src = ROOT / f
    if not (BK / src.name).exists(): shutil.copy(src, BK / src.name)
    d = json.loads((BK / src.name).read_text()); out = []
    for e in d:
        kind, x, y, z = e[0], e[1], e[2], e[3]
        if COULOIR.contains(Point(x, z)):
            if kind in PALM:
                e = [('palm_la_free' if stats['palmiers'] % 3 == 2 else 'palm_la_tall_free'), x, y, z, *e[4:]]; stats['palmiers'] += 1
            elif kind in ARBRE:
                stats['arbres retirés'] += 1; continue
        out.append(e)
        if e[0] in PALM: gardes.append((x, z))
    src.write_text(json.dumps(out))
# la rangée côté ville
neuf, last = [], -1e9
L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
G = np.array(gardes) if gardes else np.zeros((0, 2))
for i in range(I0, I1):
    if L[i] - last < 14 or g_[i]: continue
    q = p[i] + n[i] * (c_[i] + W + 1.1)
    if len(G) and np.min(np.linalg.norm(G - q, axis=1)) < 8: continue
    if any(g_[j] for j in range(max(0, i - 6), min(len(g_), i + 7))): continue      # (pas devant une entrée)
    neuf.append(['palm_la_tall_free' if len(neuf) % 3 != 2 else 'palm_la_free', round(float(q[0]), 2), 0.15, round(float(q[1]), 2), 0.0]); last = L[i]
(ROOT / 'assets/corniche_elargie/washingtonia.props.json').write_text(json.dumps(neuf))
print(stats, '; rangée côté ville :', len(neuf), 'Washingtonia ; couloir', len(quads), 'morceaux')
