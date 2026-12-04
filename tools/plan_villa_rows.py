"""The villa quarter of Anfa (the zone of tools/plan_villa_zone.py), as the
user's captures show it: along every street, both sides, the villas side by
side with no gap (their garden walls and hedges one long front), long plain
garden walls where a villa doesn't fit (by the corners, the bends) or now
and then instead of one; rows of big ficus on the sidewalks, tall LA palms
over the walls; the houses barely seen. The villas are the variants of
tools/build_villa_models.py (themes after the user's pictures, whole or one
of their two houses, mirrored or not), never the same one near another.

    python3 tools/plan_villa_rows.py <models.json> <out zone.json>

Writes a zone for src/detailedBuildings.js ({zone, models, instances, replace:
the quarter's polygon, its map buildings gone}) and <out>.props.json (trees).
"""
import sys, os, json, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import to_game

models_path, out = sys.argv[1:3]
import numpy as np
# where the streets really are (tools/street_mask.py: 1 road, 2 sidewalk / footway / square)
_m = np.load(os.path.join(os.path.dirname(os.path.abspath(models_path)), 'street_mask.npz'))
MASK, MO = _m['grid'], _m['origin']


def street(x, z):
    i, j = int(z - MO[1]), int(x - MO[0])
    if 0 <= i < MASK.shape[0] and 0 <= j < MASK.shape[1]: return int(MASK[i, j])
    return 1


def clear_rect(r, step=1.5, skip_front=0.6):
    """No street cell under the rectangle (its front row of skip_front m aside)."""
    o, a, b, c = r
    tx, tz = a[0] - o[0], a[1] - o[1]; W = math.hypot(tx, tz)
    nx, nz = c[0] - o[0], c[1] - o[1]; D = math.hypot(nx, nz)
    if W < 1e-3 or D < 1e-3: return False
    tx, tz, nx, nz = tx / W, tz / W, nx / D, nz / D
    u = 0.3
    while u < W - 0.3 + 1e-6:
        v = skip_front
        while v < D:
            if street(o[0] + tx * u + nx * v, o[1] + tz * u + nz * v): return False
            v += step
        u += step
    return True


def edges_at(line, d, side, half):
    """Along the normal at d: the curb (where the road gives way to the sidewalk)
    and the sidewalk's back edge (where the walls stand), in m from the middle line."""
    (p, t) = line.at(d)
    n = (-t[1] * side, t[0] * side)
    curb = None
    k = 0.0
    seen = False
    while k < half + 16:
        v = street(p[0] + n[0] * k, p[1] + n[1] * k)
        if v == 1: curb = None
        if v == 2 and curb is None: curb = k
        if v: seen = True
        if seen and v == 0 and k > half * 0.5: return (curb if curb is not None else half), k
        k += 0.25
    return None
MODELS = json.load(open(models_path))
rng = random.Random(20261020)

# --- The quarter (as tools/plan_villa_zone.py) ------------------------------------------------------------
ZONE_PX = [(553, 113), (815, 385), (955, 442), (850, 520), (760, 605), (728, 790), (870, 733), (965, 820), (790, 995),
           (545, 925), (370, 805), (180, 815), (85, 795), (65, 705), (200, 590), (255, 595)]
LON = lambda x: -7.661 + (x - 360) / 49000
LAT = lambda y: 33.6018 - (y - 348) / 56100
SHIFT = {(-2325, 250): (30.0, -52.5), (-1750, 250): (28.5, -46.5), (-2775, 1125): (21.0, -54.0), (-1925, 1125): (21.0, -46.5)}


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


ZONE = [shift(*to_game(LAT(y), LON(x))) for x, y in ZONE_PX]
zx = [p[0] for p in ZONE]; zz = [p[1] for p in ZONE]
BB = (min(zx) - 60, max(zx) + 60, min(zz) - 60, max(zz) + 60)

SIDEWALK = 3.2       # m from the road's edge to the garden walls
CORNER = 7.0         # m kept clear of the other streets (beyond the sidewalk)
TREE_STEP = 8.5      # m between the sidewalk trees
TREE_IN = 1.1        # m from the curb
WALL_SHARE = 0.12    # villas given up for a long plain wall now and then
OVERLAP = 0.6        # m: neighbours overlap, their garden walls meeting
NEAR = 160.0         # m: the same villa (variant, part) not again within this

# --- The streets ---------------------------------------------------------------------------------------------------
roads = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'assets', 'roads.json')))
SEG = []
LINES = []
for e in roads['edges']:
    w = max(3.0, e[2] / 10)
    fl = e[5:]
    pts = [(fl[i] / 10, fl[i + 1] / 10) for i in range(0, len(fl) - 1, 2)]
    if not any(BB[0] < x < BB[1] and BB[2] < z < BB[3] for x, z in pts): continue
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        if (ax - bx) ** 2 + (az - bz) ** 2 < 1e-4: continue
        SEG.append((ax, az, bx, bz, w / 2))
    LINES.append((pts, w / 2))
GRID = {}
for s in SEG:
    for gx in range(int(min(s[0], s[2]) // 50) - 1, int(max(s[0], s[2]) // 50) + 2):
        for gz in range(int(min(s[1], s[3]) // 50) - 1, int(max(s[1], s[3]) // 50) + 2):
            GRID.setdefault((gx, gz), []).append(s)


def road_clearance(x, z):
    """Distance from (x, z) to the nearest road's edge (negative on a road)."""
    best = 1e9
    for ax, az, bx, bz, h in GRID.get((int(x // 50), int(z // 50)), []):
        ex, ez = bx - ax, bz - az
        t = max(0, min(1, ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez)))
        best = min(best, math.hypot(x - ax - ex * t, z - az - ez * t) - h)
    return best


def rect(o, t, n, W, D):
    return [o, (o[0] + t[0] * W, o[1] + t[1] * W), (o[0] + t[0] * W + n[0] * D, o[1] + t[1] * W + n[1] * D), (o[0] + n[0] * D, o[1] + n[1] * D)]


def overlap(a, b):
    for poly in (a, b):
        for i in range(4):
            (x1, z1), (x2, z2) = poly[i], poly[(i + 1) % 4]
            ax, az = z1 - z2, x2 - x1
            pa = [ax * x + az * z for x, z in a]; pb = [ax * x + az * z for x, z in b]
            if max(pa) <= min(pb) + 0.05 or max(pb) <= min(pa) + 0.05: return False
    return True


RECTS = {}   # 40 m cells -> plot rects


def free(r):
    cells = {(int(x // 40), int(z // 40)) for x, z in r}
    return not any(overlap(r, q) for c in cells for q in RECTS.get(c, []))


# what the quarter must leave alone: the football pitches and waste grounds of
# El Hank (tools/hank_pitches.json, tools/hank_soil.json)
KEEP_OUT = []
_root = os.path.join(os.path.dirname(os.path.abspath(__file__)))
for _p in json.load(open(os.path.join(_root, 'hank_pitches.json'))):
    _a = math.radians(_p['angle']); _u = (math.cos(_a), math.sin(_a)); _v = (-_u[1], _u[0])
    _h, _w = _p['size'][0] / 2 + 8, _p['size'][1] / 2 + 8
    KEEP_OUT.append([(_p['center'][0] + _u[0] * s_ * _h + _v[0] * t_ * _w, _p['center'][1] + _u[1] * s_ * _h + _v[1] * t_ * _w)
                     for s_, t_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
KEEP_OUT += [[tuple(q) for q in (z_['outline'] if isinstance(z_, dict) else z_)] for z_ in json.load(open(os.path.join(_root, 'hank_soil.json')))['zones']]


# and the models placed by hand in Godot (assets/godot/edits.json 'added': their
# collision stand-ins' boxes, in the game)
import struct
_gp = os.path.join(_root, '..', 'assets', 'godot', 'edits.json')
if os.path.exists(_gp):
    for _a in json.load(open(_gp)).get('added', []):
        _c = os.path.join(_root, '..', _a['url'].replace('.glb', '.collision.glb'))
        if not os.path.exists(_c): continue
        _d = open(_c, 'rb').read(); _n = struct.unpack('<I', _d[12:16])[0]; _g = json.loads(_d[20:20 + _n])
        _v = [a_ for a_ in _g['accessors'] if a_.get('type') == 'VEC3' and 'min' in a_]
        if not _v: continue
        _mn = [min(a_['min'][k] for a_ in _v) for k in range(3)]; _mx = [max(a_['max'][k] for a_ in _v) for k in range(3)]
        _M = _a['matrix']                      # column-major 4x4
        _pts = []
        for _x in (_mn[0], _mx[0]):
            for _z in (_mn[2], _mx[2]):
                _pts.append((_M[0] * _x + _M[8] * _z + _M[12], _M[2] * _x + _M[10] * _z + _M[14]))
        _cx = sum(p_[0] for p_ in _pts) / 4; _cz = sum(p_[1] for p_ in _pts) / 4
        _q = sorted(_pts, key=lambda p_: math.atan2(p_[1] - _cz, p_[0] - _cx))
        # (3 m around it)
        KEEP_OUT.append([(_cx + (x_ - _cx) * 1.0 + math.copysign(3, x_ - _cx), _cz + (z_ - _cz) * 1.0 + math.copysign(3, z_ - _cz)) for x_, z_ in _q])


def kept_out(x, z):
    return any(inside(q, x, z) for q in KEEP_OUT)


def taken(x, z):
    return any(inside(q, x, z) for q in RECTS.get((int(x // 40), int(z // 40)), []))


def keep(r):
    """The plot taken (its sides inset: the neighbours along the street overlap it by OVERLAP)."""
    o, a, b, c = r
    tx, tz = a[0] - o[0], a[1] - o[1]; W = math.hypot(tx, tz) or 1.0
    k = min(OVERLAP + 0.15, W * 0.3) / W
    ins = [(o[0] + tx * k, o[1] + tz * k), (a[0] - tx * k, a[1] - tz * k), (b[0] - tx * k, b[1] - tz * k), (c[0] + tx * k, c[1] + tz * k)]
    for cell in {(int(x // 40), int(z // 40)) for x, z in ins}: RECTS.setdefault(cell, []).append(ins)


def fits(r, margin):
    """No road within margin of the plot (its sides and back; the front is on the sidewalk)."""
    o, a, b, c = r
    pts = [b, c, ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2),
           ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), ((o[0] + c[0]) / 2, (o[1] + c[1]) / 2),
           ((o[0] + b[0]) / 2, (o[1] + b[1]) / 2)]
    # the front corners: only the sidewalk's own street nearby
    return all(road_clearance(x, z) > margin for x, z in pts)


# --- The villas to pick from -------------------------------------------------------------------------------------
VILLAS = [k for k in MODELS if not k.startswith(('wall_', 'flower_'))]
PLAIN = [k for k in MODELS if k.startswith('wall_')]
FLOWERS = [k for k in MODELS if k.startswith('flower_')]


WALLS = [None]


def wall_kind_pick():
    # (only the white walls with their hedges and flowers: the plain beige ones were out of place)
    return rng.choice(FLOWERS)
used = []    # (variant base: villa_n_part, x, z)


def base_of(name):
    return name[:-1] if name.endswith('M') else name


def pick(room, last):
    """A villa fitting in room m, not the same theme as the last two, not the
    same variant within NEAR m of here (pos), the least seen first."""
    def ok(k):
        w = MODELS[k]['size'][0]
        return w * 0.9 <= room
    cands = [k for k in VILLAS if ok(k)]
    if not cands: return None
    theme = lambda k: k.split('_')[1] if k.startswith('villa_') else k.split('_')[0]
    themes = [theme(k) for k in last[-2:]]
    cands = [k for k in cands if theme(k) not in themes] or cands
    return cands


plots, props, walls_out = [], [], []
instances = []
order = sorted(range(len(SEG)), key=lambda i: -math.hypot(SEG[i][2] - SEG[i][0], SEG[i][3] - SEG[i][1]))
stats = {'villas': 0, 'walls m': 0.0, 'trees': 0, 'palms': 0}


def add_wall(o, t, n, length, kind):
    """A long garden wall from o along t, in 4 m segments (their length stretched to fit)."""
    if length < 1.0: return
    keep(rect(o, t, n, length, 1.6))
    if kind.startswith('flower_'):
        # 5 m pieces, turned along the wall (frontYaw: their length on the model's
        # z, which k stretches; their face toward the street)
        k = max(1, round(length / 5.0))
        seg = length / k
        yaw_f = math.atan2(n[1], -n[0])
        for i in range(k):
            x = o[0] + t[0] * seg * (i + 0.5); z = o[1] + t[1] * seg * (i + 0.5)
            # (the flowers changing piece by piece along the same white wall)
            # (in flower mostly, a plain stretch of hedge now and then)
            piece = 'flower_green' if rng.random() < 0.15 else rng.choice([f for f in FLOWERS if f != 'flower_green'])
            instances.append([piece, round(x, 2), round(z, 2), round(yaw_f, 4), 1.0, round(seg / 5.0, 4)])
        stats['walls m'] += length
        k = 0
    else:
        k = max(1, round(length / 4.0))
    seg = length / max(k, 1)
    yaw = math.atan2(-t[0], -t[1])        # the model runs along its -z: along t
    for i in range(k):
        x = o[0] + t[0] * seg * i + n[0] * 0.15     # (its street face on the plot's front)
        z = o[1] + t[1] * seg * i + n[1] * 0.15
        instances.append([kind, round(x, 2), round(z, 2), round(yaw, 4), 1.0, round(seg / 4.0, 4)])
    if k: stats['walls m'] += length
    # trees behind it: ficus and palms in the garden over the wall
    d = 0.0
    while d < length:
        d += rng.uniform(5, 9)
        if d >= length: break
        depth = rng.uniform(3, 8)
        x = o[0] + t[0] * d + n[0] * depth; z = o[1] + t[1] * d + n[1] * depth
        q = rng.random()
        kind_t = 'ficus_villa_free' if q < 0.45 else 'palm_la_free' if q < 0.75 else 'palm_la_tall_free'
        props.append([kind_t, round(x, 2), 0.0, round(z, 2), round(rng.uniform(0, 6.28), 2)])


def close_wall(line, d0, d1, side, f, kind):
    """The wall from d0 to d1 along the line, piece by piece on its bends (over
    its neighbours' ends a little: no slit at the joins)."""
    d0, d1 = max(0.0, d0 - OVERLAP), min(line.L, d1 + OVERLAP)
    d = d0
    while d1 - d > 0.5:
        step = min(8.0, d1 - d)
        # (each piece a little longer: their ends overlap on the bends)
        e = edges_at(line, d, side, line_half[id(line)])
        if e: f = e[1] + 0.2
        o, t, n = frame(line, d, step, side, f)
        add_wall(o, t, n, step + 0.35, kind)
        d += step


def villa_yaw(n):
    """The model's front (+z) toward the street (-n), its plot along n."""
    return math.atan2(-n[0], -n[1])


line_half = {}


class Line:
    """A street's polyline, walked by arc length."""
    def __init__(self, pts):
        self.pts = pts
        self.cum = [0.0]
        for (ax, az), (bx, bz) in zip(pts, pts[1:]): self.cum.append(self.cum[-1] + math.hypot(bx - ax, bz - az))
        self.L = self.cum[-1]

    def at(self, d):
        d = max(0.0, min(self.L, d))
        for i in range(len(self.pts) - 1):
            if self.cum[i + 1] >= d or i == len(self.pts) - 2:
                (ax, az), (bx, bz) = self.pts[i], self.pts[i + 1]
                seg = max(1e-6, self.cum[i + 1] - self.cum[i])
                u = (d - self.cum[i]) / seg
                return (ax + (bx - ax) * u, az + (bz - az) * u), ((bx - ax) / seg, (bz - az) / seg)


def frame(line, d, W, side, f):
    """The front-left corner, the direction along the front (the chord from d to
    d + W) and the one into the plot, at d on the line's side, f m from its middle."""
    (p0, t0), (p1, t1) = line.at(d), line.at(d + W)
    tx, tz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(tx, tz)
    if L < 1e-3: tx, tz = t0
    else: tx, tz = tx / L, tz / L
    n = (-tz * side, tx * side)
    return (p0[0] + n[0] * f, p0[1] + n[1] * f), (tx, tz), n


CORNER_VILLA = 14.0  # m: no villa this near a crossing (the walls turn the corner there)
STEP = 1.0


def clear_frac(r, step=1.2, skip_front=1.0):
    """The share of the rectangle's points on a street cell (its front row aside)."""
    o, a, b, c = r
    tx, tz = a[0] - o[0], a[1] - o[1]; W = math.hypot(tx, tz)
    nx, nz = c[0] - o[0], c[1] - o[1]; D = math.hypot(nx, nz)
    if W < 1e-3 or D < 1e-3: return 1.0
    tx, tz, nx, nz = tx / W, tz / W, nx / D, nz / D
    n_all = n_hit = 0
    u = 0.4
    while u < W - 0.4 + 1e-6:
        v = skip_front
        while v < D:
            n_all += 1
            if street(o[0] + tx * u + nx * v, o[1] + tz * u + nz * v): n_hit += 1
            v += step
        u += step
    return n_hit / max(1, n_all)


def front_at(line, d, side, half):
    """The wall line's distance from the middle line at d (the sidewalk's back
    edge), or None where no garden wall can stand (a crossing street, a square)."""
    e = edges_at(line, d, side, half)
    if not e: return None
    (p, t) = line.at(d)
    n = (-t[1] * side, t[0] * side)
    f = e[1] + 0.2
    # the ground behind the wall line free (not the crossing street's road or sidewalk)
    if street(p[0] + n[0] * (f + 0.8), p[1] + n[1] * (f + 0.8)): return None
    if not inside(ZONE, p[0] + n[0] * (f + 1), p[1] + n[1] * (f + 1)): return None
    # not where a villa or a wall stands already (the same street drawn twice in
    # the map, as two lines: its second line's walls ran in front of the first's villas)
    if taken(p[0] + n[0] * (f + 0.8), p[1] + n[1] * (f + 0.8)): return None
    if kept_out(p[0] + n[0] * (f + 1.0), p[1] + n[1] * (f + 1.0)) or kept_out(p[0] + n[0] * (f + 20), p[1] + n[1] * (f + 20)): return None
    return f


WALL_RUNS = []       # the continuous garden walls: polylines (game x, z) of their street face


def wall_run(line, d0, d1, side, fs, kind):
    """A continuous wall from d0 to d1: one polyline along the sidewalk's back
    edge (fs: the front distance every STEP m), built as one mesh
    (tools/build_wall_runs.py); its hedge and flowers over it, in pieces."""
    d0, d1 = max(0.0, d0 - OVERLAP), min(line.L, d1 + OVERLAP)
    if d1 - d0 < 0.5: return
    pts = []
    d = d0
    while True:
        f = fs.get(int(d / STEP)) or fs.get(int(d / STEP) + 1) or fs.get(int(d / STEP) - 1)
        if f is not None:
            (p, t) = line.at(d)
            n = (-t[1] * side, t[0] * side)
            pts.append([round(p[0] + n[0] * f, 2), round(p[1] + n[1] * f, 2), round(n[0], 4), round(n[1], 4)])
        if d >= d1: break
        d = min(d1, d + 2.0)
    if len(pts) >= 2: WALL_RUNS.append(pts)
    # the hedge and flowers over it
    d = d0
    while d1 - d > 0.3:
        step = min(6.0, d1 - d)
        f = fs.get(int(d / STEP)) or fs.get(int(d / STEP) + 1) or fs.get(int(d / STEP) - 1)
        if f is None: d += step; continue
        o, t, n = frame(line, d, step, side, f)
        add_wall(o, t, n, step + 0.4, kind)
        d += step


for pts, half in sorted(LINES, key=lambda l: -sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(l[0], l[0][1:]))):
    line = Line(pts)
    line_half[id(line)] = half
    # (the short bits of street at the crossings, their corners' curb arcs: the
    # long streets' walls run up to the corner there)
    if line.L < 20: continue
    for side in (1, -1):
        # where a garden wall can stand along this side, metre by metre
        fs = {}
        for i in range(int(line.L / STEP) + 1):
            f = front_at(line, i * STEP, side, half)
            if f is not None: fs[i] = f
        # one front line for the neighbours: the deepest edge within 12 m each way
        # (the sidewalk's measured edge wavers by a meter or so: villas and walls jagged)
        fs = {i: max(fs[j] for j in range(i - 12, i + 13) if j in fs) for i in fs}
        # its runs (between crossings, squares...)
        runs, cur = [], None
        for i in range(int(line.L / STEP) + 1):
            if i in fs:
                cur = [i, i] if cur is None else [cur[0], i]
            elif cur is not None:
                runs.append(cur); cur = None
        if cur is not None: runs.append(cur)
        for r0, r1 in runs:
            a, b = r0 * STEP, r1 * STEP
            if b - a < 2.0: continue
            last = []
            # the villas between the corners, side by side; walls before, after and in the gaps
            cursor = a + CORNER_VILLA
            wall_from = a
            kind = wall_kind_pick()
            while cursor < b - CORNER_VILLA - 6:
                room = b - CORNER_VILLA - cursor
                f = fs.get(int(cursor / STEP))
                placed = None
                if f is not None and rng.random() > WALL_SHARE:
                    o, t, n = frame(line, cursor, 10.0, side, f)
                    cands = pick(room, last) or []
                    rng.shuffle(cands)
                    def seen(k):
                        b_ = base_of(k)
                        return sum(1 for (u, ux, uz) in used if u == b_ and math.hypot(ux - o[0], uz - o[1]) < NEAR)
                    cands.sort(key=lambda k: (seen(k), -MODELS[k]['size'][0] * rng.uniform(0.6, 1.0)))
                    for k in cands[:8]:
                        w, h, dpt = MODELS[k]['size']
                        sc = rng.uniform(0.94, 1.08)
                        W = w * sc
                        if W > room: sc = room / w; W = room
                        if sc < 0.85: continue
                        f2 = fs.get(int((cursor + W) / STEP))
                        if f2 is None: continue
                        o2, t2, n2 = frame(line, cursor, W, side, max(f, f2))
                        rr = rect(o2, t2, n2, W, dpt * sc)
                        if clear_frac(rr) > 0.04 or not free(rr): continue
                        if any(kept_out(*q) for q in rr): continue
                        placed = (k, sc, W, dpt * sc, rr, o2, t2, n2)
                        break
                if placed:
                    k, sc, W, D, rr, o, t, n = placed
                    if cursor - wall_from > 0.3:
                        wall_run(line, wall_from, cursor, side, fs, kind)
                    kind = wall_kind_pick()
                    keep(rr)
                    cx, cz = o[0] + t[0] * W / 2, o[1] + t[1] * W / 2
                    instances.append([k, round(cx, 2), round(cz, 2), round(villa_yaw(n), 4), round(sc, 4), 1.0])
                    used.append((base_of(k), cx, cz)); last.append(k)
                    stats['villas'] += 1
                    for _ in range(rng.choice([0, 1, 1, 1, 2, 2])):
                        dd = rng.uniform(0.1, 0.9) * W; dp = rng.uniform(0.12, 0.45) * D
                        props.append([rng.choice(['palm_la_free', 'palm_la_tall_free']), round(o[0] + t[0] * dd + n[0] * dp, 2), 0.0,
                                      round(o[1] + t[1] * dd + n[1] * dp, 2), 0.0])
                        stats['palms'] += 1
                    if rng.random() < 0.25:
                        dd = rng.uniform(0.1, 0.9) * W; dp = rng.uniform(0.1, 0.3) * D
                        props.append(['ficus_villa_small_free', round(o[0] + t[0] * dd + n[0] * dp, 2), 0.0, round(o[1] + t[1] * dd + n[1] * dp, 2), 0.0])
                    cursor += W - OVERLAP
                    wall_from = cursor
                else:
                    cursor += 5.0
            # the wall on to the run's end (the corner: it meets the crossing street's)
            wall_run(line, wall_from, b + 0.6, side, fs, kind)
            # a big tree or a palm in each corner garden
            for dd, sgn in ((a, 1), (b, -1)):
                f = fs.get(int(dd / STEP))
                if f is None: continue
                (p, t) = line.at(dd + sgn * 3.5)
                n = (-t[1] * side, t[0] * side)
                props.append([rng.choice(['ficus_villa_free', 'palm_la_tall_free']), round(p[0] + n[0] * (f + 3.5), 2), 0.0, round(p[1] + n[1] * (f + 3.5), 2), 0.0])
        # the sidewalk's ficus, in a row
        d = 3.0 + rng.uniform(0, 3)
        while d < line.L - 3.0:
            (p, tt) = line.at(d)
            nn = (-tt[1] * side, tt[0] * side)
            et = edges_at(line, d, side, half)
            k = (et[0] + TREE_IN) if et else -1
            x, z = p[0] + nn[0] * k, p[1] + nn[1] * k
            # on the sidewalk, a little back from the curb, the wall well behind (not at a crossing)
            if et and et[1] - et[0] > 2.2 and int(d / STEP) in fs and street(x, z) == 2 and street(x + nn[0] * 0.8, z + nn[1] * 0.8) == 2 and inside(ZONE, x, z):
                props.append(['ficus_villa' if rng.random() < 0.8 else 'ficus_villa_small', round(x, 2), 0.0, round(z, 2), 0.0])
                stats['trees'] += 1
            d += TREE_STEP * rng.uniform(0.85, 1.15)

xs = [p[1] for p in instances]; zs = [p[2] for p in instances]
zone = [min(xs) - 40, max(xs) + 40, min(zs) - 40, max(zs) + 40]
json.dump(props, open(out.replace('.json', '.props.json'), 'w'))
json.dump({'_doc': 'tools/plan_villa_rows.py: the continuous garden walls, [[x, z, nx, nz]...] (n: into the garden)', 'runs': WALL_RUNS},
          open(out.replace('.json', '.walls.json'), 'w'))
json.dump({'_doc': 'tools/plan_villa_rows.py: the villa quarter (detailed buildings: villas, garden walls; its map buildings replaced)',
           'zone': [round(v, 1) for v in zone], 'models': MODELS, 'instances': instances,
           'replace': [[[round(x, 1), round(z, 1)] for x, z in ZONE]], 'noTrees': True}, open(out, 'w'))
print('ROWS', stats, 'instances', len(instances), 'props', len(props))
from collections import Counter
print('ROWS use', Counter(base_of(i[0]) for i in instances if not i[0].startswith('wall_')).most_common(6))
