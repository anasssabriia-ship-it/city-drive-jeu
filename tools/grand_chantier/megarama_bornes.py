"""#18 (2026-11-24, « il faut supprimer des barreaux de Megarama qui sont ici ») : les 4 bornes (mg_column, 0,8 m) posées au
bord nord du rond-point, le long du tracé #18 (+3 m), retirées de assets/godot/megarama.glb (sauvegarde .avant_20261124).
    python tools/grand_chantier/megarama_bornes.py"""
import sys, numpy as np, shapely
sys.path.insert(0, 'C:/dev/game/tools/grand_chantier'); from sonde import zone; from glb_outils import degenerer
sys.path.insert(0, 'C:/dev/game/tools/retouches_20261123'); from terre_pleins_lib import composantes
M = np.array([0.951062977313995, 0, -0.308997094631195, 0, 0, 1, 0, 0, 0.308997094631195, 0, 0.951062977313995, 0, -3235.65405273438, 0, 935.663818359375, 1]).reshape(4, 4)
Z = zone(18, 3)
def choisir(node, P, I):
    if node != 'mg_column': return None
    W = P @ M[:3, :3] + M[3, :3]; lab = composantes(P, I); m = np.zeros(len(I), bool)
    for g in np.unique(lab):
        c = W[I[lab == g]].mean(1)
        if shapely.contains_xy(Z, c[:, 0], c[:, 2]).all() and W[np.unique(I[lab == g]), 1].max() < 1.5: m |= lab == g
    return m
print('triangles retirés', degenerer('C:/dev/game/assets/godot/megarama.glb', choisir, source='C:/dev/game/assets/godot/megarama.glb.avant_20261124' if __import__('os').path.exists('C:/dev/game/assets/godot/megarama.glb.avant_20261124') else None))
