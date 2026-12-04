"""#19 #20 #21 (2026-11-24, « correction de grillage ») : le grillage de la forêt (tools/grillage_foret/plan.json, « ligne »)
ondulait le long de la corniche ouest ; sur chaque trait de l'utilisateur, la partie du tracé à moins de 9 m du trait est
remplacée par le trait (redécoupé tous les 2 m, même sens). Ancien plan : plan.json.avant_20261124. Écrit aussi
grillage_19_21.json (ancienne et nouvelle enceinte) pour retirer les arbres restés dehors (instances_gc.py).
    python tools/grand_chantier/grillage_19_21.py  puis  blender -b --python tools/grillage_foret/build.py"""
from pathlib import Path
import json, sys
import numpy as np
from shapely.geometry import LineString, Polygon, Point, mapping
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from sonde import A
F = Path('C:/dev/game/tools/grillage_foret/plan.json'); SRC = F.with_name('plan.json.avant_20261124')
PL = json.loads(SRC.read_text()); lg = [tuple(p) for p in PL['ligne']]; ancienne = Polygon(lg).buffer(0)
for k in ('19', '20', '21'):
    T = LineString(A[k]['pts']); couloir = T.buffer(9)
    dedans = [i for i, p in enumerate(lg) if couloir.contains(Point(p))]
    if not dedans: print(k, 'aucun point du tracé près du trait'); continue
    i0, i1 = min(dedans), max(dedans)
    # sens : le trait dans le même sens que le tracé
    if Point(lg[i0]).distance(Point(T.coords[0])) > Point(lg[i0]).distance(Point(T.coords[-1])): T = LineString(list(T.coords)[::-1])
    neuf = [tuple(np.round(T.interpolate(s).coords[0], 3)) for s in np.arange(0, T.length, 2.0)] + [tuple(np.round(T.coords[-1], 3))]
    lg = lg[:i0] + neuf + lg[i1 + 1:]
    print(k, 'points %d..%d (%d) -> %d' % (i0, i1, i1 - i0 + 1, len(neuf)))
PL['ligne'] = [list(p) for p in lg]; F.write_text(json.dumps(PL))
nouvelle = Polygon(lg).buffer(0)
(ICI / 'grillage_19_21.json').write_text(json.dumps(dict(ancienne=mapping(ancienne), nouvelle=mapping(nouvelle), lignes=[A[k]['pts'] for k in ('19', '20', '21')])))
print('enceinte %.0f -> %.0f m2' % (ancienne.area, nouvelle.area))
