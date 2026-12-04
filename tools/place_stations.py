"""Puts a fuel station on every amenity=fuel of OpenStreetMap in the city, with
the model of tools/prepare_gas_station.py in its brand look (Afriquia blue,
Shell yellow and red, the others white and grey) and its name written on
the canopy band and the sign panel.

Size from OpenStreetMap: an outline of the canopy (building=roof, or a
small area) gets the model's canopy fitted on it; an outline of the whole
station gets the station fitted in it and paved exactly over it; a point
gets a station of standard size or smaller, moved up to 30 m where it
covers the fewest buildings and roads. The front (pumps, sign pole) faces
the nearest road of the city tiles.

Writes <out_dir>/zone_stations.json (instances for src/detailedBuildings.js,
collision boxes, outlines whose map buildings are removed) and
<out_dir>/signs.glb (paved lots and names, placed as a landmark).

Usage: python3 tools/place_stations.py <tiles_dir> <stations_dir> <fuel.json> <station_parts.json>
  (fuel.json: Overpass "out geom tags" of amenity=fuel)
"""
import sys, os, io, json, math, struct, re
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import to_game
from glb_writer import GLB

tiles_dir, out_dir, fuel_file, parts_file = sys.argv[1:5]
manifest = json.load(open(os.path.join(out_dir, 'buildings.json')))
parts = json.load(open(parts_file))
W_LOT, D_LOT = manifest['station']['size'][0], manifest['station']['size'][2]   # 35.3 x 47.3 m
CANOPY = parts['canopy']    # cx, cy, cz, sx, sy, sz (model m)
SIGN = parts['sign']
# canopy pillars (inside one mesh with the pump islands: measured apart)
PILLARS = [[x, 3.4, z, 0.8, 6.8, 1.2] for x in (5.41, -8.61) for z in (4.46, 14.46)]
BASE_Y = 0.19               # as in src/detailedBuildings.js
LOT_Y = 0.205               # paved lot, just over the sidewalks

BRANDS = [('afriquia', re.compile(r'afriquia|أفريقيا|افريقيا', re.I)), ('shell', re.compile(r'shell|شل', re.I))]
LATIN = {'بتروم': 'Petrom', 'شل': 'Shell', 'أفريقيا': 'Afriquia', 'افريقيا': 'Afriquia', 'طوطال': 'Total'}
STYLE = {   # band background, text
    'afriquia': ((0, 77, 168), (255, 255, 255)),
    'shell': ((252, 204, 0), (221, 29, 33)),
    'station': ((236, 236, 232), (45, 45, 50)),
}


def latin(s):
    return s and re.search(r'[A-Za-z]', s) is not None


# --- Stations from OpenStreetMap ----------------------------------------------------------------
stations = []
for e in json.load(open(fuel_file))['elements']:
    t = e.get('tags', {})
    text = ' '.join(t.get(k, '') for k in ('brand', 'name', 'name:fr', 'operator'))
    look = next((b for b, rx in BRANDS if rx.search(text)), 'station')
    name = next((t[k] for k in ('name:fr', 'name', 'name:en') if latin(t.get(k))), None)
    if not name:
        brand = t.get('brand', '')
        name = brand if latin(brand) else next((v for k, v in LATIN.items() if k in text), 'Station')
    if e['type'] == 'node':
        poly, kind = None, 'point'
        c = np.array(to_game(e['lat'], e['lon']))
    else:
        poly = np.array([to_game(p['lat'], p['lon']) for p in e['geometry']])
        area = abs(cv2.contourArea(poly.astype(np.float32)))
        kind = 'canopy' if t.get('building') == 'roof' or area < 650 else 'lot'
        c = poly.mean(0)
    stations.append({'look': look, 'name': name.upper(), 'kind': kind, 'poly': poly, 'center': c})
# only those on the city's map
index = json.load(open(os.path.join(tiles_dir, 'tiles.json')))['tiles']
on_map = lambda c: any(t['minX'] <= c[0] < t['maxX'] and t['minZ'] <= c[1] < t['maxZ'] for t in index)
print(len(stations), 'stations in OpenStreetMap,', sum(not on_map(s['center']) for s in stations), 'off the map')
stations = [s for s in stations if on_map(s['center'])]
print(len(stations), 'stations', {k: sum(s['look'] == k for s in stations) for k in STYLE},
      {k: sum(s['kind'] == k for s in stations) for k in ('point', 'canopy', 'lot')})

# --- Roads around each station (for its front) ---------------------------------------------------
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'place_buildings.py')).read()
ns = {'json': json, 'struct': struct, 'np': np}
exec(src[src.index('def read_glb'):src.index('def piece_in_zone')], ns)
road_cache = {}


def geometry_of(tile):
    """Road triangles and building roof triangles (x, z) of a tile."""
    if tile['file'] not in road_cache:
        roads, roofs = [], []
        for name, tris in ns['read_glb'](os.path.join(tiles_dir, tile['file'])):
            if 'roads_' in name: roads.append(tris[:, :, [0, 2]])
            elif 'buildings' in name:
                n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
                up = n[:, 1] / (np.linalg.norm(n, axis=1) + 1e-12) > 0.9
                roofs.append(tris[up & (tris[:, :, 1].min(1) > 2)][:, :, [0, 2]])
        road_cache[tile['file']] = (roads, roofs)
    return road_cache[tile['file']]


R = 70   # m around the station, 1 m raster
for s in stations:
    cx, cz = s['center']
    s['roads'] = np.zeros((2 * R, 2 * R), np.uint8)
    s['buildings'] = np.zeros((2 * R, 2 * R), np.uint8)
    for t in index:
        if t['maxX'] < cx - R or t['minX'] > cx + R or t['maxZ'] < cz - R or t['minZ'] > cz + R: continue
        for grid, lists in zip((s['roads'], s['buildings']), geometry_of(t)):
            for tris in lists:
                near = (np.abs(tris[:, :, 0] - cx).min(1) < R + 50) & (np.abs(tris[:, :, 1] - cz).min(1) < R + 50)
                for tri in tris[near]:
                    cv2.fillConvexPoly(grid, np.round((tri - [cx - R, cz - R]) * 4).astype(np.int32), 1, shift=2)


def road_distance(s, d, at=(0.0, 0.0)):
    """Meters from the station center (or at, relative to it) along d to the first road (or 99)."""
    for r in np.arange(2.0, 45.0, 1.0):
        x, z = R + at[0] + d[0] * r, R + at[1] + d[1] * r
        if not (0 <= x < 2 * R and 0 <= z < 2 * R): break
        if s['roads'][int(z), int(x)]: return r
    return 99.0


DIRS = [np.array([math.cos(t), math.sin(t)]) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]


def best_spot(s):
    """Point station: center offset, front and scale covering the fewest
    buildings and roads, near the OpenStreetMap point."""
    best = None
    for dx in range(-30, 31, 3):
        for dz in range(-30, 31, 3):
            dist = math.hypot(dx, dz)
            if dist > 30: continue
            front = min(DIRS, key=lambda d: road_distance(s, d, (dx, dz)))
            if road_distance(s, front, (dx, dz)) > 30: continue
            right = np.array([front[1], -front[0]])
            for scale in (0.85, 0.72, 0.6):
                rect = [np.array([R + dx, R + dz]) + right * x * W_LOT * scale / 2 + front * z * D_LOT * scale / 2
                        for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                mask = np.zeros_like(s['roads'])
                cv2.fillConvexPoly(mask, np.round(np.array(rect) * 4).astype(np.int32), 1, shift=2)
                cost = (mask & s['buildings']).sum() + 0.5 * (mask & s['roads']).sum() + 2 * dist - 60 * scale
                if best is None or cost < best[0]:
                    best = (cost, np.array([dx, dz], float), front, scale)
    return best


# --- Placement --------------------------------------------------------------------------------------
instances, lots, signs = [], [], []
for s in stations:
    if s['kind'] == 'point':
        axes = [np.array([1.0, 0.0]), np.array([0.0, 1.0])]
        size = None
    else:
        (rx, rz), (a, b), ang = cv2.minAreaRect(s['poly'].astype(np.float32))
        s['center'] = np.array([rx, rz])
        u = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
        axes, size = [u, np.array([-u[1], u[0]])], (a, b)
    if s['kind'] == 'point':
        spot = best_spot(s)
        if spot:
            _, shift, front, point_scale = spot
            s['center'] = s['center'] + shift
        else:
            front, point_scale = min(DIRS, key=lambda d: road_distance(s, d)), 0.85
    else:
        options = [(k, sg) for k in (0, 1) for sg in (1, -1)]
        k, sg = min(options, key=lambda o: road_distance(s, axes[o[0]] * o[1]))
        front = axes[k] * sg
        across, along = size[1 - k], size[k]     # extents across the front and along it
    yaw = math.atan2(front[0], front[1])          # model +z -> front
    if s['kind'] == 'point':
        scale, offset = point_scale, 0.0
    elif s['kind'] == 'canopy':
        # model canopy (x: CANOPY[3], z: CANOPY[5]) on the outline, its center on the outline's
        scale = float(np.clip(math.sqrt(across * along / (CANOPY[3] * CANOPY[5])), 0.6, 1.5))
        offset = -CANOPY[2] * scale              # move the model so its canopy is centered
    else:
        scale = float(np.clip(min(across / W_LOT, along / D_LOT), 0.6, 1.4))
        offset = 0.0
    c = s['center'] + front * offset
    instances.append([s['look'], round(float(c[0]), 2), round(float(c[1]), 2), round(yaw, 4), round(scale, 3), 1.0])
    # paved lot: the outline of the whole station, or the model's lot
    right = np.array([front[1], -front[0]])
    rect = [c + right * x * W_LOT * scale / 2 + front * z * D_LOT * scale / 2 for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    lot = s['poly'] if s['kind'] == 'lot' else np.array(rect)
    lots.append(lot)
    signs.append({'s': s, 'c': c, 'yaw': yaw, 'scale': scale})
print('instances', len(instances))

# --- Names: texture rows, quads on the canopy band and the sign panel -------------------------------
ROWH = 64
atlas = Image.new('RGB', (1024, ROWH * len(signs)), (0, 0, 0))
draw = ImageDraw.Draw(atlas)
font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
for k, g in enumerate(signs):
    bg, fg = STYLE[g['s']['look']]
    draw.rectangle((0, k * ROWH, 1023, (k + 1) * ROWH - 1), fill=bg)
    text, size = g['s']['name'], 44
    while size > 14:
        font = ImageFont.truetype(font_path, size)
        w = draw.textlength(text, font=font)
        if w < 990: break
        size -= 2
    draw.text(((1024 - w) / 2, k * ROWH + (ROWH - size) / 2 - 5), text, font=font, fill=fg)
buf = io.BytesIO(); atlas.save(buf, 'PNG')
glb = GLB()
glb.material('station_name', texture=buf.getvalue(), emissive=(0.35, 0.35, 0.35), emissive_texture=True, roughness=0.5)
glb.material('station_lot', color=(0.24, 0.24, 0.25), roughness=0.9)
CELL = 1000.0


def world(g, x, y, z):
    """Model point -> world, for the station of sign entry g."""
    s, yaw = g['scale'], g['yaw']
    cy, sy = math.cos(yaw), math.sin(yaw)
    return (g['c'][0] + (x * cy + z * sy) * s, BASE_Y + y * s, g['c'][1] + (-x * sy + z * cy) * s)


def triangulate(pts):
    """Ear clipping of a simple polygon [(x, z), ...] -> triangles."""
    if len(pts) > 3 and np.allclose(pts[0], pts[-1]): pts = pts[:-1]
    poly = list(range(len(pts)))
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area < 0: poly.reverse()
    cross = lambda o, p, q: (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    out = []
    while len(poly) > 3:
        for i in range(len(poly)):
            a, b, c = pts[poly[i - 1]], pts[poly[i]], pts[poly[(i + 1) % len(poly)]]
            if cross(a, b, c) <= 0: continue
            if any(cross(a, b, p) > 0 and cross(b, c, p) > 0 and cross(c, a, p) > 0
                   for p in (pts[j] for j in poly) if p not in (a, b, c)): continue
            out.append((a, b, c))
            poly.pop(i)
            break
        else:
            break   # not simple: stop
    if len(poly) == 3: out.append(tuple(pts[i] for i in poly))
    return out


def mesh_of(p):
    return f'_{int(p[0] // CELL)}_{int(p[1] // CELL)}'


for k, (g, lot) in enumerate(zip(signs, lots)):
    v_top, v_bot = k * ROWH / atlas.height, (k + 1) * ROWH / atlas.height
    m = mesh_of(g['c'])
    quads, uvs = [], []
    # canopy band: front and back (long sides, along x), and the two ends
    cx, cy, cz, sx, _, sz = CANOPY
    y0, y1 = cy + 0.05, cy + 0.75
    for side in (1, -1):
        z = cz + side * (sz / 2 + 0.06)
        x0, x1 = cx - side * sx * 0.38, cx + side * sx * 0.38   # left to right seen from outside
        quads.append([world(g, x0, y0, z), world(g, x1, y0, z), world(g, x1, y1, z), world(g, x0, y1, z)])
        x = cx + side * (sx / 2 + 0.06)
        z0, z1 = cz + side * sz * 0.38, cz - side * sz * 0.38
        quads.append([world(g, x, y0, z0), world(g, x, y0, z1), world(g, x, y1, z1), world(g, x, y1, z0)])
    # sign panel (faces +-x), near its top
    px, py, pz, _, ph, pd = SIGN
    for side in (1, -1):
        x = px + side * 0.22
        z0, z1 = pz + side * pd * 0.45, pz - side * pd * 0.45
        top = py + ph / 2 - 0.4
        quads.append([world(g, x, top - 0.9, z0), world(g, x, top - 0.9, z1), world(g, x, top, z1), world(g, x, top, z0)])
    uvs = [[(0, v_bot), (1, v_bot), (1, v_top), (0, v_top)]] * len(quads)
    pos, uv = [], []
    for q, w in zip(quads, uvs):
        pos += [q[0], q[1], q[2], q[0], q[2], q[3]]
        uv += [w[0], w[1], w[2], w[0], w[2], w[3]]
    glb.triangles('station_name', pos, uv, mesh='station_name' + m)
    # paved lot (triangulated outline)
    triangles = triangulate([tuple(p) for p in lot])
    pos = [(p[0], LOT_Y, p[1]) for t3 in triangles for p in t3]
    glb.triangles('station_lot', pos, [(0, 0)] * len(pos), mesh='station_lot' + m)

glb.write(os.path.join(out_dir, 'signs.glb'))

# --- Zone file for src/detailedBuildings.js -------------------------------------------------------------
allpts = np.concatenate(lots)
models = {}
for look in STYLE:
    models[look] = {'file': manifest[look]['file'], 'frontYaw': 0.0, 'size': manifest[look]['size'],
                    'colliders': parts['colliders'] + PILLARS + [[SIGN[0], SIGN[1], SIGN[2], 0.5, SIGN[4], SIGN[5]]]}
json.dump({'zone': [float(allpts[:, 0].min()), float(allpts[:, 0].max()), float(allpts[:, 1].min()), float(allpts[:, 1].max())],
           'replace': [[[round(float(x), 1), round(float(z), 1)] for x, z in lot] for lot in lots],
           'models': models, 'instances': instances}, open(os.path.join(out_dir, 'zone_stations.json'), 'w'))
print('written', os.path.join(out_dir, 'zone_stations.json'), 'and signs.glb')
