"""The Atlantique Club (padel and football, El Hank, between the road to the
padel club and the sea), after the user's satellite view
(tools/reality/sources/ibno_hazm/atlantique_map.png: the padel courts in
red, a row along its north side and a column along the road; two football
pitches; a tall fence with a hedge along the sea promenade,
atlantique_promenade.png; a fence and greenery between the road-side courts
and the road), laid out on the game's map: from the pretreatment station's
north fence (tools/build_elhank_station.py) northward, the basketball courts
(tools/build_elhank_courts.py) against it, then the club, its west side on
the road's sidewalk and never beyond it (tools/street_mask.py 'kinds':
assets/atlantique_mask.npz).

Frame: s along the station's north fence (east, toward the sea), t along the
road (north), origin the fence's corner on the road.

    python3 tools/plan_atlantique.py

Writes tools/atlantique.json (courts, pitches, fence, hedges, the basketball
courts' origin) and adds the club's pitches to tools/hank_pitches.json.
"""
import json, math
import numpy as np

P0 = np.array([-1628.3, -401.5])                 # the station's north-west corner, on the road's sidewalk (moved south: the courts and club fit as on the satellite view)
A = np.array([0.892, -0.452])                    # along its north fence, toward the sea
R = np.array([-0.455, -0.89])                    # along the road, north
m = np.load('assets/atlantique_mask.npz')
G, (X0, Z0) = m['grid'], m['origin']


def P(s, t):
    return P0 + A * s + R * t


def street(p):
    i, j = int(p[1] - Z0), int(p[0] - X0)
    return 0 <= i < G.shape[0] and 0 <= j < G.shape[1] and G[i, j] in (1, 2, 3)


def west_edge(t):
    """The road sidewalk's back at t: walking west from inside the club, the
    first street (road, sidewalk, parking) cell, 1.4 m short of it (its 1 m cells' steps)."""
    s = 30.0
    while s > -25 and not street(P(s, t)): s -= 0.25
    return s + 1.4


def ang(v):
    return round(math.degrees(math.atan2(v[1], v[0])), 2)


# the basketball courts against the station's fence: their full court's middle
COURT_W, COURT_FULL = 14.5, 28.3
bc = P(west_edge(COURT_W / 2) + 1.5 + COURT_FULL / 2, 1.0 + COURT_W / 2)
T0 = 1.0 + COURT_W + 0.8                          # the club's south fence (t)
DEPTH = 88.0                                      # the club along the road
WIDTH = 66.0                                      # across, at most (the promenade's lawn beyond)
outline_w = [(west_edge(T0 + t), T0 + t) for t in np.arange(0, DEPTH + 0.1, 2.0)]
north = T0 + DEPTH
s_w = max(s for s, t in outline_w)                # (the courts are laid out from the widest west edge)
WIDTH = s_w + 70.0
outline = outline_w + [(WIDTH, north), (WIDTH - 4.0, T0)]

courts, pitches = [], []
# the road-side column: padel courts, their long side along the road, 1 m from the hedge
for k in range(3):
    c = P(s_w + 2.2 + 5.0, T0 + 2.0 + 10.0 + k * 21.0)
    courts.append(['padel', round(c[0], 2), round(c[1], 2), ang(R), 20.0, 10.0])
# the north row: padel courts side by side, their long side across the row
row_t = T0 + 2.0 + 3 * 21.0 + 1.0
for k in range(6):
    c = P(s_w + 2.2 + 5.2 + k * 10.6, row_t + 10.0)
    courts.append(['padel', round(c[0], 2), round(c[1], 2), ang(R), 20.0, 10.0])
# the two football pitches, side by side between the column and the sea
for k in range(2):
    c = P(s_w + 2.2 + 12.5 + 12.5 + k * 25.5, T0 + 2.0 + 31.5)
    pitches.append({'name': f'atlantique_{k}', 'center': [round(c[0], 2), round(c[1], 2)], 'angle': ang(R), 'size': [57.0, 22.0],
                    'goal': 5.0, 'fence': [4.0, 6.0], 'lamps': 2, 'lamp_h': 12.0})
fence = [[round(x, 2), round(z, 2)] for x, z in (P(s, t) for s, t in outline)]
# hedges: along the road (inside the fence) and along the sea side (outside it, on the promenade's lawn)
hedge_road = [[round(x, 2), round(z, 2)] for x, z in (P(s + 0.9, t) for s, t in outline_w)]
hedge_sea = [[round(x, 2), round(z, 2)] for x, z in (P(WIDTH - 4.0 + 1.6 + 4.0 * t / DEPTH, T0 + t) for t in np.arange(0, DEPTH + 0.1, 4.0))]
lawn_sea = [[round(x, 2), round(z, 2)] for x, z in (P(WIDTH - 4 + 4.0 * t / DEPTH, T0 + t) for t in (0, DEPTH))] + \
           [[round(x, 2), round(z, 2)] for x, z in (P(WIDTH - 4 + 12 + 4.0 * t / DEPTH, T0 + t) for t in (DEPTH, 0))]
plan = {'_doc': 'tools/plan_atlantique.py: the Atlantique Club (game x, z)', 'courts': courts, 'fence': fence,
        'hedge_road': hedge_road, 'hedge_sea': hedge_sea, 'lawn_sea': lawn_sea,
        'basket_origin': [round(bc[0], 2), round(bc[1], 2)], 'basket_road': [float(R[0]), float(R[1])]}
json.dump(plan, open('tools/atlantique.json', 'w'), indent=1)
hp = [p for p in json.load(open('tools/hank_pitches.json')) if not p['name'].startswith('atlantique_')] + pitches
json.dump(hp, open('tools/hank_pitches.json', 'w'), indent=1)
bad = sum(street(np.array(p)) for p in fence)
print('ATLANTIQUE', len(courts), 'padel', len(pitches), 'pitches', 'fence points on streets', bad, 'basket origin', plan['basket_origin'], 'west s', round(s_w, 1))
