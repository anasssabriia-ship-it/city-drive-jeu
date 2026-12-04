"""Lays out a planted median along boulevard Moulay Youssef, like the one of
boulevard Sidi Mohammed Ben Abdellah (tools/build_median.py, same kit): it
replaces the map's middle sidewalks (the two carriageways' inner sidewalks
and the strip between them).

The boulevard's two carriageways come from OpenStreetMap (tools/osm/*.osm,
"Boulevard Moulay Youssef", through tools/geo.py and tools/osm_to_city.json);
along their middle line, the gap between the tiles' road surfaces is the
median wherever the tiles have a sidewalk there (not at the crossings) and
the tram doesn't run in it.

    python3 tools/build_moulay_youssef_median.py assets/median/moulay_youssef.json
    python3 tools/build_moulay_youssef_median.py assets/median/sidi_mohammed.json \
        "Sidi Mohammed Ben Abdellah" -700 -300 -80 120
(another boulevard: its OpenStreetMap name and the area, game x0 x1 z0 z1)

Writes { segments: [{ line: [[x, z], ...], widths: [...] }], height, items:
[[kind, x, z, yaw], ...], cut: [convex polygons], clearProps: [polygons] }
(game coordinates): src/median.js draws the segments and items, src/main.js
cuts the tiles' ground and sidewalks under them (cut) and removes the street
props standing there (clearProps).
"""
import sys, os, re, json, glob
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from geo import to_game
from glb_reader import read_meshes

out = sys.argv[1]
GAME = os.path.dirname(HERE)
NAME = sys.argv[2] if len(sys.argv) > 2 else 'Moulay Youssef'
RES = 4.0                          # raster cells per m
X0, X1, Z0, Z1 = [float(v) for v in sys.argv[3:7]] if len(sys.argv) > 6 else (-250.0, 1300.0, -300.0, 2000.0)
STEP = 1.0                         # m between the samples along the boulevard
LINE_STEP = 3.0                    # m between the median's points
MIN_WIDTH, MAX_WIDTH = 2.0, 20.0   # m: a median between these
MIN_LENGTH = 10.0                  # m: shorter pieces are left as they are
END_GAP = 0.3                      # m kept clear at the crossings
WIDER = 1.3                        # ends: up to this times the piece's usual width
HEIGHT = 0.18
PALM_STEP, AGAVE_STEP, LAMP_STEP = 14.0, 2.6, 42.0
rng = np.random.default_rng(37)

# --- The two carriageways (OpenStreetMap) ------------------------------------
A = np.array(json.load(open(os.path.join(HERE, 'osm_to_city.json')))['affine'])
nodes, ways = {}, {}
for f in sorted(glob.glob(os.path.join(HERE, 'osm', '*.osm'))):
    root = ET.parse(f).getroot()
    nodes.update({n.get('id'): (float(n.get('lat')), float(n.get('lon'))) for n in root.iter('node')})
    for w in root.iter('way'):
        tags = {t.get('k'): t.get('v') for t in w.iter('tag')}
        if NAME in tags.get('name', '') and tags.get('highway') in ('primary', 'secondary', 'tertiary'):
            ways[w.get('id')] = [nd.get('ref') for nd in w.iter('nd')]
chains, left = [], dict(ways)
while left:
    _, c = left.popitem()
    grown = True
    while grown:
        grown = False
        for k, w in list(left.items()):
            if w[0] == c[-1]: c = c + w[1:]; del left[k]; grown = True
            elif w[-1] == c[0]: c = w + c[1:]; del left[k]; grown = True
    p = np.array([to_game(*nodes[i]) for i in c])
    chains.append(p @ A[:, :2].T + A[:, 2])


def resample(p, step):
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    cum = np.r_[0, np.cumsum(seg)]
    s = np.arange(0, cum[-1], step)
    return np.c_[np.interp(s, cum, p[:, 0]), np.interp(s, cum, p[:, 1])]


def nearest(p, line):
    """Nearest points of a polyline to the points p."""
    a, b = line[:-1], line[1:]
    ab = b - a
    t = np.clip(((p[:, None] - a[None]) * ab[None]).sum(2) / (ab * ab).sum(1)[None], 0, 1)
    q = a[None] + t[..., None] * ab[None]
    d = np.linalg.norm(q - p[:, None], axis=2)
    i = d.argmin(1)
    return q[np.arange(len(p)), i], d[np.arange(len(p)), i]


# Middle lines: each carriageway paired with the nearest one going the other way
middles, used = [], set()
for i, a in enumerate(chains):
    if i in used: continue
    best = None
    for j, b in enumerate(chains):
        if j == i or j in used: continue
        _, d = nearest(resample(a, 5.0), b)
        if np.median(d) < 40 and (best is None or np.median(d) < best[1]): best = (j, np.median(d))
    if best is None: continue
    used |= {i, best[0]}
    pa = resample(a, STEP)
    q, d = nearest(pa, chains[best[0]])
    keep = d < 40
    middles.append(((pa + q) / 2)[keep])

# --- The tiles' roads and sidewalks, rasterized ------------------------------
W, H = int((X1 - X0) * RES), int((Z1 - Z0) * RES)
road_im, walk_im = Image.new('1', (W, H)), Image.new('1', (W, H))
road_d, walk_d = ImageDraw.Draw(road_im), ImageDraw.Draw(walk_im)
tiles = json.load(open(os.path.join(GAME, 'assets/casablanca_tiles/tiles.json')))['tiles']
for t in tiles:
    if t['maxX'] < X0 or t['minX'] > X1 or t['maxZ'] < Z0 or t['minZ'] > Z1: continue
    for name, parts in read_meshes(os.path.join(GAME, 'assets/casablanca_tiles', t['file'])).items():
        kind = re.sub(r'\.\d+$', '', name)
        is_road = re.search(r'osm_roads_(?!pedestrian)', kind) is not None
        if not is_road and kind != 'sidewalks': continue
        for _, pos, tri in parts:
            for tr in pos[tri]:
                if kind == 'sidewalks' and tr[:, 1].mean() < 0.1: continue   # (lowered curb cuts)
                poly = [((x - X0) * RES, (z - Z0) * RES) for x, _, z in tr]
                (road_d if is_road else walk_d).polygon(poly, fill=1)
tram_im = Image.new('1', (W, H))
tram_d = ImageDraw.Draw(tram_im)
for track in json.load(open(os.path.join(GAME, 'assets/tram.json')))['tracks']:
    p = np.array(track, float).reshape(-1, 3)[:, [0, 2]] / 100
    tram_d.line([((x - X0) * RES, (z - Z0) * RES) for x, z in p], fill=1, width=int(3.0 * RES))
road, walk, tram = (np.asarray(im, bool) for im in (road_im, walk_im, tram_im))


def sample(mask, p):
    i = np.clip(((p[:, 1] - Z0) * RES).astype(int), 0, H - 1)
    j = np.clip(((p[:, 0] - X0) * RES).astype(int), 0, W - 1)
    return mask[i, j]


# --- The median along each middle line ----------------------------------------
segments = []
T = np.arange(-MAX_WIDTH, MAX_WIDTH + 0.01, 0.1)
for mid in middles:
    d = np.gradient(mid, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.c_[-d[:, 1], d[:, 0]]
    rows, walked = [], []                       # (center, width) or None per sample; on a sidewalk
    for p, nn in zip(mid, n):
        across = p[None] + T[:, None] * nn[None]
        r, w, tr = sample(road, across), sample(walk, across), sample(tram, across)
        c = len(T) // 2
        walked.append(False)
        if r[c]: rows.append(None); continue
        lo = c
        while lo > 0 and not r[lo - 1]: lo -= 1
        hi = c
        while hi < len(T) - 1 and not r[hi + 1]: hi += 1
        width = T[hi] - T[lo] + 0.1
        if lo == 0 or hi == len(T) - 1 or not MIN_WIDTH <= width <= MAX_WIDTH or tr[lo:hi + 1].any():
            rows.append(None); continue
        rows.append(((T[lo] + T[hi]) / 2, width))
        walked[-1] = w[lo:hi + 1].mean() >= 0.3
    # runs of samples between the roads, kept where they hold the map's sidewalks
    # (their bare ends at the crossings, up to the cross street, come with them)
    i = 0
    while i < len(rows):
        if rows[i] is None: i += 1; continue
        j = i
        while j < len(rows) and rows[j] is not None: j += 1
        if not any(walked[i:j]): i = j; continue
        end = j
        # the bare ends stop where the carriageways part (before a roundabout)
        usual = np.median([rows[k][1] for k in range(i, j) if walked[k]])
        while i < j and rows[i][1] > WIDER * usual: i += 1
        while j > i and rows[j - 1][1] > WIDER * usual: j -= 1
        if (j - i) * STEP >= MIN_LENGTH:
            off = np.array([r[0] for r in rows[i:j]])
            wid = np.array([r[1] for r in rows[i:j]])
            # steady edges: medians over 5 m (single samples catch road corners)
            k = 2
            off = np.array([np.median(off[max(0, a - k):a + k + 1]) for a in range(len(off))])
            wid = np.array([np.median(wid[max(0, a - k):a + k + 1]) for a in range(len(wid))])
            pts = mid[i:j] + n[i:j] * off[:, None]
            # clear of the crossings
            cut = int(np.ceil(END_GAP / STEP))
            pts, wid = pts[cut:len(pts) - cut], wid[cut:len(wid) - cut]
            # a point every LINE_STEP m (and the last one)
            keep = sorted(set(range(0, len(pts), int(LINE_STEP / STEP))) | {len(pts) - 1})
            pts, wid = pts[keep], wid[keep]
            if len(pts) >= 2: segments.append((pts, wid))
        i = end


def at(pts, cum, s):
    k = min(np.searchsorted(cum, s, side='right') - 1, len(pts) - 2)
    d = (pts[k + 1] - pts[k]) / max(np.linalg.norm(pts[k + 1] - pts[k]), 1e-6)
    return pts[k] + d * (s - cum[k]), d, k


items, cut, clear, out_segments = [], [], [], []
for pts, wid in segments:
    cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    total = cum[-1]
    out_segments.append({'line': pts.round(2).tolist(), 'widths': wid.round(2).tolist()})

    def put(kind, s, off, yaw=None):
        p, d, _ = at(pts, cum, s)
        q = p + np.array([-d[1], d[0]]) * off
        a = float(np.arctan2(d[0], d[1])) if yaw is None else yaw
        items.append([kind, round(float(q[0]), 2), round(float(q[1]), 2), round(a, 3)])

    def width_at(s):
        return float(np.interp(s, cum, wid))

    palms = np.arange(6.0, total - 4.0, PALM_STEP) if total > 12 else np.array([total / 2])
    palms = [s for s in palms if width_at(s) >= 2.4]
    for k, s in enumerate(palms):
        put(['palm_tall', 'palm_a', 'palm_tall', 'palm_b'][(len(items) + k) % 4], s, 0.0, float(rng.uniform(0, 6.28)))
    for s in np.arange(6.0 + PALM_STEP / 2 + 3.5, total - 4.0, LAMP_STEP):
        put('lamp', s, 0.0, 0.0)
    row = 0
    for s in np.arange(1.5, total - 1.0, AGAVE_STEP):
        row ^= 1
        if palms and np.min(np.abs(np.array(palms) - s)) < 1.4: continue
        off = min(0.9, width_at(s) / 2 - 0.8)
        if off < 0.3: continue
        put('agave_%d' % rng.integers(1, 5), s + rng.uniform(-0.3, 0.3), (off if row else -off) + rng.uniform(-0.15, 0.15),
            float(rng.uniform(0, 6.28)))
    # under the median: quads between consecutive points (convex)
    d = np.gradient(pts, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.c_[-d[:, 1], d[:, 0]]
    for k in range(len(pts) - 1):
        quad = lambda m: [(pts[k] - n[k] * (wid[k] / 2 + m)).round(2).tolist(), (pts[k + 1] - n[k + 1] * (wid[k + 1] / 2 + m)).round(2).tolist(),
                          (pts[k + 1] + n[k + 1] * (wid[k + 1] / 2 + m)).round(2).tolist(), (pts[k] + n[k] * (wid[k] / 2 + m)).round(2).tolist()]
        cut.append(quad(0.0))
    # street props on the old sidewalks: one polygon around the whole piece
    m = 0.5
    clear.append([*(pts - n * (wid / 2 + m)[:, None]).round(2).tolist(), *(pts + n * (wid / 2 + m)[:, None])[::-1].round(2).tolist()])

json.dump({'segments': out_segments, 'height': HEIGHT, 'items': items, 'cut': cut, 'clearProps': clear}, open(out, 'w'))
lengths = [float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) for p, _ in segments]
print(len(middles), 'middle lines,', len(segments), 'pieces,', round(sum(lengths)), 'm, widths',
      round(min(w.min() for _, w in segments), 1), '-', round(max(w.max() for _, w in segments), 1), 'm,', len(items), 'items:',
      {k: sum(1 for i in items if i[0].startswith(k)) for k in ('agave', 'palm', 'lamp')})
