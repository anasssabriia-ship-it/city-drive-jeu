"""Rebuilds the buildings of the zones of tools/zerktouni_blocks.json on their
own footprints, in the style of the video of boulevard Zerktouni: every
roof of the city tiles in the zones (a building, or a part of a block at
one height) becomes a building with
  - its exact outline (so no overlaps, no gaps, nothing squashed),
  - a height snapped to whole floors (7 floors at least along the main
    boulevards, as on the video),
  - on walls facing a street: windows, shops on the ground floor, and the
    balconies / bay windows / bands of its style; on walls against a lower
    neighbor: a blind wall, sometimes with an advertisement; walls hidden by
    a neighbor are left out,
  - a flat roof with a parapet, a stair house and water tanks.
Styles (texture atlases of tools/casa_style.py): white with balconies, cream
with bay windows, Art Deco bands, glass offices, beige, white tower (tall);
and, after the generated models of downtown buildings: white with red
pilasters and arched top windows ('rouge'), cream Art Deco with bands and
arched top windows ('arcade'), balconies with dark railings ('loggia'),
large windows between thin pilasters ('grid'). The zones file can give its
own "styles" ({name: weight}) and "drop": places kept empty (models placed
by hand there), without changing the draws of the other buildings.

Writes <out>.glb (game coordinates, cut into 250 m cells, one mesh per cell
and style, placed as a landmark in src/main.js) and <out>.json (the zones
whose map buildings it replaces).

Usage: python3 tools/build_zone_buildings.py <tiles_dir> <zones.json> <out>
(the geometry is computed here with OpenCV, then Blender, found next to the
project, draws the textures and writes the file: this same script with
--export)
"""
import sys, os, json, math, struct, subprocess
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from casa_style import BAY, FLOOR, GROUND, make_atlas, tile_uv, WIN, SHOP, WALL, ROOF, TRIM, METAL, CURTAIN, DARK, ARCH, BIG, RED, RAIL

def export(out):
    """Second step, inside Blender: textures, meshes, the .glb file."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = {
        # (walls an off-white of downtown plaster, not paper white)
        'white': make_atlas('zb_white', (0.87, 0.86, 0.82), (0.78, 0.78, 0.76), (0.30, 0.36, 0.42), (0.84, 0.82, 0.78)),
        'cream': make_atlas('zb_cream', (0.86, 0.80, 0.68), (0.91, 0.89, 0.84), (0.28, 0.33, 0.38), (0.55, 0.42, 0.30)),
        'deco': make_atlas('zb_deco', (0.89, 0.88, 0.85), (0.84, 0.84, 0.82), (0.30, 0.36, 0.42), (0.55, 0.70, 0.80)),
        'glass': make_atlas('zb_glass', (0.88, 0.88, 0.87), (0.82, 0.83, 0.83), (0.22, 0.36, 0.40), (0.7, 0.7, 0.7)),
        'beige': make_atlas('zb_beige', (0.87, 0.77, 0.66), (0.93, 0.91, 0.86), (0.28, 0.33, 0.38), (0.60, 0.48, 0.36)),
        'tower': make_atlas('zb_tower', (0.87, 0.87, 0.86), (0.76, 0.77, 0.78), (0.26, 0.32, 0.38), (0.80, 0.80, 0.78)),
        'rouge': make_atlas('zb_rouge', (0.86, 0.85, 0.82), (0.80, 0.79, 0.77), (0.24, 0.28, 0.33), (0.62, 0.30, 0.24)),
        'arcade': make_atlas('zb_arcade', (0.84, 0.78, 0.66), (0.90, 0.87, 0.81), (0.25, 0.29, 0.33), (0.50, 0.40, 0.30)),
        'loggia': make_atlas('zb_loggia', (0.86, 0.85, 0.83), (0.74, 0.74, 0.73), (0.24, 0.28, 0.32), (0.80, 0.78, 0.74)),
        'grid': make_atlas('zb_grid', (0.83, 0.83, 0.82), (0.62, 0.63, 0.64), (0.26, 0.31, 0.36), (0.75, 0.75, 0.74)),
    }
    objs = []
    for item in np.load(out + '_geom.npz')['chunks']:
        c = json.loads(str(item))
        i, j, style = c['key']
        me = bpy.data.meshes.new(f'zb_{i}_{j}_{style}')
        me.from_pydata([tuple(v) for v in c['v']], [], [tuple(f) for f in c['f']])
        me.materials.append(mats[style])
        layer = me.uv_layers.new()
        for f, uv in zip(me.polygons, c['uv']):
            for li, (u, v) in zip(f.loop_indices, uv): layer.data[li].uv = (u, v)
        me.validate()
        o = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out + '.glb', export_format='GLB', export_yup=True, use_selection=True,
                              export_image_format='JPEG')
    print(len(objs), 'meshes')


if '--export' in sys.argv:
    export(sys.argv[-1])
    sys.exit(0)

import cv2
tiles_dir, zones_file, out = sys.argv[1:4]
rng = np.random.default_rng(5)
CELL = 250.0      # m, output cells
RES = 0.5         # m, rasters
MIN_BLVD_FLOORS = 7

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'place_buildings.py')).read()
ns = {'json': json, 'struct': struct, 'np': np}
exec(src[src.index('def read_glb'):src.index('def piece_in_zone')], ns)
read_glb = ns['read_glb']

config = json.load(open(zones_file))
ZONES = config['zones'] + config.get('boulevard', [])
EXCLUDE = config.get('exclude', [])
DROP = config.get('drop', [])
# Map buildings kept as they are: a fifth of their roof or more in a "keep"
# polygon (landmarks, public buildings), or holding a "keep_points" point
KEEP = config.get('keep', [])
KEEP_POINTS = np.array(config.get('keep_points', []), float).reshape(-1, 2)


def kept(tris):
    xz = tris[:, :, [0, 2]]
    if len(KEEP_POINTS):
        a, b, c = xz[:, 0][:, None], xz[:, 1][:, None], xz[:, 2][:, None]
        p = KEEP_POINTS[None]
        cr = lambda u, v, w: (v[..., 0] - u[..., 0]) * (w[..., 1] - u[..., 1]) - (v[..., 1] - u[..., 1]) * (w[..., 0] - u[..., 0])
        d1, d2, d3 = cr(a, b, p), cr(b, c, p), cr(c, a, p)
        if (((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))).any(): return True
    if KEEP:
        cen = xz.mean(1)
        area = 0.5 * np.abs(np.cross(xz[:, 1] - xz[:, 0], xz[:, 2] - xz[:, 0]))
        box = [(np.min(np.array(q)[:, 0]), np.max(np.array(q)[:, 0]), np.min(np.array(q)[:, 1]), np.max(np.array(q)[:, 1])) for q in KEEP]
        hit = np.zeros(len(cen), bool)
        for q, (x0, x1, z0, z1) in zip(KEEP, box):
            near = (cen[:, 0] >= x0) & (cen[:, 0] <= x1) & (cen[:, 1] >= z0) & (cen[:, 1] <= z1) & ~hit
            for i in np.nonzero(near)[0]: hit[i] = inside(q, *cen[i])
        if area[hit].sum() >= 0.2 * area.sum(): return True
    return False
# Places kept free of buildings: the "replace" outlines of other zone files
# (fuel station lots, tools/place_stations.py)
for f in config.get('free', []):
    if os.path.exists(f): EXCLUDE = EXCLUDE + json.load(open(f))['replace']


def inside(poly, x, z):
    if not isinstance(poly[0], (list, tuple)):
        return poly[0] <= x <= poly[1] and poly[2] <= z <= poly[3]
    res = False
    j = len(poly) - 1
    for i in range(len(poly)):
        (xi, zi), (xj, zj) = poly[i], poly[j]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi: res = not res
        j = i
    return res


def in_zone(x, z):
    return any(inside(p, x, z) for p in ZONES) and not any(inside(p, x, z) for p in EXCLUDE)


pts = [p for poly in ZONES for p in poly]
ZX0, ZX1 = min(p[0] for p in pts) - 60, max(p[0] for p in pts) + 60
ZZ0, ZZ1 = min(p[1] for p in pts) - 60, max(p[1] for p in pts) + 60
GW, GH = int((ZX1 - ZX0) / RES), int((ZZ1 - ZZ0) / RES)
to_px = lambda xz: np.round((np.asarray(xz) - [ZX0, ZZ0]) / RES * 4).astype(np.int32)   # shift=2


def pieces_of(tris):
    """Connected pieces (vertices welded by position): label per triangle."""
    v = np.round(tris.reshape(-1, 3), 3)
    _, ids = np.unique(v, axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    label = np.arange(ids.max() + 1)
    while True:
        m = label[ids].min(1)
        new = label.copy()
        np.minimum.at(new, ids.ravel(), np.repeat(m, 3))
        new = new[new]
        if np.array_equal(new, label): break
        label = new
    return label[ids[:, 0]], ids


# --- Read the map: roofs of the buildings to rebuild, heights of the others, roads ----------
heights = np.zeros((GH, GW), np.float32)    # roof height of every building (new ones later)
roads = np.zeros((GH, GW), np.uint8)
primary = np.zeros((GH, GW), np.uint8)
parts = []                                   # {'tris': roof triangles (n,3,3), 'h': height}
KEPT = []                                    # map buildings kept in the zones (their centers)
index = json.load(open(os.path.join(tiles_dir, 'tiles.json')))['tiles']
for t in index:
    if t['maxX'] < ZX0 or t['minX'] > ZX1 or t['maxZ'] < ZZ0 or t['minZ'] > ZZ1: continue
    for name, tris in read_glb(os.path.join(tiles_dir, t['file'])):
        if 'roads_' in name:
            for tri in tris:
                cv2.fillConvexPoly(roads, to_px(tri[:, [0, 2]]), 1, shift=2)
                if 'primary' in name or 'trunk' in name: cv2.fillConvexPoly(primary, to_px(tri[:, [0, 2]]), 1, shift=2)
            continue
        if 'buildings' not in name: continue
        nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        ny = nrm[:, 1] / (np.linalg.norm(nrm, axis=1) + 1e-12)
        label, ids = pieces_of(tris)
        for piece in np.unique(label):
            sel = label == piece
            p = tris[sel].reshape(-1, 3)
            cx, cz = (p[:, 0].min() + p[:, 0].max()) / 2, (p[:, 2].min() + p[:, 2].max()) / 2
            roof = sel & (ny > 0.9) & (tris[:, :, 1].min(1) > 2)
            keep_it = in_zone(cx, cz) and roof.any() and kept(tris[roof])
            if keep_it: KEPT.append([round(cx - 0.5, 2), round(cx + 0.5, 2), round(cz - 0.5, 2), round(cz + 0.5, 2)])
            if not in_zone(cx, cz) or keep_it:
                for tri in tris[roof]:
                    cv2.fillConvexPoly(heights, to_px(tri[:, [0, 2]]), float(tri[:, 1].mean()), shift=2)
                continue
            # Roof parts: connected roof triangles at one height
            rt = tris[roof]
            if not len(rt): continue
            lab2, _ = pieces_of(rt)
            for r in np.unique(lab2):
                rr = rt[lab2 == r]
                for h in np.unique(np.round(rr[:, :, 1].mean(1) / 0.5) * 0.5):
                    part = rr[np.abs(rr[:, :, 1].mean(1) - h) < 0.3]
                    if len(part): parts.append({'tris': part, 'h': float(h)})
print('roof parts to rebuild', len(parts))


# --- Outlines --------------------------------------------------------------------------------
def outline(tris):
    """Closed loops (x, z) around triangles, simplified."""
    key = lambda p: (round(p[0], 2), round(p[2], 2))
    count = {}
    for tri in tris:
        k = [key(p) for p in tri]
        for a, b in ((k[0], k[1]), (k[1], k[2]), (k[2], k[0])):
            e = (a, b) if a < b else (b, a)
            count[e] = count.get(e, 0) + 1
    nxt = {}
    for (a, b), c in count.items():
        if c == 1:
            nxt.setdefault(a, []).append(b); nxt.setdefault(b, []).append(a)
    loops, seen = [], set()
    for start in list(nxt):
        if start in seen: continue
        loop, prev, cur = [start], None, start
        seen.add(start)
        while True:
            options = [q for q in nxt[cur] if q != prev and (q not in seen or q == start)]
            if not options: break
            q = options[0]
            if q == start: break
            loop.append(q); seen.add(q); prev, cur = cur, q
        if len(loop) >= 3:
            c = cv2.approxPolyDP(np.array(loop, np.float32).reshape(-1, 1, 2), 0.25, True)[:, 0, :]
            if len(c) >= 3: loops.append(c.astype(float))
    return loops


# --- Places of the models placed by hand ("drop"): cut out of the roofs ---------------------
def subtract_convex(poly, convex):
    """Parts of the polygon poly (x, z points) outside the convex polygon."""
    c = np.array(convex, float)
    if np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]) < 0: c = c[::-1]
    kept, rest = [], [np.array(q, float) for q in poly]
    for i in range(len(c)):
        a, b = c[i], c[(i + 1) % len(c)]
        side = lambda v: (b[0] - a[0]) * (v[1] - a[1]) - (b[1] - a[1]) * (v[0] - a[0])
        out, ins = [], []
        for j in range(len(rest)):
            p0, p1 = rest[j], rest[(j + 1) % len(rest)]
            s0, s1 = side(p0), side(p1)
            (ins if s0 > 0 else out).append(p0)
            if (s0 > 0) != (s1 > 0):
                v = p0 + (p1 - p0) * (s0 / (s0 - s1)); out.append(v); ins.append(v)
        if len(out) >= 3: kept.append(out)
        rest = ins
        if len(rest) < 3: break
    return kept if len(rest) >= 3 else [list(map(np.array, poly))]


if DROP:
    for p in parts:
        pieces = [t[:, [0, 2]] for t in p['tris']]
        for q in DROP:
            pieces = [r for piece in pieces for r in subtract_convex(piece, q)]
        tris = [np.array([[v[0], p['h'], v[1]] for v in (r[0], r[k], r[k + 1])]) for r in pieces for k in range(1, len(r) - 1)]
        area = sum(0.5 * abs((t[1, 0] - t[0, 0]) * (t[2, 2] - t[0, 2]) - (t[2, 0] - t[0, 0]) * (t[1, 2] - t[0, 2])) for t in tris)
        if area < 15: p['dropped'] = True; continue
        p['tris'] = np.array(tris)
    # the models stand there: walls against them are hidden
    for q in DROP:
        cv2.fillPoly(heights, [to_px(np.array(q))], 60.0, shift=2)

for p in parts:
    p['loops'] = outline(p['tris'])
    p['area'] = float(sum(0.5 * np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) for t in p['tris']))

# New heights: whole floors; along the main boulevards at least MIN_BLVD_FLOORS
near_primary = cv2.dilate(primary, np.ones((int(18 / RES), int(18 / RES)), np.uint8))
for p in parts:
    floors = int(np.clip(round((p['h'] - GROUND) / FLOOR), 2, 16))
    c = p['tris'].reshape(-1, 3).mean(0)
    if any(near_primary[int((pt[1] - ZZ0) / RES), int((pt[0] - ZX0) / RES)] for loop in p['loops'] for pt in loop
           if 0 <= int((pt[1] - ZZ0) / RES) < GH and 0 <= int((pt[0] - ZX0) / RES) < GW):
        floors = max(floors, int(rng.integers(MIN_BLVD_FLOORS, MIN_BLVD_FLOORS + 5)))
    p['floors'] = floors
    p['top'] = GROUND + floors * FLOOR
    for tri in p['tris']:
        cv2.fillConvexPoly(heights, to_px(tri[:, [0, 2]]), p['top'], shift=2)

# Styles: name, weight
STYLES = list(config['styles'].items()) if 'styles' in config else [('white', 3), ('cream', 3), ('deco', 2), ('glass', 1), ('beige', 1.5)]
for p in parts:
    if p['floors'] >= 13: p['style'] = 'tower'
    else: p['style'] = STYLES[rng.choice(len(STYLES), p=np.array([w for _, w in STYLES]) / sum(w for _, w in STYLES))][0]

# --- Geometry, per (cell, style) ----------------------------------------------------------------
chunks = {}


def chunk(x, z, style):
    k = (int(x // CELL), int(z // CELL), style)
    if k not in chunks: chunks[k] = {'v': [], 'f': [], 'uv': []}
    return chunks[k]


B = lambda x, z, y: (float(x), float(-z), float(y))   # game -> Blender


def quad(c, p, tile, w=1, h=1, uv=None):
    i = len(c['v'])
    c['v'] += p
    c['f'].append((i, i + 1, i + 2, i + 3))
    c['uv'].append(uv or tile_uv(*tile, w, h))


def slab(c, a, b, n, depth, z0, z1, tile):
    """Box against the wall a -> b (x, z), out by depth along n, from z0 to z1."""
    a2, b2 = a + n * depth, b + n * depth
    quad(c, [B(*a2, z0), B(*b2, z0), B(*b2, z1), B(*a2, z1)], tile)        # front
    quad(c, [B(*a, z1), B(*b, z1), B(*b2, z1), B(*a2, z1)], tile)          # top
    quad(c, [B(*a2, z0), B(*b2, z0), B(*b, z0), B(*a, z0)], tile)          # bottom
    quad(c, [B(*a, z0), B(*a2, z0), B(*a2, z1), B(*a, z1)], tile)          # ends
    quad(c, [B(*b2, z0), B(*b, z0), B(*b, z1), B(*b2, z1)], tile)


def sample(grid, x, z):
    i, j = int((z - ZZ0) / RES), int((x - ZX0) / RES)
    return grid[i, j] if 0 <= i < GH and 0 <= j < GW else 0


stats = {'parts': 0, 'faces': 0, 'blind': 0, 'ads': 0}
shopfronts = []   # ground floors on a street: [ax, az, bx, bz, nx, nz] (n: outward), for tools/build_cafes.py
for k_part, p in enumerate(parts):
    rng = np.random.default_rng((5, k_part))     # each building its own draws
    style, top, floors = p['style'], p['top'], p['floors']
    cx, _, cz = p['tris'].reshape(-1, 3).mean(0)
    dropped = p.get('dropped', False)
    # (a dropped part is still drawn, into nothing: the draws of the others stay the same)
    c = {'v': [], 'f': [], 'uv': []} if dropped else chunk(cx, cz, style)
    stats['dropped'] = stats.get('dropped', 0) + dropped
    # the part's own footprint, on a small local grid
    xy = p['tris'].reshape(-1, 3)[:, [0, 2]]
    ox, oz = xy.min(0) - 3
    own_grid = np.zeros((int((xy[:, 1].max() + 3 - oz) / RES) + 1, int((xy[:, 0].max() + 3 - ox) / RES) + 1), np.uint8)
    for tri in p['tris']:
        cv2.fillConvexPoly(own_grid, np.round((tri[:, [0, 2]] - [ox, oz]) / RES * 4).astype(np.int32), 1, shift=2)

    def own_at(x, z):
        i, j = int((z - oz) / RES), int((x - ox) / RES)
        return own_grid[i, j] if 0 <= i < own_grid.shape[0] and 0 <= j < own_grid.shape[1] else 0
    stats['parts'] += 1
    for loop in p['loops']:
        n_pts = len(loop)
        for i in range(n_pts):
            a, b = loop[i], loop[(i + 1) % n_pts]
            d = b - a
            L = float(np.linalg.norm(d))
            if L < 0.3: continue
            d /= L
            n = np.array([d[1], -d[0]])
            mid = (a + b) / 2
            if own_at(*(mid + n * 0.6)): n = -n              # outward
            # what is in front: a neighbor (its height), the street, a courtyard
            nb = max(sample(heights, *(a + d * L * u + n * 1.0)) for u in (0.15, 0.5, 0.85))
            street = any(sample(roads, *(mid + n * k)) for k in (3, 6, 9, 12))
            if street and nb <= 0.5 and L >= 4 and not dropped:
                shopfronts.append([round(float(v), 2) for v in (*a, *b, *n)])
            # facade quads, bay by bay
            nbays = max(1, round(L / BAY))
            rows = [('shop', 0.0, GROUND)] + [('win', GROUND + f * FLOOR, GROUND + (f + 1) * FLOOR) for f in range(floors)]
            ad_row = None
            if nb > 0.5 and top - nb > 9 and L > 9 and rng.random() < 0.3:
                ad_row = (nb + 1.5, min(top - 1.0, nb + 1.5 + min(L * 0.5, 7)))
                stats['ads'] += 1
            for kind, z0, z1 in rows:
                if z1 <= nb + 0.05: continue                    # hidden by the neighbor
                for k in range(nbays):
                    p0 = a + d * L * k / nbays
                    p1 = a + d * L * (k + 1) / nbays
                    if nb > 0.5:
                        tile = WALL; stats['blind'] += 1
                    elif kind == 'shop':
                        tile = SHOP[rng.integers(4)] if street else WALL
                    elif style == 'glass':
                        tile = CURTAIN
                    elif style == 'deco':
                        tile = WIN[[1, 3][rng.integers(2)]]
                    elif style in ('rouge', 'arcade') and z1 >= top - 0.05:
                        tile = ARCH                                 # arched windows on the top floor
                    elif style == 'grid':
                        tile = BIG
                    else:
                        tile = WIN[rng.integers(4)]
                    quad(c, [B(*p0, z0), B(*p1, z0), B(*p1, z1), B(*p0, z1)], tile)
            if ad_row:   # advertisement on the blind wall
                z0, z1 = ad_row
                w = min(L * 0.7, (z1 - z0) * 2)
                q0 = mid - d * w / 2 + n * 0.25
                q1 = mid + d * w / 2 + n * 0.25
                quad(c, [B(*q0, z0), B(*q1, z0), B(*q1, z1), B(*q0, z1)], (3, 0), w=2)
            # street-facing extras of the style
            if nb <= 0.5 and L >= 7:
                ia, ib = a + d * 0.6, b - d * 0.6
                for f in range(1, floors + 1):
                    z = GROUND + (f - 1) * FLOOR
                    if style == 'white' or (style == 'beige' and f % 2):
                        slab(c, ia, ib, n, 1.2, z - 0.05, z + 0.15, TRIM)
                        slab(c, ia + n * 1.05, ib + n * 1.05, n, 0.15, z + 0.15, z + 1.05, TRIM)
                    elif style == 'tower':
                        slab(c, ia, ib, n, 1.0, z - 0.05, z + 0.12, TRIM)
                        slab(c, ia + n * 0.9, ib + n * 0.9, n, 0.1, z + 0.12, z + 1.0, METAL)
                    elif style in ('deco', 'arcade'):
                        slab(c, a, b, n, 0.15, z + FLOOR - 0.12, z + FLOOR + 0.08, TRIM)
                    elif style == 'loggia':                    # balconies, every other bay
                        nb_ = max(1, round(L / BAY))
                        for k in range(nb_):
                            if (k + f) % 2: continue
                            q0, q1 = a + d * L * k / nb_ + d * 0.15, a + d * L * (k + 1) / nb_ - d * 0.15
                            slab(c, q0, q1, n, 1.1, z - 0.05, z + 0.12, TRIM)
                            slab(c, q0 + n * 1.0, q1 + n * 1.0, n, 0.08, z + 0.12, z + 1.05, RAIL)
                if style == 'grid' and L >= 7:                 # thin pilasters between the bays
                    nb_ = max(1, round(L / BAY))
                    for k in range(1, nb_):
                        q = a + d * L * k / nb_
                        slab(c, q - d * 0.18, q + d * 0.18, n, 0.18, GROUND, top, TRIM)
                if style == 'rouge' and L >= 9:                # two red pilasters framing the middle, a red band above
                    half = min(L * 0.22, 4.5)
                    for u in (L / 2 - half, L / 2 + half):
                        q = a + d * u
                        slab(c, q - d * 0.45, q + d * 0.45, n, 0.3, GROUND, top + 0.6, RED)
                    q0, q1 = a + d * (L / 2 - half), a + d * (L / 2 + half)
                    slab(c, q0, q1, n, 0.22, top - FLOOR - 0.25, top - FLOOR + 0.1, RED)
                if style == 'cream' and floors >= 3:      # bay windows every ~11 m
                    for u in np.arange(5.0, L - 4.0, 11.0):
                        q0, q1 = a + d * (u - BAY), a + d * (u + BAY)
                        for f in range(floors):
                            z0, z1 = GROUND + f * FLOOR, GROUND + (f + 1) * FLOOR
                            o0, o1 = q0 + n * 1.0, q1 + n * 1.0
                            for e0, e1 in ((o0, (o0 + o1) / 2), ((o0 + o1) / 2, o1)):
                                quad(c, [B(*e0, z0), B(*e1, z0), B(*e1, z1), B(*e0, z1)], WIN[rng.integers(4)])
                            quad(c, [B(*q0, z0), B(*o0, z0), B(*o0, z1), B(*q0, z1)], WALL)
                            quad(c, [B(*o1, z0), B(*q1, z0), B(*q1, z1), B(*o1, z1)], WALL)
                        quad(c, [B(*q0, top), B(*q1, top), B(*o1, top), B(*o0, top)], ROOF)
                        quad(c, [B(*o0, GROUND), B(*o1, GROUND), B(*q1, GROUND), B(*q0, GROUND)], TRIM)
                if style == 'glass':                         # canopy over the entrance
                    slab(c, ia, ib, n, 2.5, GROUND - 0.3, GROUND, TRIM)
            # parapet on the roof edge
            slab(c, a - n * 0.2, b - n * 0.2, n, 0.2, top, top + 0.9, TRIM)
    # roof
    for tri in p['tris']:
        q = [B(v[0], v[2], top) for v in tri]
        quad(c, [q[0], q[1], q[2], q[2]], ROOF)
    # stair house and water tanks on big roofs
    if p['area'] > 90:
        cs = p['tris'][rng.choice(len(p['tris']), size=min(3, len(p['tris'])), replace=False)].mean(1)
        for k, (x, _, z) in enumerate(cs):
            if not own_at(x + 2, z + 2) or not own_at(x - 2, z - 2): continue
            s = 2.0 if k == 0 else 0.6
            h = 2.6 if k == 0 else 1.4
            q0, q1 = np.array([x - s, z]), np.array([x + s, z])
            slab(c, q0 - np.array([0, s]), q1 - np.array([0, s]), np.array([0.0, 1.0]), 2 * s, top, top + h, WALL if k == 0 else METAL)

for c in chunks.values(): stats['faces'] += len(c['f'])
print(stats)

# --- Hand over to Blender -------------------------------------------------------------------
np.savez_compressed(out + '_geom.npz', chunks=np.array([json.dumps({'key': list(map(str, k)), **c}) for k, c in chunks.items()]))
blender = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'blender-5.0.0-linux-x64', 'blender')
subprocess.run([blender, '-b', '--python', os.path.abspath(__file__), '--', '--export', out], check=True)
os.remove(out + '_geom.npz')
# The game removes the map buildings of the zones, except in EXCLUDE (kept)
json.dump({'replace': [{'zone': z, 'except': EXCLUDE + KEPT} for z in ZONES], 'shopfronts': shopfronts}, open(out + '.json', 'w'))
print('kept', len(KEPT), 'map buildings in the zones')
print('written', out + '.glb', os.path.getsize(out + '.glb') // 1048576, 'MB')
