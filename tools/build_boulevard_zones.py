"""Zones along the boulevard driven in the video (Zerktouni from the Twin
Center, past the Mövenpick underpass, then boulevard de la Résistance):
the boulevard is found in the city tiles (primary roads along the
OpenStreetMap ways of those names), then widened into
  - a band of buildings on both sides (55 m), added to the zones of
    tools/zerktouni_blocks.json for tools/place_buildings.py;
  - the sidewalks (9 m), cut in three stretches for the street trees as in
    the video: palms north of the Twin Center, big leafy trees down to the
    underpass, palms after it; and palms in the first zone of the zones
    file (the boulevard up to the corniche) -> assets/boulevard.json
    (treeZones, read by src/main.js).

Usage: python3 tools/build_boulevard_zones.py <tiles_dir> <zones.json> <out_trees.json> <map.osm>...
  (.osm files: OpenStreetMap API extracts covering the boulevard)
"""
import sys, json, math
import xml.etree.ElementTree as ET
import numpy as np, cv2

tiles_dir, zones_file, out_trees, osm_files = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
# Latitude / longitude -> game, from the Hassan II Mosque and the Twin Center;
# the city map is a little off around the boulevard: SHIFT (fitted on the
# underpass, see tools/build_underpass.py)
G = lambda la, lo: (43.5 + (lo + 7.63247) * 92700, -409.5 + (33.60822 - la) * 110950)
SHIFT = (27.0, -13.0)
NAMES = ('Zerktouni', 'Résistance')
X0, Z0, X1, Z1 = -350, 1400, 2800, 2500     # area (game m), 1 px = 1 m
TREES = [(-1e9, 120, 'palm'), (120, 527, 'ficus'), (527, 1e9, 'palm')]   # x ranges

segs = []
for f in osm_files:
    r = ET.parse(f).getroot()
    nodes = {n.get('id'): (float(n.get('lat')), float(n.get('lon'))) for n in r.iter('node')}
    for w in r.iter('way'):
        t = {x.get('k'): x.get('v') for x in w.findall('tag')}
        name = t.get('name:fr') or t.get('name', '')
        if t.get('highway') == 'primary' and any(n in name for n in NAMES):
            pts = [G(*nodes[nd.get('ref')]) for nd in w.findall('nd') if nd.get('ref') in nodes]
            segs += list(zip(pts, pts[1:]))
print('OSM segments', len(segs))

# Primary roads of the tiles
src = open(__file__.replace('build_boulevard_zones.py', 'place_buildings.py')).read()
ns = {'json': json, 'struct': __import__('struct'), 'np': np}
exec(src[src.index('def read_glb'):src.index('def piece_in_zone')], ns)   # read_glb
prim = np.zeros((Z1 - Z0, X1 - X0), np.uint8)
for t in json.load(open(f'{tiles_dir}/tiles.json'))['tiles']:
    if t['maxX'] < X0 or t['minX'] > X1 or t['maxZ'] < Z0 or t['minZ'] > Z1: continue
    for name, tris in ns['read_glb'](f"{tiles_dir}/{t['file']}"):
        if 'roads_primary' not in name and 'roads_trunk' not in name: continue
        for tri in tris:
            cv2.fillConvexPoly(prim, np.round((tri[:, [0, 2]] - [X0, Z0]) * 4).astype(np.int32), 1, shift=2)
near = np.zeros_like(prim)
for a, b in segs:
    p = lambda q: (int(round(q[0] + SHIFT[0] - X0)), int(round(q[1] + SHIFT[1] - Z0)))
    cv2.line(near, p(a), p(b), 1, 90)
blvd = prim & near
n, lab = cv2.connectedComponents(blvd)
blvd = (lab == 1 + int(np.argmax([(lab == i).sum() for i in range(1, n)]))).astype(np.uint8)


def polygons(mask, eps):
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return [[[round(float(x + X0), 1), round(float(z + Z0), 1)] for x, z in cv2.approxPolyDP(c, eps, True)[:, 0, :]]
            for c in cs if cv2.contourArea(c) >= 500]


disk = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
band = polygons(cv2.dilate(blvd, disk(55)), 3)
walk = cv2.dilate(blvd, disk(9))
xs = np.arange(X1 - X0) + X0
trees = []
for lo, hi, kind in TREES:
    part = walk.copy()
    part[:, (xs < lo) | (xs >= hi)] = 0
    trees += [{'zone': p, 'trees': kind} for p in polygons(part, 1.5)]
# North of the Twin Center (the first zone drawn on the map): palms
trees.append({'zone': json.load(open(zones_file))['zones'][0], 'trees': 'palm'})

zones = json.load(open(zones_file))
zones['boulevard'] = band   # kept apart so a rerun replaces it
json.dump(zones, open(zones_file, 'w'), indent=1)
json.dump({'treeZones': trees}, open(out_trees, 'w'))
print('band', [len(p) for p in band], 'tree zones', [(z['trees'], len(z['zone'])) for z in trees])
