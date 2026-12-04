"""The corniche's hump by Anfa Place (dip < 0: raised; the user, 2026-10-31: « il doit y avoir une montée et une descente »)
First a dip (the user, 2026-10-31: « une petite pente aussi sur la route »,
from the yellow circle to the red one, about 2 m at the lowest): assets/anfa_place_enterre/route_pente.json,
read by src/groundWarp.js (the game: the map's ground, buildings, street props, traffic, railings and
landmarks let down) and by build.py (the pit's walls along the road, its stairs and ramp).

The corniche's middle line read on the plan (comparaisons/anfa_place_enterre_20261031/plan_aerien.png):
yellow circle -> round the roundabout's north side -> north to the red circle. The dip: 2 m times
A(u) (0 at both circles, full after 70 m) times B(d) (full within 45 m of the line, none past 85 m).

    python3 tools/touche_claude/anfa_place_enterre/route_pente.py
"""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
LINE = [(-3021, 830), (-2985, 795), (-2940, 774), (-2900, 765), (-2875, 762), (-2861, 758),
        (-2845, 735), (-2825, 710), (-2805, 675), (-2795, 640), (-2780, 610), (-2760, 580),
        (-2745, 560), (-2735, 548.5)]
P = np.array(LINE, float); L = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
json.dump({'_doc': 'tools/touche_claude/anfa_place_enterre/route_pente.py: the corniche let down by Anfa Place '
                   '(dip m at the lowest, ramps m at both ends, full m either side of the line, then fade m to none)',
           'line': LINE, 'length': round(L, 2), 'dip': -2.0, 'ramp': 70.0, 'full': 45.0, 'fade': 40.0},
          open(ROOT / 'assets/anfa_place_enterre/route_pente.json', 'w'), indent=1)
print('line %.0f m' % L)
