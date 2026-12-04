"""Recensement des morceaux de trottoir au milieu des routes, dans toutes les tuiles (2026-11-24, « supprime les trottoirs
qui sont au milieu de la route et qui n'ont aucun sens, travail très approfondi ») : pour chaque morceau connexe du nœud
« sidewalks » (terre_pleins_lib.morceaux) : part de chaussée dans une couronne de 1,5 m (frac), aire, longueur (grand axe
du rectangle minimal), largeur moyenne (2 x aire / périmètre), circularité (4 pi A / P^2). Classes :
  rond_point : circularité >= 0,75 et aire >= 40 m2 (îlot central) -> gardé ;
  terre_plein_long : longueur >= 40 m et largeur 1,2..12 m -> gardé (vrai terre-plein de boulevard) ;
  absurde : tout le reste entouré de chaussée (frac >= 0,7) -> à retirer.
Écrit tools/ilots_ville/ilots.json.    python tools/ilots_ville/recenser.py"""
from pathlib import Path
import json, sys, math
import numpy as np, shapely
from shapely.geometry import mapping
sys.path.insert(0, 'C:/dev/game/tools/retouches_20261123'); from terre_pleins_lib import morceaux
sys.path.insert(0, 'C:/dev/game/tools/grand_chantier'); from glb_outils import GLB
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text()); out = []
for n_, t in enumerate(man['tuiles']):
    try: geo = list(GLB(EX / t['fichier']).geometry((0, 0, 0)))
    except Exception as e: print('!!', t['fichier'], e); continue
    if not any(g[0] == 'sidewalks' for g in geo): continue
    for p, frac, aire in morceaux(geo, t['origine']):
        if frac < 0.7: continue
        rr = p.minimum_rotated_rectangle; c = np.array(rr.exterior.coords)[:4]
        L = max(np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[2] - c[1])); larg = 2 * aire / max(p.length, 1e-6)
        circ = 4 * math.pi * aire / max(p.length ** 2, 1e-6)
        cl = 'rond_point' if circ >= 0.75 and aire >= 40 else 'terre_plein_long' if L >= 40 and 1.2 <= larg <= 12 else 'absurde'
        out.append(dict(tuile=Path(t['fichier']).stem, classe=cl, frac=round(frac, 2), aire=round(aire, 1), long=round(L, 1), larg=round(larg, 2),
                        circ=round(circ, 2), c=[round(p.centroid.x, 1), round(p.centroid.y, 1)], poly=mapping(p.simplify(0.1))))
    if n_ % 100 == 0: print(n_, len(out), flush=True)
json.dump(out, open(Path(__file__).with_name('ilots.json'), 'w'))
import collections
for k, v in collections.Counter(o['classe'] for o in out).items(): print(k, v, '%.0f m2' % sum(o['aire'] for o in out if o['classe'] == k))
