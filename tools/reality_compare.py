"""Compares the city model with real-world open data over a zone and writes
the corrections that tools/city_processing.py applies when the tiles are
regenerated (tools/reality/<zone>.json).

Sources (open data, see tools/reality/README.md):
  - buildings: Microsoft Global ML Building Footprints (ODbL), footprints
    detected on satellite imagery, with OpenStreetMap buildings (ODbL) as
    second evidence (a model building is removed only when neither has it)
    and for the number of storeys;
  - trees: Meta / WRI global canopy height map, 1 m (CC BY 4.0), and the
    OpenStreetMap trees and tree rows (the canopy map misses slim palms);
  - bus stops: OpenStreetMap (ODbL).

Usage (plain Python 3 with numpy, scipy, opencv):
  python3 tools/reality_compare.py <zone name> <minX> <maxX> <minZ> <maxZ> \
      <footprints.geojsonl.gz> <osm_buildings.json> <canopy.npz> <osm_bus_stops.json> \
      [osm_trees.json|-] [debug.png]

The model must be the tiles generated WITHOUT these corrections (else the
added buildings count as existing and the removed ones are not seen):
CITY_BASE_TILES=<dir> (environment) points at such tiles, by default
assets/casablanca_tiles.

Coordinates are game meters (x east, z south). Real-world positions go
through tools/geo.py to_game, the fitted affine of tools/osm_to_city.json,
then a local shift measured here by matching the footprints against the
model's own buildings (the model is locally a few m off).
"""
import sys, os, json, gzip, math
import numpy as np
import cv2
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from geo import to_game
from glb_reader import read_meshes

RES = 0.5                 # m per raster cell
TOLERANCE = 1.5           # m: footprints this close count as the same building
REMOVE_BELOW = 0.2        # a model building less covered than this by real footprints is removed
ADD_BELOW = 0.15          # a real footprint less covered than this by the model is added
MIN_AREA = 25.0           # m2: smaller footprints (kiosks, sheds, noise) are ignored
FLOOR, GROUND = 3.2, 4.2  # storey heights for new buildings
TREE_MIN_HEIGHT = 3.0     # m of canopy for a tree
TREE_SPACING = 5.0        # m between detected tree crowns
TREE_ROW_SPACING = 8.0    # m between the trees of an OpenStreetMap tree row

AFFINE = np.array(json.load(open(os.path.join(HERE, 'osm_to_city.json')))['affine'])


def real_to_game(lat, lon):
    x, z = to_game(lat, lon)
    return AFFINE[:, :2] @ (x, z) + AFFINE[:, 2]


class Grid:
    def __init__(self, x0, x1, z0, z1):
        self.x0, self.z0 = x0, z0
        self.w, self.h = int(round((x1 - x0) / RES)), int(round((z1 - z0) / RES))

    def px(self, pts):
        pts = np.asarray(pts, float)
        return np.stack([(pts[:, 0] - self.x0) / RES, (pts[:, 1] - self.z0) / RES], 1)

    def world(self, col, row):
        return self.x0 + (col + 0.5) * RES, self.z0 + (row + 0.5) * RES

    def fill(self, raster, polys, values):
        for poly, v in zip(polys, values):
            cv2.fillPoly(raster, [np.round(self.px(poly) * 8).astype(np.int32)], int(v), shift=3)
        return raster


def tiles_in(x0, x1, z0, z1, size=1000):
    """Tile files covering a zone (tools/tile_city.py names: tile_<i>_<j>, j = -z)."""
    out = []
    for i in range(math.floor(x0 / size), math.ceil(x1 / size)):
        for zj in range(math.floor(z0 / size), math.ceil(z1 / size)):
            out.append(f'tile_{i}_{-zj - 1}.glb')
    return out


def model_layers(tile_dir, files):
    """Buildings as islands (welded triangles) and road / sea triangles, from the tiles."""
    buildings, roads, sea = [], [], []
    for f in files:
        for name, parts in read_meshes(os.path.join(tile_dir, f)).items():
            for mat, pos, tri in parts:
                if 'buildings' in name: buildings.append((pos, tri))
                elif 'roads_' in name and 'pedestrian' not in name: roads.append(pos[tri][:, :, [0, 2]])
                elif 'Natural' in mat: sea.append(pos[tri][:, :, [0, 2]])
    # Weld vertices by position, then triangles sharing a vertex are one island
    pos = np.concatenate([p for p, _ in buildings])
    offsets = np.cumsum([0] + [len(p) for p, _ in buildings[:-1]])
    tri = np.concatenate([t + o for (_, t), o in zip(buildings, offsets)])
    _, weld = np.unique(np.round(pos * 100).astype(np.int64), axis=0, return_inverse=True)
    weld = weld.ravel()
    t = weld[tri]
    n = weld.max() + 1
    graph = coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(n, n))
    _, label = connected_components(graph, directed=False)
    island = label[t[:, 0]]
    return pos, tri, island, np.concatenate(roads) if roads else np.zeros((0, 3, 2)), np.concatenate(sea) if sea else np.zeros((0, 3, 2))


def load_footprints(path, inside):
    out = []
    with gzip.open(path, 'rt') as f:
        for line in f:
            feat = json.loads(line)
            ring = feat['geometry']['coordinates'][0]
            lon, lat = ring[0]
            if not inside(*real_to_game(lat, lon), margin=60): continue
            out.append({'ring': np.array([real_to_game(la, lo) for lo, la in ring]),
                        'height': feat['properties'].get('height', -1)})
    return out


def load_osm_buildings(path, inside):
    """Overpass 'out geom' ways (and relation outer ways) -> [{ring, levels}]."""
    out = []
    for el in json.load(open(path))['elements']:
        tags = el.get('tags', {})
        ways = [el] if el['type'] == 'way' else [m for m in el.get('members', []) if m.get('role') == 'outer' and 'geometry' in m]
        for w in ways:
            ring = np.array([real_to_game(p['lat'], p['lon']) for p in w.get('geometry', [])])
            if len(ring) < 4 or not inside(*ring[0], margin=60): continue
            try: levels = float(tags.get('building:levels', ''))
            except ValueError: levels = None
            out.append({'ring': ring, 'levels': levels})
    return out


def best_shift(a, b, search=24):
    """Shift (cells) of b that best overlaps a, by correlation, within +-search."""
    fa = np.fft.rfft2(a.astype(np.float32))
    fb = np.fft.rfft2(b.astype(np.float32))
    corr = np.fft.irfft2(fa * np.conj(fb), s=a.shape)
    corr = np.roll(np.roll(corr, search, 0), search, 1)[:2 * search + 1, :2 * search + 1]
    r, c = np.unravel_index(np.argmax(corr), corr.shape)
    return r - search, c - search, corr.max() / max(1, b.sum())


def main():
    zone, x0, x1, z0, z1, fp_path, osm_path, canopy_path, stops_path = sys.argv[1], *map(float, sys.argv[2:6]), *sys.argv[6:10]
    trees_path = sys.argv[10] if len(sys.argv) > 10 and sys.argv[10] != '-' else None
    debug = sys.argv[11] if len(sys.argv) > 11 else None
    tile_dir = os.environ.get('CITY_BASE_TILES') or os.path.join(HERE, '..', 'assets', 'casablanca_tiles')
    if any('buildings_real' in name for f in tiles_in(x0, x1, z0, z1)[:1]
           for name in read_meshes(os.path.join(tile_dir, f))):
        sys.exit(f'{tile_dir}: these tiles already have the corrections; set CITY_BASE_TILES to tiles made without them')
    inside = lambda x, z, margin=0: x0 - margin <= x <= x1 + margin and z0 - margin <= z <= z1 + margin
    grid = Grid(x0, x1, z0, z1)

    # --- The model ---------------------------------------------------------------
    pos, tri, island, roads, sea = model_layers(tile_dir, tiles_in(x0, x1, z0, z1))
    n_isl = island.max() + 1
    xz = pos[:, [0, 2]]
    top = np.full(n_isl, -1e9)
    np.maximum.at(top, island, pos[tri][:, :, 1].max(1))
    labels = np.zeros((grid.h, grid.w), np.int32)
    order = np.argsort(island)
    grid.fill(labels, xz[tri[order]], island[order] + 1)
    model = labels > 0
    road_mask = grid.fill(np.zeros((grid.h, grid.w), np.uint8), roads, [1] * len(roads)) > 0
    sea_mask = grid.fill(np.zeros((grid.h, grid.w), np.uint8), sea, [1] * len(sea)) > 0
    print(f'model: {n_isl} building islands, {model.sum() * RES * RES / 1e4:.1f} ha of footprint')

    # --- Real footprints, aligned on the model by local shifts -----------------------
    fps = load_footprints(fp_path, inside)
    fps = [f for f in fps if cv2.contourArea(f['ring'].astype(np.float32)) >= MIN_AREA]
    real = grid.fill(np.zeros((grid.h, grid.w), np.uint8), [f['ring'] for f in fps], [1] * len(fps)) > 0
    print(f'footprints: {len(fps)} (>= {MIN_AREA} m2), {real.sum() * RES * RES / 1e4:.1f} ha')
    BLOCK = int(500 / RES)
    shifts = {}
    for by in range(0, grid.h, BLOCK):
        for bx in range(0, grid.w, BLOCK):
            a = model[by:by + BLOCK, bx:bx + BLOCK]
            b = real[by:by + BLOCK, bx:bx + BLOCK]
            if a.sum() < 2000 or b.sum() < 2000:
                continue
            dr, dc, score = best_shift(a, b)
            shifts[(by, bx)] = (dc * RES, dr * RES, score)
            print(f'  block x {x0 + bx * RES:.0f} z {z0 + by * RES:.0f}: shift ({dc * RES:+.1f}, {dr * RES:+.1f}) m, overlap {score:.2f}')
    if shifts:
        med = np.median([[s[0], s[1]] for s in shifts.values()], axis=0)
    else:
        med = np.zeros(2)
    print(f'shift applied (median of the blocks): ({med[0]:+.1f}, {med[1]:+.1f}) m')
    for f in fps: f['ring'] = f['ring'] + med
    labels_real = grid.fill(np.zeros((grid.h, grid.w), np.int32), [f['ring'] for f in fps], range(1, len(fps) + 1))
    ms = labels_real > 0
    # OpenStreetMap buildings: second evidence and storeys (the model comes
    # from OpenStreetMap, so no shift of their own)
    osm = load_osm_buildings(osm_path, inside)
    osm_mask = grid.fill(np.zeros((grid.h, grid.w), np.uint8), [b['ring'] for b in osm], [1] * len(osm)) > 0
    osm_levels = grid.fill(np.zeros((grid.h, grid.w), np.uint8), [b['ring'] for b in osm if b['levels']],
                           [min(60, b['levels']) for b in osm if b['levels']])
    print(f'OpenStreetMap buildings: {len(osm)}, {sum(1 for b in osm if b["levels"])} with storeys')
    real = ms | osm_mask

    # --- Decisions -------------------------------------------------------------------
    k = int(round(TOLERANCE / RES))
    near_real = ndimage.binary_dilation(real, iterations=k)
    near_model = ndimage.binary_dilation(model, iterations=k)
    lab = labels.ravel() - 1
    valid = lab >= 0
    count = np.bincount(lab[valid], minlength=n_isl)
    covered = np.bincount(lab[valid], weights=near_real.ravel()[valid], minlength=n_isl)
    removed = []
    boxes = ndimage.find_objects(labels)
    for i in np.nonzero((count * RES * RES >= MIN_AREA) & (covered < REMOVE_BELOW * np.maximum(count, 1)))[0]:
        # A point surely inside: the deepest cell of the island
        rs, cs = boxes[i]
        r0, c0 = rs.start, cs.start
        d = ndimage.distance_transform_edt(np.pad(labels[rs, cs] == i + 1, 1))[1:-1, 1:-1]
        r, c = np.unravel_index(np.argmax(d), d.shape)
        x, z = grid.world(c0 + c, r0 + r)
        removed.append({'x': round(x, 2), 'z': round(z, 2), 'area': round(float(count[i] * RES * RES)), 'height': round(float(top[i]), 1)})

    # Heights of the model's buildings around, for the new ones
    isl_xz = np.zeros((n_isl, 2))
    np.add.at(isl_xz, island, xz[tri].mean(1))
    isl_xz /= np.maximum(np.bincount(island, minlength=n_isl), 1)[:, None]
    big = count * RES * RES >= MIN_AREA
    added = []
    # Candidates: the Microsoft footprints, then the OpenStreetMap ones it lacks
    near_ms = ndimage.binary_dilation(ms, iterations=k)
    extra = []
    osm_labels = grid.fill(np.zeros((grid.h, grid.w), np.int32), [b['ring'] for b in osm], range(1, len(osm) + 1))
    ol = osm_labels.ravel() - 1
    vo = ol >= 0
    o_count = np.bincount(ol[vo], minlength=len(osm))
    o_ms = np.bincount(ol[vo], weights=near_ms.ravel()[vo], minlength=len(osm))
    for i, b in enumerate(osm):
        if o_count[i] and o_ms[i] < ADD_BELOW * o_count[i]:
            extra.append({'ring': b['ring'], 'height': -1})
    print(f'  OpenStreetMap footprints missing from Microsoft: {len(extra)}')
    fps = fps + extra
    labels_real = grid.fill(labels_real, [f['ring'] for f in extra], range(len(fps) - len(extra) + 1, len(fps) + 1))
    lr = labels_real.ravel() - 1
    vr = lr >= 0
    rc = np.bincount(lr[vr], minlength=len(fps))
    rcov = np.bincount(lr[vr], weights=near_model.ravel()[vr], minlength=len(fps))
    rroad = np.bincount(lr[vr], weights=road_mask.ravel()[vr], minlength=len(fps))
    rsea = np.bincount(lr[vr], weights=sea_mask.ravel()[vr], minlength=len(fps))
    real_boxes = ndimage.find_objects(labels_real)
    # Roads keep a margin: buildings stop 0.5 m before the roadway
    road_margin = ndimage.binary_dilation(road_mask, iterations=1)
    for i, f in enumerate(fps):
        if rc[i] == 0 or rcov[i] >= ADD_BELOW * rc[i]: continue
        if rsea[i] > 0.3 * rc[i]: continue
        ring = f['ring']
        if rroad[i] > 0:
            # Footprint over a road (narrow streets drawn wider in the
            # model): keep the part off the road, if most of it remains
            box = real_boxes[i]
            part = (labels_real[box] == i + 1) & ~road_margin[box]
            if part.sum() < 0.5 * rc[i] or part.sum() * RES * RES < MIN_AREA: continue
            part = ndimage.binary_opening(part, iterations=1)
            contours, _ = cv2.findContours(part.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours: continue
            cnt = max(contours, key=cv2.contourArea)
            if cv2.contourArea(cnt) * RES * RES < MIN_AREA: continue
            cnt = cv2.approxPolyDP(cnt, 0.6, True)[:, 0, :].astype(float)
            # cell corners -> world (contours run through cell centers)
            ring = np.stack([grid.world(box[1].start + cnt[:, 0], box[0].start + cnt[:, 1])[0],
                             grid.world(box[1].start + cnt[:, 0], box[0].start + cnt[:, 1])[1]], 1)
            ring = np.vstack([ring, ring[:1]])
        c = ring.mean(0)
        if not inside(*c): continue
        h = f['height']
        box = real_boxes[i]
        lv = osm_levels[box][(labels_real[box] == i + 1) & (osm_levels[box] > 0)]
        if len(lv): h = GROUND + (float(np.median(lv)) - 1) * FLOOR   # storeys above the ground floor
        if not h or h <= 0:
            d = np.hypot(*(isl_xz[big] - c).T)
            near = top[big][d < 150]
            h = float(np.median(near)) if len(near) >= 3 else GROUND + 2 * FLOOR
        # Small footprints are low (houses, garages), whatever the neighbours
        area = rc[i] * RES * RES
        if area < 80 and not len(lv): h = min(h, GROUND + FLOOR)
        floors = max(0, round((h - GROUND) / FLOOR))
        added.append({'polygon': [[round(x, 2), round(z, 2)] for x, z in ring[:-1]], 'height': round(GROUND + floors * FLOOR, 1)})
    print(f'buildings: {len(removed)} to remove, {len(added)} to add')

    # --- Trees: canopy crowns ------------------------------------------------------
    trees = []
    if canopy_path and os.path.exists(canopy_path):
        cz = np.load(canopy_path)
        chm, lat, lon = cz['height'], cz['lat'], cz['lon']
        peaks = (chm >= TREE_MIN_HEIGHT) & (chm == ndimage.maximum_filter(chm, size=int(TREE_SPACING)))
        for r, c in zip(*np.nonzero(peaks)):
            x, z = real_to_game(lat[r], lon[c]) + med
            if not inside(x, z): continue
            col, row = int((x - x0) / RES), int((z - z0) / RES)
            if near_model[row, col] or real[row, col]: continue   # roofs, not trees
            trees.append([round(float(x), 1), round(float(z), 1), round(float(chm[r, c]), 1)])
        # Plateaus of equal height give several peaks per crown: keep the
        # highest within TREE_SPACING
        kept = []
        for t in sorted(trees, key=lambda t: -t[2]):
            if all(math.hypot(t[0] - k[0], t[1] - k[1]) >= TREE_SPACING for k in kept): kept.append(t)
        trees = kept
        print(f'trees: {len(trees)} canopy crowns >= {TREE_MIN_HEIGHT} m')
    if trees_path:
        n = len(trees)
        pts = []
        for el in json.load(open(trees_path))['elements']:
            if el['type'] == 'node':
                pts.append(real_to_game(el['lat'], el['lon']))
            elif 'geometry' in el:   # tree row: a tree every TREE_ROW_SPACING m
                line = np.array([real_to_game(g['lat'], g['lon']) for g in el['geometry']])
                for a, b in zip(line[:-1], line[1:]):
                    k = max(1, int(np.hypot(*(b - a)) // TREE_ROW_SPACING))
                    pts += [a + (b - a) * (i + 0.5) / k for i in range(k)]
        for x, z in pts:
            if not inside(x, z): continue
            col, row = int((x - x0) / RES), int((z - z0) / RES)
            if real[row, col]: continue
            if trees and min(np.hypot(t[0] - x, t[1] - z) for t in trees[:n]) < 3: continue   # already a crown
            trees.append([round(float(x), 1), round(float(z), 1), 0.0])
        print(f'  + {len(trees) - n} OpenStreetMap trees')

    # --- Bus stops -----------------------------------------------------------------------
    stops = []
    if stops_path and os.path.exists(stops_path):
        for el in json.load(open(stops_path))['elements']:
            if el.get('type') != 'node': continue
            x, z = real_to_game(el['lat'], el['lon']) + med
            if inside(x, z):
                stops.append({'x': round(float(x), 2), 'z': round(float(z), 2), 'name': el.get('tags', {}).get('name', '')})
        print(f'bus stops: {len(stops)}')

    out = {
        '_doc': 'Written by tools/reality_compare.py; applied by tools/city_processing.py. Game coordinates (x, z).',
        'zone': [x0, x1, z0, z1], 'shift': [round(float(med[0]), 2), round(float(med[1]), 2)],
        'remove_buildings': removed, 'add_buildings': added, 'trees': trees, 'bus_stops': stops,
    }
    os.makedirs(os.path.join(HERE, 'reality'), exist_ok=True)
    with open(os.path.join(HERE, 'reality', f'{zone}.json'), 'w') as f:
        json.dump(out, f)

    if debug:
        img = np.full((grid.h, grid.w, 3), 235, np.uint8)
        img[road_mask] = (200, 200, 200)
        img[sea_mask] = (230, 200, 160)
        img[model] = (120, 120, 120)
        removed_mask = np.isin(labels, [0] + [int(labels[int((r['z'] - z0) / RES), int((r['x'] - x0) / RES)]) for r in removed]) & model
        img[removed_mask] = (40, 40, 220)
        outline = (real & ~ndimage.binary_erosion(real, iterations=1))
        img[outline] = (200, 90, 0)
        for a in added:
            cv2.fillPoly(img, [np.round(grid.px(a['polygon']) * 8).astype(np.int32)], (60, 180, 60), shift=3)
        for x, z, _ in trees:
            cv2.circle(img, (int((x - x0) / RES), int((z - z0) / RES)), 3, (0, 120, 0), -1)
        for s in stops:
            cv2.circle(img, (int((s['x'] - x0) / RES), int((s['z'] - z0) / RES)), 6, (0, 160, 255), -1)
        cv2.imwrite(debug, img)


if __name__ == '__main__':
    main()
