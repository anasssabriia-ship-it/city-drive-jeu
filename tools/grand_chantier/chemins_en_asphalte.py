"""#12 #15 (2026-11-24, 2e version ; la 1re — terre-plein, asphalte de comblement, palmiers sur le terre-plein — retirée :
« c'est éclaté, avant c'était mieux, il y avait juste le damier gris comme le trottoir qui apparaît sur la route ») :
les triangles des chemins piétons OSM (paths_footway / areas_pedestrian, dallage gris) DANS les tracés sont retirés des
tuiles et recopiés tels quels (mêmes sommets, même hauteur) avec l'asphalte des routes (M_102865n, UV m/4) ->
assets/grand_chantier/chaussee_A5.glb. Rien d'autre ne bouge.    python tools/grand_chantier/chemins_en_asphalte.py 12 15"""
from pathlib import Path
import json, sys
import numpy as np, shapely
ICI = Path(__file__).parent; sys.path.insert(0, str(ICI)); from sonde import zone; from glb_outils import GLB, degenerer
sys.path.insert(0, r'C:\dev\game\tools\presque_gratuit'); from glbw import ecrire, vers_le_haut
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text())
sys.path.insert(0, 'C:/dev/game/tools/retouches_20261123'); from terre_pleins_lib import morceaux
from scipy.spatial import cKDTree
Z = shapely.union_all([zone(k, 0) for k in sys.argv[1:]]); shapely.prepare(Z); Pm = []; Im = []
for t in man['tuiles']:
    b = t['bornes']
    if not Z.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
    o = np.array(t['origine'], float); geo = list(GLB(EX / t['fichier']).geometry((0, 0, 0)))
    # trottoirs posés sur la chaussée (entourés de chaussée à 70 %) dans les tracés : dessus -> asphalte à hauteur de route
    tp = [p for p, frac, aire in morceaux(geo, list(o)) if frac >= 0.7 and p.intersects(Z)]
    TP = shapely.union_all(tp).buffer(0.3) if tp else shapely.Polygon(); shapely.prepare(TP)
    RP = np.vstack([np.asarray(P, float) + o for n_, pr, P, ids in geo if 'roads_' in n_.lower() and 'footway' not in n_.lower()]); kd = cKDTree(RP[:, [0, 2]])
    def ch(node, P, I, o=o):
        if 'sidewalk' in node and not TP.is_empty:
            c = P[I].mean(1) + o; m = shapely.contains_xy(TP, c[:, 0], c[:, 2])
            for tr in I[m]:
                q = P[tr] + o
                if np.ptp(q[:, 1]) > 0.03: continue                 # (faces de bordure : retirées, pas recopiées)
                d, j = kd.query(q[:, [0, 2]], 4); y = RP[j, 1].mean(1) + 0.003
                k0 = len(Pm); Pm.extend(np.c_[q[:, 0], y, q[:, 2]].tolist()); Im.append((k0, k0 + 1, k0 + 2))
            return m
        if not any(k in node.lower() for k in ('paths_footway', 'areas_pedestrian')): return None
        c = P[I].mean(1) + o; m = shapely.contains_xy(Z, c[:, 0], c[:, 2])
        for tr in I[m]:
            k0 = len(Pm); Pm.extend((P[tr] + o).tolist()); Im.append((k0, k0 + 1, k0 + 2))
        return m
    print(t['fichier'], degenerer(EX / t['fichier'], ch), 'triangles de chemin -> asphalte')
Pm = np.array(Pm); Im = vers_le_haut(Pm, np.array(Im))
ecrire(Path('C:/dev/game/assets/grand_chantier/chaussee_A5.glb'), [('M_102865n', Pm, Im, Pm[:, [0, 2]] / 4, None)], 'grand_chantier_chaussee_A5')
print(len(Im), 'triangles')
