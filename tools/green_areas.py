"""Parks, gardens, lawns and woods of OpenStreetMap the city model lacks,
written as tools/reality/green.json for tools/city_processing.py (green
layers added when the tiles are regenerated).

Usage (Python 3 with numpy, opencv, shapely >= 2):
  python3 tools/green_areas.py <osm_green.json> [debug_dir]

<osm_green.json>: Overpass 'out geom' of leisure=park|garden|golf_course,
landuse=grass|forest|meadow|village_green|recreation_ground and
natural=wood|scrub|grassland over the city (see tools/reality/README.md).

For each tile, the areas already green in the model, its water and the sea
are left out; what remains becomes polygons (game x, z, with holes) of the
'vegetation' (lawns, parks, gardens) or 'forest' (woods, scrub) layer.
"""
import sys, os, json
import numpy as np
import cv2
import shapely
from shapely.geometry import Polygon, LineString, box
from shapely.ops import polygonize, unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from reality_compare import real_to_game, Grid, RES
from glb_reader import read_meshes

FOREST = {'forest', 'wood', 'scrub'}
MIN_AREA = 100.0      # m2: smaller green bits are left out
SIMPLIFY = 0.4        # m


def kind_of(tags):
    k = tags.get('landuse') or tags.get('natural') or tags.get('leisure')
    return 'forest' if k in FOREST else 'vegetation'


def polygons(el):
    """Shapely polygons of an Overpass element (way or multipolygon relation)."""
    if el['type'] == 'way':
        pts = [real_to_game(p['lat'], p['lon']) for p in el.get('geometry', [])]
        return [Polygon(pts).buffer(0)] if len(pts) >= 4 else []
    lines = {'outer': [], 'inner': []}
    for m in el.get('members', []):
        if m.get('type') == 'way' and m.get('role') in lines and len(m.get('geometry', [])) >= 2:
            lines[m['role']].append(LineString([real_to_game(p['lat'], p['lon']) for p in m['geometry']]))
    outer = unary_union(list(polygonize(lines['outer'])))
    inner = unary_union(list(polygonize(lines['inner'])))
    return [outer.difference(inner).buffer(0)] if not outer.is_empty else []


def main():
    src = sys.argv[1]
    debug = sys.argv[2] if len(sys.argv) > 2 else None
    tile_dir = os.environ.get('CITY_BASE_TILES') or os.path.join(HERE, '..', 'assets', 'casablanca_tiles')
    index = json.load(open(os.path.join(tile_dir, 'tiles.json')))['tiles']

    by_kind = {'vegetation': [], 'forest': []}
    for el in json.load(open(src))['elements']:
        for p in polygons(el):
            if p.area >= MIN_AREA: by_kind[kind_of(el.get('tags', {}))].append(p)
    green = {k: unary_union(v) for k, v in by_kind.items()}
    # A lawn inside a wood stays wood
    green['vegetation'] = green['vegetation'].difference(green['forest'])
    print({k: f'{g.area / 1e4:.0f} ha' for k, g in green.items()})

    out = {'_doc': 'Written by tools/green_areas.py from OpenStreetMap; applied by tools/city_processing.py. '
                   'Polygons in game coordinates (x, z): [exterior, hole...] per kind.',
           'vegetation': [], 'forest': [], 'tiles': []}
    totals = {'vegetation': 0.0, 'forest': 0.0}
    for t in index:
        x0, x1, z0, z1 = t['minX'], t['maxX'], t['minZ'], t['maxZ']
        cell = box(x0, z0, x1, z1)
        parts = {k: g.intersection(cell) for k, g in green.items()}
        if all(p.is_empty or p.area < MIN_AREA for p in parts.values()): continue
        grid = Grid(x0, x1, z0, z1)
        # What the model already has: green layers, water, sea
        have = np.zeros((grid.h, grid.w), np.uint8)
        for name, meshes in read_meshes(os.path.join(tile_dir, t['file'])).items():
            for mat, pos, tri in meshes:
                # (not the green layers added from this file: reruns give the same)
                if '_green' in name: continue
                if any(k in name for k in ('vegetation', 'forest', 'water')) or 'Natural' in mat:
                    grid.fill(have, pos[tri][:, :, [0, 2]], [1] * len(tri))
        have = cv2.dilate(have, np.ones((3, 3), np.uint8)) > 0
        added = False
        for kind, geom in parts.items():
            if geom.is_empty: continue
            mask = np.zeros((grid.h, grid.w), np.uint8)
            for poly in getattr(geom, 'geoms', [geom]):
                if not isinstance(poly, Polygon): continue
                rings = [np.round(grid.px(np.array(poly.exterior.coords)) * 8).astype(np.int32)]
                cv2.fillPoly(mask, rings, 1, shift=3)
                for hole in poly.interiors:
                    cv2.fillPoly(mask, [np.round(grid.px(np.array(hole.coords)) * 8).astype(np.int32)], 0, shift=3)
            mask[have] = 0
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            contours, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
            if hier is None: continue
            to_world = lambda c: np.stack([x0 + (c[:, 0, 0] + 0.5) * RES, z0 + (c[:, 0, 1] + 0.5) * RES], 1)
            for i, c in enumerate(contours):
                if hier[0][i][3] != -1 or len(c) < 3: continue   # holes handled with their parent
                holes = [to_world(contours[j]) for j in range(len(contours)) if hier[0][j][3] == i and len(contours[j]) >= 3]
                poly = Polygon(to_world(c), [h for h in holes]).buffer(0).simplify(SIMPLIFY)
                for p in getattr(poly, 'geoms', [poly]):
                    if not isinstance(p, Polygon) or p.area < MIN_AREA: continue
                    out[kind].append([[[round(x, 2), round(z, 2)] for x, z in r.coords[:-1]]
                                      for r in [p.exterior, *p.interiors]])
                    totals[kind] += p.area
                    added = True
        if added: out['tiles'].append(t['file'])
    print({k: f'{v / 1e4:.0f} ha added' for k, v in totals.items()}, len(out['tiles']), 'tiles')
    os.makedirs(os.path.join(HERE, 'reality'), exist_ok=True)
    with open(os.path.join(HERE, 'reality', 'green.json'), 'w') as f:
        json.dump(out, f, separators=(',', ':'))

    if debug:
        os.makedirs(debug, exist_ok=True)
        # Whole city, 4 m per pixel: existing green from the map image is not
        # at hand, so new polygons only (green = lawns, dark = woods)
        size, mpp = 21000, 4.0
        img = np.full((int(size / mpp),) * 2 + (3,), 235, np.uint8)
        for kind, color in (('vegetation', (80, 190, 80)), ('forest', (30, 110, 40))):
            for rings in out[kind]:
                pts = [np.round((np.array(r) - (-10000, -7000)) / mpp * 8).astype(np.int32) for r in rings]
                cv2.fillPoly(img, pts[:1], color, shift=3)
                for h in pts[1:]: cv2.fillPoly(img, [h], (235, 235, 235), shift=3)
        cv2.imwrite(os.path.join(debug, 'green_added.png'), img)


if __name__ == '__main__':
    main()
