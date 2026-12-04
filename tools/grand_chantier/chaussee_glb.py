"""(grand chantier 2026-11-24, copie de tools/retouches_20261123/chaussee_glb.py) Asphalte sous les terre-pleins retirés
(chaussee_<lot>.json de terre_pleins.py) -> assets/grand_chantier/chaussee_<lot>.glb
(matériau « M_102865n » : l'asphalte des tuiles, réglé après import par unreal_retouches.py ; UV = m / 4).
    python tools/grand_chantier/chaussee_glb.py A"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon
ICI = Path(__file__).parent; LOT = sys.argv[1]; OUT = Path('C:/dev/game/assets/grand_chantier'); OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, r'C:\dev\game\tools\presque_gratuit'); from glbw import ecrire, vers_le_haut
C = json.loads((ICI / ('chaussee_%s.json' % LOT)).read_text())
# hauteur : chaussée des tuiles autour (4 sommets les plus proches, inverse de la distance) — la route monte jusqu'à 2 m
sys.path.insert(0, 'C:/dev/game/resultats_codex/remplacement_villas_cotieres/scripts'); from glb import GLB
from scipy.spatial import cKDTree
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text()); RP = []
for tu in man['tuiles']:
    if Path(tu['fichier']).stem not in {t['tuile'] for t in C['trous']}: continue
    o = tu['origine']
    for node, prim, Pq, ids in GLB(EX / (tu['fichier'] + '.bak-20261123b') if (EX / (tu['fichier'] + '.bak-20261123b')).exists() else EX / tu['fichier']).geometry((0, 0, 0)):
        if 'roads_' in node.lower() and not any(x in node.lower() for x in ('footway', 'path', 'steps', 'track')): RP.append(np.asarray(Pq, float) + o)
RP = np.vstack(RP); KD = cKDTree(RP[:, [0, 2]])
def hauteur(x, y):
    d, j = KD.query((x, y), 4); w = 1 / (d + 0.05); return float((RP[j, 1] * w).sum() / w.sum())
P = []; I = []
for t in C['trous']:
    g = Polygon(t['poly'], t['trous']).buffer(0)
    for poly in getattr(g, 'geoms', [g]):
        tri = shapely.constrained_delaunay_triangles(poly)
        for tr in tri.geoms:
            if not tr.representative_point().within(poly.buffer(0.01)): continue
            q = np.array(tr.exterior.coords)[:3]; k = len(P)
            P += [(x, hauteur(x, y) + 0.004, y) for x, y in q]; I.append((k, k + 1, k + 2))
P = np.array(P); I = vers_le_haut(P, np.array(I)); UV = P[:, [0, 2]] / 4
ecrire(OUT / ('chaussee_%s.glb' % LOT), [('M_102865n', P, I, UV, None)], 'grand_chantier_chaussee_' + LOT)
print(len(I), 'triangles', OUT / ('chaussee_%s.glb' % LOT))
