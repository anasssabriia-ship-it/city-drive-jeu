"""Plots of a villa quarter, from OpenStreetMap's houses: one villa plot per
house, its front on the sidewalk of the nearest street of the game
(assets/roads.json), as wide as the house plus its garden, not crossing
another street nor another plot.

OpenStreetMap is shifted from the game's map there (tools/geo.py is set by
the mosque): the shift is read off the tiles (OSM houses against the map's
buildings, by quarter) and given here as SHIFT.

    python3 tools/plan_villa_zone.py <overpass.json> <out plan.json>

The zone: the quarter drawn on tools/reality/sources/villas/zone_anfa_map.png
(Google Maps, fitted on the streets' names: lon/lat of its pixels below).
"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import to_game

src, out = sys.argv[1:3]
ZONE_PX = [(553, 113), (815, 385), (955, 442), (850, 520), (760, 605), (728, 790), (870, 733), (965, 820), (790, 995),
           (545, 925), (370, 805), (180, 815), (85, 795), (65, 705), (200, 590), (255, 595)]
LON = lambda x: -7.661 + (x - 360) / 49000
LAT = lambda y: 33.6018 - (y - 348) / 56100
# OSM -> map shift (m, game x, z), measured by quarter
SHIFT = {(-2325, 250): (30.0, -52.5), (-1750, 250): (28.5, -46.5), (-2775, 1125): (21.0, -54.0), (-1925, 1125): (21.0, -46.5)}
SKIP = {'school', 'retail', 'office', 'commercial', 'garage', 'roof', 'apartments', 'service', 'industrial', 'hotel', 'mosque', 'church'}
SIDEWALK = 3.2       # m from the road's edge to the plot's front
DEPTH = 28.0         # m, a plot's full depth
W_MIN, W_MAX = 16.0, 38.0
GROW = 9.0           # m a plot may grow at each side to meet its neighbours


def shift(x, z):
    ws, sx, sz = 0, 0, 0
    for (cx, cz), (dx, dz) in SHIFT.items():
        w = 1 / ((x - cx) ** 2 + (z - cz) ** 2 + 1e4)
        ws += w; sx += w * dx; sz += w * dz
    return x + sx / ws, z + sz / ws


def inside(poly, x, z):
    r = False
    for i in range(len(poly)):
        (x1, z1), (x2, z2) = poly[i], poly[i - 1]
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1: r = not r
    return r


zone = [shift(*to_game(LAT(y), LON(x))) for x, y in ZONE_PX]
zx = [p[0] for p in zone]; zz = [p[1] for p in zone]
bb = (min(zx) - 60, max(zx) + 60, min(zz) - 60, max(zz) + 60)

# the game's streets: segments with their half width
roads = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'assets', 'roads.json')))
SEG = []
for e in roads['edges']:
    w = e[2] / 10
    fl = e[5:]
    for i in range(0, len(fl) - 3, 2):
        ax, az, bx, bz = fl[i] / 10, fl[i + 1] / 10, fl[i + 2] / 10, fl[i + 3] / 10
        if max(ax, bx) < bb[0] or min(ax, bx) > bb[1] or max(az, bz) < bb[2] or min(az, bz) > bb[3]: continue
        if (ax - bx) ** 2 + (az - bz) ** 2 < 1e-4: continue
        SEG.append((ax, az, bx, bz, max(1.5, w / 2)))
GRID = {}
for s in SEG:
    for gx in range(int(min(s[0], s[2]) // 50) - 1, int(max(s[0], s[2]) // 50) + 2):
        for gz in range(int(min(s[1], s[3]) // 50) - 1, int(max(s[1], s[3]) // 50) + 2):
            GRID.setdefault((gx, gz), []).append(s)


def nearest(x, z):
    best = None
    for s in GRID.get((int(x // 50), int(z // 50)), []):
        ax, az, bx, bz, h = s
        ex, ez = bx - ax, bz - az
        t = max(0, min(1, ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez)))
        qx, qz = ax + ex * t, az + ez * t
        d = math.hypot(x - qx, z - qz)
        if best is None or d - h < best[0] - best[4]: best = (d, qx, qz, s, h)
    return best


def candidates(x, z, reach):
    """The street segments within reach of (x, z): [(edge distance, q, seg, half)]."""
    out = []
    for s in GRID.get((int(x // 50), int(z // 50)), []):
        ax, az, bx, bz, h = s
        ex, ez = bx - ax, bz - az
        t = max(0, min(1, ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez)))
        qx, qz = ax + ex * t, az + ez * t
        d = math.hypot(x - qx, z - qz)
        if d - h < reach: out.append((d, qx, qz, s, h))
    return out


def long_side(pts):
    """Unit direction of a footprint's longest edge."""
    best = (0, (1, 0))
    for i in range(len(pts)):
        dx, dz = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
        L = math.hypot(dx, dz)
        if L > best[0]: best = (L, (dx / L, dz / L))
    return best[1]


def on_road(x, z, margin):
    b = nearest(x, z)
    return b is not None and b[0] < b[4] + margin


def rect(o, t, n, W, D):
    return [o, (o[0] + t[0] * W, o[1] + t[1] * W), (o[0] + t[0] * W + n[0] * D, o[1] + t[1] * W + n[1] * D), (o[0] + n[0] * D, o[1] + n[1] * D)]


def overlap(a, b):
    """Separating axis test of two convex quads."""
    for poly in (a, b):
        for i in range(4):
            (x1, z1), (x2, z2) = poly[i], poly[(i + 1) % 4]
            ax, az = z1 - z2, x2 - x1
            pa = [ax * x + az * z for x, z in a]; pb = [ax * x + az * z for x, z in b]
            if max(pa) <= min(pb) + 0.05 or max(pb) <= min(pa) + 0.05: return False
    return True


data = json.load(open(src))
houses = []
for e in data['elements']:
    t = e.get('tags', {})
    if 'building' not in t or 'geometry' not in e or t['building'] in SKIP: continue
    if t.get('building:levels') and t['building:levels'].isdigit() and int(t['building:levels']) > 3: continue
    pts = [shift(*to_game(p['lat'], p['lon'])) for p in e['geometry']]
    cx = sum(p[0] for p in pts) / len(pts); cz = sum(p[1] for p in pts) / len(pts)
    area = abs(sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))) / 2
    if not 50 < area < 900 or not inside(zone, cx, cz): continue
    houses.append((area, cx, cz, pts))
houses.sort(key=lambda h: -h[0])

plots, why = [], {}
for area, cx, cz, pts in houses:
    b = nearest(cx, cz)
    if b is None or b[0] > 45: why['far'] = why.get('far', 0) + 1; continue
    # on a corner, the street the house is turned to (its long side along it), if not much further
    ls = long_side(pts)
    def score(c):
        d_, qx_, qz_, s_, h_ = c
        ex, ez = s_[2] - s_[0], s_[3] - s_[1]; L = math.hypot(ex, ez)
        align = abs(ls[0] * ex / L + ls[1] * ez / L)
        return (d_ - h_) - 8.0 * align - 0.15 * h_          # wider streets are a little preferred
    cands = [c for c in candidates(cx, cz, (b[0] - b[4]) + 10) if c[0] > c[4] + 1]
    if cands: b = min(cands, key=score)
    d, qx, qz, seg, half = b
    if d < half + 1: why['on road'] = why.get('on road', 0) + 1; continue
    n = ((cx - qx) / d, (cz - qz) / d)
    t = (-n[1], n[0])
    st = [(p[0] - qx) * t[0] + (p[1] - qz) * t[1] for p in pts]
    W0 = max(W_MIN, min(W_MAX, max(st) - min(st) + 14))
    tc = (max(st) + min(st)) / 2
    f = half + SIDEWALK
    ok = None
    for W in sorted({W0, max(W_MIN, W0 * 0.8), max(W_MIN, W0 * 0.65), W_MIN, 14.0}, reverse=True):
        o = (qx + n[0] * f + t[0] * (tc - W / 2), qz + n[1] * f + t[1] * (tc - W / 2))
        for D in (DEPTH, 24.0, 20.0, 16.0, 13.0):
            r = rect(o, t, n, W, D)
            samples = [r[2], r[3], ((r[2][0] + r[3][0]) / 2, (r[2][1] + r[3][1]) / 2),
                       ((r[1][0] + r[2][0]) / 2, (r[1][1] + r[2][1]) / 2), ((r[0][0] + r[3][0]) / 2, (r[0][1] + r[3][1]) / 2),
                       ((r[0][0] + r[2][0]) / 2, (r[0][1] + r[2][1]) / 2)]
            if any(on_road(x, z, SIDEWALK - 0.4) for x, z in samples): continue
            if any(overlap(r, p['rect']) for p in plots): continue
            ok = (D, r); break
        if ok: break
    if not ok: why['no room'] = why.get('no room', 0) + 1; continue
    D, r = ok
    if not inside(zone, (r[0][0] + r[2][0]) / 2, (r[0][1] + r[2][1]) / 2): why['outside'] = why.get('outside', 0) + 1; continue
    plots.append({'origin': [round(o[0], 2), round(o[1], 2)], 't': [round(t[0], 5), round(t[1], 5)], 'n': [round(n[0], 5), round(n[1], 5)],
                  'W': round(W, 2), 'D': D, 'rect': [[round(x, 2), round(z, 2)] for x, z in r]})
# Plots grown sideways (left, then right, by 0.5 m) until they meet a neighbour, a
# street or GROW: villas side by side as in the quarter
def plot_ok(r, me):
    samples = [r[2], r[3], ((r[2][0] + r[3][0]) / 2, (r[2][1] + r[3][1]) / 2),
               ((r[1][0] + r[2][0]) / 2, (r[1][1] + r[2][1]) / 2), ((r[0][0] + r[3][0]) / 2, (r[0][1] + r[3][1]) / 2)]
    if any(on_road(x, z, SIDEWALK - 0.4) for x, z in samples): return False
    return not any(q is not me and overlap(r, q['rect']) for q in plots)


grown = 0
for p in plots:
    o, t, n, W, D = list(p['origin']), p['t'], p['n'], p['W'], p['D']
    for side in (-1, 1):
        g = 0.0
        while g + 0.5 <= GROW and W + 0.5 <= W_MAX:
            o2 = [o[0] + t[0] * 0.5 * (side < 0) * -1, o[1] + t[1] * 0.5 * (side < 0) * -1]
            r = rect(o2, t, n, W + 0.5, D)
            p['rect'] = [[x, z] for x, z in rect(o, t, n, W, D)]
            if not plot_ok(r, p): break
            o, W, g = o2, W + 0.5, g + 0.5
        grown += g
    p['origin'] = [round(o[0], 2), round(o[1], 2)]; p['W'] = round(W, 2)
    p['rect'] = [[round(x, 2), round(z, 2)] for x, z in rect(o, t, n, W, D)]
print('grown', round(grown), 'm in all')

json.dump({'_doc': 'tools/plan_villa_zone.py: villa plots (game x, z): origin = front-left corner, t along the street, n into the plot',
           'zone': [[round(x, 1), round(z, 1)] for x, z in zone], 'plots': plots}, open(out, 'w'))
print('houses', len(houses), 'plots', len(plots), 'skipped', why)
