"""« Il faut mettre des palmiers sur les carreaux » (2026-11-24, réponse : palmiers seulement) : fosses d'arbres
(tree_pit, SM_I_1x84bq4) des trottoirs à moins de 20 m d'une parcelle de villa, sans arbre ni palmier à moins de 1,5 m ->
un grand palmier fin (palmier de la corniche tree_18, 19 m, comme les palmiers de rue des villas) -> palmiers_fosses18.json
(lu par instances_gc.py avec les autres palmiers).    python tools/grand_chantier/fosses_vides.py"""
from pathlib import Path
import json, sys, pickle, ast
import numpy as np, shapely
from shapely.geometry import shape
from scipy.spatial import cKDTree
ICI = Path(__file__).parent
sys.path.insert(0, 'C:/dev/game/tools/villas_reference'); from haies_taillees import lire
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin'); RC = Path('C:/dev/game/resultats_codex')
vs = []
for d in ('villas_fideles_catalogue_20261119', 'villas_zones_rouges_20261119', 'villas_manquantes_anfa_20261119'):
    for v in pickle.loads((RC / d / 'plan_parcelles.pkl').read_bytes())['placed']:
        p = v['parcel']; vs.append(shape(ast.literal_eval(p) if isinstance(p, str) else p))
Z = shapely.union_all(vs).buffer(20); shapely.prepare(Z)
tete, g = lire(BIN.read_bytes())
fosses = np.vstack([m[:, 9:12] for (a, b), m in g if a == 'SM_I_1x84bq4' and len(m)]) / 100
arbres = np.vstack([m[:, 9:11] for (a, b), m in g if b.startswith('tree') and b != 'tree_pit' and len(m)]) / 100
k = shapely.contains_xy(Z, fosses[:, 0], fosses[:, 1]); f = fosses[k]
d, _ = cKDTree(arbres).query(f[:, :2]); vides = f[d > 1.5]
rng = np.random.default_rng(2411)
out = [dict(x=round(float(x), 2), y=round(float(y), 2), z=round(float(z), 2), grand=False, cap=round(float(rng.uniform(0, 360)), 1), trace='fosse') for x, y, z in vides]
json.dump(out, open(ICI / 'palmiers_fosses18.json', 'w'))
print('fosses près des villas', int(k.sum()), 'vides', len(out))
