"""Promenade Hassan II d'après les images de l'utilisateur (2026-11-21) — modifications de tools/promenade.json :
  - au niveau du trottoir du boulevard (0,20 m, city_processing.py) : dallage 0,21, pelouses 0,24, piste 0,255
    (avant 0,30 / 0,33 / 0,345 : marche de 10 cm et muret du garde-corps enterré) ;
  - tache de terre de l'image retouchée (terre.json, relevée par couleur sur resultats_codex/c11abccf-….png recalée sur la
    carte) avec deux pergolas dessus, le long de son grand axe.
Rejouable (repart de promenade.json.avant_20261121).    python tools/promenade_hassan2/maj_plan.py"""
from pathlib import Path
import json, math
import numpy as np, shapely
from shapely.geometry import Polygon
ICI = Path(__file__).resolve().parent; P = Path(r'C:\dev\game\tools\promenade.json')
d = json.loads((ICI / 'promenade.json.avant_20261121').read_text())
d['surface_y'], d['lawn_y'], d['bike_y'] = 0.21, 0.24, 0.255
T = Polygon(json.loads((ICI / 'terre.json').read_text())['terre'])
d['terre'] = []                                                      # (2026-11-21, utilisateur : tache de terre supprimée, pergolas gardées)
c = np.array(T.centroid.coords[0]); xy = np.array(T.exterior.coords)
w, v = np.linalg.eigh(np.cov((xy - c).T)); ax = v[:, -1]
L = max(np.abs((xy - c) @ ax))
d['pergolas'] = d['pergolas'] + [[float(c[0] + ax[0] * s), float(c[1] + ax[1] * s)] for s in (-0.42 * L, 0.42 * L)]
d['revision_20261121'] = 'niveau trottoir 0,21 ; terre + 2 pergolas (tools/promenade_hassan2)'
P.write_text(json.dumps(d))
print('terre %.0f m2, pergolas %d, nouvelles :' % (T.area, len(d['pergolas'])), d['pergolas'][-2:])
