"""Plan of the Megarama parking (the user's screenshot 2026-11-02_23-51, lines fitted in user_lines.json):
- the wall (green): along the road's Megarama side, WALL_OFF m from the road's middle line (Megarama's
  old street front), from abreast the small white building to the cut; the gate (blue, 10 m) in it;
- the parking (pink): the user's area, minus the road band, minus the kept Megarama (east of the cut),
  kept on land (assets/map/shore.png); stalls 2.5 x 5 m in double rows along the wall, 6.5 m aisles,
  a 2 m planted strip between back-to-back rows with date palms every 2 stalls (the mall's palm_date_free);
- parked cars: some stalls (low-poly pack), 4 covered cars (the user's covered_car.glb);
- zone.json: the map's buildings/trees/props in the area gone, the ground cut under the asphalt (convex
  pieces), the roads inside closed to the traffic.

    blender -b --python tools/corniche_elargie/plan_parking.py
"""
import sys, json, math, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/pylib'))
import numpy as np
from shapely.geometry import Polygon, LineString, Point, MultiPolygon
from shapely.ops import triangulate, unary_union
from shapely import affinity

HERE = ROOT / 'tools/corniche_elargie'
OUT = ROOT / 'assets/parking_megarama'; OUT.mkdir(exist_ok=True)
U = json.loads((HERE / 'user_lines.json').read_text())
R = json.loads((HERE / 'route.json').read_text())
rng = np.random.default_rng(20261103)
WALL_OFF = 8.3            # m from the road's middle line (Megarama's street face was ~7.7)
GATE_W = 10.0
CUT_A, CUT_B = np.array([-3299.0, 927.0]), np.array([-3266.0, 872.5])

road = LineString(R['line'])
# the wall: the user's red line (2026-11-03_01-01.png, fitted on its grid): from the commissariat to Megarama's cut face
WALL_A, WALL_B = (-3370.0, 869.0), (-3293.0, 916.6)
wall = LineString([WALL_A, WALL_B])
gate_c = wall.length / 2
gate = (gate_c - GATE_W / 2, gate_c + GATE_W / 2)
print('wall', round(wall.length, 1), 'm, gate at', round(gate_c, 1))
# the promenade in front of it: from the road's Megarama-side curb (route_plan.json sea_curb) to the wall
RP = json.loads((HERE / 'route_plan.json').read_text())
rp, rn, rs = np.array(RP['p']), np.array(RP['n']), np.array(RP['sea_curb'])
ia = int(np.argmin(np.linalg.norm(rp - np.array(WALL_A), axis=1))); ib = int(np.argmin(np.linalg.norm(rp - np.array(WALL_B), axis=1)))
i0, i1 = sorted((ia, ib))
curb = [tuple(rp[i] - rn[i] * rs[i]) for i in range(i0, i1 + 1)]
promenade = Polygon(curb + ([WALL_A, WALL_B] if ia > ib else [WALL_B, WALL_A])).buffer(0)
print('promenade', round(promenade.area), 'm2')
# the parking area
pink = Polygon(U['pink']).buffer(0)
road_band = road.buffer(WALL_OFF + 0.4)
# kept Megarama: its outline east of the cut, 1 m margin
meg = Polygon([[-3188.9, 937.3], [-3208.9, 962.7], [-3225.5, 967.0], [-3237.4, 962.5], [-3255.1, 953.5], [-3327.8, 910.9], [-3340.0, 900.8], [-3322.9, 871.9], [-3236.1, 872.7], [-3194.1, 921.1]])
d = (CUT_B - CUT_A) / np.linalg.norm(CUT_B - CUT_A); n = np.array([-d[1], d[0]])
if np.dot(np.array([-3220, 930]) - CUT_A, n) < 0: n = -n
half = Polygon([CUT_A - d * 300, CUT_B + d * 300, CUT_B + d * 300 + n * 400, CUT_A - d * 300 + n * 400])
kept = meg.intersection(half).buffer(1.0)
# land only (shore.png > 0 = sea), 12 m of beach kept
minx, minz, maxx, maxz = pink.bounds
sea = [Point(*q).buffer(1.5, 4) for q in json.loads((HERE / 'sea_points.json').read_text())]   # sea_points.py
sea = unary_union(sea).buffer(12) if sea else Polygon()
# down to the wall and the cut (Megarama's west part is gone): the hull of the wall, the cut's end and
# the pink area's bottom edge
from shapely.geometry import MultiPoint
extra = MultiPoint(list(wall.coords) + [tuple(CUT_B)] + [tuple(q) for q in U['pink'][-6:]]).convex_hull
wd = np.array(WALL_B) - np.array(WALL_A); wd /= np.linalg.norm(wd); wn = np.array([-wd[1], wd[0]])
if np.dot(np.array(CUT_B) - np.array(WALL_A), wn) < 0: wn = -wn            # toward the parking
beyond = Polygon([np.array(WALL_A) - wd * 400 + wn * 0.3, np.array(WALL_B) + wd * 400 + wn * 0.3, np.array(WALL_B) + wd * 400 + wn * 500, np.array(WALL_A) - wd * 400 + wn * 500])
area = unary_union([pink, extra]).intersection(beyond).difference(road_band).difference(kept).difference(sea)
if area.geom_type == 'MultiPolygon': area = max(area.geoms, key=lambda g: g.area)
area = area.buffer(-0.5).buffer(0.5).simplify(0.3)
print('parking', round(area.area), 'm2')

# stalls: rows along the wall direction
t = np.array(wall.coords[-1]) - np.array(wall.coords[0]); t /= np.linalg.norm(t)
nn = np.array([-t[1], t[0]])
c0 = np.array(wall.coords[0])
if np.dot(np.array(area.representative_point().coords[0]) - c0, nn) < 0: nn = -nn
ang = math.atan2(t[1], t[0])
# band pattern from the wall inward: 1.5 m margin, aisle, [row 5, strip 2, row 5, aisle 6.5]...
stalls, palms, strips = [], [], []
v = 1.5 + 6.5
SW, SD, STRIP, AISLE = 2.5, 5.0, 2.0, 6.5
lines = []                                   # painted lines (pairs of points)
while True:
    rows = [(v, v + SD, -1), (v + SD + STRIP, v + 2 * SD + STRIP, 1)]
    strip = (v + SD, v + SD + STRIP)
    any_row = False
    for r0, r1, facing in rows:
        for u in np.arange(-400, 400, SW):
            q = [c0 + t * u + nn * r0, c0 + t * (u + SW) + nn * r0, c0 + t * (u + SW) + nn * r1, c0 + t * u + nn * r1]
            P = Polygon(q)
            if area.contains(P.buffer(0.2)):
                stalls.append({'c': list(map(float, np.mean(q, 0))), 'yaw': float(math.atan2(*(nn * facing)[::1])), 'q': [list(map(float, p)) for p in q]})
                any_row = True
    # palms in the strip every 2 stalls where the strip is inside
    for u in np.arange(-400, 400, 2 * SW):
        p = c0 + t * (u + SW) + nn * (strip[0] + STRIP / 2)
        if area.contains(Point(p).buffer(1.2)): palms.append(list(map(float, p)))
    sp = Polygon([c0 + t * -400 + nn * strip[0], c0 + t * 400 + nn * strip[0], c0 + t * 400 + nn * strip[1], c0 + t * -400 + nn * strip[1]]).intersection(area.buffer(-0.3))
    if not sp.is_empty: strips.append(sp)
    if not any_row and v > 300: break
    v += 2 * SD + STRIP + AISLE
    if v > 400: break
print('stalls', len(stalls), 'palms', len(palms))
# cars: covered cars x4 + 30 low-poly cars
idx = rng.permutation(len(stalls))
covered = [int(i) for i in idx[:4]]
parked = [int(i) for i in idx[4:4 + 30]]               # « quelques voitures »
pack = sorted(p.name for p in (ROOT / 'assets/traffic/low_poly_cars_pack').glob('car_*.glb'))
cars = [{'stall': i, 'url': 'assets/traffic/low_poly_cars_pack/' + pack[int(rng.integers(len(pack)))], 'flip': bool(rng.random() < .3)} for i in parked]

# zone.json
def convex_pieces(poly):
    return [list(map(list, np.round(np.array(tr.exterior.coords[:-1]), 2))) for tr in triangulate(poly) if tr.centroid.within(poly)]
outline = list(map(list, np.round(np.array(area.exterior.coords[:-1]), 2)))
zone = {'_doc': 'tools/corniche_elargie: the Megarama parking (the user, 2026-11-03): the map\'s buildings, trees and props gone, the ground cut under the asphalt, the roads inside closed',
        'replace': [outline], 'noTrees': True, 'clearProps': [outline],   # (no clearTrees: it would take our palms too)
        'cut': convex_pieces(area) + convex_pieces(promenade), 'closedRoads': [outline]}
zone['replace'].append(list(map(list, np.round(np.array(promenade.exterior.coords[:-1]), 2))))
zone['clearProps'].append(zone['replace'][-1])
(OUT / 'zone.json').write_text(json.dumps(zone))
props = []                                   # (the user, 2026-11-03: no palms on the parking; the lawn strips stay)
(OUT / 'palmiers.props.json').write_text(json.dumps(props))
plan = {'outline': outline, 'holes': [list(map(list, np.round(np.array(h.coords[:-1]), 2))) for h in area.interiors],
        'wall': [list(map(float, c)) for c in wall.coords], 'wall_normal_lot': list(map(float, wn)), 'gate': gate,
        'promenade': list(map(list, np.round(np.array(promenade.exterior.coords[:-1]), 2))), 'promenade_curb': [list(map(float, c)) for c in curb],
        'stalls': stalls, 'strips': [list(map(list, np.round(np.array(s.exterior.coords[:-1]), 2))) for s in (strips if strips else []) if s.geom_type == 'Polygon'],
        'covered': covered, 'cars': cars, 'dir': list(map(float, t)), 'normal': list(map(float, nn))}
(HERE / 'parking_plan.json').write_text(json.dumps(plan))
print('written', OUT / 'zone.json', HERE / 'parking_plan.json')
