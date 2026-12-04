"""Plan du pont vers la maison sur l'eau (2026-11-14, l'utilisateur : buisson posé au départ de la jetée, « il va de la
promenade comme c'est tracé », une porte d'entrée, la maison au bout, son sol avec la même pierre que le pont).
Axe = la jetée de la carte (vue verticale r2_c05 : départ (-6464.7, 2548.3), maison (-6602.6, 2428)) ; départ sur le
bord de la promenade côté mer ; plateforme = emprise de la maison + 9 m (arrondie).
    python tools/pont_maison/plan.py  ->  plan.json"""
import json, numpy as np
from pathlib import Path
from shapely.geometry import Polygon, LineString, Point
ICI = Path(__file__).parent; R = ICI.parents[1]
src = open(R / 'tools/corniche_escaliers/build.py', encoding='utf8').read()
exec(src.split('la corniche (comme tools/build_corniche_mall.py)\n')[1].split('# ---------------------------------------------------------------- les emplacements')[0], g := {'np': np, 'json': json, 'ROOT': R})
C, NS, S = g['C'], g['NS'], g['S']
B = np.array([-6466.59, 2541.35])                    # le buisson (départ de la jetée sur la plage)
i = int(np.argmin(np.hypot(*(C - B).T))); u = float(S[i])
n = NS[i] / np.linalg.norm(NS[i])
J0, J1 = np.array([-6464.7, 2548.3]), np.array([-6602.6, 2428.0])
d = (J1 - J0) / np.linalg.norm(J1 - J0)
v_bord = g['prom_end'](u) + g['SEA_HEDGE']           # bord de la promenade côté mer (après la haie)
v_b = (B - C[i]) @ n
S0 = B - d * ((v_b - v_bord) / (d @ n))              # sur la ligne de l'axe, au bord de la promenade
maison = Polygon([[-6612.1, 2420.6], [-6612.5, 2427.7], [-6608.5, 2432.2], [-6602.6, 2435.1], [-6600.6, 2435.2], [-6597.2, 2431.3],
                  [-6593.3, 2425.0], [-6593.1, 2421.6], [-6597.1, 2421.3], [-6601.1, 2421.1]])
plat = maison.buffer(9, join_style=1)
axe = LineString([S0, S0 + d * 400]); X_plat = float(axe.project(Point(list(axe.intersection(plat.exterior).geoms)[0].coords[0]) if hasattr(axe.intersection(plat.exterior), 'geoms') else Point(axe.intersection(plat.exterior).coords[0])))
X_eau = float((v_b - v_bord) / (d @ n)) + 4         # (le rivage est au buisson ; l'eau un peu après)
json.dump({'u': u, 'S0': S0.round(2).tolist(), 'd': d.round(5).tolist(), 'X_eau': round(X_eau, 1), 'X_plat': round(X_plat, 1),
           'plateforme': [list(np.round(c, 2)) for c in plat.simplify(.3).exterior.coords[:-1]], 'maison': [list(c) for c in maison.exterior.coords[:-1]],
           'pergolas': [p for p in g['PERG'] if abs(p - u) < 30]}, open(ICI / 'plan.json', 'w'), indent=1)
print('u=%.0f, départ %s, eau à %.0f m, plateforme à %.0f m, pergola proche %s' % (u, S0.round(1), X_eau, X_plat, [p for p in g['PERG'] if abs(p - u) < 30]))
