"""Zone #24 : applique l'extension nord-ouest (extension_nord.py) au tracé de la zone (2026-11-25).
Les immeubles de la corniche (assets/corniche_row.glb, 24-31 m, faits à la main) sont GARDÉS : leur emprise (+ 4 m) est
retirée de l'extension. zone24.json reçoit :
  - 'ajout'        : îlots ajoutés (élargis de 1,5 m vers les chaussées, que l'implantation retire ensuite) ;
  - 'exclure_poly' : emprise gardée de la corniche (jamais de nouvel immeuble dessus) ;
  - 'vider'        : ancien vidage + îlots ajoutés (anciens bâtiments OSM des tuiles et bâtiments instanciés retirés).
Sauvegarde comparaisons/zone24_20261125/zone24.avant_extension.json.
    python tools/zone24/appliquer_extension.py"""
import sys, json, shutil
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import shape, mapping, Point
J = Path('C:/dev/game'); sys.path.insert(0, str(J / 'tools/grand_chantier')); from glb_outils import GLB
ZF = J / 'comparaisons/zone24_20261125/zone24.json'; SV = ZF.with_name('zone24.avant_extension.json')
if not SV.exists(): shutil.copy2(ZF, SV)
z = json.load(open(SV)); E = json.load(open(J / 'comparaisons/zone24_20261125/extension_nord.json'))
EXT = shape(E['union']); man = json.loads((J / 'export_unreal/manifeste.json').read_text())
pts = []
for r in man['reperes']:
    if r['url'] != 'assets/corniche_row.glb': continue
    M = np.array(r['matrice']).reshape(4, 4)
    for node, prim, P, ids in GLB(J / r['url']).geometry((0, 0, 0)):
        P = np.asarray(P, float) @ M[:3, :3] + M[3, :3]; I = np.asarray(ids).reshape(-1, 3)
        T = P[I]; ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); c = T[ar > 1e-4].mean(1)[:, [0, 2]]
        k = shapely.contains_xy(EXT.buffer(15), c[:, 0], c[:, 1]); pts += [tuple(p) for p in c[k]]
EXCL = shapely.union_all([Point(p).buffer(3.0) for p in pts]).buffer(4.0).buffer(-3.0) if pts else shapely.Polygon()
AJ = EXT.difference(EXCL)
z['ajout'] = mapping(AJ.buffer(1.5).difference(EXCL)); z['exclure_poly'] = mapping(EXCL)
z['vider'] = mapping(shape(z['vider']).union(AJ) if 'vider' in z else AJ)
json.dump(z, open(ZF, 'w'))
print('corniche gardée : %d triangles, %.0f m2 ; ajout %.0f m2' % (len(pts), EXCL.area, AJ.area))
