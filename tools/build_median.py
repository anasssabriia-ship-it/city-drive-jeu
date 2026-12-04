"""Lays out the planted median of boulevard Sidi Mohammed Ben Abdellah (between
the Zerktouni crossing and the mosque's roundabout), after a photo of it and
the generated roadside model (tools/prepare_median_kit.py): a raised lawn
with curbs on the boulevard's middle line, two staggered rows of agaves,
palms (tall and medium, alternating), a billboard facing the traffic, lamp
posts. The traffic drives 3.4 m on each side of the middle line
(src/traffic.js), so the median is 4.4 m wide.

    python3 tools/build_median.py assets/roads.json assets/median/median.json

Writes { line: [[x, z], ...], width, height, items: [[kind, x, z, yaw], ...] }
(game coordinates), read by src/median.js.
"""
import sys, json
import numpy as np

roads, out = sys.argv[1:3]
EDGE_ENDS = ((-131.5, -167.8), (-356.2, -21.5))   # the boulevard's traffic edge
MARGIN = 104.0       # m kept clear at the mosque's end: the ramp of the trémie (tools/tremie_mosquee.json)
MARGIN_WEST = 0.5    # the Zerktouni end meets the median going on to Zerktouni (sidi_mohammed.json)
WIDTH, HEIGHT = 4.4, 0.18
PALM_STEP, AGAVE_STEP, LAMP_STEP = 14.0, 2.6, 42.0
BILLBOARD_AT = 0.38  # share of the length from the Zerktouni end
rng = np.random.default_rng(31)

data = json.load(open(roads))
edge = next(e for e in data['edges']
            if np.allclose(np.array(e[5:7]) / 10, EDGE_ENDS[0], atol=0.2) and np.allclose(np.array(e[-2:]) / 10, EDGE_ENDS[1], atol=0.2))
pts = np.array(edge[5:], float).reshape(-1, 2) / 10
pts = pts[::-1]                                  # from the Zerktouni end
seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
cum = np.r_[0, np.cumsum(seg)]
total = cum[-1]


def at(s):
    """Point and unit direction at distance s along the line."""
    i = min(np.searchsorted(cum, s, side='right') - 1, len(seg) - 1)
    d = (pts[i + 1] - pts[i]) / seg[i]
    return pts[i] + d * (s - cum[i]), d


# The median's line, resampled every 2 m between the margins
s_list = np.arange(MARGIN_WEST, total - MARGIN + 0.01, 2.0)
line = [at(s)[0].round(2).tolist() for s in s_list]

items = []
def put(kind, s, off, yaw=None):
    p, d = at(s)
    n = np.array([-d[1], d[0]])
    q = p + n * off
    a = float(np.arctan2(d[0], d[1])) if yaw is None else yaw
    items.append([kind, round(float(q[0]), 2), round(float(q[1]), 2), round(a, 3)])


palms = np.arange(MARGIN + 6, total - MARGIN - 4, PALM_STEP)
for k, s in enumerate(palms):
    put(['palm_tall', 'palm_a', 'palm_tall', 'palm_b'][k % 4], s, 0.0, float(rng.uniform(0, 6.28)))
bill = MARGIN + BILLBOARD_AT * (total - 2 * MARGIN)
bill = palms[np.argmin(np.abs(palms - bill))] + PALM_STEP / 2       # between two palms
_, d = at(bill)
put('billboard', bill, 0.0, float(np.arctan2(d[0], d[1])) + np.pi / 2)  # its face across the median, toward the traffic
for s in np.arange(MARGIN + 6 + PALM_STEP / 2 + 3.5, total - MARGIN - 4, LAMP_STEP):
    if abs(s - bill) > 4: put('lamp', s, 0.0, 0.0)
row = 0
for s in np.arange(MARGIN_WEST + 1.5, total - MARGIN - 1.0, AGAVE_STEP):
    row ^= 1
    if np.min(np.abs(palms - s)) < 1.4 or abs(s - bill) < 2.2: continue
    put('agave_%d' % rng.integers(1, 5), s + rng.uniform(-0.3, 0.3), (0.9 if row else -0.9) + rng.uniform(-0.15, 0.15),
        float(rng.uniform(0, 6.28)))

json.dump({'line': line, 'width': WIDTH, 'height': HEIGHT, 'items': items}, open(out, 'w'))
print('length', round(total - 2 * MARGIN, 1), 'm,', len(items), 'items:',
      {k: sum(1 for i in items if i[0].startswith(k)) for k in ('agave', 'palm', 'billboard', 'lamp')})
